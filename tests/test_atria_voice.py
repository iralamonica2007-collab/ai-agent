# FILE: tests/test_atria_voice.py  (Raju)
# What it does : Checks the safety parts of the FormMitra site: link rules, sign-in rules and the AI brain's reply handling.
# Run          : python -m pytest tests/test_atria_voice.py     (no browser, no internet and no NVIDIA key needed)

import socket
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "atria_voice"))
import auth  # noqa: E402
import brain  # noqa: E402
import links  # noqa: E402


# ---------- links.py ----------

def fake_dns(ip):
    return lambda host, port, *a, **k: [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (ip, 0))]


def test_normal_link_gets_https(monkeypatch):
    monkeypatch.setattr(socket, "getaddrinfo", fake_dns("93.184.216.34"))
    assert links.check_url("example.com/apply") == "https://example.com/apply"


@pytest.mark.parametrize("bad", ["file:///etc/passwd", "javascript://example.com/%0aalert(1)", "http://localhost:8000", "http://127.0.0.1", "http://192.168.1.5", "http://[::1]/", "http://printer.local"])
def test_unsafe_links_are_refused(bad):
    with pytest.raises(SystemExit):
        links.check_url(bad)


def test_public_name_pointing_at_a_private_address_is_refused(monkeypatch):
    monkeypatch.setattr(socket, "getaddrinfo", fake_dns("10.0.0.7"))
    with pytest.raises(SystemExit):
        links.check_url("https://looks-public.example.com")


def test_government_only_rule(monkeypatch):
    monkeypatch.setattr(socket, "getaddrinfo", fake_dns("93.184.216.34"))
    assert links.check_url("https://scholarships.gov.in", gov_only=True)
    with pytest.raises(SystemExit):
        links.check_url("https://example.com", gov_only=True)


# ---------- auth.py (a throw-away database for each test) ----------

@pytest.fixture
def fresh_db(tmp_path, monkeypatch):
    monkeypatch.setattr(auth, "DB", tmp_path / "test.db")
    auth.init()


def test_password_is_hashed_and_checked(fresh_db):
    auth.signup("Asha Rao", "asha@example.com", "9876543210", "correct-horse")
    with auth.db() as c:
        stored = c.execute("SELECT pw FROM users").fetchone()["pw"]
    assert "correct-horse" not in stored and stored.startswith("scrypt$")
    assert auth.signin("asha@example.com", "correct-horse")
    with pytest.raises(auth.AuthError):
        auth.signin("asha@example.com", "wrong-password")


def test_unknown_email_and_wrong_password_look_the_same(fresh_db):
    auth.signup("Asha Rao", "asha@example.com", None, "correct-horse")
    messages = []
    for email in ("nobody@example.com", "asha@example.com"):
        with pytest.raises(auth.AuthError) as e:
            auth.signin(email, "nope-nope-nope")
        messages.append(str(e.value))
    assert messages[0] == messages[1]  # nobody can learn which emails have accounts


def test_lockout_after_five_wrong_tries(fresh_db):
    auth.signup("Asha Rao", "asha@example.com", None, "correct-horse")
    for _ in range(5):
        with pytest.raises(auth.AuthError):
            auth.signin("asha@example.com", "wrong")
    with pytest.raises(auth.AuthError) as e:
        auth.signin("asha@example.com", "correct-horse")  # even the right password is refused while locked
    assert "Too many" in str(e.value)


def test_session_only_stores_a_hash_and_expires(fresh_db):
    uid = auth.signup("Asha Rao", "asha@example.com", None, "correct-horse") or auth.signin("asha@example.com", "correct-horse")
    token = auth.new_session(uid)
    with auth.db() as c:
        assert c.execute("SELECT token FROM sessions").fetchone()["token"] != token  # the real token is never stored
    assert auth.user_for(token)["id"] == uid
    assert auth.user_for("a-made-up-token") is None
    auth.end_session(token)
    assert auth.user_for(token) is None


def test_phone_code_works_once_and_has_a_try_limit(fresh_db):
    auth.signup("Asha Rao", "asha@example.com", "9876543210", "correct-horse")
    phone, code = auth.start_phone("9876543210")
    assert auth.verify_phone(phone, code)
    with pytest.raises(auth.AuthError):
        auth.verify_phone(phone, code)  # a code cannot be used twice
    phone, code = auth.start_phone("9876543210")
    for _ in range(5):
        with pytest.raises(auth.AuthError):
            auth.verify_phone(phone, "000000")
    with pytest.raises(auth.AuthError):
        auth.verify_phone(phone, code)  # too many wrong tries: the code is gone


