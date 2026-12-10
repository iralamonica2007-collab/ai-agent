# FormMitra: Form Filling AI Agent (Team 4)

Helps people who find online forms hard (older people, rural users, anyone who does not read English well) fill them by
**speaking, in English, Hindi or Kannada**. The assistant asks each question aloud, writes the answer into the form, and the
person checks it and submits. It never submits for them, never ticks a box, and never touches passwords, card numbers, OTPs
or a full Aadhaar number.

## Two ways to use it
| | Guided flow | FormMitra website |
|---|---|---|
| What | Pick a form, enter details, review, submit. The backend fills a demo government form and returns a reference number | Paste **any website link**; the voice assistant opens it and fills the form by voice |
| Run | React site + backend + demo forms ([docs/RUN.md](docs/RUN.md)) | `python atria_voice/server.py`, then http://localhost:8765 |
| Needs | Python, Node | Python, Google Chrome, a microphone ([atria_voice/README.md](atria_voice/README.md)) |

## How the guided flow fits together
```
React site (frontend/, :5173)  ->  Backend API (main.py, :8000)  ->  Form filler (form_filler.py)  ->  Demo forms (sample_forms/, :8001)
                                        |-> agent/: Aadhaar photo reader, speech, chat agent
```

## Project structure
| Folder or files | What it is | Who |
|---|---|---|
| `main.py`, `functions.py` | Backend API (FastAPI, SQLite): form sessions, a yes for every answer, Aadhaar masking, safety log | Jyoshna |
| `agent/`, `tests/test_agent.py` | AI and voice: Aadhaar photo reader (NVIDIA), speech (ElevenLabs), chat agent (Google ADK) | Monica |
| `voice-extension/` | Chrome extension that fills government and Atria forms by voice ([README](voice-extension/README.md)) | Monica |
| `frontend/` | React and Vite website: language, form, details, review, receipt (English, Hindi, Kannada) | Thammiksha |
| `form_filler.py`, `sample_forms/`, `evals/`, `tests/` | Opens a form in a browser (Playwright) and types the approved answers; demo forms; tests and the 50-user evaluation | Raju |
| `atria_voice/` | The FormMitra website: landing page, sign up and sign in, profile, and the voice assistant for any website | Raju |
| `docs/RUN.md` | Step by step: how to start everything | all |

## Backend routes (port 8000)
| Route | What it does |
|---|---|
| `GET /health` | check the server is running |
| `POST /auth/register`, `/auth/login` | accounts (guests need no login) |
| `POST /fill` | start a form; only official `.gov.in` and `.nic.in` links (plus the local demo forms in demo mode) |
| `POST /upload/{id}` | read an Aadhaar photo; the photo is never saved |
| `POST /fields/{id}` | save the answers; a full Aadhaar number is masked first |
| `POST /confirm/{id}` | yes or no for each answer, then a final yes |
| `POST /submit/{id}` | fill the form and return its reference number (needs the final yes) |
| `POST /complete/{id}` | mark it done; a guest's details are deleted |
| `GET /sessions/{id}`, `GET /my-applications` | one form, or a user's list of forms |
| `POST /voice/{id}`, `POST /speak/{id}` | speech to text and text to speech (ElevenLabs) |
| `POST /agent/chat/{id}` | the chat agent asks for missing details |

## Set up once
```
pip install -r requirements.txt
cd frontend && npm install
```
Copy `.env.example` to `.env` and fill it in: `JWT_SECRET` (any long secret), `DEMO_MODE=true` for the local demo forms, and the
NVIDIA and ElevenLabs keys only if you use the photo reader and the server voice. **Never commit `.env`.** Use fake data only,
never a real person's Aadhaar. The FormMitra website has its own optional settings in `atria_voice/.env.example`.

## Tests
`python -m pytest` runs the backend, agent and form filler tests (25 pass). `python -m evals.run_evals` runs 50 fake users through
the whole flow (start the demo forms first).

## Safety rules the code follows
- A full Aadhaar number is masked before it is saved and is never typed into a form (only the last 4 digits).
- A person says yes to every answer; the assistant never presses submit.
- Passwords, OTP, card and captcha boxes are skipped and left to the person.
- Private and local web addresses are refused; "government websites only" can be switched on.

## Known limits
- Google sign-in on the FormMitra website needs a free Google Client ID, so the button stays hidden until it is set up.
- Phone-code sign-in shows the code on screen, because no SMS service is connected.
- Kannada and Hindi voices on the FormMitra website come from Microsoft's online voices, so they need internet.
- Some government websites are slow or block automated browsers; if one does not open, try another page of the site.
- The Aadhaar photo reader and the server voice need NVIDIA and ElevenLabs keys; without them the demo mode gives a sample result.
