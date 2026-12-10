# FormMitra Voice (Chrome extension)

Fill forms on **government websites (.gov.in / .nic.in) and Atria University** by speaking in English, Kannada or Hindi.
(Our own demo forms already have their own voice, so the extension is not needed there.)
It asks each question aloud, listens, types the answer and reads it back.

## Install (once, in Chrome or Edge)
1. Open `chrome://extensions` (Edge: `edge://extensions`).
2. Turn on **Developer mode** (top-right switch).
3. Click **Load unpacked** and choose this `voice-extension` folder.
4. Done. A green 🎙 button now appears at the bottom-right of government websites and Atria University's website.

## Use
1. Open a form page on a government website or Atria University.
2. Click the 🎙 button, choose **English / ಕನ್ನಡ / हिंदी**.
3. Click **▶ Fill this form** and allow the microphone when the browser asks.
4. Answer each question. The box being filled glows yellow.
   It does **not** go to the next box until this one has an answer: if it did not hear you, it asks again.
   For dropdowns it reads out the choices. Press **■ Stop** any time to end.
   You can also **type** an answer instead of speaking: it accepts it and moves on.
5. Check every answer yourself, then press the website's own Submit button.

**Typing by hand (while the 🎙 bar is open):** tapping a box reads its question aloud,
and leaving the box reads back what you typed ("Mobile Number. I typed: 9876543210").

## Safety
- It **never presses Submit**.
- It skips password, OTP, PIN, CVV, card number and captcha boxes.
- It skips search boxes, checkboxes and file uploads.

## Adding another allowed website
Add it in 3 places: `ALLOWED_SITES` in `main.py`, `allowedSites` in `src/pages/GovernmentUrl.jsx`,
and `"matches"` in `voice-extension/manifest.json`. Then reload the extension in `chrome://extensions`.

## Limits
- Normal text boxes and normal dropdowns work. Custom-made dropdowns (built from buttons, like
  Atria University's State / City / Programme) must be chosen by hand.
- A few websites block the microphone. Then the bar shows "Microphone not available on this page".
- Speech recognition needs internet (Chrome sends the voice to Google to turn it into text).
