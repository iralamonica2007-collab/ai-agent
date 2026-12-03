# Changes the user's voice into text using ElevenLabs Scribe.
# Languages: kn = Kannada, hi = Hindi

import os

import requests

ELEVENLABS_URL = "https://api.elevenlabs.io/v1/speech-to-text"
MODEL = "scribe_v2"


def speech_to_text(audio_bytes, language="kn"):

    api_key = os.getenv("ELEVENLABS_API_KEY")
    if not api_key:
        raise Exception("ELEVENLABS_API_KEY is not set")

    # One call: send the audio file + language, get the text back
    result = requests.post(
        ELEVENLABS_URL,
        headers={"xi-api-key": api_key},
        data={"model_id": MODEL, "language_code": language},
        files={"file": ("voice.webm", audio_bytes)},
        timeout=30
    ).json()

    return result["text"]
