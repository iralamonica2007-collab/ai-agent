# Voice part using ElevenLabs.
#   speech_to_text: user's voice -> text   (so the user can speak instead of typing)
#   text_to_speech: text -> voice          (reads each answer aloud for users who cannot read)
# Languages: kn = Kannada, hi = Hindi

import os

import requests

STT_URL = "https://api.elevenlabs.io/v1/speech-to-text"
STT_MODEL = "scribe_v2"

VOICE_ID = "JBFqnCBsd6RMkjVDRZzb"  # one of ElevenLabs' ready-made voices
TTS_URL = "https://api.elevenlabs.io/v1/text-to-speech/" + VOICE_ID
TTS_MODEL = "eleven_v3"  # supports Kannada and Hindi


# Function 1: get_api_key
# Purpose: Read the ElevenLabs key from .env (stop with an error if it is missing)

def get_api_key():
    api_key = os.getenv("ELEVENLABS_API_KEY")
    if not api_key:
        raise Exception("ELEVENLABS_API_KEY is not set")
    return api_key


# Function 2: speech_to_text
# Purpose: Change the user's voice into text (Kannada / Hindi)

def speech_to_text(audio_bytes, language="kn"):

    # One call: send the audio file + language, get the text back
    result = requests.post(
        STT_URL,
        headers={"xi-api-key": get_api_key()},
        data={"model_id": STT_MODEL, "language_code": language},
        files={"file": ("voice.webm", audio_bytes)},
        timeout=30
    ).json()

    return result["text"]


# Function 3: text_to_speech
# Purpose: Read an answer aloud for users who cannot read (gives back mp3 audio)

def text_to_speech(text, language="kn"):

    if not text.strip():
        raise Exception("Text is empty")

    # One call: send the text + language, get an mp3 audio back
    response = requests.post(
        TTS_URL,
        headers={"xi-api-key": get_api_key()},
        json={"text": text, "model_id": TTS_MODEL, "language_code": language},
        timeout=60
    )

    if response.status_code != 200:
        raise Exception("Text to speech failed: " + response.text)

    return response.content  # mp3 bytes, the website plays this
