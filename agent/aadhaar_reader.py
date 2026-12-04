# Reads the Aadhaar photo using NVIDIA's Nemotron 3.5 Super VL model and gives back the person's details.
# We never save the photo. We keep only the last 4 digits of Aadhaar.

import os
import json
import base64

import requests

NVIDIA_URL = "https://integrate.api.nvidia.com/v1/chat/completions"
NVIDIA_MODEL = "nvidia/nemotron-3.5-super-vl-120b-a12b"


# Error we raise when there is no NVIDIA key -> website will ask the user to type
class NotConfigured(Exception):
    pass


PROMPT = """Read this Aadhaar card photo. Reply with JSON only, with these keys:
name, dob (DD/MM/YYYY), gender, father_name, address, aadhaar_last4 (ONLY the last 4 digits).
Use "" for anything you cannot read clearly. Do not guess."""

# Fake person for demo (when we have no NVIDIA key). Not a real person.
SAMPLE = {
    "name": "Ravi Kumar",
    "dob": "15/08/1955",
    "gender": "Male",
    "father_name": "Shiva Kumar",
    "address": "12 Main Road, Mandya, Karnataka",
    "aadhaar_last4": "4321"
}


# Function 1: extract_details
# Purpose: Read the Aadhaar photo and give back the details

def extract_details(image_bytes, mime_type="image/jpeg"):

    api_key = os.getenv("NVIDIA_API_KEY")

    # 1. No key: give the fake person in demo mode, otherwise raise the error
    if not api_key:
        if os.getenv("DEMO_MODE") == "true":
            return SAMPLE.copy()
        raise NotConfigured("NVIDIA_API_KEY is not set")

    # 2. Change the photo into base64 text so we can send it inside the request
    photo = "data:" + mime_type + ";base64," + base64.b64encode(image_bytes).decode()

    # 3. Send the photo + our question to NVIDIA
    response = requests.post(
        NVIDIA_URL,
        headers={"Authorization": "Bearer " + api_key},
        json={
            "model": NVIDIA_MODEL,
            "messages": [{
                "role": "user",
                "content": [
                    {"type": "text", "text": PROMPT},
                    {"type": "image_url", "image_url": {"url": photo}}
                ]
            }],
            "temperature": 0.2,  # low = no guessing
            "max_tokens": 1024
        },
        timeout=60
    ).json()

    # 4. The model replies with JSON text -> take the part between { and } and change it to a dict
    reply = response["choices"][0]["message"]["content"]
    data = json.loads(reply[reply.find("{"): reply.rfind("}") + 1])

    # 5. Keep only the details we need
    details = {
        "name": data.get("name", ""),
        "dob": data.get("dob", ""),
        "gender": data.get("gender", ""),
        "father_name": data.get("father_name", ""),
        "address": data.get("address", ""),
        "aadhaar_last4": data.get("aadhaar_last4", "")
    }

    # 6. Safety: even if the model sends the full number, keep only the last 4 digits
    digits = ""
    for ch in str(details["aadhaar_last4"]):
        if ch.isdigit():
            digits = digits + ch
    details["aadhaar_last4"] = digits[-4:]

    return details
