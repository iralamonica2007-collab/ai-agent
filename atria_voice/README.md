# FormMitra website (atria_voice)

Start it: double-click `start_voice_assistant.bat` in the project folder, or run `python atria_voice/server.py`.
Then open http://localhost:8765. Accounts live in `formmitra.db` next to these files (never committed).

## Pages
- `/` landing page, opener ("paste a link"), About us
- `/login` animated sign up / sign in, phone code, Google, guest
- `/profile` your details, recent websites, delete account

## Sign-in options
- **Email and password:** sign up first, then sign in. Passwords are stored as a salted scrypt hash.
- **Phone code:** works for numbers added at sign up. No SMS service is connected, so the 6 digit code is shown on the
  page and printed in the program window. To send real texts, connect an SMS provider in `server.py` (`/api/phone/start`)
  and start the program with `DEMO_OTP=0`.
- **Guest:** nothing is kept; the guest session ends after 24 hours.
- **Google:** needs a free Client ID. In Google Cloud Console create an OAuth client (Web application), add
  `http://localhost:8765` as an Authorized JavaScript origin, then start the program with
  `set GOOGLE_CLIENT_ID=your-id.apps.googleusercontent.com` (PowerShell: `$env:GOOGLE_CLIENT_ID="..."`).
  The token is checked by Google on the server before anyone is signed in.

## Files
`server.py` pages and API, `auth.py` accounts, `atria_voice.py` the voice assistant windows, `overlay.js` the panel on
the website, `ui.html` `login.html` `profile.html` `site.css` the pages, `img/` the hero photos.
