# FILE: tests/test_backend.py  (Raju)
# What it does : Checks Jyoshna's backend (main.py + functions.py): login, government links,
#                Aadhaar hiding, Yes for every answer, read aloud, my applications.
# Where it starts:
#   Run  python -m pytest  -> pytest runs every function here whose name starts with test_
#   It sends requests to Jyoshna's routes with TestClient (no server needed).
#   It uses a new empty test database and no real keys, so nothing real is touched or paid for.

import os

# Settings for testing (set BEFORE Jyoshna's backend is imported):
#   JWT_SECRET = a secret word the backend needs to make login tokens
#   DEMO_MODE  = "true" lets the backend accept our demo forms on 127.0.0.1
#   empty keys = never call the real NVIDIA / ElevenLabs (free, no internet needed)
# os.environ is a plain Python dictionary of settings (the same place .env values go).
os.environ["JWT_SECRET"] = "test-secret-only-for-pytest-1234567890"
os.environ["DEMO_MODE"] = "true"
os.environ["NVIDIA_API_KEY"] = ""
os.environ["ELEVENLABS_API_KEY"] = ""

# TestClient works like requests (client.post, client.get), but it calls Jyoshna's
# main.py directly, so no server has to be running and we use our own test database.
# These tests need Jyoshna's backend (main.py and functions.py). Until it is in this branch, skip them instead of crashing pytest.
import importlib.util
import pytest

if importlib.util.find_spec("main") is None or importlib.util.find_spec("functions") is None:
    pytest.skip("Jyoshna's backend (main.py, functions.py) is not in this branch yet", allow_module_level=True)

from fastapi.testclient import TestClient
from sqlalchemy import create_engine

import functions
import main

# Use our own database file test.db (deleted first, so every run starts empty).
# The real ai_agent.db is never touched.
if os.path.exists("test.db"):
    os.remove("test.db")
functions.engine = create_engine("sqlite:///test.db")
functions.Base.metadata.create_all(functions.engine)

client = TestClient(main.app)

DEMO_FORM = "http://127.0.0.1:8001/pension.html"


# Helper 1: login_header
# Purpose   : Register + login a user and give back the header with the login token.
# Called by : tests 2, 5, 12

def login_header(username):
    client.post("/auth/register", json={"username": username, "password": "secret123"})
    reply = client.post("/auth/login", json={"username": username, "password": "secret123"})
    token = reply.json()["access_token"]
    return {"token": token}


# Helper 2: start_guest_form
# Purpose   : Start a pension form as a guest. Gives back the session id and the guest header.
# Called by : tests 5 to 11

def start_guest_form():
    reply = client.post("/fill", json={"form_name": "pension", "government_form_url": DEMO_FORM})
    session_id = reply.json()["session_id"]
    guest = {"guest-token": reply.json()["guest_token"]}
    return session_id, guest


# Test 1: test_register_and_login
# Purpose : Register works, same username twice is blocked, short password is blocked, login gives a token.
# Tests   : /auth/register, /auth/login

def test_register_and_login():
    assert client.post("/auth/register", json={"username": "ravi", "password": "secret123"}).status_code == 200
    assert client.post("/auth/register", json={"username": "ravi", "password": "secret123"}).status_code == 409
    assert client.post("/auth/register", json={"username": "abc", "password": "123"}).status_code == 400

    reply = client.post("/auth/login", json={"username": "ravi", "password": "secret123"})
    assert reply.status_code == 200
    assert "access_token" in reply.json()


# Test 2: test_wrong_password_and_bad_token
# Purpose : A wrong password and a fake token are both rejected (401).
# Tests   : /auth/login, /fill

def test_wrong_password_and_bad_token():
    login_header("sita")
    assert client.post("/auth/login", json={"username": "sita", "password": "wrong123"}).status_code == 401

    reply = client.post("/fill", headers={"token": "fake"}, json={"form_name": "p", "government_form_url": "https://a.gov.in"})
    assert reply.status_code == 401


# Test 3: test_only_government_links
# Purpose : Only https .gov.in / .nic.in links are allowed. Trick links are blocked.
# Tests   : /fill

def test_only_government_links():
    bad_links = ["https://evil-site.com/form", "https://gov.in.evil.com/form", "http://pension.gov.in/form"]
    for link in bad_links:
        assert client.post("/fill", json={"form_name": "p", "government_form_url": link}).status_code == 400

    good_links = ["https://pension.gov.in/apply", "https://ration.nic.in/apply"]
    for link in good_links:
        assert client.post("/fill", json={"form_name": "p", "government_form_url": link}).status_code == 200


