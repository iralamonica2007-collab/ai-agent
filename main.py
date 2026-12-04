# API routes for the Form Filling AI Agent. Owner: Jyoshna.

import os
import secrets
from urllib.parse import urlparse

from fastapi import FastAPI, HTTPException, Header, UploadFile, File, Form, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

import functions
from agent.voice import speech_to_text, text_to_speech             # Monica's ElevenLabs code
from agent.aadhaar_reader import extract_details, NotConfigured  # Monica's NVIDIA code

app = FastAPI()

# The React website runs on another port (5173), so the browser needs this to call our API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"]
)


# Model 1: Register
class RegisterRequest(BaseModel):
    username: str
    password: str
    preferred_language: str = "English"


# Model 2: Login
class LoginRequest(BaseModel):
    username: str
    password: str


# Model 3: Start a form
class StartFormRequest(BaseModel):
    form_name: str
    government_form_url: str


# Model 4: One form field
class FieldItem(BaseModel):
    question_label: str
    answer_type: str = "text"
    suggested_answer: str | None = None


# Model 5: Many form fields
class AddFieldsRequest(BaseModel):
    fields: list[FieldItem]


# Model 6: User says yes / no
class ConfirmRequest(BaseModel):
    consent_type: str          # "field" or "final_submission"
    decision: str              # "yes" or "no"
    field_id: int | None = None
    corrected_answer: str | None = None


# Model 7: Text to read aloud
class SpeakRequest(BaseModel):
    text: str
    language: str = "kn"       # "kn" = Kannada, "hi" = Hindi


# Get the user id from the login token. No token = guest user.

def get_user_id(token):

    if token is None:
        return None

    user_id = functions.verify_token(token)

    if user_id is None:
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    return user_id


# Check the form session exists and belongs to this user (or this guest)

def check_session(session_id, token, guest_token):

    form_session = functions.get_form_session(session_id)

    if form_session is None:
        raise HTTPException(status_code=404, detail="Form session not found")

    if form_session["user_id"] is not None:
        if get_user_id(token) != form_session["user_id"]:
            raise HTTPException(status_code=403, detail="You cannot access this session")
    else:
        if guest_token is None or functions.hash_guest_token(guest_token) != form_session["guest_token_hash"]:
            raise HTTPException(status_code=403, detail="Invalid guest token")

    return form_session
