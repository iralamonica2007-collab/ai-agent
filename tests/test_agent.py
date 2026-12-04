# Tests for Monica's part. Run:  python -m pytest
# We never call the real NVIDIA / ElevenLabs here: we use fake replies,
# so the tests run without internet, without keys, and cost nothing.
#
# monkeypatch = a pytest helper that changes something only during one test
#   setenv / delenv  -> set or remove a key from the environment (like .env)
#   setattr          -> replace a function (here: requests.post) with our fake one
# assert = "this must be true", otherwise the test fails
# pytest.raises = "this must give an error", otherwise the test fails

import pytest
from types import SimpleNamespace  # makes a quick fake object, e.g. SimpleNamespace(state={})

from agent.aadhaar_reader import NotConfigured, SAMPLE, extract_details
from agent.form_filling_agent.agent import check_before_tool, get_form_fields, has_full_aadhaar
from agent.voice import speech_to_text, text_to_speech


# Test 1: test_demo_mode_gives_fake_person
# Purpose: With no NVIDIA key and DEMO_MODE=true, the photo reader gives the fake sample person

def test_demo_mode_gives_fake_person(monkeypatch):
    monkeypatch.delenv("NVIDIA_API_KEY", raising=False)
    monkeypatch.setenv("DEMO_MODE", "true")
    assert extract_details(b"fake") == SAMPLE


# Test 2: test_no_key_and_no_demo_raises_error
# Purpose: With no NVIDIA key and no demo mode, we get NotConfigured (website then asks the user to type)

def test_no_key_and_no_demo_raises_error(monkeypatch):
    monkeypatch.delenv("NVIDIA_API_KEY", raising=False)
    monkeypatch.setenv("DEMO_MODE", "false")
    with pytest.raises(NotConfigured):
        extract_details(b"fake")


# Test 3: test_voice_without_keys
# Purpose: Voice to text gives an error when the ElevenLabs key is missing

def test_voice_without_keys(monkeypatch):
    monkeypatch.delenv("ELEVENLABS_API_KEY", raising=False)
    with pytest.raises(Exception):
        speech_to_text(b"fake", "kn")


# Fake reply, so we can test without a real key or internet.
# It acts like the reply of requests.post: it has a .json() that gives back our data.
class FakeReply:
    def __init__(self, data):
        self.data = data

    def json(self):
        return self.data


# Test 4: test_nvidia_reply_is_read_and_aadhaar_cut_to_4
# Purpose: NVIDIA's reply is read correctly, and even if it sends the full Aadhaar we keep only the last 4 digits

def test_nvidia_reply_is_read_and_aadhaar_cut_to_4(monkeypatch):
    monkeypatch.setenv("NVIDIA_API_KEY", "test-key")
    sent = {}  # we save what our code sent, to check it later

    # Fake NVIDIA: replies with JSON inside ``` marks and a FULL Aadhaar number (worst case)
    def fake_post(url, headers, json, timeout):
        sent["url"], sent["body"] = url, json
        reply = '```json\n{"name": "Ravi Kumar", "dob": "15/08/1955", "aadhaar_last4": "1234 5678 9012"}\n```'
        return FakeReply({"choices": [{"message": {"content": reply}}]})

    monkeypatch.setattr("agent.aadhaar_reader.requests.post", fake_post)
    details = extract_details(b"photo", "image/png")
    assert details["name"] == "Ravi Kumar"
    assert details["aadhaar_last4"] == "9012"  # full number never kept
    assert details["address"] == ""            # missing detail becomes empty, not an error
    assert sent["body"]["model"] == "nvidia/nemotron-3.5-super-vl-120b-a12b"  # right model
    assert sent["body"]["messages"][0]["content"][1]["image_url"]["url"].startswith("data:image/png;base64,")  # photo sent as base64


# Test 5: test_elevenlabs_reply_is_read
# Purpose: Voice to text reads ElevenLabs' reply and sends the right model and language

def test_elevenlabs_reply_is_read(monkeypatch):
    monkeypatch.setenv("ELEVENLABS_API_KEY", "test-key")
    sent = {}

    # Fake ElevenLabs: replies with Kannada text
    def fake_post(url, headers, data, files, timeout):
        sent["data"] = data
        return FakeReply({"text": "ನನ್ನ ಹೆಸರು ರವಿ"})

    monkeypatch.setattr("agent.voice.requests.post", fake_post)
    assert speech_to_text(b"audio", "kn") == "ನನ್ನ ಹೆಸರು ರವಿ"
    assert sent["data"] == {"model_id": "scribe_v2", "language_code": "kn"}


# Test 6: test_text_to_speech_gives_audio
# Purpose: Read-aloud gives back the mp3 audio and sends the right link and language

def test_text_to_speech_gives_audio(monkeypatch):
    monkeypatch.setenv("ELEVENLABS_API_KEY", "test-key")
    sent = {}

    # Fake ElevenLabs: status 200 (OK) and some fake mp3 bytes
    def fake_post(url, headers, json, timeout):
        sent["url"], sent["body"] = url, json
        return SimpleNamespace(status_code=200, content=b"mp3-audio")

    monkeypatch.setattr("agent.voice.requests.post", fake_post)
    assert text_to_speech("ನಿಮ್ಮ ಹೆಸರು ರವಿ", "kn") == b"mp3-audio"
    assert sent["url"].startswith("https://api.elevenlabs.io/v1/text-to-speech/")
    assert sent["body"]["language_code"] == "kn"


# Test 7: test_text_to_speech_errors
# Purpose: Read-aloud gives an error for: no key, empty text, and when ElevenLabs refuses

def test_text_to_speech_errors(monkeypatch):
    monkeypatch.delenv("ELEVENLABS_API_KEY", raising=False)
    with pytest.raises(Exception):
        text_to_speech("hello", "hi")  # no key

    monkeypatch.setenv("ELEVENLABS_API_KEY", "test-key")
    with pytest.raises(Exception):
        text_to_speech("   ", "hi")  # empty text

    # Fake ElevenLabs that says 401 (not allowed)
    fail = SimpleNamespace(status_code=401, text="missing permission", content=b"")
    monkeypatch.setattr("agent.voice.requests.post", lambda url, headers, json, timeout: fail)
    with pytest.raises(Exception):
        text_to_speech("hello", "hi")  # ElevenLabs said no


# Test 8: test_full_aadhaar_check
# Purpose: A 12 digit Aadhaar is caught (with spaces or dashes), but 4 digits and a 10 digit phone are okay

def test_full_aadhaar_check():
    assert has_full_aadhaar("1234 5678 9012")
    assert has_full_aadhaar("1234-5678-9012")
    assert not has_full_aadhaar("9012")
    assert not has_full_aadhaar("9876543210")  # 10 digit phone is okay


# Test 9: test_agent_guardrail
# Purpose: The agent's guardrail allows asked details, and blocks unasked details and full Aadhaar numbers

def test_agent_guardrail():
    memory = SimpleNamespace(state={})          # fake tool_context (the agent's chat memory)
    get_form_fields("pension", memory)          # user chose the pension form
    save = SimpleNamespace(name="save_answer")  # fake tool, only its name is checked
    assert check_before_tool(save, {"field": "name", "value": "Ravi"}, memory) is None       # None = allowed
    assert check_before_tool(save, {"field": "father_name", "value": "Shiva"}, memory)       # blocked: pension does not ask this
    assert check_before_tool(save, {"field": "aadhaar_last4", "value": "1234 5678 9012"}, memory)  # blocked: full Aadhaar