def test_history_is_private_to_each_user_and_deleted_with_the_account(fresh_db):
    a = auth.signup("Asha Rao", "a@example.com", None, "correct-horse") or auth.signin("a@example.com", "correct-horse")
    b = auth.signup("Bala Rao", "b@example.com", None, "correct-horse") or auth.signin("b@example.com", "correct-horse")
    auth.add_history(a, "https://one.example")
    assert [h["url"] for h in auth.history(a)] == ["https://one.example"] and auth.history(b) == []
    auth.delete_user(a)
    with auth.db() as c:
        assert c.execute("SELECT COUNT(*) n FROM history").fetchone()["n"] == 0


# ---------- brain.py ----------

def say(reply):
    return lambda body: reply


CHOICE = {"lang": "en", "field": {"label": "Specialization", "kind": "choice", "options": ["A", "B"]}, "said": "the b one"}
TEXT = {"lang": "en", "field": {"label": "First name", "kind": "text"}, "said": "skip this"}


def test_brain_without_a_key_does_nothing(monkeypatch):
    monkeypatch.delenv("NVIDIA_API_KEY", raising=False)
    assert brain.think(CHOICE) is None


def test_brain_bad_replies_are_ignored():
    for reply in ("sorry, no json", '{"intent":"delete everything","say":"x"}', '{"intent":"answer","value":""}', '{"intent":"chat"}'):
        assert brain.think(CHOICE, say(reply)) is None
    assert brain.think(CHOICE, lambda b: 1 / 0) is None


def test_brain_echoed_value_is_never_an_answer():
    r = brain.think(TEXT, say('{"intent":"skip","value":"skip this"}'))
    assert r["intent"] == "skip" and r["value"] == ""
    r = brain.think(TEXT, say('{"intent":"chat","value":"Asha","say":"Hello!"}'))
    assert r["intent"] == "chat" and r["value"] == ""


def test_brain_named_option_counts_as_an_answer():
    assert brain.think(CHOICE, say('{"intent":"skip","value":"B"}'))["intent"] == "answer"
    assert brain.think(CHOICE, say('```json\n{"intent":"answer","value":"B"}\n```'))["value"] == "B"


# ---------- guest: only name, gender and age ----------

def test_guest_needs_only_name_gender_and_age(fresh_db):
    uid = auth.guest("Asha Rao", "Female", "34")
    with auth.db() as c:
        user = c.execute("SELECT * FROM users WHERE id = ?", (uid,)).fetchone()
    info = auth.public(user)
    assert info["isGuest"] and info["name"] == "Asha Rao" and info["gender"] == "female" and info["age"] == 34
    assert info["email"] is None and info["phone"] is None and user["pw"] is None


@pytest.mark.parametrize("name, gender, age", [("", "female", "30"), ("Asha", "", "30"), ("Asha", "robot", "30"), ("Asha", "male", "abc"), ("Asha", "male", "2"), ("Asha", "male", "300")])
def test_guest_details_are_checked(fresh_db, name, gender, age):
    with pytest.raises(auth.AuthError):
        auth.guest(name, gender, age)


def test_old_database_gets_the_new_guest_columns(tmp_path, monkeypatch):
    import sqlite3
    old = tmp_path / "old.db"
    with sqlite3.connect(old) as c:  # a database made before gender and age existed
        c.execute("CREATE TABLE users(id INTEGER PRIMARY KEY, name TEXT NOT NULL, email TEXT UNIQUE, phone TEXT UNIQUE, pw TEXT, google_sub TEXT, is_guest INTEGER NOT NULL DEFAULT 0, lang TEXT NOT NULL DEFAULT 'en', created INTEGER NOT NULL)")
    monkeypatch.setattr(auth, "DB", old)
    auth.init()
    auth.init()  # running twice must not fail
    assert auth.guest("Asha Rao", "female", 34)


# ---------- the Postgres path (online), with a fake connection: no database server needed ----------

class FakeCursor:
    def __init__(self, log):
        self.log, self.rows, self.rowcount = log, [], 1

    def execute(self, sql, args):
        self.log.append((sql, args))
        self.rows = [{"id": 7}] if "RETURNING id" in sql else [{"n": 0}]

    def fetchone(self):
        return self.rows[0] if self.rows else None

    def fetchall(self):
        return self.rows


