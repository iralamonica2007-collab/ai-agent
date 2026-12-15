# FILE: atria_voice/server.py  (Raju)
# What it does : The FormMitra website on your own computer: landing page, sign up / sign in, profile, and the button that
#                opens any website with the voice assistant on it.
# Run          : python atria_voice/server.py     (or double-click start_voice_assistant.bat), then use http://localhost:8765
# Safe by design: it listens on this computer only, refuses requests that did not come from its own pages, keeps the
#                session in an HttpOnly SameSite=Strict cookie, and only the signed-in person can open websites.

import argparse
import asyncio
import hmac
import re
import json
import os
import threading
import webbrowser
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import auth
from links import check_url

try:  # the voice assistant needs playwright and edge-tts; the website itself does not
    from atria_voice import VoiceAgent
except ImportError:
    VoiceAgent = None

HERE = Path(__file__).parent
PAGES = {"/": "ui.html", "/index.html": "ui.html", "/login": "login.html", "/profile": "profile.html", "/voice": "voice.html", "/site.css": "site.css"}
KINDS = {".html": "text/html", ".css": "text/css", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp"}
def load_env():  # lets anyone turn Google sign-in on by editing a .env file, without a command line
    for file in (HERE / ".env", HERE.parent / ".env"):  # this folder first, then the project's root .env (where NVIDIA_API_KEY lives)
        try:
            lines = file.read_text(encoding="utf-8").splitlines()
        except FileNotFoundError:
            continue
        for line in lines:
            if "=" in line and not line.lstrip().startswith("#"):
                key, value = line.split("=", 1)
                os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


load_env()
GOOGLE_CLIENT_ID = os.environ.get("GOOGLE_CLIENT_ID", "").strip()  # from Google Cloud Console; see the README
COOKIE_FLAGS = "HttpOnly; SameSite=Strict; Path=/" + ("; Secure" if os.environ.get("COOKIE_SECURE") == "1" else "")  # set COOKIE_SECURE=1 when the site is served over https
ONLINE = bool(os.environ.get("VERCEL"))
SITE = os.environ.get("FORMMITRA_SITE", "https://ai-agent-xi-three.vercel.app").rstrip("/")  # the live website
# where the voice server may live: free https tunnels, or this computer while testing
LIVE_URL_OK = re.compile(r"^https://[a-z0-9-]+\.((app\.)?lhr\.life|trycloudflare\.com)$" + ("" if os.environ.get("VERCEL") else r"|^http://(localhost|127\.0\.0\.1):\d+$"))  # running as the public website (Vercel), not on someone's computer
# No SMS service is connected, so the code is shown on screen. Never online: anyone could then sign in as any phone number.
DEMO_OTP = os.environ.get("DEMO_OTP", "1") != "0" and not ONLINE


def make_handler(agent, loop, port):
    own = {"127.0.0.1:%d" % port, "localhost:%d" % port}
    # online, the site's own addresses (Vercel sets these) plus any extra ones in PUBLIC_HOSTS
    own |= {h for h in [os.environ.get(k, "") for k in ("VERCEL_URL", "VERCEL_BRANCH_URL", "VERCEL_PROJECT_PRODUCTION_URL")] + os.environ.get("PUBLIC_HOSTS", "").split(",") if h.strip()}

    class Handler(BaseHTTPRequestHandler):
        def reply(self, code, body, kind="application/json", cookie=None, location=None):
            data = body if isinstance(body, bytes) else json.dumps(body).encode()
            self.send_response(code)
            self.send_header("Content-Type", kind if kind.startswith("image/") else kind + "; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store" if kind == "application/json" else "no-cache")
            self.send_header("X-Content-Type-Options", "nosniff")
            if self.path.startswith("/api/helper/") and self.headers.get("Origin") == SITE:
                self.helper_headers()
            if cookie:
                self.send_header("Set-Cookie", cookie)
            if location:
                self.send_header("Location", location)
            self.end_headers()
            self.wfile.write(data)

        def own_page_only(self):  # stops other websites (and DNS tricks) from driving this server
            origin = self.headers.get("Origin")
            return self.headers.get("Host") in own and (origin is None or origin.split("://")[-1] in own)

        def token(self):
            jar = SimpleCookie(self.headers.get("Cookie", ""))
            return jar["fm_session"].value if "fm_session" in jar else None

        def user(self):
            return auth.user_for(self.token())

        def sign_in_cookie(self, user_id, guest=False):
            hours = auth.GUEST_HOURS if guest else auth.SESSION_DAYS * 24
            return "fm_session=%s; %s; Max-Age=%d" % (auth.new_session(user_id, hours), COOKIE_FLAGS, hours * 3600)

        def do_GET(self):
            if not self.own_page_only():
                return self.reply(403, {"ok": False, "error": "Not allowed."})
            path = self.path.split("?")[0]
            if path in PAGES:
                return self.reply(200, (HERE / PAGES[path]).read_bytes(), KINDS[Path(PAGES[path]).suffix])
            if path.startswith("/img/"):  # the photos; only plain image files inside the img folder
                photo = (HERE / "img" / path[5:]).resolve()
                if photo.parent == (HERE / "img").resolve() and photo.suffix.lower() in KINDS and photo.is_file():
                    return self.reply(200, photo.read_bytes(), KINDS[photo.suffix.lower()])
            if path == "/api/config":
                return self.reply(200, {"googleClientId": GOOGLE_CLIENT_ID or None, "demoCode": DEMO_OTP, "phone": DEMO_OTP, "preview": ONLINE})
            if path == "/api/live/check":  # the voice server asks whether a ticket is real (server to server)
                who = auth.use_ticket(parse_qs(urlparse(self.path).query).get("ticket", [""])[0])
                return self.reply(200, {"ok": bool(who), "user": who})
            if path == "/api/me":
                user = self.user()
                return self.reply(200, {"user": auth.public(user) if user else None, "history": auth.history(user["id"]) if user else []})
            self.reply(404, {"ok": False, "error": "Not found."})

        def helper_headers(self):  # only our live website may ask this computer's FormMitra to open a website
            self.send_header("Access-Control-Allow-Origin", SITE)
            self.send_header("Access-Control-Allow-Methods", "POST")
            self.send_header("Access-Control-Allow-Headers", "Content-Type")
            self.send_header("Access-Control-Allow-Private-Network", "true")  # Chrome asks before a website may reach localhost
            self.send_header("Vary", "Origin")

        def do_OPTIONS(self):
            self.send_response(204 if self.path.startswith("/api/helper/") and self.headers.get("Origin") == SITE and not ONLINE else 403)
            if self.headers.get("Origin") == SITE and not ONLINE:
                self.helper_headers()
            self.end_headers()

        def do_POST(self):
            if self.path == "/api/helper/open" and not ONLINE and self.headers.get("Origin") == SITE and "application/json" in self.headers.get("Content-Type", ""):
                # The live website found FormMitra running on this computer: open the link in a new Chrome window with the
                # voice assistant, like Open and start here. Only our own website may ask, and only to open a checked link.
                try:
                    body = json.loads(self.rfile.read(min(int(self.headers.get("Content-Length", 0)), 10000)) or b"{}")
                    url = check_url(str(body.get("url", "")), bool(body.get("govOnly")))
                    if agent is None:
                        return self.reply(503, {"ok": False, "error": "The voice assistant is not installed on this computer."})
                    asyncio.run_coroutine_threadsafe(agent.open(url, str(body.get("lang", "en"))), loop).result(timeout=150)
                    return self.reply(200, {"ok": True, "url": url})
                except SystemExit as stop:
                    return self.reply(400, {"ok": False, "error": str(stop)})
                except Exception as error:
                    return self.reply(502, {"ok": False, "error": (str(error).splitlines() or ["Could not open the website."])[0]})
            if not self.own_page_only() or "application/json" not in self.headers.get("Content-Type", ""):
                return self.reply(403, {"ok": False, "error": "Not allowed."})
            try:
                body = json.loads(self.rfile.read(min(int(self.headers.get("Content-Length", 0)), 10000)) or b"{}")
                if not isinstance(body, dict):
                    raise ValueError
            except Exception:
                return self.reply(400, {"ok": False, "error": "Send a JSON request."})
            try:
                self.route(self.path.split("?")[0], body)
            except auth.AuthError as problem:
                self.reply(400, {"ok": False, "error": str(problem)})
            except SystemExit as stop:  # check_url explains what is wrong with a link
                self.reply(400, {"ok": False, "error": str(stop)})
            except Exception as error:
                self.reply(500, {"ok": False, "error": (str(error).splitlines() or ["Something went wrong."])[0]})

        def route(self, path, body):
            user = self.user()
            if path == "/api/signup":
                auth.signup(body.get("name"), body.get("email"), body.get("phone"), body.get("password"))
                return self.reply(200, {"ok": True})  # signing up does not sign in: the person signs in next
            if path == "/api/signin":
                return self.reply(200, {"ok": True}, cookie=self.sign_in_cookie(auth.signin(body.get("email"), body.get("password"))))
            if path == "/api/phone/start":
                if not DEMO_OTP:  # shortcut: no SMS service yet, so phone sign-in is off online. Add an SMS gateway to turn it on.
                    return self.reply(400, {"ok": False, "error": "Phone sign-in is not available online yet. Use email, or continue as a guest."})
                phone, code = auth.start_phone(body.get("phone"))
                print("FormMitra sign-in code for %s: %s   (no SMS service is connected, so it is shown here)" % (phone, code), flush=True)
                return self.reply(200, {"ok": True, "demoCode": code if DEMO_OTP else None})
            if path == "/api/phone/verify":
                return self.reply(200, {"ok": True}, cookie=self.sign_in_cookie(auth.verify_phone(body.get("phone"), body.get("code"))))
            if path == "/api/google":
                return self.reply(200, {"ok": True}, cookie=self.sign_in_cookie(auth.google(body.get("credential"), GOOGLE_CLIENT_ID)))
            if path == "/api/live/register":  # the voice server tells us its current public address
                secret = os.environ.get("LIVE_REGISTER_SECRET", "")
                url = str(body.get("url", "")).strip().rstrip("/")
                if not secret or not hmac.compare_digest(secret, str(body.get("secret", ""))):
                    return self.reply(403, {"ok": False, "error": "Not allowed."})
                if not LIVE_URL_OK.match(url):
                    return self.reply(400, {"ok": False, "error": "That address is not allowed."})
                auth.set_setting("live_url", url)
                return self.reply(200, {"ok": True})
            if path == "/api/guest":
                return self.reply(200, {"ok": True}, cookie=self.sign_in_cookie(auth.guest(body.get("name"), body.get("gender"), body.get("age")), guest=True))
            if path == "/api/signout":
                auth.end_session(self.token())
                return self.reply(200, {"ok": True}, cookie="fm_session=; %s; Max-Age=0" % COOKIE_FLAGS)
            if not user:  # everything below needs a signed-in person (or a guest)
                return self.reply(401, {"ok": False, "error": "Please sign in first."})
            if path == "/api/live/ticket":  # a one-use pass so the voice server knows this person is signed in
                live = auth.get_setting("live_url") or os.environ.get("LIVE_URL", "")
                if not live:
                    return self.reply(503, {"ok": False, "error": "Voice filling is switched off right now. Please try again later."})
                return self.reply(200, {"ok": True, "ticket": auth.new_ticket(user["id"]), "liveUrl": live})
            if path == "/api/profile":
                auth.update_profile(user, body.get("name"), body.get("phone"), body.get("lang"))
                return self.reply(200, {"ok": True, "user": auth.public(auth.user_for(self.token()))})
            if path == "/api/delete-account":
                auth.delete_user(user["id"])
                return self.reply(200, {"ok": True}, cookie="fm_session=; %s; Max-Age=0" % COOKIE_FLAGS)
            if path == "/api/open":
                url = check_url(str(body.get("url", "")), bool(body.get("govOnly")))
                if ONLINE:  # the voice assistant needs the person's own Chrome and microphone; the page explains
                    return self.reply(200, {"ok": False, "needsApp": True, "url": url})
                if agent is None:
                    return self.reply(503, {"ok": False, "error": "The voice assistant needs two more packages. Run: pip install playwright edge-tts, then start FormMitra again."})
                try:
                    asyncio.run_coroutine_threadsafe(agent.open(url, str(body.get("lang", user["lang"]))), loop).result(timeout=150)
                except Exception as error:
                    return self.reply(502, {"ok": False, "error": (str(error).splitlines() or ["Could not open the website."])[0]})
                auth.add_history(user["id"], url)
                return self.reply(200, {"ok": True, "url": url})
            self.reply(404, {"ok": False, "error": "Not found."})

        def log_message(self, *args):  # keep the terminal quiet
            pass

    return Handler


def main():
    ask = argparse.ArgumentParser(description="The FormMitra website, on this computer.")
    ask.add_argument("--port", type=int, default=8765)
    ask.add_argument("--no-browser", action="store_true", help="do not open the website automatically")
    args = ask.parse_args()

    loop = asyncio.new_event_loop()
    threading.Thread(target=loop.run_forever, daemon=True).start()
    agent = VoiceAgent(headless=os.environ.get("VOICE_HEADLESS") == "1", fake_mic=os.environ.get("VOICE_HEADLESS") == "1") if VoiceAgent else None  # the env switch is for tests only
    server = ThreadingHTTPServer(("127.0.0.1", args.port), make_handler(agent, loop, args.port))
    link = "http://localhost:%d" % args.port
    print("FormMitra is ready at %s  (press Ctrl+C to stop)" % link, flush=True)
    if agent is None:
        print("Preview mode: pages and sign-in work. For the voice assistant run: pip install playwright edge-tts", flush=True)
    if not GOOGLE_CLIENT_ID:
        print("Google sign-in is off: set GOOGLE_CLIENT_ID to turn it on (see the README).", flush=True)
    if not args.no_browser:
        webbrowser.open(link)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        if agent:
            asyncio.run_coroutine_threadsafe(agent.close(), loop).result(timeout=20)


if __name__ == "__main__":
    main()
