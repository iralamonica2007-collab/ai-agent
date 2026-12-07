# Form Filling AI Agent (Team 4) — Monica's part: AI and voice

```
agent/
├── aadhaar_reader.py            reads the Aadhaar photo with NVIDIA AI (keeps only last 4 digits)
├── voice.py                     ElevenLabs: voice -> text, and text -> voice (Kannada, Hindi, English)
└── form_filling_agent/agent.py  Google ADK chat agent: asks missing details, blocks unasked details
tests/test_agent.py              tests for this part
```

## How my part is connected to the team

```
Thammiksha's website  ->  Jyoshna's backend (main.py)  ->  MY functions  ->  NVIDIA / ElevenLabs
```

| User does this on the website | Website calls (Jyoshna) | Jyoshna's main.py calls (Monica) | File |
|---|---|---|---|
| Uploads Aadhaar photo | `POST /upload/{id}` | `extract_details(photo)` | `agent/aadhaar_reader.py` |
| Presses 🎤 and speaks | `POST /voice/{id}` | `speech_to_text(audio, language)` | `agent/voice.py` |
| Presses 🔊 Read aloud | `POST /speak/{id}` | `text_to_speech(text, language)` | `agent/voice.py` |

Jyoshna's `main.py` imports them like this:

```python
from agent.voice import speech_to_text, text_to_speech
from agent.aadhaar_reader import extract_details, NotConfigured
```

The chat agent (`agent.py`) is started on its own with `adk web agent`. ADK looks for `root_agent`.

## Starting points

| Command | What starts first |
|---|---|
| `python -m pytest` | pytest runs every `test_` function in `tests/test_agent.py` |
| `adk web agent` | ADK loads `root_agent` in `agent/form_filling_agent/agent.py` |
| Jyoshna's backend running | `extract_details`, `speech_to_text`, `text_to_speech` run when the website calls her routes |

## Setup (one time)

```powershell
cd $HOME\Downloads\ai-agent
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Make a file named `.env` in the project folder with these lines, and paste your keys after `=`:

```
NVIDIA_API_KEY=
ELEVENLABS_API_KEY=
DEMO_MODE=true
```

**Never commit `.env`.** With `DEMO_MODE=true` and no NVIDIA key, the photo reader gives a fake sample person.

## Run

```powershell
python -m pytest        # tests
adk web agent           # chat with the agent (needs NVIDIA_API_KEY)
```

Use only fake data. Never a real person's Aadhaar.
