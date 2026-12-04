# Tests for Monica's part. Run:  python -m pytest

import pytest
from types import SimpleNamespace

from agent.aadhaar_reader import NotConfigured, SAMPLE, extract_details
from agent.form_filling_agent.agent import check_before_tool, get_form_fields, has_full_aadhaar
from agent.voice import speech_to_text, text_to_speech


def test_demo_mode_gives_fake_person(monkeypatch):
    monkeypatch.delenv("NVIDIA_API_KEY", raising=False)
    monkeypatch.setenv("DEMO_MODE", "true")
    assert extract_details(b"fake") == SAMPLE


def test_no_key_and_no_demo_raises_error(monkeypatch):
    monkeypatch.delenv("NVIDIA_API_KEY", raising=False)
    monkeypatch.setenv("DEMO_MODE", "false")
    with pytest.raises(NotConfigured):
        extract_details(b"fake")


def test_voice_without_keys(monkeypatch):
    monkeypatch.delenv("ELEVENLABS_API_KEY", raising=False)
    with pytest.raises(Exception):
        speech_to_text(b"fake", "kn")


# Fake reply, so we can test without a real key or internet
class FakeReply:
    def __init__(self, data):
        self.data = data

    def json(self):
        return self.data


def test_nvidia_reply_is_read_and_aadhaar_cut_to_4(monkeypatch):
    monkeypatch.setenv("NVIDIA_API_KEY", "test-key")
    sent = {}

    def fake_post(url, headers, json, timeout):
        sent["url"], sent["body"] = url, json
        reply = '```json\n{"name": "Ravi Kumar", "dob": "15/08/1955", "aadhaar_last4": "1234 5678 9012"}\n```'
        return FakeReply({"choices": [{"message": {"content": reply}}]})

    monkeypatch.setattr("agent.aadhaar_reader.requests.post", fake_post)
    details = extract_details(b"photo", "image/png")
    assert details["name"] == "Ravi Kumar"
    assert details["aadhaar_last4"] == "9012"  # full number never kept
    assert details["address"] == ""
    assert sent["body"]["model"] == "nvidia/nemotron-3.5-super-vl-120b-a12b"
    assert sent["body"]["messages"][0]["content"][1]["image_url"]["url"].startswith("data:image/png;base64,")


def test_elevenlabs_reply_is_read(monkeypatch):
    monkeypatch.setenv("ELEVENLABS_API_KEY", "test-key")
    sent = {}

    def fake_post(url, headers, data, files, timeout):
        sent["data"] = data
        return FakeReply({"text": "ನನ್ನ ಹೆಸರು ರವಿ"})

    monkeypatch.setattr("agent.voice.requests.post", fake_post)
    assert speech_to_text(b"audio", "kn") == "ನನ್ನ ಹೆಸರು ರವಿ"
    assert sent["data"] == {"model_id": "scribe_v2", "language_code": "kn"}


def test_text_to_speech_gives_audio(monkeypatch):
    monkeypatch.setenv("ELEVENLABS_API_KEY", "test-key")
    sent = {}

    def fake_post(url, headers, json, timeout):
        sent["url"], sent["body"] = url, json
        return SimpleNamespace(status_code=200, content=b"mp3-audio")

    monkeypatch.setattr("agent.voice.requests.post", fake_post)
    assert text_to_speech("ನಿಮ್ಮ ಹೆಸರು ರವಿ", "kn") == b"mp3-audio"
    assert sent["url"].startswith("https://api.elevenlabs.io/v1/text-to-speech/")
    assert sent["body"]["language_code"] == "kn"


def test_text_to_speech_errors(monkeypatch):
    monkeypatch.delenv("ELEVENLABS_API_KEY", raising=False)
    with pytest.raises(Exception):
        text_to_speech("hello", "hi")  # no key

    monkeypatch.setenv("ELEVENLABS_API_KEY", "test-key")
    with pytest.raises(Exception):
        text_to_speech("   ", "hi")  # empty text

    fail = SimpleNamespace(status_code=401, text="missing permission", content=b"")
    monkeypatch.setattr("agent.voice.requests.post", lambda url, headers, json, timeout: fail)
    with pytest.raises(Exception):
        text_to_speech("hello", "hi")  # ElevenLabs said no


def test_full_aadhaar_check():
    assert has_full_aadhaar("1234 5678 9012")
    assert has_full_aadhaar("1234-5678-9012")
    assert not has_full_aadhaar("9012")
    assert not has_full_aadhaar("9876543210")  # 10 digit phone is okay


def test_agent_guardrail():
    memory = SimpleNamespace(state={})
    get_form_fields("pension", memory)
    save = SimpleNamespace(name="save_answer")
    assert check_before_tool(save, {"field": "name", "value": "Ravi"}, memory) is None
    assert check_before_tool(save, {"field": "father_name", "value": "Shiva"}, memory)  # pension does not ask this
    assert check_before_tool(save, {"field": "aadhaar_last4", "value": "1234 5678 9012"}, memory)
