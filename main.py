from typing import Optional
import secrets
from pathlib import Path
from datetime import datetime, timedelta, timezone

from fastapi import FastAPI, Depends, HTTPException, Header, UploadFile, File
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, HttpUrl
from sqlalchemy.orm import Session
import jwt

import functions


# ---------------- FASTAPI APP ----------------

app = FastAPI(
    title="AI Agent - Government Form Filling",
    description="Backend API for voice-assisted government form filling.",
    version="1.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"]
)


# ---------------- AUTHENTICATION SETTINGS ----------------

SECRET_KEY = "change-this-secret-key-before-deployment"
ALGORITHM = "HS256"
ACCESS_TOKEN_MINUTES = 60

security = HTTPBearer(auto_error=False)


# ---------------- REQUEST MODELS ----------------

class RegisterRequest(BaseModel):
    username: str = Field(min_length=3, max_length=40)
    password: str = Field(min_length=8, max_length=72)
    preferred_language: str = "English"


class LoginRequest(BaseModel):
    username: str
    password: str


class StartFormRequest(BaseModel):
    form_name: str
    government_form_url: HttpUrl


class VoiceRequest(BaseModel):
    transcript: str


class FieldItem(BaseModel):
    question_label: str
    answer_type: str = "text"
    suggested_answer: Optional[str] = None


class AddFieldsRequest(BaseModel):
    fields: list[FieldItem]


class ConfirmRequest(BaseModel):
    consent_type: str = Field(pattern="^(field|final_submission)$")
    decision: str = Field(pattern="^(yes|no)$")
    field_id: Optional[int] = None
    corrected_answer: Optional[str] = None


# ---------------- COMMON FUNCTIONS ----------------

def create_access_token(user_id, username):
    expiry = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_MINUTES)

    token_data = {
        "sub": str(user_id),
        "username": username,
        "exp": expiry
    }

    return jwt.encode(token_data, SECRET_KEY, algorithm=ALGORITHM)


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)