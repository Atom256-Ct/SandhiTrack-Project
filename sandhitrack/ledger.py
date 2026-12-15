"""SQLite ledger for a single-user synthetic workspace. Each request owns its connection."""
import json
import privacy
import clinical
import os
import sqlite3
import threading
from contextlib import closing
from datetime import date, datetime, timezone
from pathlib import Path
from demo import CASES, SEED_FIELDS, SEED_NOTE
from grounding import corpus, retrieve

DB = Path(os.environ.get("SANDHITRACK_DB", Path(__file__).resolve().parent / "local" / "workspace.sqlite3"))
FIELDS = ("finding", "plan", "rationale")
_INIT_LOCK = threading.Lock()
_INITIALIZED = set()


def connection(path=None):
    db = sqlite3.connect(path or DB, timeout=15)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    db.execute("PRAGMA busy_timeout=10000")
    db.execute("PRAGMA synchronous=NORMAL")
    db.execute("PRAGMA temp_store=MEMORY")
    return db


def stamp():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def initialize(path=None):
    target = (path or DB).resolve()
    if target.is_file():
        st = target.stat()
        key = (str(target), st.st_dev, st.st_ino, st.st_ctime_ns)
        with _INIT_LOCK:
            if key in _INITIALIZED:
                return
    target.parent.mkdir(parents=True, exist_ok=True)
    with _INIT_LOCK:
        if target.is_file():
            st = target.stat()
            if (str(target), st.st_dev, st.st_ino, st.st_ctime_ns) in _INITIALIZED:
                return
        with closing(connection(target)) as db, db:
            privacy.setup(db)
            db.executescript("""
            CREATE TABLE IF NOT EXISTS accounts(username TEXT PRIMARY KEY, name TEXT NOT NULL,
              salt BLOB NOT NULL, digest BLOB NOT NULL);
            CREATE TABLE IF NOT EXISTS sessions(digest TEXT PRIMARY KEY, username TEXT NOT NULL REFERENCES accounts(username),
              expires REAL NOT NULL);
            CREATE TABLE IF NOT EXISTS cases(id TEXT PRIMARY KEY, name TEXT NOT NULL, initials TEXT NOT NULL,
              joint TEXT NOT NULL, age TEXT NOT NULL, consent TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY, case_id TEXT REFERENCES cases(id),
              kind TEXT NOT NULL, day TEXT NOT NULL, author TEXT NOT NULL, payload TEXT NOT NULL, created TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS proposals(id INTEGER PRIMARY KEY, case_id TEXT REFERENCES cases(id),
              note TEXT NOT NULL, payload TEXT NOT NULL, state TEXT NOT NULL, created TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS visits(request_id TEXT PRIMARY KEY, case_id TEXT REFERENCES cases(id),
              request TEXT NOT NULL, event_ids TEXT NOT NULL);
            CREATE TRIGGER IF NOT EXISTS no_edit BEFORE UPDATE ON events BEGIN SELECT RAISE(ABORT,'append-only'); END;
            CREATE TRIGGER IF NOT EXISTS no_delete BEFORE DELETE ON events BEGIN SELECT RAISE(ABORT,'append-only'); END;
            """)
            if not db.execute("SELECT 1 FROM cases LIMIT 1").fetchone():
                db.execute("BEGIN IMMEDIATE")
                db.executemany("INSERT INTO cases VALUES(?,?,?,?,?,'Synthetic demonstration')", CASES)
                add(db, "ST-001", "Decision", "2026-11-18", "Demo reviewer", {
                    "note": SEED_NOTE, **SEED_FIELDS, "references": [], "origin": "Manual entry", "revises": None})
                for day, pain, function in [("2026-11-18", 7, "Needed the rail on each step."),
                                            ("2026-11-27", 6, "Paused halfway up one flight."),
                                            ("2026-12-04", 4, "Used the rail for the last few steps.")]:
                    add(db, "ST-001", "Outcome", day, "Demo reviewer", {
                        "pain": pain, "function": function, "instrument": "Patient-reported NRS 0–10",
                        "interval": "At this visit", "missing": ""})
                add(db, "ST-001", "Delivery", "2026-12-04", "Demo reviewer", {
                    "actual": "Activity diary completed on four days.", "adherence": "Partial",
                    "changes": "Two entries missed while travelling.", "medicines": "Not recorded", "decision_id": 1})
        st = target.stat()
        _INITIALIZED.add((str(target), st.st_dev, st.st_ino, st.st_ctime_ns))


