from datetime import datetime
from pathlib import Path

from sqlalchemy import (
    create_engine, Column, Integer, String, Boolean, DateTime, ForeignKey, Text
)
from sqlalchemy.orm import declarative_base, sessionmaker, relationship

# ---------------- DATABASE CONNECTION ----------------

DB_PATH = Path("ai_agent.db")
engine = create_engine(
    f"sqlite:///{DB_PATH}",
    connect_args={"check_same_thread": False}
)

SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()


# ---------------- DATABASE TABLES ----------------

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, nullable=False)
    password_hash = Column(String, nullable=False)
    preferred_language = Column(String, default="English")
    created_at = Column(DateTime, default=datetime.now)

    form_sessions = relationship("FormSession", back_populates="user")


class FormSession(Base):
    __tablename__ = "form_sessions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    guest_token_hash = Column(String, nullable=True)
    form_name = Column(String, nullable=False)
    government_form_url = Column(String, nullable=False)
    status = Column(String, default="Started")
    created_at = Column(DateTime, default=datetime.now)

    user = relationship("User", back_populates="form_sessions")
    fields = relationship("FormField", back_populates="form_session",
                          cascade="all, delete-orphan")
    consent_records = relationship("ConsentRecord", back_populates="form_session",
                                   cascade="all, delete-orphan")


class FormField(Base):
    __tablename__ = "form_fields"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("form_sessions.id"), nullable=False)
    question_label = Column(String, nullable=False)
    answer_type = Column(String, default="text")
    suggested_answer = Column(Text, nullable=True)
    user_approved = Column(Boolean, default=False)

    form_session = relationship("FormSession", back_populates="fields")
    consent_records = relationship("ConsentRecord", back_populates="form_field")


class ConsentRecord(Base):
    __tablename__ = "consent_records"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("form_sessions.id"), nullable=False)
    field_id = Column(Integer, ForeignKey("form_fields.id"), nullable=True)
    consent_type = Column(String, nullable=False)
    decision = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.now)

    form_session = relationship("FormSession", back_populates="consent_records")
    form_field = relationship("FormField", back_populates="consent_records")


# Create the four tables
Base.metadata.create_all(bind=engine)

