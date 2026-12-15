# FILE: atria_voice/atria_voice.py  (Raju)
# What it does : Opens any website you give it in Chrome and adds the voice assistant panel (overlay.js).
#                The assistant finds the form boxes, asks each one aloud and fills them by voice.
#                It never presses submit, never ticks a checkbox, and skips passwords, card, OTP and Aadhaar boxes.
# Why two windows : Atria's page forbids the microphone (header Permissions-Policy: microphone=()).
#                So a small separate window on our own local address listens, and its text goes to the Atria page.
# Run          : python atria_voice/atria_voice.py https://some.site/form      (or run it and paste the link; close the window to stop)
#                add --gov-only to allow only .gov.in / .nic.in websites
# Needs        : Google Chrome installed, internet (Chrome's speech recognition), a microphone.

import argparse
import asyncio
import base64
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from links import check_url
import brain  # Monica's Nemotron model: understands what the person means
import edge_tts  # Hindi and Kannada voices: this PC has none, so they come from Microsoft's online voices
from playwright.async_api import async_playwright

OVERLAY = Path(__file__).with_name("overlay.js")
VOICES = {"hi": "hi-IN-SwaraNeural", "kn": "kn-IN-SapnaNeural", "en": "en-IN-NeerjaNeural"}

# The listener window. listenOnce() records one answer and gives back {text} or {error}.
LISTENER = """<!DOCTYPE html><meta charset="utf-8"><title>Microphone</title>
<body style="font:20px Segoe UI,Arial;text-align:center;padding:24px;background:#111;color:#fff">
<div id="s">Microphone window. Keep it open.</div>
<script>
// playB64 plays one spoken question (mp3) and returns when it has finished.
window.playB64 = b64 => new Promise(res => { const a = new Audio('data:audio/mpeg;base64,' + b64); a.onended = res; a.onerror = res; a.play().catch(res); });
window.listenOnce = (code, slow) => new Promise(res => {
  const R = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!R) return res({error: 'no-speech-api'});
  // continuous: a pause in the middle of an answer ("MS by research in ... digital transformation") must not end it.
  const r = new R(); r.lang = code || 'en-IN'; r.continuous = true; r.interimResults = true;
  let heard = '', error = null, last = 0, done = false; const started = Date.now();
  const finish = () => {
    if (done) return; done = true; clearInterval(timer); try { r.stop(); } catch (e) {}
    const text = heard.trim(); s.textContent = text ? 'Heard: ' + text : 'Microphone window. Keep it open.';
    res(text ? {text} : {error: error || 'no-speech'});
  };
  r.onresult = e => { heard = Array.from(e.results).map(x => x[0].transcript).join(' '); last = Date.now(); s.textContent = '🎤 ' + heard; };
  r.onerror = e => { error = e.error; if (e.error === 'not-allowed' || e.error === 'audio-capture' || e.error === 'network') finish(); };
  r.onend = finish;
  window.stopListen = finish; // the page can cancel this answer (they typed it, or changed the language)
  const timer = setInterval(() => { const now = Date.now(); if ((last && now - last > (slow ? 2500 : 1300)) || now - started > (slow ? 20000 : 12000)) finish(); }, 250); // 1.3 s of silence ends an answer; 2.5 s for numbers, said in groups
  s.textContent = '🎤 Listening... speak now';
  try { r.start(); } catch (e) { res({error: 'start-failed'}); }
});
</script>"""


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(LISTENER.encode())

    def log_message(self, *args):  # keep the terminal quiet
        pass