def add(db, case, kind, day, author, payload):
    return db.execute("INSERT INTO events(case_id,kind,day,author,payload,created) VALUES(?,?,?,?,?,?)",
                      (case, kind, day, author, privacy.store(payload), stamp())).lastrowid


def required(obj, key, limit=1200, optional=False):
    value = obj.get(key, "")
    if not isinstance(value, str) or len(value) > limit or (not optional and not value.strip()):
        raise ValueError(f"Check the {key} field (up to {limit} characters).")
    return value.strip()


def case_exists(db, case):
    if not db.execute("SELECT 1 FROM cases WHERE id=?", (case,)).fetchone():
        raise ValueError("Unknown case.")


def timeline(db, case):
    case_exists(db, case)
    return [dict(r) | {"payload": privacy.load(r["payload"])} for r in db.execute(
        "SELECT * FROM events WHERE case_id=? ORDER BY day DESC,id DESC", (case,))]


def current_decision(db, case):
    row = db.execute("SELECT id,day FROM events WHERE case_id=? AND kind='Decision' ORDER BY id DESC LIMIT 1", (case,)).fetchone()
    return dict(row) if row else {}


def validate_date(obj):
    day = required(obj, "day", 10)
    if date.fromisoformat(day).isoformat() != day:
        raise ValueError("Enter a date in YYYY-MM-DD format.")
    return day


def save_decision(db, case, obj):
    case_exists(db, case)
    day, author = validate_date(obj), required(obj, "reviewer", 80)
    previous = current_decision(db, case)
    if previous.get("id") != obj.get("revises"):
        raise ValueError("The decision has changed. Reload the case and review again.")
    if previous and day < previous["day"]:
        raise ValueError("A revision must be dated on or after the decision it revises.")
    note = required(obj, "note", 3000)
    fields = {key: required(obj, key) for key in FIELDS}
    if obj.get("confirmed") is not True:
        raise ValueError("Confirm the review before signing.")
    source = None
    if obj.get("proposal_id") is not None:
        source = db.execute("SELECT * FROM proposals WHERE id=? AND case_id=? AND state='draft'",
                            (obj["proposal_id"], case)).fetchone()
        if not source or privacy.load(source["note"]) != note:
            raise ValueError("This draft does not match the source note or has already been reviewed.")
    refs = []
    if obj.get("reference_id"):
        candidates = retrieve(fields["finding"])
        ref = next((r for r in candidates if r["id"] == obj["reference_id"]), None)
        if not ref:
            ref = next((r for r in corpus() if r["id"] == obj["reference_id"]), None)
        if not ref or obj.get("support_confirmed") is not True:
            raise ValueError("Check the passage against the finding and confirm support.")
        ref_snap = {k: ref[k] for k in ("id","span","url","edition","locator","title","concept")}
        for opt_k in ("iast", "hi"):
            if ref.get(opt_k):
                ref_snap[opt_k] = ref[opt_k]
        refs.append(ref_snap | {
            "finding": fields["finding"], "scope": "Historical wording only", "reviewer": author})
    payload = dict(fields, **clinical.structured(obj), safety=obj.get("_screen"), note=note, references=refs, revises=previous.get("id"),
                   origin="Reviewed AyurParam draft" if source else "Manual entry")
    if source:
        payload.update(proposal_id=source["id"], original_extraction=privacy.load(source["payload"]))
        db.execute("UPDATE proposals SET state='signed' WHERE id=?", (source["id"],))
    return add(db, case, "Decision", day, author, payload)


