# FILE: atria_voice/live_server.py  (Raju)
# What it does : Voice filling from our website, with nothing to install for the person.
#                The person talks on our website (their own phone's microphone and speaker). This server opens the form in
#                its own Chrome, runs the same assistant (overlay.js) on it and fills it. The person sees a live picture of
#                the form, and ticks the consent box and presses submit themselves, from our page.
# Run          : python atria_voice/live_server.py --tunnel        (free public https address through localhost.run)
#                python atria_voice/live_server.py                 (this computer only, for testing)
# Safe by design: only people signed in on our website (one-use tickets), at most 2 at a time, idle sessions close after
#                10 minutes, private and internal addresses can never be reached, and nothing is ticked or submitted
#                unless the person taps for it.

import argparse
import asyncio
import base64
import ipaddress
import json
import os
import re
import secrets
import socket
import subprocess
import threading
import time
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import server  # noqa: F401  (loads atria_voice/.env: the NVIDIA key, LIVE_REGISTER_SECRET)
import brain
import edge_tts
from links import check_url
from playwright.async_api import async_playwright

HERE = Path(__file__).parent
OVERLAY = HERE / "overlay.js"
SITE = os.environ.get("FORMMITRA_SITE", "https://ai-agent-xi-three.vercel.app").rstrip("/")
ORIGINS = {SITE, "http://localhost:8765", "http://127.0.0.1:8765"} | {o.strip() for o in os.environ.get("LIVE_ORIGINS", "").split(",") if o.strip()}
MAX_SESSIONS = int(os.environ.get("LIVE_MAX_SESSIONS", "2"))
IDLE_SECONDS = 600
VOICES = {"hi": "hi-IN-SwaraNeural", "kn": "kn-IN-SapnaNeural", "en": "en-IN-NeerjaNeural"}


class Busy(Exception):
    pass


class Refused(Exception):
    pass


_private = {}


def is_private(host):
    """True if a name points at this computer, the home network or a cloud's internal address (169.254.x.x)."""
    host = (host or "").lower().strip("[]")
    if host in _private:
        return _private[host]
    try:
        addresses = {a[4][0].split("%")[0] for a in socket.getaddrinfo(host, None)}
        bad = any(not ipaddress.ip_address(a).is_global for a in addresses)
    except (socket.gaierror, ValueError, UnicodeError):
        bad = False  # the name does not resolve: the page load fails by itself, nothing private is reached
    _private[host] = bad
    return bad


async def make_voice(text, lang):
    mp3 = b""
    async for chunk in edge_tts.Communicate(text, VOICES[lang], rate="+10%").stream():
        if chunk["type"] == "audio":
            mp3 += chunk["data"]
    return base64.b64encode(mp3).decode()


class Session:
    """One person, one private browser. Their phone speaks and listens; this side waits for it."""

    def __init__(self, sid, user, lang):
        self.sid, self.user, self.lang = sid, user, lang
        self.events, self.waiting, self.next_id = [], {}, 0
        self.seen = time.time()
        self.ctx = self.page = None

    def push(self, event):
        event["id"] = self.next_id
        self.next_id += 1
        self.events.append(event)
        return event["id"]

    async def wait(self, event, seconds):
        future = asyncio.get_running_loop().create_future()
        i = self.push(event)
        self.waiting[i] = future
        try:
            return await asyncio.wait_for(future, seconds)
        except asyncio.TimeoutError:
            return None
        finally:
            self.waiting.pop(i, None)

    async def speak(self, text, lang):  # overlay.js calls window.__speak(text, lang): the phone says it
        audio = None
        if lang in ("hi", "kn"):
            try:
                audio = await make_voice(text, lang)
            except Exception:
                audio = None  # no voice made: the phone shows the text and tries its own voice
        await self.wait({"type": "say", "text": text, "lang": lang, "audio": audio}, 40)

    async def listen(self, code="en-IN", slow=False):  # overlay.js calls window.__listen(code, slow): the phone listens
        result = await self.wait({"type": "listen", "code": code, "slow": bool(slow)}, 45)
        return result if isinstance(result, dict) else {"error": "no-speech"}

    async def stop_listen(self):  # the person typed or changed language: stop waiting for the phone
        for future in list(self.waiting.values()):
            if not future.done():
                future.set_result({"error": "stopped"})
        self.push({"type": "stop"})

    def answer(self, i, result):
        future = self.waiting.get(i)
        if future and not future.done():
            future.set_result(result)


