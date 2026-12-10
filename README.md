<div align="center">

# FormMitra
### Form Filling AI Agent · ಫಾರ್ಮ್ ಮಿತ್ರ · फ़ॉर्म मित्र

**Fill government forms just by speaking, in English, Hindi or Kannada.**

![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-backend-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)
![SQLite](https://img.shields.io/badge/SQLite-database-003B57?logo=sqlite&logoColor=white)
![NVIDIA](https://img.shields.io/badge/NVIDIA-Nemotron-76B900?logo=nvidia&logoColor=white)
![ElevenLabs](https://img.shields.io/badge/ElevenLabs-voice-000000)
![Playwright](https://img.shields.io/badge/Playwright-automation-2EAD33?logo=playwright&logoColor=white)
![Tests](https://img.shields.io/badge/tests-25%20pytest-brightgreen)

*Team 4 · College project · December 2026*

</div>

---

## Table of contents
1. [Overview](#1-overview)
2. [Key features](#2-key-features)
3. [System architecture](#3-system-architecture)
4. [Tech stack](#4-tech-stack)
5. [Repository structure](#5-repository-structure)
6. [Module details](#6-module-details)
7. [API reference](#7-api-reference)
8. [Getting started](#8-getting-started)
9. [Testing and evaluation](#9-testing-and-evaluation)
10. [Safety, privacy and guardrails](#10-safety-privacy-and-guardrails)
11. [Team and contributions](#11-team-and-contributions)
12. [Development timeline](#12-development-timeline)

---

## 1. Overview

### The problem
Government services in India are moving online, but their forms are long, mostly in English, and full of fields that
are confusing for **elderly people, rural users and anyone not comfortable reading or typing**. Many people depend on
others to fill forms for them, which costs time and money and exposes personal data such as Aadhaar numbers.

### Our solution
**FormMitra** ("form friend") is an AI assistant that fills forms **by voice**. It reads each question aloud in the
person's own language, listens to the answer, writes it into the form and reads it back. It can read details directly
from an **Aadhaar card photo**, and an AI agent asks only for what is still missing. The person stays in control:
every answer needs their **yes**, sensitive fields are never touched, and a full Aadhaar number is never stored.

FormMitra can be used in two ways:
- **Guided web app:** a step-by-step React website backed by a FastAPI server, which fills and submits our demo
  government forms after the user approves every answer.
- **Any-website voice assistant:** paste the link of a real form (for example a `.gov.in` site or Atria University's
  application page) and the assistant fills that page by voice. The user presses Submit themselves.

---

## 2. Key features
| | Feature | What it does |
|---|---|---|
| 🗣️ | **Voice in 3 languages** | Speech-to-text and text-to-speech in English, Hindi and Kannada |
| 🪪 | **Aadhaar photo reader** | Reads name, date of birth, gender and address from a photo; the photo is never saved |
| 🤖 | **AI form agent** | Asks only the details the chosen form still needs, one at a time |
| 🧭 | **Guided web app** | Language → form → details → review → receipt with a real reference number |
| 🌐 | **Any-website assistant** | Fills real form pages by voice, even on sites that block the microphone |
| 🧩 | **Browser extension** | Adds a voice bar to government (`.gov.in` / `.nic.in`) form pages |
| 🔐 | **Accounts or guest** | Sign up / log in, or continue as a guest whose data is deleted after submission |
| 🛡️ | **Guardrails** | Fake-link blocking, Aadhaar masking, consent for every answer, full safety log |
| ✅ | **Tested and evaluated** | 25 automated tests and a 50-user end-to-end evaluation |

---

## 3. System architecture
```mermaid
flowchart LR
    U([👤 User]) -->|speaks / types / uploads Aadhaar| FE[React website<br/>frontend/]
    FE -->|REST API| BE[FastAPI backend<br/>main.py]
    BE --> DB[(SQLite<br/>functions.py)]
    BE --> V[ElevenLabs<br/>agent/voice.py]
    BE --> AR[NVIDIA Nemotron vision<br/>agent/aadhaar_reader.py]
    BE --> AG[ADK chat agent + guardrail<br/>agent/form_filling_agent]
    BE --> FF[Playwright form filler<br/>form_filler.py]
    FF --> SF[Demo government forms<br/>sample_forms/]

    U2([👤 User]) -->|pastes any form link| AV[FormMitra voice website<br/>atria_voice/]
    AV --> BR[Nemotron brain<br/>brain.py]
    AV --> RS[Real website<br/>gov.in / Atria]
```

**Guided flow, step by step**
1. The user selects a language and a form, then gives details by voice, by typing or by uploading an Aadhaar photo.
2. The backend converts speech to text (ElevenLabs) and reads the Aadhaar photo (NVIDIA Nemotron vision).
3. Answers are saved with full Aadhaar numbers masked; the user confirms each one, and every yes/no is recorded.
4. After the final yes, the form filler opens the form with Playwright, types the approved answers, submits the demo
   form and returns its reference number, which the website shows on the receipt.
5. For a guest, all form data is deleted once the form is complete.

---

## 4. Tech stack
| Layer | Technology |
|---|---|
| Frontend | React 19, Vite |
| Backend | Python 3.13, FastAPI, Uvicorn, Pydantic |
| Database | SQLite with SQLAlchemy |
| AI models | NVIDIA Nemotron via NVIDIA NIM: a vision model for Aadhaar, `nemotron-3.5-lightning` for the agent and voice brain |
| Agent framework | Google ADK with LiteLLM |
| Voice | ElevenLabs (`scribe_v2` speech-to-text, `eleven_v3` text-to-speech), Microsoft Edge TTS, browser Web Speech API |
| Automation | Playwright (Chromium / Google Chrome) |
| Security | Argon2 password hashing, JWT login tokens, hashed guest tokens, scrypt (voice website accounts) |
| Testing | pytest, custom 50-user evaluation |

---

## 5. Repository structure
```
ai-agent/
├── agent/                          # AI and voice ......................... Monica
│   ├── voice.py                    #   ElevenLabs speech-to-text / text-to-speech
│   ├── aadhaar_reader.py           #   Aadhaar photo reader (NVIDIA Nemotron vision)
│   └── form_filling_agent/
│       └── agent.py                #   Google ADK chat agent with tools and guardrail
├── voice-extension/                # Chrome/Edge voice extension ........... Monica
│   ├── manifest.json
│   └── voice.js
├── main.py                         # FastAPI backend, 14 endpoints ......... Jyoshna
├── functions.py                    # Database, login, masking, logs ........ Jyoshna
├── frontend/                       # React website ......................... Thammiksha
│   └── src/                        #   screens, translations, API client
├── form_filler.py                  # Playwright form filler ................ Raju
├── sample_forms/                   # 4 demo government forms with voice .... Raju
├── atria_voice/                    # FormMitra any-website voice site ...... Raju
├── tests/                          # pytest suites (agent, backend, filler)
├── evals/run_evals.py              # 50-user end-to-end evaluation ......... Raju
├── start_voice_assistant.bat       # One-click start for atria_voice
├── requirements.txt                # Python dependencies
└── .env.example                    # Key names to fill in (never commit .env)
```

---

## 6. Module details

### 6.1 AI and voice: `agent/` (Monica)
| File | Responsibility |
|---|---|
| `voice.py` | `speech_to_text()` turns a voice recording into text with ElevenLabs `scribe_v2`; `text_to_speech()` reads an answer aloud as MP3 with `eleven_v3`, for users who cannot read. Supports Kannada, Hindi and English. |
| `aadhaar_reader.py` | `extract_details()` sends an Aadhaar photo to an NVIDIA Nemotron vision model and returns name, date of birth, gender, address and only the **last 4** Aadhaar digits. Raises a clear error if no key is set. |
| `form_filling_agent/agent.py` | A Google ADK agent on Nemotron with two tools, `get_form_fields` (what the form needs) and `save_answer` (store one answer, report what is missing), plus the guardrail `check_before_tool`, which blocks details the form did not ask for and any full 12-digit Aadhaar number. |

### 6.2 Browser extension: `voice-extension/` (Monica)
A Manifest V3 extension that adds a **🎙 voice bar** to government form pages. It reads each question aloud, listens,
fills the box and reads the answer back; it waits on each box until it gets an answer, reads dropdown choices aloud,
and also reads back answers the user types. It never presses Submit and skips password, OTP, PIN, card and captcha boxes.

### 6.3 Backend and database: `main.py`, `functions.py` (Jyoshna)
- **`main.py`**: the FastAPI server with 14 endpoints (see [API reference](#7-api-reference)). It checks the login
  token or guest token on every request, only accepts official `https` `.gov.in` / `.nic.in` links (plus local demo
  forms in demo mode), and writes every safety decision to the guardrail log.
- **`functions.py`**: 17 functions over 5 SQLite tables:

| Table | Stores |
|---|---|
| `users` | Account, Argon2 password hash and preferred language |
| `form_sessions` | Each application: owner or guest, form, link and status |
| `form_fields` | Each suggested answer (Aadhaar masked) and whether the user approved it |
| `consent_records` | Every yes / no the user gave, for fields and for submission |
| `guardrail_logs` | Every safety check and whether it passed or was rejected |

Key functions include `register_user`, `verify_login`, `create_token` / `verify_token` (JWT), `hash_guest_token`,
`mask_aadhaar`, `create_form_session`, `add_form_fields`, `confirm_form_field`, `add_consent_record`,
`add_guardrail_log` and `delete_guest_session`.

### 6.4 Website: `frontend/` (Thammiksha)
A React 19 + Vite single-page app that walks the user through the guided flow:

| Screen | Purpose |
|---|---|
| `LanguageSelection.jsx` | Choose English, Hindi or Kannada |
| `FormSelection.jsx` | Choose the government form |
| `UserDetails.jsx` + `AadhaarUpload.jsx` | Enter details or fill them from an Aadhaar photo |
| `ReviewAnswers.jsx` | Check every answer before submitting |
| `Receipt.jsx` | Confirmation with the form's reference number |
| `translations.jsx` | All screen text in the 3 languages |
| `api.js` | Calls the backend (`startApplication`, `submitApplication`) |

### 6.5 Form filling, demo forms and voice website (Raju)
- **`form_filler.py`**: opens the form with Playwright, types each approved answer into the matching box, submits the
  demo form and returns its reference number. A last safety check refuses any answer that looks like a full Aadhaar.
- **`sample_forms/`**: four demo government forms (**Scholarship, Pension, Health Card, Ration Card**) clearly marked
  as demos, each with a built-in voice assistant that reads fields aloud when touched.
- **`atria_voice/`**: the FormMitra voice website (http://localhost:8765):

| File | Responsibility |
|---|---|
| `server.py` | Landing page, sign up / sign in, profile and "Open and start"; local-only, HttpOnly cookie sessions |
| `auth.py` | Accounts: email + password (scrypt hash), phone code, Google, guest; profile and history |
| `links.py` | Turns typed text into a safe link or a plain error message |
| `atria_voice.py` | Opens the site in Chrome and injects the assistant; a separate microphone window works around sites that block the mic (such as Atria) |
| `overlay.js` | The voice panel on the real page: asks, listens, fills boxes and dropdowns; never ticks consent or presses Submit |
| `brain.py` | Uses the Nemotron model to understand a spoken sentence (answer, skip, repeat, go home); falls back to fixed rules offline |

---

## 7. API reference
| # | Method | Endpoint | Purpose |
|---|---|---|---|
| 1 | GET | `/health` | Check the server is running |
| 2 | POST | `/auth/register` | Create an account |
| 3 | POST | `/auth/login` | Log in and get a token |
| 4 | POST | `/fill` | Start a form session (user or guest) after the link check |
| 5 | POST | `/voice/{session_id}` | Speech → text (ElevenLabs) |
| 6 | POST | `/upload/{session_id}` | Read an Aadhaar photo (NVIDIA); the photo is not stored |
| 7 | POST | `/fields/{session_id}` | Save the suggested answers |
| 8 | POST | `/confirm/{session_id}` | User says yes / no to a field or to the final submission |
| 9 | POST | `/complete/{session_id}` | Mark the form done; guest data is deleted |
| 10 | GET | `/sessions/{session_id}` | View a session and its answers |
| 11 | POST | `/speak/{session_id}` | Read an answer aloud (ElevenLabs) |
| 12 | POST | `/submit/{session_id}` | Fill and submit the form with the approved answers |
| 13 | POST | `/agent/chat/{session_id}` | Chat with the AI agent for missing details |
| 14 | GET | `/my-applications` | A logged-in user's applications and their status |

Interactive documentation is available at **http://127.0.0.1:8000/docs** while the backend is running.

---

## 8. Getting started

### Prerequisites
- Python 3.13, Node.js 18+, Google Chrome and a microphone
- An **NVIDIA API key** (build.nvidia.com) and an **ElevenLabs API key** (elevenlabs.io); the free plans are enough

### Installation
```bash
git clone https://github.com/iralamonica2007-collab/ai-agent.git
cd ai-agent
pip install -r requirements.txt
cd frontend && npm install && cd ..
```
Create `.env` from `.env.example`:
```
JWT_SECRET=any-long-random-text
NVIDIA_API_KEY=your-nvidia-key
ELEVENLABS_API_KEY=your-elevenlabs-key
DEMO_MODE=true
```

### Run option 1: Guided web app (3 terminals)
```bash
python -m http.server 8001 --directory sample_forms   # demo forms
python -m uvicorn main:app --port 8000                # backend
cd frontend && npm run dev                            # website
```
Open **http://localhost:5173**, choose a language and a form, fill the details, then **Confirm** and **Submit**.

### Run option 2: Any website by voice
```bash
python atria_voice/server.py      # or double-click start_voice_assistant.bat
```
Open **http://localhost:8765**, paste a form link, choose a language and press **Open and start**. Two Chrome windows
open: the form and a small **Microphone** window. Keep the microphone window open while speaking.
Needs `playwright` and `edge-tts` (both in `requirements.txt`) and Google Chrome.

### Run option 3: Browser extension
Open `chrome://extensions`, enable **Developer mode**, click **Load unpacked** and select the `voice-extension` folder.
A 🎙 button appears on `.gov.in` / `.nic.in` form pages.

---

## 9. Testing and evaluation

### Automated tests (25)
```bash
python -m pytest
```
| Suite | Tests | Covers |
|---|---|---|
| `tests/test_backend.py` | 12 | Register and login, bad tokens, government-only links, demo mode, guest token, Aadhaar masking, photo upload, voice, a yes for every field, guest deletion, read aloud, my applications |
| `tests/test_agent.py` | 7 | Demo Aadhaar reader, missing-key errors for reader and voice, empty text, full Aadhaar check, agent guardrail |
| `tests/test_form_filler.py` | 6 | Filling the pension, scholarship and ration forms, extra details not typed, masked Aadhaar to last 4, full Aadhaar blocked, missing answer not submitted |

### 50-user evaluation
```bash
python -m http.server 8001 --directory sample_forms    # first, in another terminal
python -m evals.run_evals
```
Fifty fake users go through the complete app (backend + form filler) and four results are reported:

| Metric | Goal |
|---|---|
| Field accuracy: answers typed into the form exactly right | 100% |
| Aadhaar leak rate: a full Aadhaar number seen anywhere | 0% |
| Forms submitted with a reference number | 50 / 50 |
| Guest data deleted after submission | 50 / 50 |

The evaluation uses no real keys and no internet, and every person in it is fake.

---

## 10. Safety, privacy and guardrails
- **Aadhaar protection.** Full Aadhaar numbers are masked before saving (`mask_aadhaar`), blocked by the agent
  guardrail, and refused by the form filler. Only the last 4 digits are ever kept. Aadhaar photos are not stored.
- **Consent for everything.** Every answer needs the user's yes, every yes/no is stored in `consent_records`, and the
  any-website assistant and extension never press Submit or tick consent boxes.
- **Sensitive fields skipped.** Passwords, OTP, PIN, card numbers and captcha are always left to the user.
- **Fake link protection.** The backend accepts only official `https` `.gov.in` / `.nic.in` links; every decision is
  written to `guardrail_logs`.
- **Secure accounts.** Argon2 and scrypt password hashes, signed JWT tokens, hashed guest tokens, HttpOnly cookies.
- **Guest privacy.** A guest's form, answers and consent records are permanently deleted after submission.
- **Secrets stay local.** API keys live only in `.env`, which is git-ignored. Only fake test data is used.

---

## 11. Team and contributions

| Member | GitHub | Role | Commits on `main`* |
|---|---|---|---|
| **Monica Irala** | `iralamonica2007-collab` | AI and Voice Engineer · Repository owner | 11 |
| **K Jyoshna** | `jyoshna17-lab` | Backend and Database Engineer | 9 |
| **Elluri Thammiksha** | `ThammikshaElluri` | Frontend Engineer | 2 |
| **Raju** | `nandakishoreraju16-lab` | Automation, Testing and Integration Engineer | 7 |

<sub>*Commits written by the member, not counting merge commits.</sub>

### Monica Irala: AI and Voice
- Set up the repository, `.gitignore` and project structure.
- Built **voice** with ElevenLabs: speech-to-text and text-to-speech in Kannada, Hindi and English (`agent/voice.py`).
- Built the **Aadhaar photo reader** on an NVIDIA Nemotron vision model, returning only the last 4 digits
  (`agent/aadhaar_reader.py`).
- Built the **AI chat agent** with Google ADK and Nemotron: form-field and save-answer tools plus a guardrail that blocks
  unrequested details and full Aadhaar numbers (`agent/form_filling_agent/agent.py`).
- Wrote the **agent tests** (`tests/test_agent.py`).
- Built the **FormMitra Voice browser extension** for government form pages (`voice-extension/`).
- Her Nemotron model also powers the "brain" of the any-website assistant (`atria_voice/brain.py`).

### K Jyoshna: Backend and Database
- Built the **FastAPI backend** with 14 endpoints for login, form sessions, voice, Aadhaar upload, answers, consent,
  submission, speech, agent chat and applications (`main.py`).
- Designed the **SQLite database** with 5 tables and 17 functions (`functions.py`).
- Implemented **security**: Argon2 password hashing, JWT tokens, hashed guest tokens and session ownership checks.
- Implemented **privacy and safety**: Aadhaar masking, the official-link check, consent records, the guardrail log and
  guest data deletion.
- Connected Monica's AI modules and the form filler to the API, and documented every function and endpoint.

### Elluri Thammiksha: Frontend
- Created the **React + Vite** web application and organised it into the `frontend/` folder.
- Built every screen of the guided flow: language, form selection, user details, Aadhaar upload, review and receipt.
- Built **multilingual support** for English, Hindi and Kannada (`translations.jsx`).

### Raju: Automation, Testing and Integration
- Built the **Playwright form filler** with a final Aadhaar safety check (`form_filler.py`).
- Built the four **demo government forms** with a built-in voice assistant (`sample_forms/`).
- Wrote the **backend and form filler tests** and the **50-user evaluation** (`tests/`, `evals/run_evals.py`).
- **Integrated** all branches, connected the React screens to the backend (real submit and reference number), restored
  the applications route so every test passes, and cleaned up the repository.
- Built the **FormMitra any-website voice assistant** with accounts, a Nemotron-powered brain and a microphone window
  that works on sites that block the mic (`atria_voice/`, `start_voice_assistant.bat`).

---

## 12. Development timeline
| Date | Milestone |
|---|---|
| 3 Dec 2026 | Repository set up; React app created; AI and voice module (Aadhaar reader, ElevenLabs, ADK agent); FastAPI backend and database |
| 4 Dec 2026 | Text-to-speech in Kannada and Hindi; backend APIs and security features; function documentation |
| 5 Dec 2026 | Backend functions and endpoints completed |
| 7 Dec 2026 | Form filler, demo forms, tests and evaluation; agent chat endpoint; branches merged into the backend |
| 10 Dec 2026 | React app moved to `frontend/`; integration merged into `main` (PR #1); voice extension (PR #2); repository cleanup (PR #3); Nemotron voice brain (PR #4) |

---

<div align="center">

**FormMitra: if you can speak, you can apply.**

</div>