class VoiceAgent:
    """Two Chrome windows: the website (with overlay.js on it) and a small microphone window.
    open() can be called again to move the same windows to another website."""

    def __init__(self, headless=False, fake_mic=False):
        self.headless, self.fake_mic = headless, fake_mic
        self.lang = "en"
        self.playwright = self.mic_browser = self.browser = self.page = self.mic_page = None
        self.made = {}  # (lang, text) -> a task that makes the mp3, so every question is made once and shared
        self.gate = asyncio.Semaphore(4)  # at most 4 voices being made at once
        threading.Thread(target=self._serve_listener, daemon=True).start()

    def _serve_listener(self):
        self.listener = HTTPServer(("127.0.0.1", 0), Handler)  # port 0 = any free port
        self.listener.serve_forever()

    async def _make(self, text, lang):
        async with self.gate:
            mp3 = b""
            async for chunk in edge_tts.Communicate(text, VOICES[lang], rate="+25%").stream():
                if chunk["type"] == "audio":
                    mp3 += chunk["data"]
        return base64.b64encode(mp3).decode()

    def voice_for(self, text, lang):
        if (lang, text) not in self.made:
            self.made[(lang, text)] = asyncio.ensure_future(self._make(text, lang))
        return self.made[(lang, text)]

    async def _listen(self, code="en-IN", slow=False):  # overlay.js calls window.__listen(code); async so the two windows cannot block each other
        return await self.mic_page.evaluate("([c, s]) => listenOnce(c, s)", [code, bool(slow)])

    async def _stop_listen(self):  # overlay.js calls window.__stopListen() so an old listener cannot hear the next question
        try:
            await self.mic_page.evaluate("() => window.stopListen && window.stopListen()")
        except Exception:
            pass

    async def _speak(self, text, lang):  # overlay.js calls window.__speak(text, lang) for Hindi and Kannada
        await self.mic_page.evaluate("b64 => playB64(b64)", await self.voice_for(text, lang))  # plays in the microphone window, our own page

    async def _prefetch(self, texts, lang):  # start making the voices early
        for text in texts:
            self.voice_for(text, lang)

    async def _language(self):  # overlay.js asks which language to start in
        return self.lang

    async def _warm_up(self):  # make every fixed question in Hindi and Kannada now, while the user is still reading the page
        try:
            pairs = await self.page.evaluate("""() => { const o = [], V = window.__atriaVoice;
                for (const l of ['hi', 'kn']) { const T = V.TXT[l];
                  o.push([l, T.greet], [l, T.noHear], [l, T.noCatch], [l, T.noMatch], [l, T.spell], [l, T.done], [l, T.keep('India', 'Indian')]);
                  for (const st of V.STEPS) o.push([l, st.ask[l]]); } return o; }""")
            await asyncio.gather(*(self.voice_for(t, l) for l, t in pairs), return_exceptions=True)
        except Exception:
            pass  # the page moved on; the questions are then made when needed

    async def _start(self):
        await self.close()
        while not hasattr(self, "listener"):
            await asyncio.sleep(0.05)
        listener_url = "http://127.0.0.1:%d/" % self.listener.server_port
        self.playwright = await async_playwright().start()
        # channel="chrome" = the real Chrome. Playwright's own Chromium has no speech recognition.
        mic_args = ["--window-size=460,200", "--window-position=40,40", "--autoplay-policy=no-user-gesture-required"] + (["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"] if self.fake_mic else [])
        # Playwright starts Chrome with --mute-audio by default; turn that off so the spoken questions are heard.
        self.mic_browser = await self.playwright.chromium.launch(channel="chrome", headless=self.headless, args=mic_args, ignore_default_args=["--mute-audio"])
        mic_context = await self.mic_browser.new_context(permissions=["microphone"])
        self.mic_page = await mic_context.new_page()
        await self.mic_page.goto(listener_url)

        self.browser = await self.playwright.chromium.launch(channel="chrome", headless=self.headless, ignore_default_args=["--mute-audio"])
        context = await self.browser.new_context(**({} if self.headless else {"viewport": None}))
        await context.expose_function("__listen", self._listen)
        await context.expose_function("__speak", self._speak)
        await context.expose_function("__stopListen", self._stop_listen)
        await context.expose_function("__prefetch", self._prefetch)
        await context.expose_function("__initLang", self._language)
        if brain.available():  # no NVIDIA key = no brain: the overlay then keeps using its fixed questions
            await context.expose_function("__think", lambda payload: asyncio.to_thread(brain.think, payload))
        await context.add_init_script(path=str(OVERLAY))
        self.page = await context.new_page()

    async def open(self, url, lang="en"):
        """Open the website in the voice-assistant window (starting the windows the first time)."""
        self.lang = lang if lang in VOICES else "en"
        if self.page is None or self.page.is_closed() or not self.browser.is_connected():
            try:
                await self._start()
            except Exception as error:
                text = str(error)
                await self.close()
                if "Executable" in text or "chrome" in text.lower():
                    raise RuntimeError("Google Chrome is needed for the voice assistant. Install it from google.com/chrome, then try again.")
                raise RuntimeError("Could not start the voice assistant windows. (%s)" % (text.splitlines() or ["unknown error"])[0])
        for attempt in range(1, 3):  # one retry, in case of a short internet drop
            try:  # "domcontentloaded" = the form is there; waiting for every picture and tracker makes slow government sites time out
                await self.page.goto(url, timeout=30000, wait_until="domcontentloaded")
                break
            except Exception as error:
                if attempt == 2:
                    reason = str(error).splitlines()[0]
                    if any(x in reason for x in ("TIMED_OUT", "NAME_NOT_RESOLVED", "CONNECTION", "ERR_")):
                        raise RuntimeError("That website did not answer. Some government websites are slow or block automated browsers. Try again, or try another page of the same site.")
                    raise RuntimeError("Could not open %s. (%s)" % (url, reason))
                await asyncio.sleep(2)
        await self.page.bring_to_front()
        asyncio.ensure_future(self._warm_up())

    async def close(self):
        for thing in (self.browser, self.mic_browser):
            try:
                if thing:
                    await thing.close()
            except Exception:
                pass
        if self.playwright:
            try:
                await self.playwright.stop()
            except Exception:
                pass
        self.playwright = self.mic_browser = self.browser = self.page = self.mic_page = None


async def main():
    ask = argparse.ArgumentParser(description="Open any website and fill its form by voice (English, Hindi, Kannada).")
    ask.add_argument("url", nargs="?", help="the website link; asked for if left out")
    ask.add_argument("--gov-only", action="store_true", help="only allow .gov.in and .nic.in websites")
    ask.add_argument("--lang", choices=sorted(VOICES), default="en", help="language the assistant starts in")
    args = ask.parse_args()
    url = check_url(args.url or input("Paste the website link: "), args.gov_only)
    agent = VoiceAgent()
    try:
        await agent.open(url, args.lang)
    except RuntimeError as error:
        raise SystemExit(str(error))
    await agent.page.wait_for_event("close", timeout=0)  # stay open until the user closes the website window
    await agent.close()


if __name__ == "__main__":
    asyncio.run(main())
