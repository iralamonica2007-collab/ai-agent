# FILE: atria_voice/auth.py  (Raju)
# What it does : Accounts for the FormMitra website: sign up, sign in, phone code, Google, guest, profile, history.
# Where it is stored : formmitra.db next to this file (SQLite, never committed), or the hosted Postgres in DATABASE_URL when online.
# Passwords are never stored, only a salted scrypt hash. A session is a random token; only its hash is stored.

import hashlib
import hmac
import json
import os
import re
import secrets
import sqlite3
import time
import urllib.parse
import urllib.request
from pathlib import Path

DB = Path(__file__).with_name("formmitra.db")
SESSION_DAYS = 14
GUEST_HOURS = 24
OTP_MINUTES = 5

# Online (Vercel) the database is a hosted Postgres; on a computer it is the SQLite file. Same tables, same code.
DATABASE_URL = (os.environ.get("DATABASE_URL") or os.environ.get("POSTGRES_URL") or "").strip()
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = "postgresql://" + DATABASE_URL[len("postgres://"):]
if DATABASE_URL:
    import psycopg2
    import psycopg2.extras
    INTEGRITY = (sqlite3.IntegrityError, psycopg2.IntegrityError)
else:
    INTEGRITY = (sqlite3.IntegrityError,)


class AuthError(Exception):
    """A problem the user can fix; the message is safe to show."""


class _Result:
    """What sqlite3 gives back after execute(): rows to read, and the new row's id."""

    def __init__(self, cur, lastrowid):
        self.cur, self.lastrowid, self.rowcount = cur, lastrowid, cur.rowcount

    def fetchone(self):
        return self.cur.fetchone()

    def fetchall(self):
        return self.cur.fetchall()

    def __iter__(self):
        return iter(self.cur.fetchall())


class _Pg:
    """Postgres with the same small interface as sqlite3: c.execute(sql with ?, args) -> .fetchone() / .fetchall() / .lastrowid."""

    def __init__(self):
        self.conn = psycopg2.connect(DATABASE_URL, cursor_factory=psycopg2.extras.RealDictCursor, connect_timeout=10)

    def execute(self, sql, args=()):
        sql = sql.replace("?", "%s")
        returning = sql.lstrip().upper().startswith("INSERT INTO USERS") or sql.lstrip().upper().startswith("INSERT INTO HISTORY")
        cur = self.conn.cursor()
        cur.execute(sql + (" RETURNING id" if returning else ""), tuple(args))
        return _Result(cur, cur.fetchone()["id"] if returning else None)

    def __enter__(self):
        return self

    def __exit__(self, kind, *rest):
        (self.conn.rollback if kind else self.conn.commit)()
        self.conn.close()


def db():
    if DATABASE_URL:
        return _Pg()
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


ID = "SERIAL PRIMARY KEY" if DATABASE_URL else "INTEGER PRIMARY KEY"
TABLES = [
    "CREATE TABLE IF NOT EXISTS users(id %s, name TEXT NOT NULL, email TEXT UNIQUE, phone TEXT UNIQUE, pw TEXT, google_sub TEXT,"
    " is_guest INTEGER NOT NULL DEFAULT 0, lang TEXT NOT NULL DEFAULT 'en', created BIGINT NOT NULL)" % ID,
    "CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE, expires BIGINT NOT NULL)",
    "CREATE TABLE IF NOT EXISTS history(id %s, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE, url TEXT NOT NULL, opened BIGINT NOT NULL)" % ID,
    # wrong tries and phone codes live in the database, so they still count when the website runs on many servers (online)
    "CREATE TABLE IF NOT EXISTS fails(key TEXT NOT NULL, at DOUBLE PRECISION NOT NULL)",
    "CREATE TABLE IF NOT EXISTS otps(phone TEXT PRIMARY KEY, hash TEXT NOT NULL, expires DOUBLE PRECISION NOT NULL, tries INTEGER NOT NULL DEFAULT 0)",
    # one-use tickets that let the voice server check a person is signed in here, and small settings (the voice server's address)
    "CREATE TABLE IF NOT EXISTS tickets(hash TEXT PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE, expires DOUBLE PRECISION NOT NULL)",
    "CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT NOT NULL)",
]


