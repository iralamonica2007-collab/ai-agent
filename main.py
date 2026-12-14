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
from form_filler import fill_form
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types
from agent.form_filling_agent.agent import root_agent


app = FastAPI()
# The React website runs on another port (5173), so the browser needs this to call our API
# Only our own frontend may call this API from a browser. Set ALLOWED_ORIGINS to the real frontend address(es), comma separated, when deploying.
ORIGINS = [o.strip() for o in os.getenv("ALLOWED_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",") if o.strip()]
app.add_middleware(CORSMiddleware, allow_origins=ORIGINS, allow_methods=["*"], allow_headers=["*"])
# Initialize Google ADK AI Agent

# Runs Monica's AI agent. A new chat is made on the first message of each form.
runner = Runner(agent=root_agent, app_name="form_filling_agent",
                session_service=InMemorySessionService(), auto_create_session=True)

FORM_FIELDS = {
    "pension": ["name", "dob", "aadhaar_last4", "address"],
    "ration": ["name", "aadhaar_last4", "address"],
    "scholarship": ["name", "dob", "father_name", "aadhaar_last4"],
}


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

# Model 8: Message sent to the AI Agent
class AgentMessageRequest(BaseModel):
    message: str
    language: str = "English"

# Function 1: get_user_id
# Purpose   : Read the user id from a login token. No token means this is a guest.
# Called by : Routes and check_session() below
# Gets      : token = the login token from the website, or None for a guest
def get_user_id(token):
    if token is None:
        return None
    user_id = functions.verify_token(token)
    if user_id is None:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    return user_id


# Function 2: check_session
# Purpose   : Make sure the form session exists and belongs to this user or guest.
# Called by : Routes that read or change a form session
# Gets      : session_id and login token or guest token from the website
def check_session(session_id, token, guest_token):
    form_session = functions.get_form_session(session_id)
    if form_session is None:
        raise HTTPException(status_code=404, detail="Form session not found")
    if form_session["user_id"] is not None:
        if get_user_id(token) != form_session["user_id"]:
            raise HTTPException(status_code=403, detail="You cannot access this session")
    elif guest_token is None or functions.hash_guest_token(guest_token) != form_session["guest_token_hash"]:
        raise HTTPException(status_code=403, detail="Invalid guest token")
    return form_session


# Function 3: is_government_url
# Purpose   : Allow official HTTPS .gov.in and .nic.in websites (plus local demo forms).
# Called by : start_form(), before a form session is created
# Gets      : url = the government form website address
def is_government_url(url):
    link = urlparse(url)
    host = (link.hostname or "").lower()
    # Demo forms (sample_forms) run on our own computer, allowed only in demo mode
    if os.getenv("DEMO_MODE") == "true" and host in ["127.0.0.1", "localhost"]:
        return True
    if link.scheme != "https":
        return False
    # Demo forms hosted online (for example on Vercel) are allowed only if their host is listed in DEMO_FORM_HOSTS (comma separated).
    if host in [h.strip().lower() for h in os.getenv("DEMO_FORM_HOSTS", "").split(",") if h.strip()]:
        return True
    return host == "gov.in" or host.endswith(".gov.in") or host == "nic.in" or host.endswith(".nic.in")


# Endpoint 1: GET /health
# Purpose: Check the server is running
# Called by : Website or monitoring tool to check the backend
@app.get("/health")
def health():
    return {"status": "ok"}


# Endpoint 2: POST /auth/register
# Purpose: Register a new user
# Gets: username, password and preferred language from the website
@app.post("/auth/register")
def register(data: RegisterRequest):
    if len(data.username.strip()) < 3:
        raise HTTPException(status_code=400, detail="Username must have at least 3 letters")
    if len(data.password) < 8:
        raise HTTPException(status_code=400, detail="Password must have at least 8 characters")
    user_id = functions.register_user(data.username.strip(), data.password, data.preferred_language)
    if user_id is None:
        raise HTTPException(status_code=409, detail="Username already exists")
    return {"message": "Registration successful", "user_id": user_id}


# Endpoint 3: POST /auth/login
# Purpose: Login and get a token
# Gets: username and password from the website
@app.post("/auth/login")
def login(data: LoginRequest):
    result = functions.verify_login(data.username.strip(), data.password)
    if not result:
        raise HTTPException(status_code=401, detail="Incorrect username or password")
    return {"message": "Login successful","access_token": result["access_token"],"user_id": result["user_id"]}


# Endpoint 4: POST /fill
# Purpose: Start filling a form (logged-in user or guest)
# Gets: form name and government form URL; login token if the user is signed in
@app.post("/fill")
def start_form(data: StartFormRequest, token: str = Header(None)):
    user_id = get_user_id(token)
    if not is_government_url(data.government_form_url):
        functions.add_guardrail_log(None, "government_url_check", "rejected")
        raise HTTPException(status_code=400, detail="Only official https .gov.in and .nic.in websites are allowed")

    # A guest has no login, so we give a secret guest token to open this form later
    guest_token = None
    guest_token_hash = None
    if user_id is None:
        guest_token = secrets.token_urlsafe(32)
        guest_token_hash = functions.hash_guest_token(guest_token)
    form_session = functions.create_form_session(user_id,guest_token_hash,data.form_name,data.government_form_url)
    functions.add_guardrail_log(form_session["id"], "government_url_check", "approved")
    response = {"message": "Form application started","session_id": form_session["id"],"status": form_session["status"]}
    if guest_token is not None:
        response["guest_token"] = guest_token
    return response


# Endpoint 5: POST /voice/{session_id}
# Purpose: Change the user's voice into text (ElevenLabs)
# Gets: audio recording and language from the website, plus session access token
@app.post("/voice/{session_id}")
def process_voice(session_id: int, audio: UploadFile = File(...), language: str = Form("kn"),
                  token: str = Header(None), guest_token: str = Header(None)):
    check_session(session_id, token, guest_token)
    if not (audio.content_type or "").startswith("audio/"):
        raise HTTPException(status_code=415, detail="Please upload an audio file")
    recording = audio.file.read(10 * 1024 * 1024 + 1)
    if len(recording) == 0 or len(recording) > 10 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="Audio must be between 1 byte and 10 MB")
    try:
        transcript = speech_to_text(recording, language)
    except Exception:
        raise HTTPException(status_code=502, detail="Voice to text failed. Please type your answer.")
    return {"session_id": session_id, "transcript": transcript}


# Endpoint 6: POST /upload/{session_id}
# Purpose: Read details from the Aadhaar photo (NVIDIA). The photo is never saved.
# Gets: JPG or PNG photo and session access token from the website
@app.post("/upload/{session_id}")
def upload_document(session_id: int, file: UploadFile = File(...),
                    token: str = Header(None), guest_token: str = Header(None)):
    form_session = check_session(session_id, token, guest_token)
    if file.content_type not in ["image/jpeg", "image/png"]:
        raise HTTPException(status_code=415, detail="Only JPG and PNG photos are allowed")
    photo = file.file.read(5 * 1024 * 1024 + 1)
    if len(photo) == 0 or len(photo) > 5 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="Photo must be between 1 byte and 5 MB")
    try:
        details = extract_details(photo, file.content_type)
    except NotConfigured:
        raise HTTPException(status_code=503, detail="Photo reading is not set up. Please type your details.")
    except Exception:
        raise HTTPException(status_code=502, detail="Could not read the photo. Please type your details.")

    fields = []
    for name in FORM_FIELDS.get(form_session["form_name"].strip().lower(), []):
        fields.append({"question_label": name, "answer_type": "text", "suggested_answer": details.get(name, "")})
    return {"session_id": session_id, "fields": fields}