class Live:
    def __init__(self):
        self.playwright = self.browser = None
        self.sessions = {}

    async def _browser(self):
        if not self.browser or not self.browser.is_connected():
            self.playwright = self.playwright or await async_playwright().start()
            self.browser = await self.playwright.chromium.launch(headless=True, args=["--disable-dev-shm-usage"])
        return self.browser

    async def tidy(self):
        for sid, s in list(self.sessions.items()):
            if time.time() - s.seen > IDLE_SECONDS:
                await self.end(sid)

    async def start(self, url, lang, user):
        await self.tidy()
        if len(self.sessions) >= MAX_SESSIONS:
            raise Busy("FormMitra is helping other people right now. Please try again in a minute.")
        browser = await self._browser()
        sid = secrets.token_urlsafe(24)
        s = Session(sid, user, lang if lang in VOICES else "en")
        s.ctx = await browser.new_context(viewport={"width": 1100, "height": 1300}, locale="en-IN")
        loop = asyncio.get_running_loop()

        async def guard(route):  # every request the form makes, including redirects, is checked
            link = urllib.parse.urlparse(route.request.url)
            if link.scheme in ("data", "blob"):
                return await route.continue_()
            if link.scheme not in ("http", "https") or await loop.run_in_executor(None, is_private, link.hostname):
                return await route.abort()
            await route.continue_()

        await s.ctx.route("**/*", guard)
        await s.ctx.expose_function("__speak", s.speak)
        await s.ctx.expose_function("__listen", s.listen)
        await s.ctx.expose_function("__stopListen", s.stop_listen)
        await s.ctx.expose_function("__initLang", lambda: s.lang)
        await s.ctx.expose_function("__prefetch", lambda texts, lang: None)
        if brain.available():
            await s.ctx.expose_function("__think", lambda payload: asyncio.to_thread(brain.think, payload))
        await s.ctx.add_init_script("window.__remote = true;")
        await s.ctx.add_init_script(path=str(OVERLAY))
        s.page = await s.ctx.new_page()
        self.sessions[sid] = s
        try:
            await s.page.goto(url, wait_until="domcontentloaded", timeout=40000)
        except Exception:
            await self.end(sid)
            raise Refused("That website did not open. Please check the link and try again.")
        return sid

    def get(self, sid):
        s = self.sessions.get(sid)
        if not s:
            raise Refused("This voice session has ended. Please start again.")
        s.seen = time.time()
        return s

    async def poll(self, sid):
        s = self.get(sid)
        events, s.events = s.events, []
        panel = await s.page.evaluate("""() => { const h = [...document.documentElement.children].find(e => e.shadowRoot);
            if (!h) return {}; const r = h.shadowRoot; const t = id => (r.getElementById(id) || {}).textContent || '';
            return {caption: t('cap'), sub: t('st'), button: t('go')}; }""")
        return {"events": events, **panel}

    async def shot(self, sid):
        s = self.get(sid)
        return base64.b64encode(await s.page.screenshot(type="jpeg", quality=45)).decode()  # small: the free tunnel is slow

    async def button(self, sid, name):
        s = self.get(sid)
        if name.startswith("lang:"):
            selector = '[data-l="%s"]' % name[5:] if name[5:] in VOICES else None
        else:
            selector = "#" + name if name in ("go", "again", "next") else None
        if not selector:
            raise Refused("Unknown button.")
        await s.page.evaluate("sel => [...document.documentElement.children].find(e => e.shadowRoot).shadowRoot.querySelector(sel).click()", selector)

    async def checks(self, sid):
        """The tick boxes on the form, with their words, so the person can read them and tick them themselves."""
        s = self.get(sid)
        return await s.page.evaluate("""() => [...document.querySelectorAll('input[type=checkbox]')].map((b, i) => {
            const l = (b.labels && b.labels[0]) || b.closest('label') || b.parentElement;
            return {index: i, label: ((l && l.innerText) || b.name || 'Tick box').trim().slice(0, 400), checked: b.checked};
          }).filter(x => x.label)""")

    async def tick(self, sid, index):
        s = self.get(sid)
        box = s.page.locator("input[type=checkbox]").nth(int(index))
        await box.scroll_into_view_if_needed()
        await box.check()

    PRIVATE_BOXES = """() => { const S = window.__atriaVoice.SENSITIVE;
        return [...document.querySelectorAll('input, textarea')].filter(el => !['checkbox', 'radio', 'hidden', 'submit', 'button'].includes((el.type || '').toLowerCase())
          && el.offsetParent !== null && (el.type === 'password' || S.test([el.name, el.id, el.autocomplete, el.placeholder, el.labels && el.labels[0] && el.labels[0].innerText].join(' ')))); }"""

    async def privates(self, sid):
        """Password, OTP, card and Aadhaar boxes: the assistant never asks for these aloud. The person types them on our page."""
        s = self.get(sid)
        return await s.page.evaluate("(" + self.PRIVATE_BOXES + ")().map((el, i) => ({index: i, label: ((el.labels && el.labels[0] && el.labels[0].innerText) || el.placeholder || el.name || 'Private box').trim().slice(0, 120), password: el.type === 'password', filled: !!el.value}))")

    async def fill_private(self, sid, index, value):
        s = self.get(sid)
        box = await s.page.evaluate_handle("i => (" + self.PRIVATE_BOXES + ")()[i]", int(index))
        element = box.as_element()
        if not element:
            raise Refused("That box is no longer on the page.")
        await element.fill(str(value)[:200])  # never logged, never stored, never sent to the AI

    async def submit(self, sid):
        """Only when the person taps Submit on our page."""
        s = self.get(sid)
        before = s.page.url
        button = s.page.locator("button[type=submit], input[type=submit]").or_(s.page.get_by_role("button", name=re.compile(r"submit|register|apply|send", re.I))).first
        await button.scroll_into_view_if_needed()
        await button.click()
        await s.page.wait_for_timeout(4000)
        text = (await s.page.evaluate("document.body.innerText"))[:600]
        return {"moved": s.page.url != before, "url": s.page.url, "text": text}

    async def end(self, sid):
        s = self.sessions.pop(sid, None)
        if s and s.ctx:
            try:
                await s.ctx.close()
            except Exception:
                pass