def init():
    with db() as c:
        for table in TABLES:
            c.execute(table)
        for column in ("gender TEXT", "age INTEGER"):  # added later: older databases get the new columns once
            if DATABASE_URL:
                c.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS " + column)
            else:
                try:
                    c.execute("ALTER TABLE users ADD COLUMN " + column)
                except sqlite3.OperationalError:
                    pass  # the column is already there


# ---------- small checks ----------

def clean_name(name):
    name = re.sub(r"\s+", " ", str(name or "")).strip()
    if not 2 <= len(name) <= 60:
        raise AuthError("Enter your name (2 to 60 letters).")
    return name


GENDERS = ("female", "male", "other", "prefer not to say")


def clean_guest(gender, age):
    gender = str(gender or "").strip().lower()
    if gender not in GENDERS:
        raise AuthError("Choose your gender.")
    try:
        age = int(str(age or "").strip())
    except ValueError:
        raise AuthError("Enter your age in numbers.")
    if not 5 <= age <= 120:
        raise AuthError("Enter an age between 5 and 120.")
    return gender, age


def clean_email(email):
    email = str(email or "").strip().lower()
    if len(email) > 120 or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        raise AuthError("Enter a valid email address.")
    return email


def clean_phone(phone, required=False):
    digits = re.sub(r"\D", "", str(phone or ""))
    if not digits and not required:
        return None
    if len(digits) > 10 and digits.startswith("91"):
        digits = digits[-10:]
    if not re.fullmatch(r"[6-9]\d{9}", digits):
        raise AuthError("Enter a 10 digit Indian mobile number.")
    return digits


def too_many(key, limit=5, window=900):
    now = time.time()
    with db() as c:
        c.execute("DELETE FROM fails WHERE at < ?", (now - 3600,))  # nothing older than an hour is ever needed
        return c.execute("SELECT COUNT(*) AS n FROM fails WHERE key = ? AND at > ?", (key, now - window)).fetchone()["n"] >= limit


def failed(key):
    with db() as c:
        c.execute("INSERT INTO fails(key, at) VALUES(?, ?)", (key, time.time()))


# ---------- passwords and sessions ----------

def hash_pw(password):
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=2 ** 14, r=8, p=1)
    return "scrypt$%s$%s" % (salt.hex(), digest.hex())


def check_pw(password, stored):
    try:
        _, salt, digest = stored.split("$")
        again = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=2 ** 14, r=8, p=1)
        return hmac.compare_digest(again.hex(), digest)
    except Exception:
        return False


def _hash_token(token):
    return hashlib.sha256(token.encode()).hexdigest()


def new_session(user_id, hours=SESSION_DAYS * 24):
    token = secrets.token_urlsafe(32)
    with db() as c:
        c.execute("DELETE FROM sessions WHERE expires < ?", (int(time.time()),))
        c.execute("INSERT INTO sessions(token, user_id, expires) VALUES(?,?,?)", (_hash_token(token), user_id, int(time.time() + hours * 3600)))
    return token


def user_for(token):
    if not token:
        return None
    with db() as c:
        return c.execute("SELECT u.* FROM sessions s JOIN users u ON u.id = s.user_id WHERE s.token = ? AND s.expires > ?",
                         (_hash_token(token), int(time.time()))).fetchone()


def end_session(token):
    with db() as c:
        c.execute("DELETE FROM sessions WHERE token = ?", (_hash_token(token or ""),))


