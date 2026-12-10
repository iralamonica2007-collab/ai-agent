# FormMitra: Form Filling AI Agent (Team 4)

FormMitra helps people who find online forms hard (older people, rural users, anyone who does not read English well)
fill them **by speaking, in English, Hindi or Kannada**. It asks each question aloud, listens, writes the answer into
the form and reads it back. The person checks every answer and presses Submit themselves.

## What we built
- **Voice form filling** in 3 languages: questions are spoken aloud, answers are heard, typed in and read back.
- **Aadhaar photo reader**: the person uploads a photo of their Aadhaar card and the details are read from it.
- **AI chat agent** that asks only the details still missing, one by one.
- **Guided web app**: choose a language and a form, fill the details, review every answer, get a receipt.
- **Any-website voice assistant**: paste a form link (government sites, Atria University) and it fills that form by voice.
- **Safety built in**: fake links are blocked, a full Aadhaar number is never saved or typed, passwords, OTP, card and
  captcha boxes are never touched, and nothing is submitted without the person's yes.
- **Tests and an evaluation** with 50 fake users to prove it works.

## Who did what

### Monica: AI and voice (`agent/`, `voice-extension/`, `tests/test_agent.py`)
- `agent/voice.py`: speech to text and text to speech with **ElevenLabs** (Kannada, Hindi, English).
- `agent/aadhaar_reader.py`: reads name, date of birth, gender and address from an Aadhaar photo with
  **NVIDIA Nemotron** (vision model). Only the last 4 Aadhaar digits are kept.
- `agent/form_filling_agent/agent.py`: the chat agent (Google ADK + NVIDIA Nemotron) that asks the missing details
  one by one, with a guardrail that checks every answer before it is saved.
- `voice-extension/`: a Chrome/Edge extension that adds a voice bar to government (.gov.in / .nic.in) form pages.
  Install: `chrome://extensions` > Developer mode > Load unpacked > choose the `voice-extension` folder.
- `tests/test_agent.py`: tests for the agent and voice code.

### Jyoshna: backend and database (`main.py`, `functions.py`)
- **FastAPI** backend with the app's endpoints: sign up and log in, start a form, voice, Aadhaar upload, save answers,
  confirm, submit, speak, chat with the agent, and "my applications".
- **SQLite database** (SQLAlchemy) for users, form sessions, answers, every yes/no consent and a safety log.
- Secure login (argon2 hashed passwords, JWT login tokens), guest access with a secret guest token, Aadhaar masking,
  and a link check that only accepts official https .gov.in / .nic.in websites.

### Thammiksha: website (`frontend/`)
- **React** web app for the guided flow: language choice, form choice, details, Aadhaar upload, review answers,
  receipt and "my forms".
- Every screen in English, Hindi and Kannada (`translations.jsx`), connected to the backend (`api.js`).

### Raju: form filling, demo forms, testing and the voice website
- `form_filler.py`: opens the form in a browser (Playwright) and types the approved answers.
- `sample_forms/`: 4 demo government forms (scholarship, pension, health card, ration card) with built-in voice.
- `tests/test_backend.py`, `tests/test_form_filler.py` and `evals/run_evals.py` (50 fake users: field accuracy,
  Aadhaar leak rate, forms submitted, guest data deleted).
- `atria_voice/`: the FormMitra website at http://localhost:8765. Paste any form link and the voice assistant fills it,
  with sign up, sign in and profile. It uses Monica's Nemotron model (`brain.py`) to understand what the person says,
  and works even on sites that block the microphone (like Atria) by listening from a separate small window.

## How to run

### Set up once
```
pip install -r requirements.txt
cd frontend && npm install
```
Copy `.env.example` to `.env` and fill in `JWT_SECRET`, `NVIDIA_API_KEY`, `ELEVENLABS_API_KEY` and `DEMO_MODE=true`.
**Never commit `.env`.** Use fake data only, never a real person's Aadhaar.

### 1. Guided flow (3 terminals)
- Demo forms: `python -m http.server 8001 --directory sample_forms`
- Backend (port 8000), from the project folder: `python -m uvicorn main:app --port 8000`
- Website (port 5173), from the `frontend` folder: `npm run dev`

Open http://localhost:5173, choose a language and a form, enter the details, then Confirm and Submit.

### 2. Any website by voice
`python atria_voice/server.py` (or double-click `start_voice_assistant.bat`), then open http://localhost:8765.
Needs Google Chrome and a microphone. Paste a website link, pick a language and press **Open and start**. Two Chrome
windows open: the website and a small Microphone window (keep it open; it does the listening).

### Tests
`python -m pytest` runs the backend, agent and form filler tests.
For the 50-user evaluation, start the demo forms first, then run `python -m evals.run_evals`.

## Safety rules the code follows
- A full Aadhaar number is masked before it is saved and is never typed into a form (only the last 4 digits).
- Only the person says yes to each answer; the assistant never presses Submit.
- Passwords, OTP, card and captcha boxes are skipped and left to the person.
- Only official https .gov.in / .nic.in links are accepted by the backend; fake links are rejected.