# Test 4: test_demo_form_only_in_demo_mode
# Purpose : Our demo forms on 127.0.0.1 are allowed only when DEMO_MODE=true.
# Tests   : /fill

def test_demo_form_only_in_demo_mode():
    assert client.post("/fill", json={"form_name": "p", "government_form_url": DEMO_FORM}).status_code == 200

    os.environ["DEMO_MODE"] = "false"
    status = client.post("/fill", json={"form_name": "p", "government_form_url": DEMO_FORM}).status_code
    os.environ["DEMO_MODE"] = "true"

    assert status == 400


# Test 5: test_guest_token_protects_form
# Purpose : Nobody can open a guest's form without the right guest token,
#           and a guest cannot open a logged-in user's form.
# Tests   : /sessions

def test_guest_token_protects_form():
    session_id, guest = start_guest_form()
    user = login_header("kiran")
    link = "/sessions/" + str(session_id)

    assert client.get(link, headers=guest).status_code == 200
    assert client.get(link).status_code == 403
    assert client.get(link, headers={"guest-token": "wrong"}).status_code == 403
    assert client.get(link, headers=user).status_code == 403

    user_form = client.post("/fill", headers=user, json={"form_name": "p", "government_form_url": DEMO_FORM}).json()
    assert client.get("/sessions/" + str(user_form["session_id"]), headers=guest).status_code == 403


# Test 6: test_full_aadhaar_is_masked
# Purpose : A full Aadhaar is saved only as "XXXX XXXX" + last 4 digits (also when corrected).
#           A phone number is not changed.
# Tests   : /fields, /confirm, /sessions

def test_full_aadhaar_is_masked():
    session_id, guest = start_guest_form()

    new_fields = [
        {"question_label": "aadhaar_last4", "suggested_answer": "1234 5678 9012"},
        {"question_label": "note", "suggested_answer": "1234  5678-9012"},
        {"question_label": "phone", "suggested_answer": "9876543210"}
    ]
    reply = client.post("/fields/" + str(session_id), headers=guest, json={"fields": new_fields})
    saved = reply.json()["fields"]

    assert saved[0]["suggested_answer"] == "XXXX XXXX 9012"
    assert saved[1]["suggested_answer"] == "XXXX XXXX 9012"
    assert saved[2]["suggested_answer"] == "9876543210"

    correction = {"consent_type": "field", "decision": "yes", "field_id": saved[2]["field_id"], "corrected_answer": "111122223333"}
    client.post("/confirm/" + str(session_id), headers=guest, json=correction)

    form = client.get("/sessions/" + str(session_id), headers=guest).json()
    assert form["fields"][2]["suggested_answer"] == "XXXX XXXX 3333"


# Test 7: test_upload_photo
# Purpose : Only JPG / PNG photos are accepted. In demo mode the photo gives the sample person.
# Tests   : /upload

def test_upload_photo():
    session_id, guest = start_guest_form()
    link = "/upload/" + str(session_id)

    bad = client.post(link, headers=guest, files={"file": ("a.txt", b"hi", "text/plain")})
    assert bad.status_code == 415

    good = client.post(link, headers=guest, files={"file": ("a.png", b"photo", "image/png")})
    assert good.status_code == 200

    details = {}
    for field in good.json()["fields"]:
        details[field["question_label"]] = field["suggested_answer"]

    assert details["name"] == "Ravi Kumar"
    assert details["aadhaar_last4"] == "4321"


# Fake voice-to-text for Test 8 (so we do not call the real ElevenLabs)
def fake_speech_to_text(recording, language):
    return "ನನ್ನ ಹೆಸರು ರವಿ " + language


# Test 8: test_voice_to_text
# Purpose : The voice route sends the recording + language to speech_to_text and gives back the text.
# Tests   : /voice

def test_voice_to_text():
    session_id, guest = start_guest_form()
    main.speech_to_text = fake_speech_to_text

    reply = client.post("/voice/" + str(session_id), headers=guest, data={"language": "hi"},
                        files={"audio": ("v.webm", b"audio", "audio/webm;codecs=opus")})

    assert reply.status_code == 200
    assert reply.json()["transcript"] == "ನನ್ನ ಹೆಸರು ರವಿ hi"