def public(user):
    method = "guest" if user["is_guest"] else "google" if user["google_sub"] else "email" if user["pw"] else "phone"
    return {"id": user["id"], "name": user["name"], "email": user["email"], "phone": user["phone"], "method": method,
            "isGuest": bool(user["is_guest"]), "lang": user["lang"], "created": user["created"],
            "gender": user["gender"] if "gender" in user.keys() else None, "age": user["age"] if "age" in user.keys() else None}


# ---------- the ways in ----------

def signup(name, email, phone, password):
    name, email, phone = clean_name(name), clean_email(email), clean_phone(phone)
    if len(str(password or "")) < 8 or len(password) > 100:
        raise AuthError("Use a password of at least 8 characters.")
    try:
        with db() as c:
            c.execute("INSERT INTO users(name, email, phone, pw, created) VALUES(?,?,?,?,?)", (name, email, phone, hash_pw(password), int(time.time())))
    except INTEGRITY:
        raise AuthError("That email or phone number already has an account. Try signing in.")


def signin(email, password):
    email = clean_email(email)
    if too_many("in:" + email):
        raise AuthError("Too many wrong tries. Wait 15 minutes and try again.")
    with db() as c:
        user = c.execute("SELECT * FROM users WHERE email = ? AND pw IS NOT NULL", (email,)).fetchone()
    if not user or not check_pw(str(password or ""), user["pw"]):
        failed("in:" + email)
        raise AuthError("Wrong email or password. New here? Use the Sign up tab first.")
    return user["id"]


def start_phone(phone):
    phone = clean_phone(phone, required=True)
    if too_many("otp:" + phone, limit=5, window=600):
        raise AuthError("Too many codes asked for. Wait 10 minutes.")
    with db() as c:
        if not c.execute("SELECT 1 FROM users WHERE phone = ?", (phone,)).fetchone():
            raise AuthError("No account uses this number. Sign up first, then sign in.")
    failed("otp:" + phone)  # counts the request, not a failure
    code = "%06d" % secrets.randbelow(1000000)
    with db() as c:
        c.execute("DELETE FROM otps WHERE phone = ?", (phone,))
        c.execute("INSERT INTO otps(phone, hash, expires, tries) VALUES(?, ?, ?, 0)", (phone, _hash_token(phone + code), time.time() + OTP_MINUTES * 60))
    return phone, code  # the caller decides how the code reaches the person (SMS gateway, or shown on screen in demo mode)


def verify_phone(phone, code):
    phone = clean_phone(phone, required=True)
    with db() as c:  # count this try first and save it, so refusing below cannot undo it
        entry = c.execute("SELECT hash, expires, tries FROM otps WHERE phone = ?", (phone,)).fetchone()
        if entry:
            c.execute("UPDATE otps SET tries = tries + 1 WHERE phone = ?", (phone,))
    if not entry or entry["expires"] < time.time():
        raise AuthError("That code has expired. Ask for a new one.")
    if entry["tries"] + 1 > 5:
        with db() as c:
            c.execute("DELETE FROM otps WHERE phone = ?", (phone,))
        raise AuthError("Too many wrong codes. Ask for a new one.")
    if not hmac.compare_digest(entry["hash"], _hash_token(phone + re.sub(r"\D", "", str(code or "")))):
        raise AuthError("That code is not right.")
    with db() as c:
        c.execute("DELETE FROM otps WHERE phone = ?", (phone,))  # a code works once
        return c.execute("SELECT id FROM users WHERE phone = ?", (phone,)).fetchone()["id"]


