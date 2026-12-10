<div align="center">

# FormMitra
### Form Filling AI Agent · ಫಾರ್ಮ್ ಮಿತ್ರ · फ़ॉर्म मित्र

**Fill any government form just by speaking, in English, Hindi or Kannada.**

![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-backend-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)
![NVIDIA](https://img.shields.io/badge/NVIDIA-Nemotron-76B900?logo=nvidia&logoColor=white)
![ElevenLabs](https://img.shields.io/badge/ElevenLabs-voice-000000)
![Playwright](https://img.shields.io/badge/Playwright-automation-2EAD33?logo=playwright&logoColor=white)

*Team 4 · College project*

</div>

---

## Table of contents
- [The problem](#the-problem)
- [Our solution](#our-solution)
- [Key features](#key-features)
- [How it works](#how-it-works)
- [Tech stack](#tech-stack)
- [Project structure](#project-structure)
- [Getting started](#getting-started)
- [Testing and evaluation](#testing-and-evaluation)
- [Safety and privacy](#safety-and-privacy)
- [Team and contributions](#team-and-contributions)

---

## The problem
Government services in India are moving online, but their forms are long, mostly in English, and full of fields that are
confusing for **elderly people, rural users and anyone who is not comfortable reading or typing**. Many depend on
others to fill forms for them, which costs time and money and exposes personal data such as Aadhaar numbers.

## Our solution
**FormMitra** ("form friend") is an AI assistant that fills forms **by voice**. It reads each question aloud in the
person's language, listens to the answer, types it into the form and reads it back. It can also read the details
straight from an **Aadhaar card photo**. The person stays in control: they check every answer and press **Submit**
themselves. FormMitra never submits on its own.

## Key features
| | Feature | Description |
|---|---|---|
| 🗣️ | **Voice form filling** | Questions spoken aloud, answers heard, typed in and read back, in English, Hindi and Kannada |
| 🪪 | **Aadhaar photo reader** | Reads name, date of birth, gender and address from a photo of the card |
| 🤖 | **AI chat agent** | Asks only the details that are still missing, one at a time |
| 🧭 | **Guided web app** | Language → form → details → review → receipt, with a list of past applications |
| 🌐 | **Any-website assistant** | Paste a real form link (government sites, Atria University) and fill it by voice |
| 🛡️ | **Safety first** | Blocks fake links, masks Aadhaar, skips passwords/OTP/card/captcha, needs a "yes" for every answer |
| ✅ | **Tested** | Automated tests plus a 50-user evaluation of accuracy, privacy and completion |

## How it works
```mermaid
flowchart LR
    U[👤 User speaks] --> F[React website]
    F --> B[FastAPI backend]
    B --> V[ElevenLabs<br/>speech ↔ text]
    B --> A[NVIDIA Nemotron<br/>Aadhaar reader + chat agent]
    B --> D[(SQLite database)]
    B --> P[Playwright form filler]
    P --> G[Government form]
    G --> U2[👤 User checks and submits]
```

1. The user picks a language and a form, then answers by voice, by typing, or by uploading an Aadhaar photo.
2. The backend turns speech into text (**ElevenLabs**) and lets the AI agent (**NVIDIA Nemotron**) understand it.
3. Every answer is checked by safety rules and shown to the user for a **yes** before it is saved.
4. The form filler (**Playwright**) types the approved answers into the form. The user reviews and submits.

## Tech stack
| Layer | Technology |
|---|---|
| Frontend | React 19, Vite |
| Backend | Python, FastAPI, Uvicorn |
| Database | SQLite with SQLAlchemy |
| AI models | NVIDIA Nemotron via NVIDIA NIM (vision model for Aadhaar, `nemotron-3.5-lightning` for the agent), Google ADK + LiteLLM |
| Voice | ElevenLabs (`scribe_v2` speech-to-text, `eleven_v3` text-to-speech), Microsoft Edge TTS, browser Web Speech API |
| Automation | Playwright |
| Security | Argon2 password hashing, JWT login tokens, guest tokens |
| Testing | pytest, custom 50-user evaluation |

## Project structure
```
ai-agent/
├── agent/                    # AI and voice (Monica)
│   ├── voice.py              #   ElevenLabs speech-to-text / text-to-speech
│   ├── aadhaar_reader.py     #   Aadhaar photo reader (NVIDIA Nemotron vision)
│   └── form_filling_agent/   #   Chat agent with answer guardrail (Google ADK + Nemotron)
├── voice-extension/          # Chrome/Edge extension: voice bar on .gov.in / .nic.in forms (Monica)
├── main.py                   # FastAPI backend and endpoints (Jyoshna)
├── functions.py              # Database, login, Aadhaar masking, safety log (Jyoshna)
├── frontend/                 # React website (Thammiksha)
├── form_filler.py            # Types approved answers into a form with Playwright (Raju)
├── sample_forms/             # 4 demo government forms with built-in voice (Raju)
├── atria_voice/              # FormMitra any-website voice assistant, port 8765 (Raju)
├── tests/                    # Backend, agent and form filler tests
├── evals/                    # 50-user evaluation
├── requirements.txt
└── .env.example              # Names of the keys to fill in (never commit .env)
```

## Getting started

### Prerequisites
- Python 3.13, Node.js, Google Chrome and a microphone
- An **NVIDIA API key** (build.nvidia.com) and an **ElevenLabs API key** (elevenlabs.io). The free plans are enough.

### Installation
```bash
git clone https://github.com/iralamonica2007-collab/ai-agent.git
cd ai-agent
pip install -r requirements.txt
cd frontend && npm install && cd ..
```
Copy `.env.example` to `.env` and fill in:
```
JWT_SECRET=any-long-random-text
NVIDIA_API_KEY=your-nvidia-key
ELEVENLABS_API_KEY=your-elevenlabs-key
DEMO_MODE=true
```

### Option 1: Guided web app (3 terminals)
```bash
python -m http.server 8001 --directory sample_forms   # demo forms
python -m uvicorn main:app --port 8000                # backend
cd frontend && npm run dev                            # website
```
Open **http://localhost:5173**, choose a language and a form, fill the details, then **Confirm** and **Submit**.

### Option 2: Any website by voice
```bash
python atria_voice/server.py        # or double-click start_voice_assistant.bat
```
Open **http://localhost:8765**, paste a form link, choose a language and press **Open and start**.
Two Chrome windows open: the form and a small **Microphone** window. Keep the microphone window open while you speak.

### Option 3: Browser extension
Open `chrome://extensions`, turn on **Developer mode**, click **Load unpacked** and choose the `voice-extension` folder.
A 🎙 button appears on government (.gov.in / .nic.in) form pages.

## Testing and evaluation
```bash
python -m pytest              # backend, agent and form filler tests
python -m evals.run_evals     # 50-user evaluation (start the demo forms first)
```
The evaluation runs 50 fake users through the whole app and reports:

| Metric | Goal |
|---|---|
| Field accuracy (answers typed exactly right) | 100% |
| Aadhaar leak rate | 0% |
| Forms submitted with a reference number | 50 / 50 |
| Guest data deleted after submit | 50 / 50 |

## Safety and privacy
- **Aadhaar protection:** a full Aadhaar number is masked before it is saved and is never typed into a form; only the
  last 4 digits are kept.
- **User consent:** every answer needs the user's **yes**, and every yes/no is recorded. The assistant never presses Submit.
- **Sensitive fields skipped:** passwords, OTP, PIN, card numbers and captcha are always left to the user.
- **Fake link protection:** the backend accepts only official **https .gov.in / .nic.in** websites.
- **Guest privacy:** guest data is deleted as soon as the form is finished.
- **Secrets stay local:** API keys live in `.env`, which is never committed. Only fake test data is used.

## Team and contributions
| Member | Role | Contribution |
|---|---|---|
| **Monica Irala** | AI & Voice | ElevenLabs speech-to-text and text-to-speech; NVIDIA Nemotron Aadhaar photo reader; chat agent with answer guardrail (Google ADK); voice browser extension; agent tests |
| **K Jyoshna** | Backend & Database | FastAPI backend and all endpoints; SQLite database (users, sessions, answers, consent, safety log); Argon2 + JWT login; guest tokens; Aadhaar masking; link check |
| **Elluri Thammiksha** | Frontend | React website for the full guided flow (language, form, details, Aadhaar upload, review, receipt, my forms) in English, Hindi and Kannada, connected to the backend |
| **Nanda Kishore Raju** | Automation, Testing & Voice Website | Playwright form filler; 4 demo government forms with built-in voice; backend and form filler tests; 50-user evaluation; FormMitra any-website voice assistant (`atria_voice`) using the Nemotron model |

---

<div align="center">

**FormMitra: if you can speak, you can apply.**

</div>
