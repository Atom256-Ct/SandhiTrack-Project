"""Loopback-only HTTP application for the synthetic SandhiTrack demonstration."""
import argparse
import hmac
import json
import mimetypes
import os
import re
import sqlite3
import ssl
import subprocess
import threading
import urllib.error
import urllib.request
from contextlib import closing
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
import ledger
import clinical
import privacy
import accounts
from grounding import corpus, lookup, retrieve, verify_citations
from worker import MODEL_ID, spans, worker_secret

ROOT = Path(__file__).resolve().parent
WORKER = (os.environ.get("WORKER_URL") or os.environ.get("SANDHITRACK_WORKER_URL") or "http://127.0.0.1:8742").rstrip("/")
WORKER_TIMEOUT = float(os.environ.get("WORKER_TIMEOUT", "7"))
worker_lock = threading.Lock()
started_worker = None


def drafting_status(start=False):
    global started_worker
    try:
        return local_worker("/health")
    except RuntimeError:
        pass
    with worker_lock:
        if started_worker is not None and started_worker.poll() is None:
            return {"ready":False, "starting":True}
        if start and re.fullmatch(r"http://(?:127\.0\.0\.1|localhost):\d+", WORKER):
            configured = os.environ.get("SANDHITRACK_MODEL_DIR")
            choices = [Path(configured)] if configured else [ROOT/"local/AyurParam", Path("D:/Ayurparam")]
            folder = next((p for p in choices if (p/"config.json").is_file()),None)
            runtime = ROOT/".venv-gpu"/("Scripts/python.exe" if os.name=="nt" else "bin/python")
            if folder and runtime.is_file():
                try:
                    started_worker = subprocess.Popen(
                        [str(runtime),str(ROOT/"worker.py"),"--model-dir",str(folder.resolve()),"--device","cuda4"],
                        cwd=ROOT, creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
                    return {"ready":False,"starting":True}
                except OSError:
                    pass
    return {"ready":False,"starting":False}


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def local_worker(path, note=None, context=None):
    key = os.environ.get("WORKER_BEARER_SECRET","")
    remote = not re.fullmatch(r"http://(?:127\.0\.0\.1|localhost):\d+",WORKER)
    if remote and (len(key)<32 or not re.fullmatch(r"https://[a-z0-9.-]+(?::\d+)?",WORKER,re.I)):
        raise RuntimeError("Remote worker needs HTTPS and a strong secret.")
    if not remote:
        key = worker_secret()
    headers = {"Content-Type":"application/json"}
    if key:
        headers["Authorization"] = "Bearer " + key
    payload = {"note":note,"context":context or []}
    req = urllib.request.Request(WORKER+path, data=None if note is None else json.dumps(payload,ensure_ascii=False).encode(),headers=headers)
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    try:
        with opener.open(req, timeout=5 if note is None else WORKER_TIMEOUT) as response:
            data = json.load(response)
    except urllib.error.HTTPError as exc:
        if exc.code == 422:
            raise ValueError("We couldn’t prepare a draft from this note. Try up to nine short sentences or enter the fields yourself.") from exc
        raise RuntimeError("The draft could not be prepared. You can still enter the fields yourself.") from exc
    except (OSError, ValueError) as exc:
        raise RuntimeError("Drafting is temporarily unavailable. You can still enter the fields yourself.") from exc
    if not isinstance(data, dict) or data.get("model") != MODEL_ID:
        raise RuntimeError("Drafting is unavailable. You can still enter the fields yourself.")
    return data


def checked_draft(note, raw):
    allowed = spans(note, max_sentences=None)
    fields = raw.get("fields")
    if not isinstance(fields, dict) or set(fields) != set(ledger.FIELDS):
        raise ValueError("Draft failed the field check. Use manual entry.")
    if all(value is None for value in fields.values()):
        raise ValueError("No source-backed fields were extracted. Use manual entry.")
    for value in fields.values():
        if value is not None and value not in allowed:
            raise ValueError("Draft failed the source-span check. Use manual entry.")
    if len({v["start"] for v in fields.values() if v}) != sum(v is not None for v in fields.values()):
        raise ValueError("Duplicate draft spans. Use manual entry.")
    return fields


class Handler(BaseHTTPRequestHandler):
    def respond(self, status, data, mime="application/json; charset=utf-8", headers=()):
        body = data if isinstance(data, bytes) else json.dumps(data, ensure_ascii=False).encode()
        try:
            self.send_response(status)
            self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control","no-store")
            for key,value in headers:
                self.send_header(key,value)
            self.send_header("X-Content-Type-Options","nosniff")
            self.send_header("Content-Security-Policy","default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
            self.end_headers()
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionAbortedError, ConnectionResetError):
            pass

    def dispatch(self, method):
        bound_host = self.server.server_address[0]
        extra_hosts = tuple(h.strip() for h in os.environ.get("ALLOWED_HOSTS", "").split(",") if h.strip())
        hosts = extra_hosts or (("127.0.0.1","localhost") if bound_host in ("127.0.0.1","0.0.0.0") else (bound_host,))
        if self.headers.get("Host","").split(":")[0] not in hosts:
            return self.respond(403, {"error":"Local requests only."})
        raw_split = urlsplit(self.path)
        p = raw_split.path
        if p.startswith("/api/v1/"):
            p = "/api/" + p[len("/api/v1/"):]
        if p.startswith("/api/") and os.environ.get("REQUIRE_BRIDGE_KEY") == "1":
            bridge_key = os.environ.get("SANDHI_BRIDGE_KEY", "")
            supplied = self.headers.get("Authorization", "").encode()
            if len(bridge_key) < 32 or not hmac.compare_digest(supplied, ("Bearer " + bridge_key).encode()):
                return self.respond(403, {"error":"Bridge authorization required."})
        token = accounts.cookie_token(self.headers.get("Cookie"))
        with closing(ledger.connection()) as auth_db:
            user = accounts.practitioner(auth_db,token) if token else None
        if method == "GET" and ((p=="/" and not user) or (p=="/signin" and user)):
            return self.respond(303,b"","text/plain",headers=[("Location","/" if user else "/signin")])
        if method == "GET" and p in ("/","/signin","/checkin","/signin.js","/features.js","/checkin.html","/checkin.js","/language.js","/app.js","/styles.css","/mark.svg","/report","/report.css","/sources",
                                     "/app.webmanifest","/app-192.png","/app-512.png","/touch-icon.png","/botanical.webp","/sw.js","/install.js"):
            file = {"/": ROOT/"web/index.html", "/report": ROOT/"docs/technical-clinical-report.html",
                    "/signin": ROOT/"web/signin.html", "/checkin": ROOT/"web/checkin.html",
                    "/report.css": ROOT/"docs/report.css",
                    "/sources": ROOT/"data/SOURCES.md"}.get(p, ROOT/"web"/p[1:])
            mime = {".md":"text/plain",".js":"text/javascript",".webmanifest":"application/manifest+json",
                    ".webp":"image/webp"}.get(file.suffix, mimetypes.guess_type(file)[0]) or "application/octet-stream"
            return self.respond(200, file.read_bytes(), mime+("; charset=utf-8" if mime.startswith("text/") else ""))
        obj = {}
        if method == "POST":
            origin = self.headers.get("Origin")
            https = isinstance(self.connection,ssl.SSLSocket) or (
                os.environ.get("TRUST_PROXY_PROTO") == "1" and
                self.headers.get("X-Forwarded-Proto", "").split(",")[0].strip().lower() == "https"
            )
            if origin and origin != ("https://" if https else "http://") + self.headers.get("Host",""):
                return self.respond(403, {"error":"Local form requests only."})
            if self.headers.get_content_type() != "application/json":
                return self.respond(415, {"error":"JSON body required."})
            length = int(self.headers.get("Content-Length",0))
            if not 0 < length <= 32000:
                return self.respond(413, {"error":"Invalid request size."})
            obj = json.loads(self.rfile.read(length))
            if not isinstance(obj,dict):
                raise ValueError("Expected a form object.")
        if method=="POST" and p in ("/api/register","/api/signin","/api/signout"):
            with closing(ledger.connection()) as db, db:
                if p=="/api/signout":
                    fresh, age = "", 0
                else:
                    fresh = accounts.authenticate(db,obj,p=="/api/register")
                    if not fresh:
                        return self.respond(401,{"error":"Check your username and password."})
                    age = accounts.TTL
                db.execute("DELETE FROM sessions WHERE digest=?", (accounts.fingerprint(token),))
                db.commit()
                cookie = f"{accounts.COOKIE}={fresh}; Path=/; HttpOnly; SameSite=Strict; Max-Age={age}"
                if https:
                    cookie += "; Secure"
                return self.respond(200,{"ok":True},headers=[("Set-Cookie",cookie)])
        if method=="POST" and p=="/api/patient-checkin":
            return self.respond(201,privacy.checkin(obj))
        if not user:
            return self.respond(401,{"error":"Sign in to open the practitioner workspace."})
        if method=="GET" and p=="/api/session":
            return self.respond(200,user)
        if method=="POST" and p=="/api/profile":
            name = ledger.required(obj,"name",48)
            with closing(ledger.connection()) as db, db:
                db.execute("UPDATE accounts SET name=? WHERE username=?", (name,user["username"]))
            return self.respond(200,dict(user,name=name))
        if (method,p) in (("GET","/api/model"),("POST","/api/drafting/start")):
            return self.respond(200,drafting_status(method=="POST"))
        if method == "GET" and p == "/api/sources":
            return self.respond(200, corpus())
        verse_match = re.fullmatch(r"/api/corpus/verses/([A-Za-z0-9._-]+)", p)
        if method == "GET" and verse_match:
            verse = next((r for r in corpus() if r["id"] == verse_match.group(1)), None)
            if not verse:
                return self.respond(404, {"error":"Verse not found."})
            return self.respond(200, verse)
        if method == "POST" and p == "/api/lookup":
            return self.respond(200, lookup(ledger.required(obj,"query",500)))
        if method == "POST" and p == "/api/candidates":
            return self.respond(200, retrieve(ledger.required(obj,"finding")))
        if method == "POST" and p == "/api/safety/check":
            return self.respond(200, clinical.check(obj, str(obj.get("age", ""))))
        actor = user["username"]
        with closing(privacy.workspace(actor)) as db, db:
            if p == "/api/cases" and method == "GET":
                # Existing casebooks store the presenting complaint in the original joint column.
                return self.respond(200, [dict(r, permissions=privacy.flags(db,r["id"])) for r in db.execute("SELECT *, joint AS complaint FROM cases ORDER BY id")])
            if method == "POST" and p == "/api/cases":
                if obj.get("synthetic") is not True:
                    raise ValueError("Confirm that this is a fictional case.")
                name = ledger.required(obj,"name",60)
                complaint = ledger.required(obj, "complaint" if "complaint" in obj else "joint", 100)
                if complaint.casefold() in {"other", "custom"} or any(not c.isprintable() and c not in "\u200c\u200d" for c in complaint):
                    raise ValueError("Enter the main complaint on one line.")
                db.execute("BEGIN IMMEDIATE")
                n = db.execute("SELECT count(*)+1 FROM cases").fetchone()[0]
                case = f"ST-{n:03d}"
                db.execute("INSERT INTO cases VALUES(?,?,?,?,?,?)",(case,name,"".join(w[0] for w in name.split()[:2]).upper(),
                           complaint,ledger.required(obj,"age",20),"Synthetic demonstration"))
                privacy.audit(db,case,actor,"create")
                if "permissions" in obj:
                    privacy.consent(db,case,obj["permissions"],actor)
                db.commit()
                return self.respond(201,{"id":case})
            if method == "POST" and p == "/api/ai/extract":
                case = ledger.required(obj, "case_id", 20)
                p = f"/api/cases/{case}/extract"
            prop_match = re.fullmatch(r"/api/ai-proposals/(\d+)/review", p)
            if method == "POST" and prop_match:
                pid = int(prop_match.group(1))
                decision_state = str(obj.get("status", "")).upper()
                if decision_state not in ("ACCEPTED", "EDITED", "REJECTED"):
                    raise ValueError("Status must be ACCEPTED, EDITED, or REJECTED.")
                new_state = "rejected" if decision_state == "REJECTED" else "draft"
                changed = db.execute("UPDATE proposals SET state=? WHERE id=?", (new_state, pid)).rowcount
                if not changed:
                    return self.respond(404, {"error":"Proposal not found."})
                db.commit()
                return self.respond(200, {"id": pid, "status": decision_state})
            m = re.fullmatch(r"/api/cases/(ST-\d+)/(timeline|decisions|followup|followups|outcomes|adverse-events|extract|reject|consent|export|invite|checkin-token|safety)", p)
            if not m:
                return self.respond(404, {"error":"Unknown route."})
            case, action = m.groups()
            if action == "followups":
                action = "followup"
            elif action == "checkin-token":
                action = "invite"
            if action in ("decisions","followup","outcomes","adverse-events"):
                obj["reviewer"] = f"{user['name']} (@{user['username']})"
            ledger.case_exists(db,case)
            record = db.execute("SELECT age,name FROM cases WHERE id=?", (case,)).fetchone()
            if method == "GET" and action == "timeline":
                return self.respond(200,ledger.timeline(db,case) if privacy.flags(db,case)["care"] else [])
            if method != "POST":
                return self.respond(405, {"error":"Method unavailable."})
            if action == "extract":
                privacy.require(db,case,"care")
                note = ledger.required(obj,"note",3000)
                screened = clinical.check(obj, record["age"])
                clean = clinical.scrub(note,record["name"])
                refs = retrieve(clean) if obj.get("assisted") is True else []
                context = [r["span"] for r in refs]
                raw = local_worker("/extract",clean,context) if refs else local_worker("/extract",clean)
                fields = checked_draft(clean,raw)
                extracted_clinical = clinical.extract_ayurvedic_fields(clean)
                payload = {"model":MODEL_ID,"fields":fields,"clinical":extracted_clinical,
                           "safety":screened,"context_ids":[r["id"] for r in refs],
                           "citation_verification":verify_citations(clean, refs)}
                db.execute("BEGIN IMMEDIATE")
                privacy.require(db,case,"care")
                id_ = db.execute("INSERT INTO proposals(case_id,note,payload,state,created) VALUES(?,?,?,'draft',?)",
                                 (case,privacy.store(note),privacy.store(payload),ledger.stamp())).lastrowid
                result = {"id":id_, **payload}
            elif action == "consent":
                db.execute("BEGIN IMMEDIATE")
                result = privacy.consent(db,case,obj,actor)
            else:
                db.execute("BEGIN IMMEDIATE")
                privacy.require(db,case,"followup" if action in ("followup","invite","outcomes","adverse-events") else "care")
                if action == "export":
                    fmt = "csv" if obj.get("format") == "csv" else "json"
                    result = privacy.export(db,case,fmt=fmt)
                    if fmt == "csv":
                        privacy.audit(db,case,actor,"export-csv")
                        db.commit()
                        return self.respond(200, result.encode("utf-8"), "text/csv; charset=utf-8",
                                            headers=[("Content-Disposition", f'attachment; filename="{case}-outcomes.csv"')])
                elif action == "invite":
                    result = privacy.invite(db,case,actor)
                elif action == "safety":
                    result = clinical.check(obj,record["age"])
                elif action == "decisions":
                    screen = clinical.check(obj,record["age"])
                    if screen["status"] == "hold":
                        privacy.audit(db,case,actor,"held decision")
                        db.commit()
                        return self.respond(422,{"error":screen.get("hold_reason") or "Decision blocked by clinical safety rules.", "safety":screen})
                    if screen["flags"] and obj.get("safety_reviewed") is not True:
                        raise ValueError("Review and acknowledge the safety flags before signing.")
                    obj["_screen"] = screen
                    result = {"id":ledger.save_decision(db,case,obj)}
                elif action == "followup":
                    result = {"ids":ledger.save_followup(db,case,obj)}
                elif action == "outcomes":
                    result = {"id":ledger.save_outcome(db,case,obj)}
                elif action == "adverse-events":
                    result = {"id":ledger.save_adverse_event(db,case,obj)}
                elif action == "reject":
                    changed = db.execute("UPDATE proposals SET state='rejected' WHERE id=? AND case_id=? AND state='draft'",
                                         (obj.get("proposal_id"),case)).rowcount
                    if not changed:
                        raise ValueError("No pending proposal.")
                    result = {"rejected":True}
                else:
                    return self.respond(405, {"error":"Method unavailable."})
            if action != "consent":
                privacy.audit(db,case,actor,action)
            db.commit()
            return self.respond(201,result)

    def handle_method(self, method):
        try:
            self.dispatch(method)
        except (BrokenPipeError, ConnectionAbortedError, ConnectionResetError):
            pass
        except (ValueError, TypeError, KeyError) as exc:
            self.respond(400, {"error":str(exc)})
        except RuntimeError as exc:
            self.respond(503, {"error":str(exc)})
        except (OSError, sqlite3.Error):
            self.respond(500, {"error":"Local storage unavailable. Check the server console and disk space."})

    def do_GET(self):
        self.handle_method("GET")

    def do_POST(self):
        self.handle_method("POST")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port",type=int,default=8741)
    args = parser.parse_args()
    privacy.use_local_key()
    ledger.initialize()
    server = ThreadingHTTPServer(("127.0.0.1",args.port),Handler)
    print(f"SandhiTrack at http://127.0.0.1:{server.server_port}",flush=True)
    server.serve_forever()
