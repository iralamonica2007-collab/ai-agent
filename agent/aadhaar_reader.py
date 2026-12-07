# FILE: agent/aadhaar_reader.py  (Monica)
# What it does : Reads the Aadhaar photo with NVIDIA AI and gives back the person's details.
# Where it starts in the app:
#   User uploads the Aadhaar photo on Thammiksha's website
#   -> website calls Jyoshna's backend  POST /upload/{session_id}
#   -> Jyoshna's main.py calls  extract_details()  from this file
#   -> the details go back to the website.

import os
import json
import base64

import requests

NVIDIA_URL = "https://integrate.api.nvidia.com/v1/chat/completions"
NVIDIA_MODEL = "nvidia/nemotron-3.5-super-vl-120b-a12b"

QUESTION = """Read this Aadhaar card photo. Reply with JSON only, with these keys:
name, dob (DD/MM/YYYY), gender, father_name, address, aadhaar_last4 (ONLY the last 4 digits).
Use "" for anything you cannot read clearly. Do not guess."""

SAMPLE = {
    "name": "Ravi Kumar",
    "dob": "15/08/1955",
    "gender": "Male",
    "father_name": "Shiva Kumar",
    "address": "12 Main Road, Mandya, Karnataka",
    "aadhaar_last4": "4321"
}


# NotConfigured
# Purpose : Our own error, raised when there is no NVIDIA key.
# Used by : Jyoshna's main.py catches it and asks the user to type the details.

class NotConfigured(Exception):
    pass


# Function 1: extract_details   (STARTING FUNCTION of this file)
# Purpose   : Send the Aadhaar photo to NVIDIA and give back name, dob, gender,
#             father_name, address and only the LAST 4 digits of Aadhaar.
#             No key + DEMO_MODE=true -> gives the fake SAMPLE person.
# Called by : Jyoshna's main.py, route POST /upload/{session_id}
# Gets      : photo = the Aadhaar photo from the website,  photo_type = "image/jpeg" or "image/png",
#             the key from .env

def extract_details(photo, photo_type="image/jpeg"):

    key = os.getenv("NVIDIA_API_KEY")

    if not key:
        if os.getenv("DEMO_MODE") == "true":
            return SAMPLE.copy()
        raise NotConfigured("NVIDIA_API_KEY is not set")

    photo_as_text = base64.b64encode(photo).decode()
    photo_for_ai = "data:" + photo_type + ";base64," + photo_as_text

    question_part = {"type": "text", "text": QUESTION}
    photo_part = {"type": "image_url", "image_url": {"url": photo_for_ai}}

    body = {
        "model": NVIDIA_MODEL,
        "messages": [{"role": "user", "content": [question_part, photo_part]}],
        "temperature": 0.2,
        "max_tokens": 1024
    }

    nvidia_reply = requests.post(
        NVIDIA_URL,
        headers={"Authorization": "Bearer " + key},
        json=body,
        timeout=60
    )

    reply_data = nvidia_reply.json()
    answer_text = reply_data["choices"][0]["message"]["content"]

    start = answer_text.find("{")
    end = answer_text.rfind("}") + 1
    answer = json.loads(answer_text[start:end])

    details = {
        "name": answer.get("name", ""),
        "dob": answer.get("dob", ""),
        "gender": answer.get("gender", ""),
        "father_name": answer.get("father_name", ""),
        "address": answer.get("address", ""),
        "aadhaar_last4": answer.get("aadhaar_last4", "")
    }

    digits = ""
    for letter in str(details["aadhaar_last4"]):
        if letter.isdigit():
            digits = digits + letter
    details["aadhaar_last4"] = digits[-4:]

    return details