class FakeConn:
    def __init__(self, log):
        self.log, self.done = log, []

    def cursor(self):
        return FakeCursor(self.log)

    def commit(self):
        self.done.append("commit")

    def rollback(self):
        self.done.append("rollback")

    def close(self):
        self.done.append("close")


def test_postgres_path_translates_queries_and_returns_new_ids(monkeypatch):
    import types
    log, conns = [], []
    fake = types.SimpleNamespace(connect=lambda *a, **k: conns.append(FakeConn(log)) or conns[-1], IntegrityError=Exception,
                                 extras=types.SimpleNamespace(RealDictCursor=object))
    monkeypatch.setattr(auth, "DATABASE_URL", "postgresql://user@host/db")
    monkeypatch.setattr(auth, "psycopg2", fake, raising=False)
    with auth.db() as c:
        new = c.execute("INSERT INTO users(name, is_guest, created) VALUES(?,?,?)", ("A", 1, 1))
        assert new.lastrowid == 7  # Postgres has no lastrowid: the id comes back from RETURNING id
        assert c.execute("SELECT COUNT(*) AS n FROM fails WHERE key = ?", ("k",)).fetchone()["n"] == 0
        assert list(c.execute("SELECT url FROM history WHERE user_id = ?", (1,))) == [{"n": 0}]
    assert log[0][0] == "INSERT INTO users(name, is_guest, created) VALUES(%s,%s,%s) RETURNING id"  # ? becomes %s
    assert "RETURNING" not in log[1][0] and "%s" in log[1][0]
    assert conns[0].done == ["commit", "close"]
    try:
        with auth.db() as c:
            raise ValueError("boom")
    except ValueError:
        pass
    assert conns[1].done == ["rollback", "close"]  # a failure never half-saves


# ---------- voice filling from the website: tickets, the voice server's address, private addresses ----------

def test_ticket_works_once_and_expires(fresh_db):
    uid = auth.guest("Asha Rao", "female", 30)
    ticket = auth.new_ticket(uid)
    assert auth.use_ticket(ticket)["id"] == uid
    assert auth.use_ticket(ticket) is None  # one use only
    old = auth.new_ticket(uid, seconds=-1)
    assert auth.use_ticket(old) is None  # expired
    assert auth.use_ticket("made-up") is None


def test_settings_keep_the_latest_value(fresh_db):
    auth.set_setting("live_url", "https://one.lhr.life")
    auth.set_setting("live_url", "https://two.lhr.life")
    assert auth.get_setting("live_url") == "https://two.lhr.life" and auth.get_setting("missing") is None


def test_only_free_tunnel_addresses_can_be_registered():
    import server
    ok = server.LIVE_URL_OK.match
    assert ok("https://abc123.lhr.life") and ok("https://fb3575acd0a96b.app.lhr.life") and ok("https://my-tunnel.trycloudflare.com")
    for bad in ("http://abc.lhr.life", "https://evil.com", "https://abc.lhr.life.evil.com", "https://abc.lhr.life/path", "https://admin.localhost.run", "https://a.b.app.lhr.life", "javascript:alert(1)"):
        assert not ok(bad), bad


def test_voice_server_refuses_private_addresses(monkeypatch):
    import live_server
    live_server._private.clear()
    for host in ("localhost", "127.0.0.1", "169.254.169.254", "10.0.0.5", "192.168.1.1"):
        assert live_server.is_private(host), host
    monkeypatch.setattr(socket, "getaddrinfo", fake_dns("93.184.216.34"))
    live_server._private.clear()
    assert not live_server.is_private("www.atriauniversity.edu.in")
    monkeypatch.setattr(socket, "getaddrinfo", fake_dns("10.1.2.3"))
    live_server._private.clear()
    assert live_server.is_private("looks-public.example.com")  # a DNS trick is caught


def test_nat64_address_from_mobile_networks_is_allowed(monkeypatch):
    def nat64(host, port, *a, **k):  # what an Indian mobile network gives for atriauniversity.edu.in
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("187.127.147.33", 0)), (socket.AF_INET6, socket.SOCK_STREAM, 6, "", ("64:ff9b::bb7f:9321", 0, 0, 0))]
    monkeypatch.setattr(socket, "getaddrinfo", nat64)
    assert links.check_url("https://www.atriauniversity.edu.in/apply-now")
