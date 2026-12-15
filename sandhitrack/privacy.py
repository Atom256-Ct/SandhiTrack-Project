"""Private casebooks, opt-in encrypted JSON storage and scoped check-ins."""
import base64
import hashlib
import json
import os
import secrets
import time
from contextlib import closing
from datetime import date

import ledger


def use_local_key():
    path = ledger.DB.parent / "field.key"
    if "FIELD_ENCRYPTION_KEY" not in os.environ and path.is_file():
        os.environ["FIELD_ENCRYPTION_KEY"] = path.read_text(encoding="ascii").strip()
        load(store({"test":True}))


def setup(db):
    db.executescript("""
    CREATE TABLE IF NOT EXISTS consent_flags(case_id TEXT PRIMARY KEY REFERENCES cases(id),
        care INTEGER, followup INTEGER, rwe INTEGER, revision INTEGER);
    CREATE TABLE IF NOT EXISTS audit_logs(id INTEGER PRIMARY KEY, case_id TEXT, actor TEXT, action TEXT, at TEXT);
    CREATE TRIGGER IF NOT EXISTS audit_no_edit BEFORE UPDATE ON audit_logs BEGIN SELECT RAISE(ABORT,'append-only'); END;
    CREATE TRIGGER IF NOT EXISTS audit_no_delete BEFORE DELETE ON audit_logs BEGIN SELECT RAISE(ABORT,'append-only'); END;
    CREATE TABLE IF NOT EXISTS invites(digest TEXT PRIMARY KEY, owner TEXT, case_id TEXT,
        decision_id INTEGER, revision INTEGER, expires REAL);
    """)


def store(obj):
    data = json.dumps(obj, ensure_ascii=False, sort_keys=True)
    key = os.environ.get("FIELD_ENCRYPTION_KEY")
    if not key:
        return data
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    nonce = secrets.token_bytes(12)
    cipher = AESGCM(bytes.fromhex(key)).encrypt(nonce, data.encode(), b"sandhitrack-v1")
    return "aes256:" + base64.b64encode(nonce+cipher).decode()


def load(data):
    if data.startswith("aes256:"):
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        raw = base64.b64decode(data[7:])
        try:
            data = AESGCM(bytes.fromhex(os.environ["FIELD_ENCRYPTION_KEY"])).decrypt(raw[:12],raw[12:],b"sandhitrack-v1")
        except Exception as exc:
            raise RuntimeError("Casebook decryption unavailable.") from exc
    return json.loads(data)


def workspace(username):
    # Never accept an owner or a path from the client.
    tenant = hashlib.sha256(username.encode()).hexdigest()
    path = ledger.DB.parent / (ledger.DB.name+".cases") / (tenant+".sqlite3")
    ledger.initialize(path)
    return ledger.connection(path)


def audit(db,case,actor,action):
    db.execute("INSERT INTO audit_logs(case_id,actor,action,at) VALUES(?,?,?,?)",
               (case,actor,action,ledger.stamp()))


def flags(db, case):
    row = db.execute("SELECT * FROM consent_flags WHERE case_id=?", (case,)).fetchone()
    if row:
        return dict(care=bool(row["care"]),followup=bool(row["followup"]),rwe=bool(row["rwe"]),revision=row["revision"])
    # Seeded and legacy fictional examples permit demo care and follow-up only.
    return dict(care=True,followup=True,rwe=False,revision=0)


def consent(db,case,obj,actor):
    values = [obj.get(k) for k in ("care","followup","rwe")]
    if not all(type(v) is bool for v in values):
        raise ValueError("Choose all three permissions.")
    old = flags(db,case)
    if obj.get("revision") != old["revision"]:
        raise ValueError("Permissions changed. Reload before saving.")
    db.execute("INSERT OR REPLACE INTO consent_flags VALUES (?,?,?,?,?)",(case,*values,old["revision"]+1))
    audit(db,case,actor,"consent "+json.dumps(values))
    return flags(db,case)


def require(db,case,purpose):
    f = flags(db,case)
    if not f["care"] or not f[purpose]:
        raise ValueError("Permission is off for this action. Review case permissions.")
    return f


def export(db,case,fmt="json"):
    require(db,case,"rwe")
    from clinical import SCORES
    rows = []
    for event in reversed(ledger.timeline(db,case)):
        if event["kind"] == "Outcome":
            row = {k:v for k,v in event["payload"].items() if k in ("pain", *SCORES) and type(v) is int}
            if fmt == "csv":
                row["day"] = event["day"]
                row["interval"] = event["payload"].get("interval", "")
            rows.append(row)
    if fmt == "csv":
        import csv, io
        cols = ["day", "interval", "pain", *SCORES]
        buf = io.StringIO()
        writer = csv.DictWriter(buf, fieldnames=cols, extrasaction="ignore")
        writer.writeheader()
        for r in rows:
            writer.writerow(r)
        return buf.getvalue()
    return {"synthetic": True, "outcomes": rows}


def invite(db,case,user):
    consent = require(db,case,"followup")
    decision = ledger.current_decision(db,case)
    if not decision:
        raise ValueError("A signed decision is needed.")
    token = secrets.token_urlsafe(32)
    with closing(ledger.connection()) as auth, auth:
        auth.execute("DELETE FROM invites WHERE expires<?", (time.time(),))
        auth.execute("INSERT INTO invites VALUES(?,?,?,?,?,?)",(hashlib.sha256(token.encode()).hexdigest(),
                     user,case,decision["id"],consent["revision"],time.time()+1800))
    return {"token":token}


def checkin(obj):
    digest = hashlib.sha256(ledger.required(obj,"token",64).encode()).hexdigest()
    with closing(ledger.connection()) as auth:
        row = auth.execute("SELECT * FROM invites WHERE digest=? AND expires>?",(digest,time.time())).fetchone()
    if not row:
        raise ValueError("Check-in link expired or invalid.")
    case = row["case_id"]
    with closing(workspace(row["owner"])) as db, db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("CREATE TABLE IF NOT EXISTS redeemed(digest TEXT PRIMARY KEY)")
        if (require(db,case,"followup")["revision"] != row["revision"] or
                ledger.current_decision(db,case).get("id") != row["decision_id"] or
                db.execute("SELECT 1 FROM redeemed WHERE digest=?",(digest,)).fetchone()):
            raise ValueError("Request a new check-in link.")
        adherence = ledger.required(obj,"adherence",12)
        pain = obj.get("pain")
        if adherence not in ("Full","Partial","None","Unknown") or (pain is not None and (type(pain)!=int or not 0<=pain<=10)):
            raise ValueError("Check the responses.")
        event = dict(adherence=adherence, pain=pain, association=ledger.required(obj,"association",500,True),
                     function=ledger.required(obj,"function",500,True),decision_id=row["decision_id"])
        db.execute("INSERT INTO redeemed VALUES(?)",(digest,))
        ledger.add(db,case,"Check-in",date.today().isoformat(),"Demo participant",event)
        audit(db,case,"participant","check-in")
    return {"ok":True}
