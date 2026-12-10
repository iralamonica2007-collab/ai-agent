# FILE: form_filler.py  (Raju)
# What it does : Opens the government form in a browser (Playwright), types the approved
#                answers into the boxes, clicks Submit and gives back the reference number.
# Where it starts in the app:
#   User says Yes to every answer and presses Submit on Thammiksha's website
#   -> website calls Jyoshna's backend  POST /submit/{session_id}
#   -> Jyoshna's main.py calls  fill_form(url, answers)  from this file
#   -> the reference number goes back to the website and is shown on the receipt.

# Playwright opens a real browser and fills the form like a person (types, clicks Submit).
# sync_playwright is the simple version: every line runs one after another, in order.
from playwright.sync_api import sync_playwright


# Function 1: has_full_aadhaar
# Purpose   : Last safety check. True if the answer has 12 or more digits (may be a full Aadhaar).
# Called by : fill_form (below), and tests/test_form_filler.py

def has_full_aadhaar(value):
    digits = 0
    for letter in str(value):
        if letter.isdigit():
            digits = digits + 1
    return digits >= 12


# Function 2: only_last4
# Purpose   : Keep only the last 4 digits, e.g. "XXXX XXXX 1234" -> "1234".
#             (The backend saves Aadhaar as "XXXX XXXX 1234", but the form box takes only 4 digits.)
# Called by : fill_form (below), and tests/test_form_filler.py

def only_last4(value):
    digits = ""
    for letter in str(value):
        if letter.isdigit():
            digits = digits + letter
    return digits[-4:]


# Function 3: fill_form   (STARTING FUNCTION of this file)
# Purpose   : Open the form, type each answer into the box with the same id, click Submit,
#             and give back {"filled": what was typed, "skipped": boxes the form does not have,
#             "reference": the reference number}.
#             Stops with an error if any answer looks like a full Aadhaar number.
# Called by : Jyoshna's main.py, route POST /submit/{session_id}
#             (also tests/test_form_filler.py and evals/run_evals.py)
# Gets      : url = the form link,  answers = {"name": "Ravi", "dob": "15/08/1955", ...}
#             from the backend database (only answers the user said Yes to)

def fill_form(url, answers):

    for field in answers:
        if has_full_aadhaar(answers[field]):
            raise Exception("Blocked: answer '" + field + "' looks like a full Aadhaar number")

    with sync_playwright() as playwright:

        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(url, timeout=30000)

        filled = {}
        skipped = []

        for field in answers:
            box = page.locator("#" + field)

            if box.count() == 0:
                skipped.append(field)
                continue

            value = str(answers[field])
            if field == "aadhaar_last4":
                value = only_last4(value)

            box.fill(value)
            filled[field] = box.input_value()

        page.click("#submit")

        page.wait_for_selector("#reference:not(:empty)", timeout=10000)
        reference = page.inner_text("#reference")

        browser.close()

    return {"filled": filled, "skipped": skipped, "reference": reference}
