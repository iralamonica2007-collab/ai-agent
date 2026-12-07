# FILE: agent/voice.py  (Monica)
# What it does : Voice with ElevenLabs. Speech -> text, and text -> speech.
#                Languages: "kn" Kannada, "hi" Hindi, "en" English.
# Where it starts in the app:
#   🎤 button on Thammiksha's website -> Jyoshna's  POST /voice/{id}  -> speech_to_text()
#   🔊 button on Thammiksha's website -> Jyoshna's  POST /speak/{id}  -> text_to_speech()

import os

import requests

VOICE_TO_TEXT_URL = "https://api.elevenlabs.io/v1/speech-to-text"
VOICE_TO_TEXT_MODEL = "scribe_v2"

VOICE_ID = "JBFqnCBsd6RMkjVDRZzb"
TEXT_TO_VOICE_URL = "https://api.elevenlabs.io/v1/text-to-speech/" + VOICE_ID
TEXT_TO_VOICE_MODEL = "eleven_v3"


# Function 1: get_api_key
# Purpose   : Read the ElevenLabs key from .env. Gives an error if it is missing.
# Called by : speech_to_text and text_to_speech (below, in this file)

def get_api_key():
    key = os.getenv("ELEVENLABS_API_KEY")
    if not key:
        raise Exception("ELEVENLABS_API_KEY is not set")
    return key


# Function 2: speech_to_text   (STARTING FUNCTION for the 🎤 button)
# Purpose   : Change the user's voice recording into text, so they do not have to type.
# Called by : Jyoshna's main.py, route POST /voice/{session_id}
# Gets      : recording = the user's voice,  language = "kn" / "hi" / "en"  (from the website)

def speech_to_text(recording, language="kn"):

    elevenlabs_reply = requests.post(
        VOICE_TO_TEXT_URL,
        headers={"xi-api-key": get_api_key()},
        data={"model_id": VOICE_TO_TEXT_MODEL, "language_code": language},
        files={"file": ("voice.webm", recording)},
        timeout=30
    )

    reply_data = elevenlabs_reply.json()
    return reply_data["text"]


# Function 3: text_to_speech   (STARTING FUNCTION for the 🔊 button)
# Purpose   : Read an answer aloud for users who cannot read. Gives back mp3 audio.
# Called by : Jyoshna's main.py, route POST /speak/{session_id}
# Gets      : the text and language from the website

def text_to_speech(text, language="kn"):

    if text.strip() == "":
        raise Exception("Text is empty")

    elevenlabs_reply = requests.post(
        TEXT_TO_VOICE_URL,
        headers={"xi-api-key": get_api_key()},
        json={"text": text, "model_id": TEXT_TO_VOICE_MODEL, "language_code": language},
        timeout=60
    )

    if elevenlabs_reply.status_code != 200:
        raise Exception("Text to speech failed: " + elevenlabs_reply.text)

    return elevenlabs_reply.content