# Endpoint 7: POST /fields/{session_id}
# Purpose: Save the answers the AI filled
# Gets: form fields and session access token from the website
@app.post("/fields/{session_id}")
def save_fields(session_id: int, data: AddFieldsRequest, token: str = Header(None), guest_token: str = Header(None)):
    check_session(session_id, token, guest_token)
    fields = []
    for field in data.fields:
        fields.append({"question_label": field.question_label, "answer_type": field.answer_type,
                       "suggested_answer": field.suggested_answer})
    return {"message": "Form fields saved", "fields": functions.add_form_fields(session_id, fields)}

# Endpoint 8: POST /confirm/{session_id}
# Purpose: User says yes / no to one field, or to the final submission
# Gets: consent decision, optional corrected answer, and session access token
@app.post("/confirm/{session_id}")
def confirm_answer(
    session_id: int,
    data: ConfirmRequest,
    token: str = Header(None),
    guest_token: str = Header(None)
):
    check_session(session_id, token, guest_token)
    if data.consent_type not in ["field", "final_submission"]:
        raise HTTPException(status_code=400, detail="consent_type must be field or final_submission")
    if data.decision not in ["yes", "no"]:
        raise HTTPException(status_code=400, detail="decision must be yes or no")
    if data.consent_type == "field":
        if data.field_id is None:
            raise HTTPException(status_code=400, detail="field_id is required")
        field = functions.confirm_form_field(session_id, data.field_id, data.decision, data.corrected_answer)
        if field is None:
            raise HTTPException(status_code=404, detail="Form field not found")

    # Final yes is allowed only after the user said yes to every field
    if data.consent_type == "final_submission" and data.decision == "yes":
        fields = functions.get_session_fields(session_id)
        if len(fields) == 0:
            raise HTTPException(status_code=409, detail="There are no form fields to submit")
        for field in fields:
            if not field["user_approved"]:
                raise HTTPException(status_code=409, detail="All form fields must be approved first")
    functions.add_consent_record(session_id, data.field_id, data.consent_type, data.decision)
    if data.consent_type == "final_submission" and data.decision == "yes":
        functions.update_session_status(session_id, "Ready for submission")
    elif data.consent_type == "final_submission":
        functions.update_session_status(session_id, "Not approved")
    return {
        "message": "Confirmation saved",
        "session_id": session_id,
        "consent_type": data.consent_type,
        "decision": data.decision
    }


