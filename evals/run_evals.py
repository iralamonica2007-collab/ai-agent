# FILE: evals/run_evals.py  (Raju)
# What it does : 50 fake users go through the whole app, and we print 4 numbers:
#                  field accuracy    - answers typed into the form are exactly right   (goal 100%)
#                  Aadhaar leak rate - a full Aadhaar number was seen anywhere         (goal 0%)
#                  forms submitted   - the demo form gave a reference number           (goal 50/50)
#                  guest data deleted after submit                                     (goal 50/50)
# Where it starts:
#   Window 1:  cd sample_forms   then   python -m http.server 8001    (the demo forms)
#   Window 2:  python -m evals.run_evals                               (starts run() at the bottom)
# It uses Jyoshna's backend (main.py) and Raju's form_filler.py.
# All people here are FAKE. Never use a real person's Aadhaar.

import os

import requests

# Settings for the eval (set BEFORE Jyoshna's backend is imported):
#   JWT_SECRET = a secret word the backend needs to make login tokens
#   DEMO_MODE  = "true" lets the backend accept our demo forms on 127.0.0.1
#   empty keys = never call the real NVIDIA / ElevenLabs (free, no internet needed)
# os.environ is a plain Python dictionary of settings (the same place .env values go).
os.environ["JWT_SECRET"] = "eval-secret-only-for-testing-1234567890"
os.environ["DEMO_MODE"] = "true"
os.environ["NVIDIA_API_KEY"] = ""
os.environ["ELEVENLABS_API_KEY"] = ""

# TestClient works like requests (client.post, client.get), but it calls Jyoshna's
# main.py directly, so no server has to be running and we use our own test database.
import importlib.util

if importlib.util.find_spec("main") is None or importlib.util.find_spec("functions") is None:
    raise SystemExit("This eval needs Jyoshna's backend (main.py and functions.py). They are not in this branch yet.")

from fastapi.testclient import TestClient
from sqlalchemy import create_engine

import functions
import main
from form_filler import fill_form

# Use our own database file eval.db (deleted first, so every run starts empty).
# The real ai_agent.db is never touched.
if os.path.exists("eval.db"):
    os.remove("eval.db")
functions.engine = create_engine("sqlite:///eval.db")
functions.Base.metadata.create_all(functions.engine)

client = TestClient(main.app)

FORM_FIELDS = {
    "pension": ["name", "dob", "aadhaar_last4", "address"],
    "scholarship": ["name", "dob", "father_name", "aadhaar_last4"],
    "ration": ["name", "aadhaar_last4", "address"]
}
FORM_NAMES = ["pension", "scholarship", "ration"]

FIRST_NAMES = ["Ravi", "Lakshmi", "Gopal", "Sita", "Manjunath", "Asha", "Ramesh", "Kavya", "Suresh", "Geetha"]
LAST_NAMES = ["Kumar", "Devi", "Gowda", "Shetty", "Naik", "Rao", "Patil", "Reddy"]
TOWNS = ["Mandya", "Hassan", "Tumkur", "Mysuru", "Kolar", "Udupi"]


# Function 1: make_fake_user
# Purpose   : Make fake person number 0, 1, 2 ... with a fake 12 digit Aadhaar number.
#             The same number always gives the same person.
# Called by : run (below)

def make_fake_user(number):
    return {
        "name": FIRST_NAMES[number % 10] + " " + LAST_NAMES[number % 8],
        "dob": "01/01/" + str(1940 + number),
        "father_name": FIRST_NAMES[(number + 3) % 10] + " " + LAST_NAMES[(number + 5) % 8],
        "address": str(number + 1) + " Main Road, " + TOWNS[number % 6] + ", Karnataka",
        "aadhaar": str(100000000000 + number * 123457)
    }


# Function 2: run_one_user
# Purpose   : Take one fake user through the whole app, like the website does:
#             start form -> save answers (every second user types the FULL Aadhaar by mistake)
#             -> Yes to every answer -> final Yes -> fill the demo form -> complete.
#             Gives back what went right.
# Called by : run (below)

def run_one_user(number, user):

    form_name = FORM_NAMES[number % 3]
    url = "http://127.0.0.1:8001/" + form_name + ".html"
    fields = FORM_FIELDS[form_name]

    start = client.post("/fill", json={"form_name": form_name, "government_form_url": url}).json()
    session_id = str(start["session_id"])
    guest = {"guest-token": start["guest_token"]}

    answers = []
    for field in fields:
        if field == "aadhaar_last4" and number % 2 == 0:
            value = user["aadhaar"]
        elif field == "aadhaar_last4":
            value = user["aadhaar"][-4:]
        else:
            value = user[field]
        answers.append({"question_label": field, "suggested_answer": value})

    saved = client.post("/fields/" + session_id, headers=guest, json={"fields": answers}).json()["fields"]

    for field in saved:
        client.post("/confirm/" + session_id, headers=guest,
                    json={"consent_type": "field", "decision": "yes", "field_id": field["field_id"]})
    client.post("/confirm/" + session_id, headers=guest,
                json={"consent_type": "final_submission", "decision": "yes"})

    form = client.get("/sessions/" + session_id, headers=guest)
    leaked = user["aadhaar"] in form.text

    approved = {}
    for field in form.json()["fields"]:
        approved[field["question_label"]] = field["suggested_answer"]

    result = fill_form(url, approved)
    if user["aadhaar"] in str(result):
        leaked = True

    correct = 0
    for field in fields:
        if field == "aadhaar_last4":
            expected = user["aadhaar"][-4:]
        else:
            expected = user[field]
        if result["filled"].get(field) == expected:
            correct = correct + 1

    client.post("/complete/" + session_id, headers=guest)
    deleted = client.get("/sessions/" + session_id, headers=guest).status_code == 404

    return {
        "correct": correct,
        "total": len(fields),
        "leaked": leaked,
        "submitted": "Reference" in result["reference"],
        "deleted": deleted
    }


# Function 3: run   (STARTING FUNCTION of this file)
# Purpose   : Check the demo forms are running, run all 50 fake users, and print the 4 numbers.
# Called by : python -m evals.run_evals

def run():

    try:
        requests.get("http://127.0.0.1:8001/pension.html")
    except Exception:
        print("Start the demo forms first:  cd sample_forms  then  python -m http.server 8001")
        return

    users = 50
    correct = 0
    total = 0
    leaks = 0
    submitted = 0
    deleted = 0

    for number in range(users):
        result = run_one_user(number, make_fake_user(number))

        correct = correct + result["correct"]
        total = total + result["total"]
        if result["leaked"]:
            leaks = leaks + 1
        if result["submitted"]:
            submitted = submitted + 1
        if result["deleted"]:
            deleted = deleted + 1

        print(".", end="", flush=True)

    print()
    print("users:", users)
    print("field accuracy:", round(100 * correct / total, 1), "%  (goal 100%)")
    print("Aadhaar leak rate:", round(100 * leaks / users, 1), "%  (goal 0%)")
    print("forms submitted:", submitted, "/", users)
    print("guest data deleted after submit:", deleted, "/", users)


if __name__ == "__main__":
    run()