def save_followup(db, case, obj):
    case_exists(db, case)
    request_id = required(obj, "request_id", 80)
    previous = db.execute("SELECT * FROM visits WHERE request_id=?", (request_id,)).fetchone()
    if previous:
        if previous["case_id"] != case or privacy.load(previous["request"]) != obj:
            raise ValueError("The visit was already saved with different data. Reload the case.")
        return json.loads(previous["event_ids"])
    day, author = validate_date(obj), required(obj, "reviewer", 80)
    decision = current_decision(db, case)
    if not decision or obj.get("decision_id") != decision["id"]:
        raise ValueError("Review the current signed decision first.")
    if day < decision["day"]:
        raise ValueError("Follow-up precedes the linked decision.")
    delivery = {k: required(obj, k, optional=k in ("changes","medicines")) for k in ("actual","adherence","changes","medicines")}
    if delivery["adherence"] not in ("Full", "Partial", "None", "Unknown"):
        raise ValueError("Select an adherence value.")
    outcome = {k: required(obj, k, optional=k in ("function","missing")) for k in ("function","interval","missing")}
    pain = obj.get("pain")
    if pain is not None and (type(pain) is not int or not 0 <= pain <= 10):
        raise ValueError("Pain must be 0–10 or missing.")
    if (pain is None or not outcome["function"]) and not outcome["missing"]:
        raise ValueError("Explain the missing outcome data.")
    outcome.update(**clinical.outcomes(obj), pain=pain, instrument="Patient-reported NRS 0–10")
    events = [("Delivery", delivery), ("Outcome", outcome)]
    if obj.get("ae") is True:
        adverse = {k: required(obj,k) for k in ("onset","seriousness","association","action")}
        date.fromisoformat(adverse["onset"])
        if adverse["onset"] > day:
            raise ValueError("Onset cannot follow the visit.")
        if adverse["seriousness"] not in ("Unassessed","Non-serious","Serious"):
            raise ValueError("Select a seriousness value.")
        events.append(("Adverse event", adverse))
    ids = [add(db,case,kind,day,author,dict(data,decision_id=decision["id"])) for kind,data in events]
    db.execute("INSERT INTO visits VALUES(?,?,?,?)", (request_id, case, privacy.store(obj), json.dumps(ids)))
    return ids


def save_outcome(db, case, obj):
    case_exists(db, case)
    day, author = validate_date(obj), required(obj, "reviewer", 80)
    decision = current_decision(db, case)
    outcome = {k: required(obj, k, optional=k in ("function", "missing")) for k in ("function", "interval", "missing")}
    pain = obj.get("pain")
    if pain is not None and (type(pain) is not int or not 0 <= pain <= 10):
        raise ValueError("Pain must be 0–10 or missing.")
    if (pain is None or not outcome["function"]) and not outcome["missing"]:
        raise ValueError("Explain the missing outcome data.")
    outcome.update(**clinical.outcomes(obj), pain=pain, instrument="Patient-reported NRS 0–10",
                   decision_id=decision.get("id"))
    return add(db, case, "Outcome", day, author, outcome)


def save_adverse_event(db, case, obj):
    case_exists(db, case)
    day, author = validate_date(obj), required(obj, "reviewer", 80)
    decision = current_decision(db, case)
    adverse = {k: required(obj, k) for k in ("onset", "seriousness", "association", "action")}
    date.fromisoformat(adverse["onset"])
    if adverse["onset"] > day:
        raise ValueError("Onset cannot follow the visit.")
    if adverse["seriousness"] not in ("Unassessed", "Non-serious", "Serious"):
        raise ValueError("Select a seriousness value.")
    causality = obj.get("causality", "")
    if causality:
        adverse["causality"] = required(obj, "causality", 120)
    adverse["decision_id"] = decision.get("id")
    return add(db, case, "Adverse event", day, author, adverse)
