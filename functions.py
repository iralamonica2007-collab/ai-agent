# Database, login and Aadhaar masking for the Form Filling AI Agent. Owner: Jyoshna.

import os
import hashlib
from datetime import datetime, timedelta, timezone

from sqlalchemy import create_engine, Column, Integer, String, Boolean, ForeignKey
from sqlalchemy.orm import declarative_base, Session
import jwt  # login token
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from dotenv import load_dotenv

load_dotenv()  # reads the .env file

ph = PasswordHasher()

# Database connection
DB_PATH = "ai_agent.db"
engine = create_engine(f"sqlite:///{DB_PATH}")

SECRET_KEY = os.getenv("JWT_SECRET")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRY = 60  # mins

if not SECRET_KEY:
    raise Exception("JWT_SECRET is missing. Add it to your .env file.")

# Create base class
Base = declarative_base()


# Users Table
class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    username = Column(String, unique=True)
    password_hash = Column(String)
    preferred_language = Column(String, default="English")


# Form Sessions Table (one row = one form a user is filling)
class FormSession(Base):
    __tablename__ = "form_sessions"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"))  # empty = guest
    guest_token_hash = Column(String)
    form_name = Column(String)
    government_form_url = Column(String)
    status = Column(String, default="Started")
    created_at = Column(String)


# Form Fields Table (one row = one answer in the form)
class FormField(Base):
    __tablename__ = "form_fields"

    id = Column(Integer, primary_key=True)
    session_id = Column(Integer, ForeignKey("form_sessions.id"))
    question_label = Column(String)
    answer_type = Column(String, default="text")
    suggested_answer = Column(String)
    user_approved = Column(Boolean, default=False)


# Consent Records Table (every yes / no the user says)
class ConsentRecord(Base):
    __tablename__ = "consent_records"

    id = Column(Integer, primary_key=True)
    session_id = Column(Integer, ForeignKey("form_sessions.id"))
    field_id = Column(Integer)
    consent_type = Column(String)
    decision = Column(String)
    created_at = Column(String)


# Guardrail Log Table (every safety check result)
class GuardrailLog(Base):
    __tablename__ = "guardrail_log"

    id = Column(Integer, primary_key=True)
    session_id = Column(Integer)
    action = Column(String)
    result = Column(String)
    created_at = Column(String)


# Create database tables
Base.metadata.create_all(engine)


# ---------------- LOGIN ----------------

def register_user(username, password, preferred_language):

    session = Session(engine)

    user_exists = session.query(User).filter_by(username=username).first()

    if user_exists is not None:
        session.close()
        return None

    new_user = User(
        username=username,
        password_hash=ph.hash(password),
        preferred_language=preferred_language
    )

    session.add(new_user)
    session.commit()

    user_id = new_user.id
    session.close()
    return user_id


def verify_login(username, password):

    session = Session(engine)
    user = session.query(User).filter_by(username=username).first()

    if user is None:
        session.close()
        return False

    try:
        ph.verify(user.password_hash, password)
    except VerifyMismatchError:
        session.close()
        return False

    user_id = user.id
    session.close()

    return {"access_token": create_token(user_id), "user_id": user_id}


def create_token(user_id):
    payload = {
        "user_id": user_id,
        "exp": datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRY)
    }
    return jwt.encode(payload, key=SECRET_KEY, algorithm=ALGORITHM)


def verify_token(token):
    try:
        payload = jwt.decode(token, key=SECRET_KEY, algorithms=[ALGORITHM])
    except jwt.InvalidTokenError:
        return None
    return payload["user_id"]


# Guest token is saved as a hash, same idea as password hash
def hash_guest_token(token):
    return hashlib.sha256(token.encode()).hexdigest()


# ---------------- AADHAAR MASK ----------------
# If an answer has 12 or more digits, it may be a full Aadhaar -> keep only the last 4

def mask_aadhaar(value):

    if value is None:
        return None

    digits = ""
    for ch in str(value):
        if ch.isdigit():
            digits = digits + ch

    # shortcut: counts all digits in the answer, so a long answer with many numbers is also masked; fine for short form answers
    if len(digits) >= 12:
        return "XXXX XXXX " + digits[-4:]

    return value


