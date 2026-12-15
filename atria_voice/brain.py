"""The assistant's brain: Monica's Nemotron model (NVIDIA NIM) decides what a spoken sentence means.

The overlay hears a sentence and asks think(); the answer says what to do: use it as the answer, skip, repeat,
go home, or just talk. No key, no network or a bad reply -> think() returns None and the old fixed rules take over.
The key stays on this computer (NVIDIA_API_KEY in atria_voice/.env or the root .env); the web page never sees it.
"""
import json
import os
import re
import urllib.request

URL = "https://integrate.api.nvidia.com/v1/chat/completions"
MODEL = os.environ.get("NVIDIA_CHAT_MODEL", "nvidia/nemotron-3.5-lightning-30b-a3b")  # the model Monica's agent uses
INTENTS = {"answer", "skip", "repeat", "home", "help", "chat"}
LANGS = {"en": "English", "hi": "Hindi", "kn": "Kannada"}

SYSTEM = """You are FormMitra, a kind voice assistant helping an older or rural person in India fill an online form. You hear one sentence at a time.
Reply with ONE JSON object and nothing else: {"intent": "...", "value": "...", "say": "..."}
intent:
- "answer": the person gave the answer to the field being asked. Put the clean value in "value".
- "skip": they want to leave this field (skip, next, I don't know, not now).
- "repeat": ONLY when they ask you to say the question again ("repeat", "once more", "I did not hear").
- "home": they want to go to the home page / start over.
- "help": they ask what to do or where to go. Put a short helpful reply in "say".
- "chat": anything else: small talk, a question about anything, how they feel, a joke, advice. Talk like a warm, patient friend. Answer properly in "say" (up to 3 short sentences), and only if it fits, end with a gentle nudge back to the form. You may talk about things unrelated to the form.
For a text field, "answer" is ONLY a name, number or email that they said. Anything asking something (in any language, including Hindi and Kannada: "who are you", "how is the weather") is "chat", not "answer"; reply to it properly.
A question, a request for help or small talk is NEVER an answer, even if it is about the field ("where do I start", "what is this").
Rules for "value":
- Text fields: only the value itself. For a first-name field "my name is Asha Rao" -> "Asha"; for a field that is just "Name" or "Full name" -> "Asha Rao" (keep the whole name). Email: "asha at the rate gmail dot com" -> "asha@gmail.com". Mobile: digits only.
- Choice fields: "value" must be EXACTLY one of the given options when one clearly fits (they may say a number, a part of the name or use other words). If two or more fit, or none, use intent "chat" and in "say" list the closest options.
If a choice field comes with no options list, never list or invent options: ask them to say it again.
Rules for "say": simple short words, at most two sentences for help (up to three for chat), in the person's language (English, Hindi or Kannada, as given). Never leave it empty for help/chat.
For health, money or legal worries, be kind and say they should ask a doctor, a bank or a trusted person. Never invent facts about the website, the college or the form. If you do not know, say so simply and ask the person to read the box on the screen or ask someone they trust.
Never ask for or accept a password, OTP, card number, Aadhaar number or CAPTCHA, and never say you submitted or ticked anything: you only fill boxes, the person submits."""


def available():
    return bool(os.environ.get("NVIDIA_API_KEY", "").strip())


def _post(body):
    req = urllib.request.Request(URL, json.dumps(body).encode(), {
        "Content-Type": "application/json", "Authorization": "Bearer " + os.environ["NVIDIA_API_KEY"].strip()})
    with urllib.request.urlopen(req, timeout=8) as r:
        return json.load(r)["choices"][0]["message"]["content"]


def _parse(text):
    m = re.search(r"\{.*\}", text or "", re.S)  # models sometimes wrap the JSON in words or code fences
    d = json.loads(m.group(0)) if m else {}
    if d.get("intent") not in INTENTS:
        return None
    d = {"intent": d["intent"], "value": str(d.get("value") or "").strip(), "say": str(d.get("say") or "").strip()}
    if d["intent"] == "answer" and not d["value"]:
        return None
    if d["intent"] in ("help", "chat") and not d["say"]:
        return None
    return d