def check_ticket(ticket):
    """Ask our website whether this one-use ticket is real. Answers the person, or None."""
    try:
        with urllib.request.urlopen(SITE + "/api/live/check?ticket=" + urllib.parse.quote(str(ticket or "")), timeout=15) as r:
            data = json.load(r)
        return data.get("user") if data.get("ok") else None
    except Exception:
        return None


def make_handler(live, loop):
    def run(coro, timeout=90):
        return asyncio.run_coroutine_threadsafe(coro, loop).result(timeout=timeout)

    class Handler(BaseHTTPRequestHandler):
        def cors(self):
            origin = self.headers.get("Origin", "")
            if origin in ORIGINS:
                self.send_header("Access-Control-Allow-Origin", origin)
                self.send_header("Vary", "Origin")
                self.send_header("Access-Control-Allow-Headers", "Content-Type")
                self.send_header("Access-Control-Allow-Methods", "POST, GET, OPTIONS")

        def reply(self, code, obj):
            data = json.dumps(obj).encode()
            self.send_response(code)
            self.cors()
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_OPTIONS(self):
            self.send_response(204)
            self.cors()
            self.end_headers()

        def do_GET(self):
            if self.path.split("?")[0] == "/health":
                return self.reply(200, {"ok": True, "busy": len(live.sessions), "max": MAX_SESSIONS})
            self.reply(404, {"ok": False, "error": "Not found."})

        def do_POST(self):
            if self.headers.get("Origin", "") not in ORIGINS or "application/json" not in self.headers.get("Content-Type", ""):
                return self.reply(403, {"ok": False, "error": "Not allowed."})
            try:
                body = json.loads(self.rfile.read(min(int(self.headers.get("Content-Length", 0)), 20000)) or b"{}")
                path, sid = self.path.split("?")[0], str(body.get("sid", ""))
                if path == "/live/start":
                    user = check_ticket(body.get("ticket"))
                    if not user:
                        return self.reply(401, {"ok": False, "error": "Please sign in on FormMitra first."})
                    url = check_url(str(body.get("url", "")))
                    return self.reply(200, {"ok": True, "sid": run(live.start(url, str(body.get("lang", "en")), user))})
                if path == "/live/poll":
                    return self.reply(200, {"ok": True, **run(live.poll(sid), 20)})
                if path == "/live/reply":  # the phone heard an answer (or nothing), or finished speaking
                    result = body.get("result") if isinstance(body.get("result"), dict) else {}
                    clean = {"text": str(result["text"])[:500]} if result.get("text") else {"error": str(result.get("error", "no-speech"))[:40]}
                    loop.call_soon_threadsafe(live.get(sid).answer, int(body.get("id", -1)), clean)
                    return self.reply(200, {"ok": True})
                if path == "/live/shot":
                    return self.reply(200, {"ok": True, "jpeg": run(live.shot(sid), 30)})
                if path == "/live/button":
                    run(live.button(sid, str(body.get("name", ""))), 10)
                    return self.reply(200, {"ok": True})
                if path == "/live/checks":
                    return self.reply(200, {"ok": True, "checks": run(live.checks(sid), 15)})
                if path == "/live/privates":
                    return self.reply(200, {"ok": True, "boxes": run(live.privates(sid), 15)})
                if path == "/live/private":
                    run(live.fill_private(sid, body.get("index", -1), body.get("value", "")), 15)
                    return self.reply(200, {"ok": True})
                if path == "/live/tick":
                    run(live.tick(sid, body.get("index", -1)), 15)
                    return self.reply(200, {"ok": True})
                if path == "/live/submit":
                    return self.reply(200, {"ok": True, **run(live.submit(sid), 40)})
                if path == "/live/end":
                    run(live.end(sid), 15)
                    return self.reply(200, {"ok": True})
                self.reply(404, {"ok": False, "error": "Not found."})
            except (Busy, Refused) as problem:
                self.reply(400, {"ok": False, "error": str(problem)})
            except SystemExit as stop:  # check_url explains what is wrong with a link
                self.reply(400, {"ok": False, "error": str(stop)})
            except Exception as error:
                self.reply(500, {"ok": False, "error": "Something went wrong: " + (str(error).splitlines() or ["unknown"])[0][:200]})

        def log_message(self, *args):  # never log what people say
            pass

    return Handler


