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

# Database connection and login settings used by the functions below
def normalize_db_url(url):
    """The database address. Some hosts still give 'postgres://', which SQLAlchemy no longer accepts."""
    return "postgresql://" + url[len("postgres://"):] if url.startswith("postgres://") else url


# DATABASE_URL = the hosted database (for example Postgres). Without it, a local SQLite file is used, as before.
DATABASE_URL = normalize_db_url(os.getenv("DATABASE_URL", "sqlite:///ai_agent.db"))
engine = create_engine(DATABASE_URL, pool_pre_ping=True)

SECRET_KEY = os.getenv("JWT_SECRET")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRY = 60  # mins

if not SECRET_KEY:
    raise Exception("JWT_SECRET is missing. Add it to your .env file.")
# Outside demo mode (that is, when deployed) the secret must be long and real, not the example from .env.example.
if os.getenv("DEMO_MODE") != "true" and (SECRET_KEY == "replace-with-a-long-random-secret" or len(SECRET_KEY) < 32):
    raise Exception('JWT_SECRET is too weak for a deployed site. Make one with: python -c "import secrets; print(secrets.token_urlsafe(48))"')

# Create base class
Base = declarative_base()


# Users Table
# Purpose: Store each registered user's login details and preferred language.
class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    username = Column(String, unique=True)
    password_hash = Column(String)
    preferred_language = Column(String, default="English")


# Form Sessions Table (one row = one form a user is filling)
# Purpose: Store each form application, its owner or guest, URL and current status.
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
# Purpose: Store the suggested answer for each question and whether the user approved it.
class FormField(Base):
    __tablename__ = "form_fields"
    id = Column(Integer, primary_key=True)
    session_id = Column(Integer, ForeignKey("form_sessions.id"))
    question_label = Column(String)
    answer_type = Column(String, default="text")
    suggested_answer = Column(String)
    user_approved = Column(Boolean, default=False)


# Consent Records Table (every yes / no the user says)
# Purpose: Keep a record of the user's yes / no decisions for fields and submission.
class ConsentRecord(Base):
    __tablename__ = "consent_records"
    id = Column(Integer, primary_key=True)
    session_id = Column(Integer, ForeignKey("form_sessions.id"))
    field_id = Column(Integer)
    consent_type = Column(String)
    decision = Column(String)
    created_at = Column(String)


# Guardrail Log Table (every safety check result)
# Purpose: Record safety check actions and whether they passed or were rejected.
class GuardrailLog(Base):
    __tablename__ = "guardrail_log"
    id = Column(Integer, primary_key=True)
    session_id = Column(Integer)
    action = Column(String)
    result = Column(String)
    created_at = Column(String)


# Create database tables
# Purpose: Make sure the database tables above exist when the app starts.
Base.metadata.create_all(engine)


# ---------------- LOGIN ----------------

# Function 1: register_user
# Purpose   : Create a user account with a securely hashed password.
# Called by : Jyoshna's main.py, route POST /auth/register
# Gets      : username, password and preferred language from the website
def register_user(username, password, preferred_language):
    session = Session(engine)
    user_exists = session.query(User).filter_by(username=username).first()
    if user_exists is not None:
        session.close()
        return None
    new_user = User(username=username,password_hash=ph.hash(password),preferred_language=preferred_language)
    session.add(new_user)
    session.commit()
    user_id = new_user.id
    session.close()
    return user_id


# Function 2: verify_login
# Purpose   : Check a user's password and return a login token if it matches.
# Called by : Jyoshna's main.py, route POST /auth/login
# Gets      : username and password from the website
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


# Function 3: create_token
# Purpose   : Create a signed login token for a user, valid for the configured time.
# Called by : verify_login(), after the password is accepted
# Gets      : user_id = the id of the account that logged in
def create_token(user_id):
    payload = {
        "user_id": user_id,
        "exp": datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRY)
    }
    return jwt.encode(payload, key=SECRET_KEY, algorithm=ALGORITHM)


# Function 4: verify_token
# Purpose   : Check a login token and return its user id, or None if invalid or expired.
# Called by : Jyoshna's main.py, get_user_id()
# Gets      : token = the login token sent by the website
def verify_token(token):
    try:
        payload = jwt.decode(token, key=SECRET_KEY, algorithms=[ALGORITHM])
    except jwt.InvalidTokenError:
        return None
    return payload["user_id"]


# Function 5: hash_guest_token
# Purpose   : Hash a guest access token before saving it in the database.
# Called by : Jyoshna's main.py, when a guest starts a form
# Gets      : token = the guest access token
def hash_guest_token(token):
    return hashlib.sha256(token.encode()).hexdigest()


