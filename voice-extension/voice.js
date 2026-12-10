// FormMitra Voice: fill any website form by speaking.
// Runs on every page. Asks each question aloud, listens, types the answer and reads it back.
// It never presses Submit and skips password, OTP and card number boxes.

(function () {
  // Do not add the button twice, or inside small frames like ads
  if (window.formMitraVoice || window.innerWidth < 300) return;
  window.formMitraVoice = true;

  const speechLang = { en: "en-IN", kn: "kn-IN", hi: "hi-IN" };

  const words = {
    en: { say: "Please say", youSaid: "I typed", again: "Sorry, I did not catch that. Let us try again.", done: "Done. Please check every answer, then submit the form yourself.", none: "No form boxes found on this page.", listen: "Listening... speak now", noMic: "Microphone not available on this page.", fill: "Fill this form", stop: "Stop" },
    kn: { say: "ದಯವಿಟ್ಟು ಹೇಳಿ", youSaid: "ನಾನು ಟೈಪ್ ಮಾಡಿದ್ದು", again: "ಕ್ಷಮಿಸಿ, ಸರಿಯಾಗಿ ಕೇಳಲಿಲ್ಲ. ಮತ್ತೊಮ್ಮೆ ಹೇಳಿ.", done: "ಮುಗಿಯಿತು. ಎಲ್ಲಾ ಉತ್ತರಗಳನ್ನು ಪರಿಶೀಲಿಸಿ, ನಂತರ ನೀವೇ ಅರ್ಜಿ ಸಲ್ಲಿಸಿ.", none: "ಈ ಪುಟದಲ್ಲಿ ಯಾವುದೇ ಬಾಕ್ಸ್ ಇಲ್ಲ.", listen: "ಕೇಳುತ್ತಿದೆ... ಈಗ ಮಾತನಾಡಿ", noMic: "ಈ ಪುಟದಲ್ಲಿ ಮೈಕ್ ಲಭ್ಯವಿಲ್ಲ.", fill: "ಈ ಅರ್ಜಿ ತುಂಬಿ", stop: "ನಿಲ್ಲಿಸಿ" },
    hi: { say: "कृपया बताइए", youSaid: "मैंने लिखा", again: "माफ़ कीजिए, ठीक से सुनाई नहीं दिया। फिर से बोलिए।", done: "हो गया। हर उत्तर जाँच लें, फिर फ़ॉर्म ख़ुद जमा करें।", none: "इस पेज पर कोई बॉक्स नहीं मिला।", listen: "सुन रहा है... अब बोलिए", noMic: "इस पेज पर माइक उपलब्ध नहीं है।", fill: "यह फ़ॉर्म भरें", stop: "रोकें" }
  };

  let lang = "en";
  let running = false;

  // ---------- The floating voice bar (inside a shadow root so the website's styles cannot break it) ----------
  const host = document.createElement("div");
  host.style.cssText = "position:fixed;right:18px;bottom:18px;z-index:2147483647;";
  const root = host.attachShadow({ mode: "open" });
  root.innerHTML = `
    <style>
      * { box-sizing: border-box; font-family: "Segoe UI", "Noto Sans Kannada", "Noto Sans Devanagari", sans-serif; }
      .mic { width: 58px; height: 58px; border: none; border-radius: 50%; cursor: pointer; font-size: 26px;
             background: linear-gradient(135deg, #14b8a6, #0f766e); color: #fff; box-shadow: 0 8px 24px rgba(0,0,0,.35); }
      .bar { display: none; width: 320px; padding: 14px; margin-bottom: 10px; border-radius: 16px;
             background: #062420; color: #fff; border: 1px solid #14b8a6; box-shadow: 0 12px 36px rgba(0,0,0,.4); }
      .bar.open { display: block; }
      .title { font-weight: 700; margin-bottom: 8px; }
      .title span { color: #fbbf24; }
      select, button.act { width: 100%; padding: 10px; margin-top: 8px; border-radius: 10px; font-size: 15px; }
      select { background: #0b3b35; color: #fff; border: 1px solid #2dd4bf; }
      button.act { border: none; cursor: pointer; font-weight: 700; color: #fff; background: #0f766e; }
      button.stop { background: #b91c1c; }
      .text { min-height: 40px; margin-top: 10px; font-size: 15px; line-height: 1.4; }
      .wrap { display: flex; flex-direction: column; align-items: flex-end; }
    </style>
    <div class="wrap">
      <div class="bar">
        <div class="title">🎙 Form<span>Mitra</span> Voice</div>
        <select class="lang">
          <option value="en">English</option>
          <option value="kn">ಕನ್ನಡ</option>
          <option value="hi">हिंदी</option>
        </select>
        <button class="act fill"></button>
        <button class="act stop"></button>
        <div class="text"></div>
      </div>
      <button class="mic" title="FormMitra Voice">🎙</button>
    </div>`;
  document.documentElement.appendChild(host);

  const bar = root.querySelector(".bar");
  const langBox = root.querySelector(".lang");
  const fillButton = root.querySelector(".fill");
  const stopButton = root.querySelector(".stop");
  const textBox = root.querySelector(".text");

  // Show the button texts in the chosen language
  function updateTexts() {
    fillButton.textContent = "▶ " + words[lang].fill;
    stopButton.textContent = "■ " + words[lang].stop;
  }
  updateTexts();

  root.querySelector(".mic").onclick = function () { bar.classList.toggle("open"); };
  langBox.onchange = function () { lang = langBox.value; updateTexts(); };
  fillButton.onclick = function () { if (!running) fillWholeForm(); };
  stopButton.onclick = stopAll;

  // ---------- Speaking and listening ----------

  // Speak a sentence and wait until it is finished
  function say(text) {
    textBox.textContent = text;
    return new Promise(function (done) {
      if (!window.speechSynthesis) return done();
      speechSynthesis.cancel();
      const u = new SpeechSynthesisUtterance(text);
      u.lang = speechLang[lang];
      u.onend = done;
      u.onerror = done;
      speechSynthesis.speak(u);
    });
  }

  // Listen once and give back what the person said ("" if nothing)
  function listenOnce() {
    return new Promise(function (done) {
      const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
      if (!Recognition) { running = false; textBox.textContent = words[lang].noMic; return done(""); }
      const listener = new Recognition();
      listener.lang = speechLang[lang];
      let heard = "";
      listener.onresult = function (e) { heard = e.results[0][0].transcript; };
      listener.onend = function () { done(heard.trim()); };
      listener.onerror = function (e) {
        // Microphone blocked or missing: stop instead of asking the same box forever
        if (["not-allowed", "service-not-allowed", "audio-capture"].includes(e.error)) {
          running = false;
          textBox.textContent = words[lang].noMic;
        }
        done("");
      };
      textBox.textContent = "🎤 " + words[lang].listen;
      listener.start();
      setTimeout(function () { listener.stop(); }, 9000);
    });
  }

  function stopAll() {
    running = false;
    if (window.speechSynthesis) speechSynthesis.cancel();
  }

  // ---------- Finding the form boxes ----------

  // Boxes we must never fill by voice (safety)
  function isSensitive(box) {
    const info = (box.name + " " + box.id + " " + box.autocomplete + " " + labelOf(box)).toLowerCase();
    return box.type === "password" || /otp|cvv|card ?number|\bpin\b(?! ?code)|password|captcha/.test(info);
  }

  // A <label> placed next to the box but not linked to it: look up to 3 parents for exactly one label
  function nearbyLabel(box) {
    let parent = box.parentElement;
    for (let i = 0; i < 3 && parent; i++) {
      const labels = parent.querySelectorAll("label");
      const boxes = parent.querySelectorAll("input:not([type=hidden]), textarea, select");
      if (labels.length === 1 && boxes.length === 1) return labels[0].innerText;
      if (boxes.length > 1) return "";
      parent = parent.parentElement;
    }
    return "";
  }

  // Find the question text for a box: <label>, aria-label, nearby label, placeholder or name
  function labelOf(box) {
    let text = "";
    if (box.labels && box.labels[0]) text = box.labels[0].innerText;
    else if (box.getAttribute("aria-label")) text = box.getAttribute("aria-label");
    else if (nearbyLabel(box)) text = nearbyLabel(box);
    else if (box.placeholder) text = box.placeholder;
    else text = (box.name || box.id || "").replace(/[_-]/g, " ").replace(/([a-z])([A-Z])/g, "$1 $2");
    // "Enter your first name*" -> "first name", easier to understand when spoken
    return text.replace(/[*:]/g, "").replace(/^\s*(please\s+)?(enter|type|select)\s+(your\s+)?/i, "").trim();
  }

  // All visible boxes the person can type into or choose from
  function findBoxes() {
    return Array.from(document.querySelectorAll("input, textarea, select")).filter(function (box) {
      const skipTypes = ["hidden", "submit", "button", "reset", "file", "image", "checkbox", "radio", "search"];
      if (/search/i.test(box.name + " " + box.id + " " + (box.placeholder || "") + " " + (box.getAttribute("aria-label") || ""))) return false;
      const visible = box.offsetParent !== null && box.getBoundingClientRect().width > 0;
      return visible && !box.disabled && !box.readOnly && !skipTypes.includes(box.type) && labelOf(box) && !isSensitive(box);
    });
  }

  // ---------- Typing the answer ----------

  // Turn spoken words into the right format for the box
  function cleanAnswer(box, text) {
    if (box.type === "email" || /e-?mail/i.test(labelOf(box))) {
      return text.toLowerCase().replace(/ at the rate | at /g, "@").replace(/ dot /g, ".").replace(/\s+/g, "");
    }
    if (box.type === "tel" || box.type === "number" || /mobile|phone|pin ?code|\bage\b/i.test(labelOf(box))) {
      return text.replace(/[^0-9]/g, "");
    }
    return text;
  }

  // Pick the dropdown option that best matches what was said
  function pickOption(box, text) {
    const said = text.toLowerCase().trim();
    if (!said) return "";
    const match = Array.from(box.options).find(function (o) {
      const name = o.text.toLowerCase().trim();
      return o.value && name && (said.includes(name) || name.includes(said));
    });
    return match ? match.value : "";
  }

  // Set the value so that websites built with React or Angular also notice the change
  function typeInto(box, value) {
    const proto = box.tagName === "SELECT" ? HTMLSelectElement.prototype
      : box.tagName === "TEXTAREA" ? HTMLTextAreaElement.prototype : HTMLInputElement.prototype;
    Object.getOwnPropertyDescriptor(proto, "value").set.call(box, value);
    box.dispatchEvent(new Event("input", { bubbles: true }));
    box.dispatchEvent(new Event("change", { bubbles: true }));
  }

  // ---------- Typing by hand: speak the question, then read back the answer ----------
  // Only while the 🎙 bar is open, so the extension stays quiet on pages where it is not wanted

  // Is this a box we help with? (never passwords, OTP, PIN, card or captcha boxes)
  function isOurBox(box) {
    return bar.classList.contains("open") && !running && findBoxes().includes(box);
  }

  // Tapping a box reads its question aloud
  document.addEventListener("focusin", function (e) {
    if (!isOurBox(e.target) || !window.speechSynthesis) return;
    // Queue it (no cancel) so a read-back that is still playing is not cut off when Tab moves here
    const u = new SpeechSynthesisUtterance(labelOf(e.target));
    u.lang = speechLang[lang];
    textBox.textContent = u.text;
    speechSynthesis.speak(u);
  });

  // Leaving a box after typing (or picking a choice) reads back the answer
  document.addEventListener("change", function (e) {
    const box = e.target;
    if (!e.isTrusted || !isOurBox(box) || !box.value.trim()) return;
    const shown = box.tagName === "SELECT" ? box.options[box.selectedIndex].text : box.value;
    say(labelOf(box) + ". " + words[lang].youSaid + ": " + shown);
  });

  // ---------- Main flow: ask, listen, type, read back ----------
  async function fillWholeForm() {
    const boxes = findBoxes();
    if (!boxes.length) { await say(words[lang].none); return; }
    running = true;
    for (const box of boxes) {
      if (!running) break;
      if (box.value && box.tagName !== "SELECT") continue; // already filled
      box.scrollIntoView({ behavior: "smooth", block: "center" });
      box.style.outline = "4px solid #fbbf24";
      // Do not move to the next box until this one has an answer (Stop ends it)
      let answer = "";
      let typedByHand = false;
      const before = box.value;
      while (!answer && running) {
        // For a dropdown, also read out the choices so the person knows what to say
        const choices = box.tagName === "SELECT"
          ? ". " + Array.from(box.options).filter(function (o) { return o.value; }).map(function (o) { return o.text; }).join(", ")
          : "";
        await say(words[lang].say + ": " + labelOf(box) + choices);
        if (!running) break;
        const heard = await listenOnce();
        answer = box.tagName === "SELECT" ? pickOption(box, heard) : cleanAnswer(box, heard);
        // The person typed or picked the answer instead of speaking: accept it
        if (!answer && box.value.trim() && box.value !== before) { answer = box.value; typedByHand = true; }
        if (!answer && running) await say(words[lang].again);
      }
      if (answer) {
        if (!typedByHand) typeInto(box, answer);
        const shown = box.tagName === "SELECT" ? box.options[box.selectedIndex].text : answer;
        await say(words[lang].youSaid + ": " + shown);
      }
      box.style.outline = "";
    }
    if (running) await say(words[lang].done);
    running = false;
  }
})();
