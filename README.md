# FormMitra: Form Filling AI Agent (Team 4)

Helps people who find online forms hard (older people, rural users, anyone who does not read English well) fill them by
speaking, in **English, Hindi or Kannada**. The assistant asks each question aloud, writes the answer into the form, and the
person checks it and submits. It never submits for them, never ticks a box, and never touches passwords, card numbers, OTPs
or a full Aadhaar number.

## The parts
| Folder or files | What it is | Who |
|---|---|---|
| `main.py`, `functions.py` | Backend API (FastAPI and SQLite): form sessions, a yes for every answer, Aadhaar masking, safety log | Jyoshna |
| `agent/`, `voice-extension/`, `tests/test_agent.py` | AI and voice: Aadhaar photo reader, speech, chat agent, Chrome extension | Monica |
| `frontend/` | React website for the guided flow (language, form, details, review, receipt) | Thammiksha |
| `form_filler.py`, `sample_forms/`, `evals/`, `tests/` | Form filler (opens a form and types the approved answers), demo forms, tests and evaluation | Raju |
| `atria_voice/` | The FormMitra website: paste any website link and the voice assistant fills its form. Sign up, sign in, profile | Raju |

## Two ways to use it
1. **Guided flow** (React site, backend and demo forms). Run these in 3 terminals:
   - Demo forms: `python -m http.server 8001 --directory sample_forms`
   - Backend (port 8000), from the project folder: `python -m uvicorn main:app --port 8000`
   - Website (port 5173), from the `frontend` folder: `npm run dev`

   Open http://localhost:5173, choose a language and a form, enter the details, then Confirm and Submit.
2. **Any website by voice** (the FormMitra site): `python atria_voice/server.py`, then open http://localhost:8765.
   Needs Google Chrome and a microphone. Paste a website link, pick a language and press Open and start. Two Chrome
   windows open: the website and a small Microphone window (keep it open; it does the listening).

## Set up once
```
pip install -r requirements.txt
cd frontend && npm install
```
Copy `.env.example` to `.env` and fill it in (`JWT_SECRET`, and the NVIDIA and ElevenLabs keys if you use the photo reader and
the server voice). **Never commit `.env`.** Use fake data only. Never a real person's Aadhaar.

## Tests
`python -m pytest` runs the backend, agent and form filler tests.

## Safety rules the code follows
- A full Aadhaar number is masked before it is saved and is never typed into a form (only the last 4 digits).
- Only the person says yes to each answer; the assistant never presses submit.
- Passwords, OTP, card and captcha boxes are skipped and left to the person.