# Test 9: test_yes_for_every_field_before_final
# Purpose : The final Yes is blocked until the user said Yes to every answer.
# Tests   : /fields, /confirm

def test_yes_for_every_field_before_final():
    session_id, guest = start_guest_form()
    link = "/confirm/" + str(session_id)

    new_fields = [
        {"question_label": "name", "suggested_answer": "Ravi"},
        {"question_label": "dob", "suggested_answer": "15/08/1955"}
    ]
    saved = client.post("/fields/" + str(session_id), headers=guest, json={"fields": new_fields}).json()["fields"]

    final_yes = {"consent_type": "final_submission", "decision": "yes"}
    assert client.post(link, headers=guest, json=final_yes).status_code == 409

    client.post(link, headers=guest, json={"consent_type": "field", "decision": "yes", "field_id": saved[0]["field_id"]})
    assert client.post(link, headers=guest, json=final_yes).status_code == 409

    client.post(link, headers=guest, json={"consent_type": "field", "decision": "yes", "field_id": saved[1]["field_id"]})
    assert client.post(link, headers=guest, json=final_yes).status_code == 200

    wrong = {"consent_type": "field", "decision": "maybe", "field_id": saved[0]["field_id"]}
    assert client.post(link, headers=guest, json=wrong).status_code == 400


# Test 10: test_guest_data_deleted_after_submit
# Purpose : /complete works only after the final Yes, and then the guest's data is deleted.
# Tests   : /complete, /confirm, /sessions

def test_guest_data_deleted_after_submit():
    session_id, guest = start_guest_form()

    new_fields = [{"question_label": "name", "suggested_answer": "Ravi"}]
    field = client.post("/fields/" + str(session_id), headers=guest, json={"fields": new_fields}).json()["fields"][0]

    assert client.post("/complete/" + str(session_id), headers=guest).status_code == 409

    client.post("/confirm/" + str(session_id), headers=guest, json={"consent_type": "field", "decision": "yes", "field_id": field["field_id"]})
    client.post("/confirm/" + str(session_id), headers=guest, json={"consent_type": "final_submission", "decision": "yes"})

    assert client.post("/complete/" + str(session_id), headers=guest).status_code == 200
    assert client.get("/sessions/" + str(session_id), headers=guest).status_code == 404


# Fake read-aloud for Test 11 (so we do not call the real ElevenLabs)
def fake_text_to_speech(text, language):
    return b"fake-mp3"


# Test 11: test_speak_read_aloud
# Purpose : /speak gives back mp3 audio, and blocks empty text, long text, wrong language and strangers.
# Tests   : /speak

def test_speak_read_aloud():
    session_id, guest = start_guest_form()
    main.text_to_speech = fake_text_to_speech
    link = "/speak/" + str(session_id)

    reply = client.post(link, headers=guest, json={"text": "ನಿಮ್ಮ ಹೆಸರು ರವಿ", "language": "kn"})
    assert reply.status_code == 200
    assert reply.content == b"fake-mp3"
    assert reply.headers["content-type"] == "audio/mpeg"

    assert client.post(link, headers=guest, json={"text": "  ", "language": "kn"}).status_code == 400
    assert client.post(link, headers=guest, json={"text": "a" * 501, "language": "kn"}).status_code == 400
    assert client.post(link, headers=guest, json={"text": "hi", "language": "fr"}).status_code == 400
    assert client.post(link, json={"text": "hi", "language": "kn"}).status_code == 403


# Test 12: test_my_applications
# Purpose : A user sees only their own forms, newest first. Guests cannot use it.
# Tests   : /my-applications

def test_my_applications():
    asha = login_header("asha")
    gopal = login_header("gopal")

    client.post("/fill", headers=asha, json={"form_name": "pension", "government_form_url": DEMO_FORM})
    client.post("/fill", headers=asha, json={"form_name": "ration", "government_form_url": DEMO_FORM})
    client.post("/fill", headers=gopal, json={"form_name": "scholarship", "government_form_url": DEMO_FORM})

    asha_forms = client.get("/my-applications", headers=asha).json()["applications"]
    assert len(asha_forms) == 2
    assert asha_forms[0]["form_name"] == "ration"
    assert asha_forms[1]["form_name"] == "pension"

    gopal_forms = client.get("/my-applications", headers=gopal).json()["applications"]
    assert len(gopal_forms) == 1
    assert gopal_forms[0]["form_name"] == "scholarship"

    assert client.get("/my-applications").status_code == 401