def google(credential, client_id):
    """Check a Google sign-in token with Google itself, then find or create the account."""
    if not client_id:
        raise AuthError("Google sign-in is not set up yet.")
    try:
        url = "https://oauth2.googleapis.com/tokeninfo?id_token=" + urllib.parse.quote(str(credential))
        with urllib.request.urlopen(url, timeout=10) as reply:
            info = json.load(reply)
    except Exception:
        raise AuthError("Google could not confirm this sign-in.")
    if info.get("aud") != client_id or str(info.get("email_verified")).lower() != "true" or not info.get("email"):
        raise AuthError("Google could not confirm this sign-in.")
    email, sub = info["email"].lower(), info["sub"]
    with db() as c:
        user = c.execute("SELECT * FROM users WHERE google_sub = ? OR email = ?", (sub, email)).fetchone()
        if user:
            c.execute("UPDATE users SET google_sub = ? WHERE id = ?", (sub, user["id"]))
            return user["id"]
        name = clean_name(info.get("name") or email.split("@")[0].ljust(2, "_"))
        return c.execute("INSERT INTO users(name, email, google_sub, created) VALUES(?,?,?,?)", (name, email, sub, int(time.time()))).lastrowid


def guest(name, gender, age):
    """A guest gives only a name, gender and age. No email, phone or password; the session lasts a day."""
    name = clean_name(name)
    gender, age = clean_guest(gender, age)
    with db() as c:
        return c.execute("INSERT INTO users(name, is_guest, gender, age, created) VALUES(?,?,?,?,?)", (name, 1, gender, age, int(time.time()))).lastrowid


# ---------- the voice server: tickets and its address ----------

def new_ticket(user_id, seconds=120):
    """A one-use pass for the voice server, valid for 2 minutes. Only its hash is stored."""
    ticket = secrets.token_urlsafe(24)
    with db() as c:
        c.execute("DELETE FROM tickets WHERE expires < ?", (time.time(),))
        c.execute("INSERT INTO tickets(hash, user_id, expires) VALUES(?, ?, ?)", (_hash_token(ticket), user_id, time.time() + seconds))
    return ticket


def use_ticket(ticket):
    """The voice server asks: is this ticket real? Answers the person (id, name) once; the ticket is then gone."""
    with db() as c:
        row = c.execute("SELECT t.user_id, t.expires, u.name FROM tickets t JOIN users u ON u.id = t.user_id WHERE t.hash = ?", (_hash_token(str(ticket or "")),)).fetchone()
        c.execute("DELETE FROM tickets WHERE hash = ?", (_hash_token(str(ticket or "")),))
    return {"id": row["user_id"], "name": row["name"]} if row and row["expires"] > time.time() else None


def set_setting(key, value):
    with db() as c:
        c.execute("DELETE FROM settings WHERE key = ?", (key,))
        c.execute("INSERT INTO settings(key, value) VALUES(?, ?)", (key, value))


def get_setting(key):
    with db() as c:
        row = c.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
    return row["value"] if row else None


# ---------- profile and history ----------

def update_profile(user, name, phone, lang):
    if lang not in ("en", "hi", "kn"):
        raise AuthError("Choose English, Hindi or Kannada.")
    if user["is_guest"]:
        name, phone = user["name"], None  # a guest can only pick a language; sign up to keep details
    else:
        name, phone = clean_name(name), clean_phone(phone)
    try:
        with db() as c:
            c.execute("UPDATE users SET name = ?, phone = ?, lang = ? WHERE id = ?", (name, phone, lang, user["id"]))
    except INTEGRITY:
        raise AuthError("Another account already uses that phone number.")


def add_history(user_id, url):
    with db() as c:
        c.execute("INSERT INTO history(user_id, url, opened) VALUES(?,?,?)", (user_id, url, int(time.time())))
        c.execute("DELETE FROM history WHERE user_id = ? AND id NOT IN (SELECT id FROM history WHERE user_id = ? ORDER BY id DESC LIMIT 30)", (user_id, user_id))


def history(user_id, limit=10):
    with db() as c:
        return [{"url": r["url"], "opened": r["opened"]} for r in c.execute("SELECT url, opened FROM history WHERE user_id = ? ORDER BY id DESC LIMIT ?", (user_id, limit))]


def delete_user(user_id):
    with db() as c:
        c.execute("DELETE FROM users WHERE id = ?", (user_id,))


init()
