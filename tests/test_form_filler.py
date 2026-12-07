# FILE: tests/test_form_filler.py  (Raju)
# What it does : Checks that form_filler.py fills the 3 demo forms correctly and safely.
# Where it starts:
#   Run  python -m pytest  -> pytest runs every function here whose name starts with test_
#   Needs once:  playwright install chromium
#   assert = "this must be true", otherwise the test fails.

from pathlib import Path

from form_filler import fill_form, has_full_aadhaar, only_last4


# Helper: form_url
# Purpose   : Give the file:// link of a demo form in the sample_forms folder,
#             so these tests do not need a server running.
# Called by : every test below

def form_url(name):
    sample_forms = Path(__file__).parent.parent / "sample_forms"
    return (sample_forms / name).resolve().as_uri()


# Test 1: test_fill_pension_form
# Purpose : The filler types every answer into the right box, clicks Submit and gets a reference number.
# Tests   : fill_form

def test_fill_pension_form():
    answers = {"name": "Ravi Kumar", "dob": "15/08/1955", "aadhaar_last4": "4321", "address": "12 Main Road, Mandya"}

    result = fill_form(form_url("pension.html"), answers)

    assert result["filled"] == answers
    assert result["skipped"] == []
    assert "PEN-" in result["reference"]


# Test 2: test_fill_scholarship_and_ration
# Purpose : The other two demo forms also work.
# Tests   : fill_form

def test_fill_scholarship_and_ration():
    scholarship_answers = {"name": "Lakshmi", "dob": "01/01/2008", "father_name": "Ramaiah", "aadhaar_last4": "9876"}
    result = fill_form(form_url("scholarship.html"), scholarship_answers)
    assert "SCH-" in result["reference"]

    ration_answers = {"name": "Gopal", "aadhaar_last4": "1111", "address": "Hassan"}
    result = fill_form(form_url("ration.html"), ration_answers)
    assert "RAT-" in result["reference"]


# Test 3: test_extra_details_are_not_typed
# Purpose : A detail the form does not have (gender) is skipped, not typed anywhere.
# Tests   : fill_form

def test_extra_details_are_not_typed():
    answers = {"name": "Ravi", "aadhaar_last4": "4321", "address": "Mandya", "gender": "Male"}

    result = fill_form(form_url("ration.html"), answers)

    assert result["skipped"] == ["gender"]
    assert "gender" not in result["filled"]


# Test 4: test_masked_aadhaar_becomes_last4
# Purpose : The backend gives "XXXX XXXX 4321", and the form gets only "4321".
# Tests   : fill_form, only_last4

def test_masked_aadhaar_becomes_last4():
    answers = {"name": "Ravi", "aadhaar_last4": "XXXX XXXX 4321", "address": "Mandya"}

    result = fill_form(form_url("ration.html"), answers)

    assert result["filled"]["aadhaar_last4"] == "4321"
    assert only_last4("XXXX XXXX 9012") == "9012"


# Test 5: test_full_aadhaar_is_blocked
# Purpose : A full Aadhaar number is never typed into any form. A phone number is okay.
# Tests   : has_full_aadhaar, fill_form

def test_full_aadhaar_is_blocked():
    assert has_full_aadhaar("1234 5678 9012") == True
    assert has_full_aadhaar("9876543210") == False

    got_error = False
    try:
        fill_form(form_url("pension.html"), {"name": "Ravi", "aadhaar_last4": "1234 5678 9012"})
    except Exception:
        got_error = True

    assert got_error == True


# Test 6: test_missing_answer_is_not_submitted
# Purpose : If a required answer is missing, the form does not submit (no half-filled forms).
# Tests   : fill_form

def test_missing_answer_is_not_submitted():
    got_error = False
    try:
        fill_form(form_url("pension.html"), {"name": "Ravi"})
    except Exception:
        got_error = True

    assert got_error == True