def _fix(d, options):
    """The model sometimes labels 'the energy one' as skip but names the option. That is an answer only if the value really is one of the options;
    otherwise a stray value (an echo of the sentence) is dropped, so it can never be typed into a box."""
    if d and d["intent"] in ("skip", "repeat", "chat", "help", "home"):
        if d["value"] in options and d["intent"] != "help":
            d["intent"] = "answer"
        else:
            d["value"] = ""
            if d["intent"] in ("help", "chat") and not d["say"]:
                return None
    return d


def think(payload, post=_post):
    """payload: lang, site, field (label, kind, options), said, done (labels only, never values), left (labels)."""
    if not available() and post is _post:
        return None
    f = payload.get("field") or {}
    context = ("Language: %s. Website: %s. Field being asked: %s (%s)." % (LANGS.get(payload.get("lang"), "English"), str(payload.get("site", ""))[:80], f.get("label"), f.get("kind"))
               + (" Options: " + " | ".join(map(str, f["options"][:12])) + "." if f.get("options") else "")
               + " Already filled: %s. Still to ask: %s." % (", ".join(payload.get("done") or []) or "none", ", ".join(payload.get("left") or []) or "none")
               + '\nThe person said: "%s"' % str(payload.get("said", ""))[:300])
    try:
        body = ({"model": MODEL, "temperature": 0, "max_tokens": 300, "chat_template_kwargs": {"enable_thinking": False},  # thinking mode used all the tokens before answering; this is a quick lookup
                
                "messages": [{"role": "system", "content": SYSTEM}] + [m for said, reply in (payload.get("talk") or [])[-4:] for m in ({"role": "user", "content": str(said)[:300]}, {"role": "assistant", "content": json.dumps({"intent": "chat", "value": "", "say": str(reply)[:400]})})] + [{"role": "user", "content": context}]})
        for _ in range(2):  # the model sometimes answers in words instead of JSON: one more try
            d = _fix(_parse(post(body)), [str(o) for o in (f.get("options") or [])])
            if d:
                return d
        return None
    except Exception:  # offline, slow, bad key, bad JSON: the caller falls back to the fixed rules
        return None


if __name__ == "__main__":  # python brain.py  -> checks the reply handling with fake model answers (no key, no network)
    fake = lambda out: (lambda body: out)
    P = {"lang": "en", "site": "x.in", "field": {"label": "Specialization", "kind": "drop", "options": ["A", "B"]}, "said": "b please"}
    assert think(P, fake('```json\n{"intent":"answer","value":"B"}\n```'))["value"] == "B"
    assert think(P, fake('{"intent":"skip"}'))["intent"] == "skip"
    assert think(P, fake('{"intent":"skip","value":"B"}'))["intent"] == "answer"  # real model slip seen in testing: it named a real option
    T = dict(P, field={"label": "First name", "kind": "text"}, said="skip this")  # a text box has no options
    r = think(T, fake('{"intent":"skip","value":"skip this"}')); assert r["intent"] == "skip" and r["value"] == ""  # an echo is never an answer
    r = think(T, fake('{"intent":"chat","value":"Asha","say":"Hello"}')); assert r["intent"] == "chat" and r["value"] == ""
    assert think(P, fake('{"intent":"answer","value":""}')) is None  # an answer with nothing in it is not usable
    assert think(P, fake('{"intent":"chat"}')) is None  # talking with nothing to say is not usable
    assert think(P, fake('{"intent":"delete everything","say":"x"}')) is None
    assert think(P, fake("sorry, no json")) is None
    assert think(P, lambda b: 1 / 0) is None  # a crash in the call becomes "no brain", not an error
    seen = []; think(dict(P, done=["First name"]), lambda b: seen.append(b["messages"][1]["content"]) or '{"intent":"skip"}')
    assert "First name" in seen[0] and "Options: A | B" in seen[0]
    print("brain.py checks passed")
