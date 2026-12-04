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