# ---------------- AADHAAR MASK ----------------
# If an answer has 12 or more digits, it may be a full Aadhaar -> keep only the last 4
# Function 6: mask_aadhaar
# Purpose   : Hide Aadhaar digits in a long answer, keeping only its last 4 digits.
# Called by : add_form_fields() and confirm_form_field(), before saving an answer
# Gets      : value = the answer text to check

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

# Function 7: create_form_session
# Purpose   : Save a new form application and return its id and starting status.
# Called by : Jyoshna's main.py, route POST /fill
# Gets      : user or guest details, form name and government form URL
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


# Function 8: get_form_session
# Purpose   : Find a form application and return the details needed to check access.
# Called by : Jyoshna's main.py, check_session()
# Gets      : session_id = the form application's id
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
# Function 9: get_user_sessions
# Purpose   : Return a user's form applications, newest first.
# Called by : Jyoshna's main.py, route GET /my-applications
# Gets      : user_id = the logged-in account's id
def get_user_sessions(user_id):
    session = Session(engine)
    form_sessions = session.query(FormSession).filter(FormSession.user_id == user_id).order_by(FormSession.id.desc()).all()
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


# Function 10: update_session_status
# Purpose   : Change the status of a form application.
# Called by : Jyoshna's main.py, when voice input or consent changes the status
# Gets      : session_id and the new status text
def update_session_status(session_id, status):
    session = Session(engine)
    form_session = session.get(FormSession, session_id)
    if form_session is not None:
        form_session.status = status
        session.commit()
    session.close()


# Guest details are deleted after the form is submitted
# Function 11: delete_guest_session
# Purpose   : Permanently remove a guest's form, answers and consent records.
# Called by : Jyoshna's main.py, after a guest submits the form
# Gets      : session_id = the guest form application's id
def delete_guest_session(session_id):
    session = Session(engine)
    session.query(FormField).filter(FormField.session_id == session_id).delete()
    session.query(ConsentRecord).filter(ConsentRecord.session_id == session_id).delete()
    session.query(FormSession).filter(FormSession.id == session_id).delete()
    session.commit()
    session.close()


# ---------------- FORM FIELDS ----------------

# Function 12: field_to_dict
# Purpose   : Convert a database form answer into the format returned to the website.
# Called by : add_form_fields(), get_session_fields() and confirm_form_field()
# Gets      : field = one form answer database record
def field_to_dict(field):
    return {
        "field_id": field.id,
        "question_label": field.question_label,
        "answer_type": field.answer_type,
        "suggested_answer": field.suggested_answer,
        "user_approved": field.user_approved
    }


# Function 13: add_form_fields
# Purpose   : Save suggested answers for a form, masking Aadhaar digits first.
# Called by : Jyoshna's main.py, routes POST /upload/{session_id} and /fields/{session_id}
# Gets      : session_id and a list of question labels, answer types and suggested answers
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


# Function 14: get_session_fields
# Purpose   : Return all saved answers for one form application.
# Called by : Jyoshna's main.py, routes GET /sessions/{session_id} and /confirm/{session_id}
# Gets      : session_id = the form application's id
def get_session_fields(session_id):
    session = Session(engine)
    fields = session.query(FormField).filter(FormField.session_id == session_id).all()
    response = []
    for field in fields:
        response.append(field_to_dict(field))
    session.close()
    return response


# Function 15: confirm_form_field
# Purpose   : Save the user's approval or correction for one suggested answer.
# Called by : Jyoshna's main.py, route POST /confirm/{session_id}
# Gets      : session and field ids, yes/no decision and optional corrected answer
def confirm_form_field(session_id, field_id, decision, corrected_answer):
    session = Session(engine)
    field = session.query(FormField).filter(FormField.id == field_id,FormField.session_id == session_id).first()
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

# Function 16: add_consent_record
# Purpose   : Save a record of the user's yes/no decision.
# Called by : Jyoshna's main.py, route POST /confirm/{session_id}
# Gets      : session id, optional field id, consent type and decision
def add_consent_record(session_id, field_id, consent_type, decision):
    session = Session(engine)
    record = ConsentRecord(session_id=session_id,field_id=field_id,consent_type=consent_type,decision=decision,created_at=str(datetime.now()))
    session.add(record)
    session.commit()
    session.close()


# Function 17: add_guardrail_log
# Purpose   : Save the result of a safety check in the guardrail log.
# Called by : Jyoshna's main.py, when checking a form website in POST /fill
# Gets      : session id, safety check action and result
def add_guardrail_log(session_id, action, result):
    session = Session(engine)
    log = GuardrailLog(session_id=session_id,action=action,result=result,created_at=str(datetime.now()))
    session.add(log)
    session.commit()
    session.close()
