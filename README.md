# Form Filling AI Agent (Team 4) — Monica's part: AI and voice

```
agent/
├── aadhaar_reader.py            reads the Aadhaar photo with NVIDIA Nemotron 3.5 Super VL (keeps only last 4 digits)
├── voice.py                     ElevenLabs: voice to text (Scribe) and reads answers aloud (text to speech), Kannada + Hindi
└── form_filling_agent/agent.py  Google ADK agent on NVIDIA Nemotron 3.5 Lightning: asks missing details, blocks unasked details
tests/test_agent.py              tests for this part
```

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