def open_tunnel(port):
    """A free public https address for this computer, through localhost.run (uses the ssh that Windows already has)."""
    proc = subprocess.Popen(["ssh", "-o", "StrictHostKeyChecking=accept-new", "-o", "ServerAliveInterval=30", "-R", "80:localhost:%d" % port, "nokey@localhost.run"],
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, text=True, bufsize=1)
    deadline = time.time() + 40
    for line in proc.stdout:
        found = "tunneled" in line and re.search(r"https://[a-z0-9-]+(\.app)?\.lhr\.life", line)  # the line that names this tunnel
        if found:
            threading.Thread(target=lambda: [None for _ in proc.stdout], daemon=True).start()  # keep reading so the tunnel never blocks
            return found.group(0), proc
        if time.time() > deadline:
            break
    proc.kill()
    raise SystemExit("Could not open the free tunnel. Check the internet and try again.")


def register(url):
    secret = os.environ.get("LIVE_REGISTER_SECRET", "")
    if not secret:
        return False  # no shared secret: set LIVE_URL on the website by hand instead
    req = urllib.request.Request(SITE + "/api/live/register", json.dumps({"url": url, "secret": secret}).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return bool(json.load(r).get("ok"))


def main():
    ask = argparse.ArgumentParser(description="FormMitra voice filling server")
    ask.add_argument("--port", type=int, default=8790)
    ask.add_argument("--tunnel", action="store_true", help="open a free public https address and tell the website about it")
    args = ask.parse_args()
    loop = asyncio.new_event_loop()
    threading.Thread(target=loop.run_forever, daemon=True).start()
    live = Live()
    httpd = ThreadingHTTPServer(("127.0.0.1", args.port), make_handler(live, loop))
    print("Voice filling server on http://localhost:%d  (brain %s)" % (args.port, "on" if brain.available() else "off"), flush=True)
    if args.tunnel:
        url, _ = open_tunnel(args.port)
        told = False
        try:
            told = register(url)
        except Exception:
            told = False
        print("Public address: %s  (%s; keep this window open)" % (url, "the website now uses it" if told else "set LIVE_URL on the website to this address"), flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
