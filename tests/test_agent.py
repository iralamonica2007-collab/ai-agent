# FILE: tests/test_agent.py  (Monica)
# What it does : Checks that my functions work. No internet, no real keys needed.
# Where it starts:
#   Run  python -m pytest  -> pytest runs every function here whose name starts with test_
#   assert = "this must be true", otherwise the test fails.

import os

from agent.aadhaar_reader import SAMPLE, extract_details
from agent.form_filling_agent.agent import check_before_tool, get_form_fields, has_full_aadhaar
from agent.voice import speech_to_text, text_to_speech


# Test 1: test_demo_mode_gives_fake_person
# Purpose : No NVIDIA key + DEMO_MODE=true -> extract_details gives the fake SAMPLE person.
# Tests   : extract_details  (agent/aadhaar_reader.py)

def test_demo_mode_gives_fake_person():
    os.environ["NVIDIA_API_KEY"] = ""
    os.environ["DEMO_MODE"] = "true"

    details = extract_details(b"fake")

    assert details == SAMPLE


# Test 2: test_no_key_gives_error
# Purpose : No NVIDIA key + no demo mode -> extract_details gives an error.
#           At the end DEMO_MODE goes back to "true", because Raju's tests run after this one.
# Tests   : extract_details  (agent/aadhaar_reader.py)

def test_no_key_gives_error():
    os.environ["NVIDIA_API_KEY"] = ""
    os.environ["DEMO_MODE"] = "false"

    got_error = False
    try:
        extract_details(b"fake")
    except Exception:
        got_error = True

    os.environ["DEMO_MODE"] = "true"

    assert got_error == True


# Test 3: test_voice_without_key_gives_error
# Purpose : No ElevenLabs key -> speech_to_text gives an error.
# Tests   : speech_to_text  (agent/voice.py)

def test_voice_without_key_gives_error():
    os.environ["ELEVENLABS_API_KEY"] = ""

    got_error = False
    try:
        speech_to_text(b"fake", "kn")
    except Exception:
        got_error = True

    assert got_error == True


# Test 4: test_read_aloud_without_key_gives_error
# Purpose : No ElevenLabs key -> text_to_speech gives an error.
# Tests   : text_to_speech  (agent/voice.py)

def test_read_aloud_without_key_gives_error():
    os.environ["ELEVENLABS_API_KEY"] = ""

    got_error = False
    try:
        text_to_speech("hello", "hi")
    except Exception:
        got_error = True

    assert got_error == True


# Test 5: test_read_aloud_empty_text_gives_error
# Purpose : Empty text -> text_to_speech gives an error.
# Tests   : text_to_speech  (agent/voice.py)

def test_read_aloud_empty_text_gives_error():
    got_error = False
    try:
        text_to_speech("   ", "hi")
    except Exception:
        got_error = True

    assert got_error == True


# Test 6: test_full_aadhaar_check
# Purpose : 12 digit Aadhaar is caught (with spaces or dashes); 4 digits and a 10 digit phone are okay.
# Tests   : has_full_aadhaar  (agent/form_filling_agent/agent.py)

def test_full_aadhaar_check():
    assert has_full_aadhaar("1234 5678 9012") == True
    assert has_full_aadhaar("1234-5678-9012") == True
    assert has_full_aadhaar("9012") == False
    assert has_full_aadhaar("9876543210") == False


# FakeMemory and FakeTool
# Purpose : Pretend to be the agent's memory (.state) and a tool (.name) for Test 7.
#           The guardrail reads them with a dot, and a dictionary cannot do that.

class FakeMemory:
    state = {}


class FakeTool:
    name = "save_answer"


# Test 7: test_agent_guardrail
# Purpose : The guardrail allows details the form asks for, and blocks other details and full Aadhaar.
#           None = allowed, anything else = blocked.
# Tests   : get_form_fields, check_before_tool  (agent/form_filling_agent/agent.py)

def test_agent_guardrail():
    memory = FakeMemory()
    save = FakeTool()

    get_form_fields("pension", memory)

    result = check_before_tool(save, {"field": "name", "value": "Ravi"}, memory)
    assert result == None

    result = check_before_tool(save, {"field": "father_name", "value": "Shiva"}, memory)
    assert result != None

    result = check_before_tool(save, {"field": "aadhaar_last4", "value": "1234 5678 9012"}, memory)
    assert result != None