# Endpoint 9: POST /complete/{session_id}
# Purpose: Call after the form is really submitted. Guest details are deleted.
# Gets: session access token after the user submits the form
@app.post("/complete/{session_id}")
def complete_submission(session_id: int, token: str = Header(None), guest_token: str = Header(None)):
    form_session = check_session(session_id, token, guest_token)
    if form_session["status"] != "Ready for submission":
        raise HTTPException(status_code=409, detail="The form must be approved first")
    if form_session["user_id"] is None:
        functions.delete_guest_session(session_id)
        return {"message": "Guest details deleted after submission"}
    functions.update_session_status(session_id, "Submitted")
    return {"message": "Application marked as submitted"}


# Endpoint 10: GET /sessions/{session_id}
# Purpose: See a form session and its answers
# Gets: session id and login or guest access token from the website
@app.get("/sessions/{session_id}")
def view_session(session_id: int, token: str = Header(None), guest_token: str = Header(None)):
    form_session = check_session(session_id, token, guest_token)
    return {
        "session_id": form_session["id"],
        "form_name": form_session["form_name"],
        "government_form_url": form_session["government_form_url"],
        "status": form_session["status"],
        "fields": functions.get_session_fields(session_id)  # Aadhaar is already masked in the database
    }


# Endpoint 11: POST /speak/{session_id}
# Purpose: Read an answer aloud in Kannada / Hindi (ElevenLabs), for users who cannot read
# Gets: text, language and session access token from the website
@app.post("/speak/{session_id}")
def speak(session_id: int, data: SpeakRequest, token: str = Header(None), guest_token: str = Header(None)):
    # Only someone filling this form can use it, so strangers cannot spend our ElevenLabs credits
    check_session(session_id, token, guest_token)
    if not data.text.strip() or len(data.text) > 500:
        raise HTTPException(status_code=400, detail="Text must be 1 to 500 letters")
    if data.language not in ["kn", "hi", "en"]:
        raise HTTPException(status_code=400, detail="language must be kn, hi or en")
    try:
        audio = text_to_speech(data.text, data.language)
    except Exception:
        raise HTTPException(status_code=502, detail="Could not read aloud right now")
    return Response(content=audio, media_type="audio/mpeg") # the website plays this mp3


# Endpoint 13: POST /submit/{session_id}
# Purpose: Fill and submit the form with answers the user approved.
# Gets: session id and login or guest access token from the website
@app.post("/submit/{session_id}")
def submit_form(session_id: int, token: str = Header(None), guest_token: str = Header(None)):
    form_session = check_session(session_id, token, guest_token)
    if form_session["status"] != "Ready for submission":
        raise HTTPException(status_code=409, detail="The form must be approved first")

    answers = {}
    for field in functions.get_session_fields(session_id):
        answers[field["question_label"]] = field["suggested_answer"]
    try:
        result = fill_form(form_session["government_form_url"], answers)
    except Exception:
        functions.add_guardrail_log(session_id, "form_fill", "failed")
        raise HTTPException(status_code=502, detail="Could not fill the form. Please try again.")

    functions.add_guardrail_log(session_id, "form_fill", "submitted")
    return {"session_id": session_id, "reference": result["reference"], "filled": result["filled"]}

# Endpoint 14: POST /agent/chat/{session_id}
# Purpose: Chat with Monica's AI agent. It asks the missing details one by one.
#          Gives back the agent's reply and the answers it saved, so the website can fill the boxes.
#          The user still checks every answer and says Yes before anything is submitted.

@app.post("/agent/chat/{session_id}")
def chat_with_agent(session_id: int, data: AgentMessageRequest, token: str = Header(None), guest_token: str = Header(None)):
    form_session = check_session(session_id, token, guest_token)
    if not data.message.strip():
        raise HTTPException(status_code=400, detail="Message is empty")

    form_name = form_session["form_name"].strip().lower()
    text = "The user is filling the " + form_name + " form. Reply in " + data.language + ". User says: " + data.message
    message = types.Content(role="user", parts=[types.Part(text=text)])

    reply = ""
    answers = {}
    try:
        for event in runner.run(user_id="user_" + str(session_id), session_id="form_" + str(session_id),
                                new_message=message, state_delta={"asked_fields": FORM_FIELDS.get(form_name, [])}):
            for key in event.actions.state_delta:
                if key.startswith("answer_"):
                    answers[key[7:]] = functions.mask_aadhaar(str(event.actions.state_delta[key]))
            if event.is_final_response() and event.content:
                for part in event.content.parts:
                    if part.text:
                        reply = reply + part.text
    except Exception:
        raise HTTPException(status_code=502, detail="AI Agent could not answer. Please type your details.")

    return {"session_id": session_id, "reply": reply, "answers": answers}


# Endpoint 15: GET /my-applications
# Purpose: A logged-in user sees all their forms and status (restored; the test and the website use it)
# Called by : Website "My forms" page
@app.get("/my-applications")
def my_applications(token: str = Header(None)):

    user_id = get_user_id(token)

    if user_id is None:
        raise HTTPException(status_code=401, detail="Please login to see your applications")

    return {"applications": functions.get_user_sessions(user_id)}
