"""Device-local practitioner accounts for the shared fictional-case workspace."""
import hashlib
import hmac
import re
import secrets
import sqlite3
import time
from http.cookies import SimpleCookie, CookieError

COOKIE = "sandhi_session"
TTL = 8 * 3600


def cookie_token(header):
    jar = SimpleCookie()
    try:
        jar.load(header or "")
    except CookieError:
        return ""
    return jar[COOKIE].value if COOKIE in jar else ""


def fingerprint(token):
    return hashlib.sha256(token.encode()).hexdigest()


def practitioner(db, token):
    row = db.execute("""SELECT a.name,a.username FROM accounts a JOIN sessions s
                        ON a.username=s.username WHERE s.digest=? AND s.expires>?""",
                     (fingerprint(token), time.time())).fetchone()
    return dict(row) if row else None


def authenticate(db, obj, register):
    username = obj.get("username")
    password = obj.get("password")
    if not isinstance(username, str) or not isinstance(password, str) or len(password)>256:
        raise ValueError("Enter your username and password.")
    username = username.strip().lower()
    if register:
        name = obj.get("name")
        if not isinstance(name, str) or not 1 <= len(name.strip()) <= 48:
            raise ValueError("Enter a display name of up to 48 characters.")
        if not re.fullmatch(r"[a-z0-9._-]{3,24}", username):
            raise ValueError("Use 3–24 letters, numbers, dots, dashes or underscores for your username.")
        if len(password) < 10:
            raise ValueError("Choose a password with at least 10 characters.")
        salt = secrets.token_bytes(16)
        digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 600000)
        try:
            db.execute("INSERT INTO accounts VALUES (?,?,?,?)", (username,name.strip(),salt,digest))
        except sqlite3.IntegrityError as exc:
            raise ValueError("That username is already in use.") from exc
    else:
        row = db.execute("SELECT salt,digest FROM accounts WHERE username=?", (username,)).fetchone()
        digest = hashlib.pbkdf2_hmac("sha256",password.encode(),row["salt"] if row else bytes(16),600000)
        if not row or not hmac.compare_digest(row["digest"], digest):
            return None
    token = secrets.token_urlsafe(32)
    db.execute("DELETE FROM sessions WHERE expires<=?", (time.time(),))
    db.execute("INSERT INTO sessions VALUES (?,?,?)",(fingerprint(token),username,time.time()+TTL))
    return token