# ---------------- FORM SESSIONS ----------------

def create_form_session(user_id, guest_token_hash, form_name, government_form_url):

    session = Session(engine)

    form_session = FormSession(
        user_id=user_id,
        guest_token_hash=guest_token_hash,
        form_name=form_name,
        government_form_url=government_form_url,
        created_at=str(datetime.now())
    )

    session.add(form_session)
    session.commit()

    response = {
        "id": form_session.id,
        "status": form_session.status
    }

    session.close()
    return response


def get_form_session(session_id):

    session = Session(engine)
    form_session = session.get(FormSession, session_id)

    if form_session is None:
        session.close()
        return None

    response = {
        "id": form_session.id,
        "user_id": form_session.user_id,
        "guest_token_hash": form_session.guest_token_hash,
        "form_name": form_session.form_name,
        "government_form_url": form_session.government_form_url,
        "status": form_session.status
    }

    session.close()
    return response


# All forms of one logged-in user, newest first (for the "My applications" page)
def get_user_sessions(user_id):

    session = Session(engine)

    form_sessions = session.query(FormSession).filter(
        FormSession.user_id == user_id
    ).order_by(FormSession.id.desc()).all()

    response = []
    for form_session in form_sessions:
        response.append({
            "session_id": form_session.id,
            "form_name": form_session.form_name,
            "status": form_session.status,
            "created_at": form_session.created_at
        })

    session.close()
    return response


def update_session_status(session_id, status):

    session = Session(engine)
    form_session = session.get(FormSession, session_id)

    if form_session is not None:
        form_session.status = status
        session.commit()

    session.close()


# Guest details are deleted after the form is submitted
def delete_guest_session(session_id):

    session = Session(engine)

    session.query(FormField).filter(FormField.session_id == session_id).delete()
    session.query(ConsentRecord).filter(ConsentRecord.session_id == session_id).delete()
    session.query(FormSession).filter(FormSession.id == session_id).delete()

    session.commit()
    session.close()


# ---------------- FORM FIELDS ----------------

def field_to_dict(field):
    return {
        "field_id": field.id,
        "question_label": field.question_label,
        "answer_type": field.answer_type,
        "suggested_answer": field.suggested_answer,
        "user_approved": field.user_approved
    }


def add_form_fields(session_id, fields):

    session = Session(engine)
    new_fields = []

    for field in fields:
        new_field = FormField(
            session_id=session_id,
            question_label=field["question_label"],
            answer_type=field["answer_type"],
            suggested_answer=mask_aadhaar(field["suggested_answer"])  # mask before saving
        )
        session.add(new_field)
        new_fields.append(new_field)

    session.commit()

    response = []
    for field in new_fields:
        response.append(field_to_dict(field))

    session.close()
    return response


def get_session_fields(session_id):

    session = Session(engine)
    fields = session.query(FormField).filter(FormField.session_id == session_id).all()

    response = []
    for field in fields:
        response.append(field_to_dict(field))

    session.close()
    return response


def confirm_form_field(session_id, field_id, decision, corrected_answer):

    session = Session(engine)

    field = session.query(FormField).filter(
        FormField.id == field_id,
        FormField.session_id == session_id
    ).first()

    if field is None:
        session.close()
        return None

    if corrected_answer is not None:
        field.suggested_answer = mask_aadhaar(corrected_answer)  # mask again if user edits

    field.user_approved = (decision == "yes")
    session.commit()

    response = field_to_dict(field)
    session.close()
    return response


# ---------------- CONSENT + GUARDRAIL LOG ----------------

def add_consent_record(session_id, field_id, consent_type, decision):

    session = Session(engine)

    record = ConsentRecord(
        session_id=session_id,
        field_id=field_id,
        consent_type=consent_type,
        decision=decision,
        created_at=str(datetime.now())
    )

    session.add(record)
    session.commit()
    session.close()


def add_guardrail_log(session_id, action, result):

    session = Session(engine)

    log = GuardrailLog(
        session_id=session_id,
        action=action,
        result=result,
        created_at=str(datetime.now())
    )

    session.add(log)
    session.commit()
    session.close()
