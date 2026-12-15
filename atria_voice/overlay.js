// FILE: atria_voice/overlay.js
// What it does : A small voice-assistant panel that runs ON the real apply-now page.
//                It asks each question aloud (English / Hindi / Kannada), listens, and fills the real boxes and dropdowns.
// What it never does : tick the consent checkbox or press "Register Now". The user does that.
// Where it starts : atria_voice.py injects this file into every page; it waits for the form, then shows the panel.
// Needs : real Chrome (SpeechRecognition + speechSynthesis) and microphone permission.
(() => {
  if (window.__atriaVoice) return;

  const SPEECH = {en: 'en-IN', hi: 'hi-IN', kn: 'kn-IN'};
  const REC = window.SpeechRecognition || window.webkitSpeechRecognition;

  // ---- words (UI + questions) in the three languages ----
  const TXT = {
    en: {start: 'Start voice assistant', stop: 'Stop', again: 'Repeat', next: 'Next', listening: 'Listening...',
      idle: 'Press Start. I will ask each question aloud and fill the form for you.',
      greet: 'Hello. I will ask you a few questions and fill the form. Answer by speaking.',
      noHear: 'I did not hear you. Please try again, or type the answer.', noCatch: 'I did not catch that. Please say it again.', spell: 'Please spell it letter by letter.', noMatch: 'I could not find that option. Please say it again.',
      sure: v => `${v}. Is that correct?`, keep: (c, n) => `Country ${c}. Nationality ${n}.`,
      skipped: 'Okay, I will leave that one for you.', more: d => `I have ${d}. Please say the rest of the number.`, onScreen: 'The choices are on the screen. Say the number or the name.', doneRemote: 'All the details are filled in. Please check the picture of the form. When you are ready, tick the box and press Submit below.', leave: 'Do you want to leave this form and go to the website home page? What you typed may be lost. Say yes or no.', privacy: 'Some of what you say is processed by NVIDIA\'s AI service to understand you. Do not say passwords or card numbers.', resume: n => `${n} boxes are already filled. I will keep them and ask only the rest.`, options: l => `The options are: ${l}. Say the number or the name.`, which: l => `Did you mean: ${l}. Say the number.`, notDone: l => `I could not fill: ${l}. Please fill them yourself, and check everything. I have not ticked any box and I will not press the submit button.`,
      noForm: 'I could not find any form boxes on this page. Open the page that has the form and press Start again.', left: l => `Please fill these yourself: ${l}.`,
      noVoice: 'No Hindi/Kannada voice is installed on this PC, so I can only show the questions in writing. Add the voice in Windows Settings > Time & language > Speech.',
      done: 'All the details are filled in. Please check them. I have not ticked any box and I will not press the submit button. Please do that yourself.',
      noMic: 'This browser cannot listen.', typeIt: 'Type the answer in the form, then press Next.',
      micErr: c => `I cannot use the microphone (${c}). Start me with the Python launcher, atria_voice.py, because this page blocks the microphone.`},
    hi: {start: 'वॉइस असिस्टेंट शुरू करें', stop: 'रुकें', again: 'दोबारा', next: 'आगे', listening: 'सुन रहा हूँ...',
      idle: 'शुरू दबाएं। मैं हर सवाल बोलकर पूछूंगा और फॉर्म भर दूंगा।',
      greet: 'नमस्ते। मैं आपसे कुछ सवाल पूछकर फॉर्म भरूंगा। बोलकर जवाब दें।',
      noHear: 'मुझे सुनाई नहीं दिया। फिर से बोलें या टाइप करें।', noCatch: 'मैं समझ नहीं पाया। कृपया फिर से बोलें।', spell: 'कृपया अक्षर-अक्षर बोलकर बताइए।', noMatch: 'यह विकल्प नहीं मिला। कृपया फिर से बोलें।',
      sure: v => `${v}। सही है?`, keep: (c, n) => `देश ${c}। राष्ट्रीयता ${n}।`,
      skipped: 'ठीक है, इसे आप खुद भर लें।', more: d => `मेरे पास ${d} है। बाकी नंबर बोलें।`, onScreen: 'विकल्प स्क्रीन पर हैं। नंबर या नाम बोलें।', doneRemote: 'सारी जानकारी भर दी गई है। फॉर्म की तस्वीर जांच लें। तैयार हों तो नीचे बॉक्स पर टिक करें और सबमिट दबाएं।', leave: 'क्या आप यह फॉर्म छोड़कर वेबसाइट के होम पेज पर जाना चाहते हैं? जो आपने भरा है वह जा सकता है। हाँ या नहीं बोलें।', privacy: 'आप जो बोलते हैं उसका कुछ हिस्सा समझने के लिए NVIDIA की AI सेवा से गुज़रता है। पासवर्ड या कार्ड नंबर न बोलें।', resume: n => `${n} बॉक्स पहले से भरे हैं। मैं उन्हें रखूंगा और बाकी ही पूछूंगा।`, options: l => `विकल्प ये हैं: ${l}। नंबर या नाम बोलें।`, which: l => `क्या आपका मतलब: ${l}। नंबर बोलें।`, notDone: l => `मैं ये नहीं भर पाया: ${l}। कृपया इन्हें खुद भरें और सब कुछ जांच लें। मैंने कोई बॉक्स नहीं चुना है और मैं सबमिट बटन नहीं दबाऊंगा।`,
      noForm: 'इस पेज पर मुझे कोई फॉर्म नहीं मिला। फॉर्म वाला पेज खोलें और फिर शुरू दबाएं।', left: l => `ये आप खुद भरें: ${l}।`,
      noVoice: 'इस पीसी में हिंदी आवाज़ नहीं है, इसलिए मैं सवाल सिर्फ़ लिखकर दिखाऊंगा। Windows Settings > Time & language > Speech में आवाज़ जोड़ें।',
      done: 'सारी जानकारी भर दी गई है। कृपया जांच लें। मैंने कोई बॉक्स नहीं चुना है और मैं सबमिट बटन नहीं दबाऊंगा। यह आप खुद करें।',
      noMic: 'यह ब्राउज़र सुन नहीं सकता।', typeIt: 'फॉर्म में जवाब टाइप करें, फिर आगे दबाएं।',
      micErr: c => `मैं माइक्रोफ़ोन इस्तेमाल नहीं कर पा रहा (${c})। मुझे पाइथन लॉन्चर atria_voice.py से शुरू करें, क्योंकि यह पेज माइक्रोफ़ोन रोकता है।`},
    kn: {start: 'ಧ್ವನಿ ಸಹಾಯಕ ಆರಂಭಿಸಿ', stop: 'ನಿಲ್ಲಿಸಿ', again: 'ಮತ್ತೆ', next: 'ಮುಂದೆ', listening: 'ಕೇಳುತ್ತಿದ್ದೇನೆ...',
      idle: 'ಆರಂಭಿಸಿ ಒತ್ತಿ. ನಾನು ಪ್ರತಿ ಪ್ರಶ್ನೆಯನ್ನು ಹೇಳಿ ಕೇಳಿ ಫಾರ್ಮ್ ತುಂಬುತ್ತೇನೆ.',
      greet: 'ನಮಸ್ಕಾರ. ನಾನು ಕೆಲವು ಪ್ರಶ್ನೆಗಳನ್ನು ಕೇಳಿ ಫಾರ್ಮ್ ತುಂಬುತ್ತೇನೆ. ಮಾತನಾಡಿ ಉತ್ತರಿಸಿ.',
      noHear: 'ನನಗೆ ಕೇಳಿಸಲಿಲ್ಲ. ಮತ್ತೆ ಹೇಳಿ ಅಥವಾ ಟೈಪ್ ಮಾಡಿ.', noCatch: 'ನನಗೆ ಅರ್ಥವಾಗಲಿಲ್ಲ. ದಯವಿಟ್ಟು ಮತ್ತೆ ಹೇಳಿ.', spell: 'ದಯವಿಟ್ಟು ಅಕ್ಷರ ಅಕ್ಷರವಾಗಿ ಹೇಳಿ.', noMatch: 'ಆ ಆಯ್ಕೆ ಸಿಗಲಿಲ್ಲ. ದಯವಿಟ್ಟು ಮತ್ತೆ ಹೇಳಿ.',
      sure: v => `${v}. ಸರಿಯೇ?`, keep: (c, n) => `ದೇಶ ${c}. ರಾಷ್ಟ್ರೀಯತೆ ${n}.`,
      skipped: 'ಸರಿ, ಇದನ್ನು ನೀವೇ ತುಂಬಿ.', more: d => `ನನ್ನ ಬಳಿ ${d} ಇದೆ. ಉಳಿದ ಸಂಖ್ಯೆ ಹೇಳಿ.`, onScreen: 'ಆಯ್ಕೆಗಳು ಪರದೆಯ ಮೇಲಿವೆ. ಸಂಖ್ಯೆ ಅಥವಾ ಹೆಸರು ಹೇಳಿ.', doneRemote: 'ಎಲ್ಲಾ ವಿವರಗಳನ್ನು ತುಂಬಲಾಗಿದೆ. ಫಾರ್ಮ್‌ನ ಚಿತ್ರವನ್ನು ಪರಿಶೀಲಿಸಿ. ಸಿದ್ಧರಾದಾಗ ಕೆಳಗೆ ಪೆಟ್ಟಿಗೆಯನ್ನು ಟಿಕ್ ಮಾಡಿ ಸಬ್ಮಿಟ್ ಒತ್ತಿ.', leave: 'ಈ ಫಾರ್ಮ್ ಬಿಟ್ಟು ವೆಬ್‌ಸೈಟ್‌ನ ಮುಖಪುಟಕ್ಕೆ ಹೋಗಬೇಕೇ? ನೀವು ತುಂಬಿದ್ದು ಹೋಗಬಹುದು. ಹೌದು ಅಥವಾ ಇಲ್ಲ ಹೇಳಿ.', privacy: 'ನೀವು ಹೇಳುವುದರ ಕೆಲವು ಭಾಗ ನಿಮ್ಮನ್ನು ಅರ್ಥಮಾಡಿಕೊಳ್ಳಲು NVIDIA ದ AI ಸೇವೆಯ ಮೂಲಕ ಹೋಗುತ್ತದೆ. ಪಾಸ್‌ವರ್ಡ್ ಅಥವಾ ಕಾರ್ಡ್ ಸಂಖ್ಯೆ ಹೇಳಬೇಡಿ.', resume: n => `${n} ಪೆಟ್ಟಿಗೆಗಳು ಈಗಾಗಲೇ ತುಂಬಿವೆ. ಅವನ್ನು ಉಳಿಸಿ ಉಳಿದವನ್ನು ಮಾತ್ರ ಕೇಳುತ್ತೇನೆ.`, options: l => `ಆಯ್ಕೆಗಳು: ${l}. ಸಂಖ್ಯೆ ಅಥವಾ ಹೆಸರು ಹೇಳಿ.`, which: l => `ನೀವು ಹೇಳಿದ್ದು: ${l}. ಸಂಖ್ಯೆ ಹೇಳಿ.`, notDone: l => `ನನಗೆ ಇವನ್ನು ತುಂಬಲಾಗಲಿಲ್ಲ: ${l}. ದಯವಿಟ್ಟು ಇವನ್ನು ನೀವೇ ತುಂಬಿ, ಎಲ್ಲವನ್ನೂ ಪರಿಶೀಲಿಸಿ. ನಾನು ಯಾವುದೇ ಪೆಟ್ಟಿಗೆಯನ್ನು ಆರಿಸಿಲ್ಲ, ಸಬ್ಮಿಟ್ ಬಟನ್ ಒತ್ತುವುದಿಲ್ಲ.`,
      noForm: 'ಈ ಪುಟದಲ್ಲಿ ನನಗೆ ಯಾವುದೇ ಫಾರ್ಮ್ ಸಿಗಲಿಲ್ಲ. ಫಾರ್ಮ್ ಇರುವ ಪುಟ ತೆರೆದು ಮತ್ತೆ ಆರಂಭಿಸಿ ಒತ್ತಿ.', left: l => `ಇವನ್ನು ನೀವೇ ತುಂಬಿ: ${l}.`,
      noVoice: 'ಈ ಪಿಸಿಯಲ್ಲಿ ಕನ್ನಡ ಧ್ವನಿ ಇಲ್ಲ, ಆದ್ದರಿಂದ ನಾನು ಪ್ರಶ್ನೆಗಳನ್ನು ಬರಹದಲ್ಲಿ ಮಾತ್ರ ತೋರಿಸುತ್ತೇನೆ. Windows Settings > Time & language > Speech ನಲ್ಲಿ ಧ್ವನಿ ಸೇರಿಸಿ.',
      done: 'ಎಲ್ಲಾ ವಿವರಗಳನ್ನು ತುಂಬಲಾಗಿದೆ. ದಯವಿಟ್ಟು ಪರಿಶೀಲಿಸಿ. ನಾನು ಯಾವುದೇ ಪೆಟ್ಟಿಗೆಯನ್ನು ಆರಿಸಿಲ್ಲ, ಮತ್ತು ಸಬ್ಮಿಟ್ ಬಟನ್ ಒತ್ತುವುದಿಲ್ಲ. ಅದನ್ನು ನೀವೇ ಮಾಡಿ.',
      noMic: 'ಈ ಬ್ರೌಸರ್ ಕೇಳಲು ಸಾಧ್ಯವಿಲ್ಲ.', typeIt: 'ಫಾರ್ಮ್‌ನಲ್ಲಿ ಉತ್ತರ ಟೈಪ್ ಮಾಡಿ, ನಂತರ ಮುಂದೆ ಒತ್ತಿ.',
      micErr: c => `ನನಗೆ ಮೈಕ್ರೊಫೋನ್ ಬಳಸಲಾಗುತ್ತಿಲ್ಲ (${c}). ನನ್ನನ್ನು ಪೈಥಾನ್ ಲಾಂಚರ್ atria_voice.py ಮೂಲಕ ಆರಂಭಿಸಿ, ಏಕೆಂದರೆ ಈ ಪುಟ ಮೈಕ್ರೊಫೋನ್ ತಡೆಯುತ್ತದೆ.`}
  };
  // field = the `name` of the real input. kind: text | tel | email | drop. keep: dropdown already set on the page (India / Indian).
  const STEPS = [
    {k: 'firstName', kind: 'text', ask: {en: 'What is your first name?', hi: 'आपका पहला नाम क्या है?', kn: 'ನಿಮ್ಮ ಮೊದಲ ಹೆಸರು ಏನು?'}},
    {k: 'lastName', kind: 'text', ask: {en: 'What is your last name?', hi: 'आपका अंतिम नाम क्या है?', kn: 'ನಿಮ್ಮ ಕೊನೆಯ ಹೆಸರು ಏನು?'}},
    {k: 'mobile', kind: 'tel', ask: {en: 'Tell me your 10 digit mobile number.', hi: 'अपना 10 अंकों का मोबाइल नंबर बताइए।', kn: 'ನಿಮ್ಮ 10 ಅಂಕಿಯ ಮೊಬೈಲ್ ಸಂಖ್ಯೆ ಹೇಳಿ.'}},
    {k: 'email', kind: 'email', ask: {en: 'What is your email address?', hi: 'आपका ईमेल पता क्या है?', kn: 'ನಿಮ್ಮ ಇಮೇಲ್ ವಿಳಾಸ ಏನು?'}, hint: {en: 'Tip: spell the part after the @ sign letter by letter.', hi: 'सुझाव: @ के बाद वाला हिस्सा अक्षर-अक्षर बोलें।', kn: 'ಸಲಹೆ: @ ನಂತರದ ಭಾಗವನ್ನು ಅಕ್ಷರ ಅಕ್ಷರವಾಗಿ ಹೇಳಿ.'}},
    {k: 'state', kind: 'drop', ask: {en: 'Which state do you live in?', hi: 'आप किस राज्य में रहते हैं?', kn: 'ನೀವು ಯಾವ ರಾಜ್ಯದಲ್ಲಿ ವಾಸಿಸುತ್ತೀರಿ?'}},
    {k: 'city', kind: 'drop', ask: {en: 'Which city do you live in?', hi: 'आप किस शहर में रहते हैं?', kn: 'ನೀವು ಯಾವ ನಗರದಲ್ಲಿ ವಾಸಿಸುತ್ತೀರಿ?'}},
    {k: 'programme', kind: 'drop', ask: {en: 'Which programme level, under graduate or post graduate?', hi: 'कौन सा कोर्स, अंडर ग्रेजुएट या पोस्ट ग्रेजुएट?', kn: 'ಯಾವ ಕೋರ್ಸ್, ಅಂಡರ್ ಗ್ರಾಜುಯೇಟ್ ಅಥವಾ ಪೋಸ್ಟ್ ಗ್ರಾಜುಯೇಟ್?'}, alias: [[/under|ug|bachelor|degree/i, 'UG'], [/post|pg|master/i, 'PG']]},
    {k: 'specialization', kind: 'drop', ask: {en: 'Which specialization do you prefer?', hi: 'आप कौन सी विशेषज्ञता पसंद करते हैं?', kn: 'ನಿಮ್ಮ ಆದ್ಯತೆಯ ವಿಶೇಷತೆ ಯಾವುದು?'}}
  ];


  // ---- any website: find the form boxes on the page and turn each into a question ----
  const isAtria = () => !!document.querySelector('input[name="firstName"]') && /atriauniversity/.test(location.hostname);
  const SENSITIVE = /pass(word|code)?|otp|one[\s_-]?time|cvv|cvc|card[\s_-]?(no|num)|credit|debit|\bpin\b|captcha|aadhaa?r|\bssn\b|\bpan\b|security[\s_-]?code/i;
  const visible = el => !!(el.offsetParent || el.getClientRects().length) && getComputedStyle(el).visibility !== 'hidden';
  const clean = t => String(t || '').replace(/\*/g, ' ').replace(/[_-]+/g, ' ').replace(/\s+/g, ' ').trim().replace(/[:?]+$/, '').trim().slice(0, 60);
  function labelOf(el) {
    let t = (el.labels && el.labels[0] && el.labels[0].innerText) || el.getAttribute('aria-label') || '';
    if (!t) { const id = el.getAttribute('aria-labelledby'); if (id) t = (document.getElementById(id) || {}).innerText || ''; }
    if (!t) t = el.placeholder || '';
    if (!t) for (let p = el.parentElement, i = 0; p && i < 3 && !t; p = p.parentElement, i++) { const l = p.querySelector('label,legend'); if (l && !l.contains(el)) t = l.innerText; }
    return clean(t || el.name || el.id);
  }
  function groupLabel(radio) { // the question a group of round buttons answers ("Gender"), not one button's own word ("Male")
    const legend = radio.closest('fieldset') && radio.closest('fieldset').querySelector('legend');
    if (legend) return clean(legend.innerText);
    for (let p = radio.parentElement, i = 0; p && i < 4; p = p.parentElement, i++) {
      const l = [...p.querySelectorAll('label,legend,span,strong,b')].find(x => !x.querySelector('input') && !(x.htmlFor && document.getElementById(x.htmlFor) && document.getElementById(x.htmlFor).type === 'radio') && clean(x.innerText).length > 1);
      if (l) return clean(l.innerText);
    }
    return clean(radio.getAttribute('aria-label') || radio.name || 'Choose one');
  }
  const askFor = (label, opts) => ({
    en: 'Please tell me: ' + label + '.' + (opts ? ' Options: ' + opts + '.' : ''),
    hi: 'कृपया बताइए: ' + label + '।' + (opts ? ' विकल्प: ' + opts + '।' : ''),
    kn: 'ದಯವಿಟ್ಟು ಹೇಳಿ: ' + label + '.' + (opts ? ' ಆಯ್ಕೆಗಳು: ' + opts + '.' : '')
  });
  const MONTHS = ['january', 'february', 'march', 'april', 'may', 'june', 'july', 'august', 'september', 'october', 'november', 'december'];
  function toDate(said) { // "15 august 1999" / "15 8 1999" / "1999-08-15" -> 1999-08-15
    const w = String(said).toLowerCase().replace(/(\d)(st|nd|rd|th)\b/g, '$1').split(/[\s,\/.-]+/).filter(Boolean); const nums = [];
    for (const t of w) { const m = MONTHS.findIndex(x => x.startsWith(t.slice(0, 3)) && t.length >= 3); if (m >= 0) nums.push(m + 1); else if (/^\d+$/.test(t)) nums.push(+t); }
    if (nums.length !== 3) return null; let [d, m, y] = nums; if (d > 31) [y, m, d] = nums; if (y < 100) y += 1900; if (m > 12 || d > 31) return null;
    return y + '-' + String(m).padStart(2, '0') + '-' + String(d).padStart(2, '0');
  }
  const NUMW = {zero: 0, oh: 0, one: 1, two: 2, three: 3, four: 4, five: 5, six: 6, seven: 7, eight: 8, nine: 9, ten: 10, eleven: 11, twelve: 12, fifteen: 15, twenty: 20, thirty: 30, forty: 40, fifty: 50};
  function toTime(said) { // "6 30 pm" / "six thirty" / "18:45" -> 18:30
    const t = String(said).toLowerCase(), pm = /\bp\.?\s?m\b/.test(t), am = /\ba\.?\s?m\b/.test(t), nums = [];
    for (const w of t.replace(/[:.]/g, ' ').split(/[\s-]+/)) { if (/^\d+$/.test(w)) nums.push(+w); else if (w in NUMW) nums.push(NUMW[w]); }
    if (!nums.length) return null;
    let h = nums[0], m = nums.slice(1).reduce((a, b) => a + b, 0);
    if (nums.length === 1 && h > 24) { m = h % 100; h = Math.floor(h / 100); }
    if (pm && h < 12) h += 12; if (am && h === 12) h = 0;
    return h > 23 || m > 59 ? null : String(h).padStart(2, '0') + ':' + String(m).padStart(2, '0');
  }
  // Returns {steps, skipped}. Passwords, card / OTP / Aadhaar boxes and checkboxes are never filled: they are listed for the user.
  function buildSteps() {
    if (isAtria()) return {steps: STEPS, skipped: []};
    const steps = [], skipped = [], radios = new Set();
    for (const el of document.querySelectorAll('input,textarea,select')) {
      const type = (el.type || '').toLowerCase();
      if (el.disabled || el.readOnly || !visible(el) || host.contains(el)) continue;
      if (['hidden', 'submit', 'button', 'reset', 'image', 'file', 'color', 'range', 'search'].includes(type)) continue;
      // site menus are not the form: language pickers, search boxes, dark-mode switches in the header or footer
      if (el.closest('nav,header,footer,[role=search],[role=navigation],[role=banner]') || /^(lang|language|lan|locale)$|search|theme|dark|font.?size/i.test(el.name || el.id || '')) continue;
      const label = type === 'radio' ? groupLabel(el) : labelOf(el);
      if (/^search|search for|dark mode|light mode|theme|^language$|font size/i.test(label)) continue;
      if (type === 'checkbox') { if (!skipped.includes(label)) skipped.push(label); continue; }
      if (type === 'password' || SENSITIVE.test([label, el.name, el.id, el.autocomplete].join(' ')) || /^cc-/.test(el.autocomplete || '')) { skipped.push(label); continue; }
      if (type === 'radio') {
        if (radios.has(el.name)) continue; radios.add(el.name);
        const group = [...document.querySelectorAll('input[type=radio]')].filter(r => r.name === el.name && visible(r));
        const names = group.map(r => clean((r.labels && r.labels[0] && r.labels[0].innerText) || r.value));
        steps.push({kind: 'radio', el, label, group, names, ask: askFor(label, names.slice(0, 5).join(', '))}); continue;
      }
      const base = {el, label, confirm: type === 'email' || type === 'tel' || /name/i.test(label)};
      if (el.tagName === 'SELECT') { const names = [...el.options].map(o => o.text.trim()).filter(t => t && !/^select|^choose|^--/i.test(t)); steps.push({...base, kind: 'nselect', names, confirm: false, ask: askFor(label, names.slice(0, 5).join(', '))}); }
      else { // many government forms mark mobile, phone and pincode boxes as plain text: go by the label too, so "nine eight..." becomes digits
        const kind = type === 'email' || /e-?mail/i.test(label) ? 'email' : type === 'tel' || /mobile|phone|contact no|whatsapp/i.test(label) ? 'tel' : type === 'number' || /pin ?code|postal code|zip/i.test(label) ? 'num' : type === 'date' ? 'date' : type === 'time' ? 'time' : 'text';
        steps.push({...base, kind, confirm: base.confirm || kind === 'tel' || kind === 'email', ask: askFor(label)});
      }
    }
    return {steps, skipped};
  }

  // ---- helpers that work on the real page ----
  const norm = s => String(s || '').toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim();
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  const input = n => document.querySelector(`input[name="${n}"]`);
  async function until(fn, ms = 6000) { const t = Date.now(); while (Date.now() - t < ms) { const v = fn(); if (v) return v; await sleep(120); } return null; }
  function setInput(el, v) { // React ignores el.value = ...; use the native setter and fire the events
    const proto = el.tagName === 'TEXTAREA' ? HTMLTextAreaElement.prototype : HTMLInputElement.prototype;
    Object.getOwnPropertyDescriptor(proto, 'value').set.call(el, v);
    el.dispatchEvent(new Event('input', {bubbles: true})); el.dispatchEvent(new Event('change', {bubbles: true}));
  }
  const DIGITS = {zero: 0, oh: 0, one: 1, two: 2, to: 2, too: 2, three: 3, four: 4, for: 4, five: 5, six: 6, seven: 7, eight: 8, ate: 8, nine: 9};
  function toDigits(s) {
    let out = '', times = 1;
    for (const t of String(s).toLowerCase().split(/[\s,-]+/)) {
      if (t === 'double') { times = 2; continue; } if (t === 'triple') { times = 3; continue; }
      const d = t in DIGITS ? String(DIGITS[t]) : t.replace(/\D/g, '');
      out += d.length === 1 ? d.repeat(times) : d; times = 1;
    }
    return out;
  }
  // Letter names as Chrome writes them when someone spells: "tea aitch ay em em eye" = thammi
  const LETTERS = {ay: 'a', bee: 'b', be: 'b', see: 'c', sea: 'c', dee: 'd', ee: 'e', eff: 'f', gee: 'g', aitch: 'h', eye: 'i', jay: 'j', kay: 'k', el: 'l', ell: 'l', em: 'm', en: 'n', oh: 'o', pee: 'p', cue: 'q', queue: 'q', are: 'r', ess: 's', tea: 't', you: 'u', vee: 'v', ex: 'x', why: 'y', zed: 'z', zee: 'z'};
  const SYMBOLS = {dot: '.', period: '.', point: '.', underscore: '_', dash: '-', hyphen: '-', minus: '-'};
  // Spoken tokens -> text. "double m" -> mm. Single letters, letter names, digits and (for email) symbols become characters.
  function spellJoin(text, symbols) {
    const out = []; let times = 1;
    for (const t of String(text).toLowerCase().replace(/[.,]+(?=\s|$)/g, ' ').split(/[\s-]+/)) {
      if (!t) continue;
      if (t === 'double') { times = 2; continue; } if (t === 'triple') { times = 3; continue; }
      let c = t;
      if (symbols && t in SYMBOLS) c = SYMBOLS[t]; else if (t in LETTERS) c = LETTERS[t]; else if (t in DIGITS) c = String(DIGITS[t]);
      out.push(c.length === 1 ? c.repeat(times) : c); times = 1;
    }
    return out.join('');
  }
  // True when the words are mostly single letters / letter names, i.e. the person is spelling.
  const looksSpelled = s => { const w = String(s).toLowerCase().replace(/[.,]/g, ' ').split(/\s+/).filter(x => x && x !== 'double' && x !== 'triple'); return w.length >= 3 && w.filter(x => x.length === 1 || x in LETTERS).length / w.length >= 0.7; };
  function toEmail(s) {
    let t = String(s).toLowerCase().trim();
    if (t.includes('@')) return t.replace(/\s+/g, ''); // Chrome already wrote the @ sign
    t = t.replace(/\b(at\s+the\s+rate(\s+of)?|at\s+rate|add\s+the\s+rate|at\s+sign|attherate)\b/g, ' @ ');
    if (!t.includes('@')) { const w = t.split(/\s+/), k = w.indexOf('at'); if (k > 0 && k === w.lastIndexOf('at')) { w[k] = '@'; t = w.join(' '); } } // a lone "at" between words
    return t.split('@').map(part => spellJoin(part, true)).join('@');
  }
  // Pick the dropdown option that best matches what was said. Returns the option text, or null.
  const compact = t => String(t || '').toLowerCase().replace(/[^a-z0-9]/g, '');
  const NUMS = {one: 1, two: 2, to: 2, too: 2, three: 3, four: 4, for: 4, five: 5, six: 6, seven: 7, eight: 8, nine: 9, ten: 10};
  function numberIn(t) { // "2", "two", "option two" -> 2, so a person can answer with the number that was read out
    const m = String(t).toLowerCase().match(/^\W*(?:option|number|no|choice)?\W*(\d{1,2}|one|two|to|too|three|four|for|five|six|seven|eight|nine|ten)\W*$/);
    return m ? (/^\d/.test(m[1]) ? +m[1] : NUMS[m[1]]) : 0;
  }
  const numbered = list => list.map((x, k) => (k + 1) + ', ' + x).join('. ');
  const same = (a, b) => a === b || (a.length >= 4 && b.startsWith(a)) || (b.length >= 4 && a.startsWith(b)); // science / sciences
  // Which options fit what was said? One = sure. Several = ask which. None = read the options out.
  function matchOptions(texts, said, alias) {
    for (const [re, to] of alias || []) if (re.test(said)) { const t = texts.find(x => norm(x) === norm(to)); if (t) return [t]; }
    const heard = String(said).replace(/\bph\.?\s?d\b|doctorate/gi, 'ph d'), s = norm(heard), cs = compact(heard); if (!s) return [];
    const words = s.split(' ').filter(w => w.length > 2); let top = 0; const scored = [];
    for (const t of texts) {
      const n = norm(t), cn = compact(t); let sc = 0;
      if (n === s) sc = 100;
      else if (cs.length >= 3 && (cn.includes(cs) || (cs.includes(cn) && cn.length >= 3))) sc = 50 + Math.min(cn.length, 20);
      else sc = n.split(' ').filter(w => w.length > 2 && words.some(u => same(w, u))).length * 10;
      scored.push([t, sc]); top = Math.max(top, sc);
    }
    return top > 0 ? scored.filter(x => x[1] === top).map(x => x[0]) : [];
  }
  const bestOption = (texts, said, alias) => matchOptions(texts, said, alias)[0] || null;
  let lastList = [], ambiguous = [], pending = []; // pending = the numbered list the person was just read
  async function pickDropdown(name, said, alias) {
    const wrap = input(name).parentElement, btn = wrap.querySelector('button[aria-haspopup="listbox"]');
    if (!await until(() => !btn.disabled)) return null; // city / specialization unlock only after the one before
    btn.click();
    const items = await until(() => { const l = [...wrap.querySelectorAll('div.cursor-pointer')]; return l.length ? l : null; }, 4000);
    if (!items) return null;
    const texts = items.map(i => i.innerText.trim()); lastList = texts; ambiguous = [];
    const n = numberIn(said), ties = n && pending.length && n <= pending.length ? [pending[n - 1]] : matchOptions(texts, said, alias);
    const pick = ties.length === 1 ? ties[0] : null; if (ties.length > 1) ambiguous = ties; // several fit: do not guess
    const el = pick && items.find(i => i.innerText.trim() === pick);
    if (el) el.click(); else if (btn.getAttribute('aria-expanded') === 'true') btn.click();
    if (!el || !await until(() => input(name).value, 2000)) return null; // the page must show it chosen
    pending = []; return pick;
  }
  async function peekOptions(name) { // open a small dropdown, read its choices, close it again
    const wrap = input(name).parentElement, btn = wrap.querySelector('button[aria-haspopup="listbox"]');
    if (!btn || !await until(() => !btn.disabled, 3000)) return [];
    btn.click(); const items = await until(() => { const l = [...wrap.querySelectorAll('div.cursor-pointer')]; return l.length ? l : null; }, 3000);
    const texts = items ? items.map(i => i.innerText.trim()) : [];
    if (btn.getAttribute('aria-expanded') === 'true') btn.click(); await sleep(250); return texts;
  }
  const stepName = st => st.label || LABELS[st.k] || st.k;
  const optionsOf = step => step.kind === 'drop' ? (pending.length ? pending : lastList) : step.names;
  async function think(step, said) { // asks the brain (python side); null = no brain / no answer -> the fixed rules go on
    const choice = ['drop', 'nselect', 'radio'].includes(step.kind), options = optionsOf(step);
    try {
      const d = await Promise.race([window.__think({lang, site: location.hostname, said, field: {label: stepName(step), kind: choice ? 'choice' : step.kind, options: choice && options && options.length <= 12 ? options : undefined},
        talk, done: allSteps.filter(filled).map(stepName), left: allSteps.filter(s => s !== step && !filled(s)).map(stepName)}), sleep(9000).then(() => null)]); // never wait long for it
      return d && typeof d === 'object' ? d : null;
    } catch (e) { return null; }
  }
  async function applyAnswer(step, said, spell) { // returns the text now shown in the box, or null
    const el = step.el || input(step.k);
    if (step.kind === 'drop') return pickDropdown(step.k, said, step.alias);
    // a dropdown's list is read when it is asked: State and District only fill in after Country and State are chosen
    if (step.kind === 'nselect') { step.names = [...el.options].map(o => o.text.trim()).filter(t => t && !/^select|^choose|^--/i.test(t)); const num = numberIn(said), pick = num && pending.length && num <= pending.length ? pending[num - 1] : bestOption(step.names, said); if (!pick) return null; const o = [...el.options].find(x => x.text.trim() === pick); Object.getOwnPropertyDescriptor(HTMLSelectElement.prototype, 'value').set.call(el, o.value); el.dispatchEvent(new Event('input', {bubbles: true})); el.dispatchEvent(new Event('change', {bubbles: true})); return pick; }
    if (step.kind === 'radio') { const num = numberIn(said), i = step.names.indexOf(num && pending.length && num <= pending.length ? pending[num - 1] : bestOption(step.names, said)); if (i < 0) return null; step.group[i].click(); return step.names[i]; }
    if (step.kind === 'date') { const d = toDate(said); if (!d) return null; setInput(el, d); return d; }
    if (step.kind === 'time') { const d = toTime(said); if (!d) return null; setInput(el, d); return d; }
    if (step.kind === 'num') { const v = toDigits(said) || said.replace(/[^\d.]/g, ''); if (!v) return null; setInput(el, v); return v; }
    let v = said.trim();
    if (step.kind === 'tel') { v = toDigits(said); v = isAtria() ? v.slice(-10) : v; if (isAtria() ? v.length !== 10 : v.length < 6) return null; }
    if (step.kind === 'email') { v = toEmail(said); if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(v)) return null; }
    if (step.kind === 'text') { if (spell || looksSpelled(v)) v = spellJoin(v, false); v = v.replace(/\b\w/g, c => c.toUpperCase()); }
    setInput(el, v); return v;
  }

  // ---- speech ----
  let lang = 'en', running = false, ctl = null, rec = null, allSteps = [], redo = false, talk = []; // talk = the last few things said to the brain and its replies, so it remembers the chat
  const T = () => TXT[lang];
  const hasVoice = () => lang === 'en' || !!window.__speak || speechSynthesis.getVoices().some(v => v.lang.toLowerCase().startsWith(lang));
  async function say(text) {
    if ((lang !== 'en' || window.__remote) && window.__speak) { try { await window.__speak(text, lang); return; } catch (e) {} } // Hindi / Kannada from the Python launcher; in remote mode every sentence is spoken on the person's own phone
    return new Promise(res => {
      if (!('speechSynthesis' in window) || !hasVoice()) return res(); // no voice for this language: the text stays on the panel
      speechSynthesis.cancel();
      const u = new SpeechSynthesisUtterance(text); u.lang = SPEECH[lang]; u.rate = 1.15;
      const done = () => res(); u.onend = done; u.onerror = done; setTimeout(done, 20000);
      setTimeout(() => speechSynthesis.speak(u), 150); // Chrome drops speech started right after cancel()
    });
  }
  // The apply-now page forbids the microphone (Permissions-Policy: microphone=()), so listening happens in a separate
  // local window that atria_voice.py opens; it reaches us as window.__listen. Without it we try the page's own mic, which Atria blocks.
  let lastErr = null;
  const FATAL = /not-allowed|service-not-allowed|audio-capture|network|language-not-supported/;
  const canListen = () => !!(window.__listen || REC);
  async function listen(code = 'en-IN', slow = false) {
    lastErr = null;
    if (window.__listen) { const r = await window.__listen(code, slow); if (r && r.text) return r.text; lastErr = (r && r.error) || 'no-speech'; return null; }
    return new Promise(res => {
      rec = new REC(); rec.lang = code; rec.interimResults = false; rec.maxAlternatives = 1; // answers (names, email, places) are English text; yes/no use the chosen language
      let got = null; rec.onresult = e => { got = e.results[0][0].transcript; };
      rec.onend = () => { if (got === null && !lastErr) lastErr = 'no-speech'; res(got); }; rec.onerror = e => { lastErr = e.error; };
      try { rec.start(); } catch (e) { lastErr = 'start-failed'; res(null); }
      setTimeout(() => { try { rec.stop(); } catch (e) {} }, 9000);
    });
  }
  const YES = /\b(yes|yeah|yep|correct|right|ok|okay|haan|han|sahi)\b|हाँ|हां|सही|ಹೌದು|ಸರಿ/i, NO = /\b(no|nope|wrong|nahi|nahin)\b|नहीं|नही|ಇಲ್ಲ|ತಪ್ಪು/i;

  // ---- panel (shadow DOM so the page's CSS cannot touch it) ----
  const host = document.createElement('div'), root = host.attachShadow({mode: 'open'});
  root.innerHTML = `<style>
    .p{position:fixed;right:16px;bottom:16px;width:330px;max-width:calc(100vw - 32px);background:#111;color:#fff;border-radius:16px;padding:14px;font:14px/1.4 Segoe UI,Arial,sans-serif;box-shadow:0 10px 30px rgba(0,0,0,.35);z-index:2147483647}
    .h{display:flex;gap:6px;margin-bottom:10px}.h button{flex:1;padding:7px;border-radius:99px;border:1px solid #555;background:transparent;color:#fff;font-weight:600;cursor:pointer}
    .h button[aria-pressed=true]{background:#fab932;border-color:#fab932;color:#1a1200}
    .c{background:#222;border-radius:10px;padding:10px;min-height:48px;margin-bottom:10px;font-size:15px}.c small{display:block;color:#fab932;margin-top:4px}
    .r{display:flex;gap:6px}.r button{flex:1;padding:10px;border:0;border-radius:10px;font-weight:700;cursor:pointer;background:#fff;color:#111}
    .r .go{background:#fab932}.on{background:#e5484d!important;color:#fff!important}
  </style><div class="p" role="region" aria-label="Voice assistant">
    <div class="h"><button data-l="en" aria-pressed="true">English</button><button data-l="hi" aria-pressed="false">हिन्दी</button><button data-l="kn" aria-pressed="false">ಕನ್ನಡ</button></div>
    <div class="c" aria-live="polite"><span id="cap"></span><small id="st"></small></div>
    <div class="r"><button class="go" id="go"></button><button id="again"></button><button id="next"></button></div></div>`;
  const $ = id => root.getElementById(id);
  function ui() { $('go').textContent = running ? T().stop : T().start; $('again').textContent = T().again; $('next').textContent = T().next;
    root.querySelectorAll('[data-l]').forEach(b => b.setAttribute('aria-pressed', b.dataset.l === lang)); if (!running) $('cap').textContent = T().idle + (window.__think ? ' ' + T().privacy : ''); }
  const cap = (t, s = '') => { $('cap').textContent = t; $('st').textContent = s; };
  const hear = () => { $('go').classList.add('on'); $('st').textContent = T().listening; };
  const quiet = () => { $('go').classList.remove('on'); };
  function stopMic() { try { rec && rec.abort(); } catch (e) {} try { window.__stopListen && window.__stopListen(); } catch (e) {} } // also stops the listener in the microphone window
  function stopAll() { running = false; stopMic(); speechSynthesis.cancel(); if (ctl) ctl('stop'); ui(); }

  // One question: ask, listen, fill, confirm. Buttons can cut in at any time through `ctl`.
  const wait = () => new Promise(r => { ctl = r; }); // wait for the Repeat / Next buttons
  const heardOrButton = async (code, slow) => { hear(); const r = await Promise.race([listen(code, slow), wait()]); ctl = null; quiet(); return r; };
  function fatal() { const m = T().micErr(lastErr); stopAll(); cap(m); say(m); }
  const val = st => st.kind === 'radio' ? (((r) => r ? (r.value || 'on') : '')(st.group.find(r => r.checked))) : (st.el ? st.el.value : ((input(st.k) || {}).value || ''));
  // The assistant's eyes: when the person types or clicks in the box being asked, it sees the value appear and moves on instead of asking again.
  // Only real (trusted) events count, so the assistant's own filling never triggers it.
  function watchTyping(step) {
    let t = 0;
    const inside = n => step.kind === 'radio' ? step.group.includes(n) : step.kind === 'drop' ? (input(step.k).parentElement || document.body).contains(n) : (() => { const el = step.el || input(step.k); return !!el && el.contains(n); })();
    const on = e => {
      if (!e.isTrusted || !running || !inside(e.target)) return;
      clearTimeout(t); t = setTimeout(() => { if (val(step)) { step.typed = true; stopMic(); ctl && ctl('typed'); } }, e.type === 'click' ? 600 : 1300); // wait until they stop typing
    };
    document.addEventListener('input', on, true); document.addEventListener('click', on, true);
    return {stop() { clearTimeout(t); document.removeEventListener('input', on, true); document.removeEventListener('click', on, true); }};
  }
  async function oneStep(step) { step.typed = false; const w = watchTyping(step); try { await oneStep0(step); } finally { w.stop(); } }
  const COMMAND = /\b(skip|next|home|repeat|help|stop|back|again|what|why|how|who|where|when|which|can|could|should|tell|joke|hello|hi|hey|thanks?)\b|\?/i;
  // The brain costs about a second, so plain answers ("Asha", a phone number, an email) go straight to our own parsers.
  const needsBrain = (step, said) => COMMAND.test(said) || /[^\u0000-ɏ\s]/.test(said) || (step.kind === 'text' && String(said).trim().split(/\s+/).length > 2);
  async function oneStep0(step) {
    let misses = 0, short = false, spell = false;
    for (let tries = 0; running && tries < 8; tries++) {
      const q = step.ask[lang];
      if (short) short = false;
      else { // small dropdowns (programme, specialization): read the real choices out, so nobody has to guess
        let opts = '';
        if (step.kind === 'drop' && (step.k === 'programme' || step.k === 'specialization')) { const l = await peekOptions(step.k); if (l.length && l.length <= 8) { pending = l; opts = l.length <= 3 ? T().options(numbered(l)) : T().onScreen; cap(q, numbered(l)); } }
        if (!opts) cap(q, step.hint ? step.hint[lang] : ''); await say(opts ? q + ' ' + opts : q);
      } // after a miss, only the short message was spoken
      if (!running) return;
      if (redo) { redo = false; continue; } // the language was changed while speaking: ask again in the new one
      if (step.typed) { cap(val(step)); return; } // they typed it themselves while the question was spoken
      let said = null;
      if (canListen() && misses < 2) {
        said = await heardOrButton(undefined, ['tel', 'num'].includes(step.kind)); if (!running) return;
        if (said === null && lastErr && FATAL.test(lastErr)) return fatal(); // say what is wrong once; do not keep going
      } else { cap(q, T().typeIt); said = await wait(); ctl = null; if (!running) return; }
      if (said === 'typed' || step.typed) { cap(val(step)); return; } // they filled it themselves: accept it, do not ask again
      if (said === 'next') return; if (said === 'again') { misses = 0; redo = false; tries--; continue; }
      if (!said) { misses++; if (misses < 2) { cap(T().noHear); await say(T().noHear); short = true; } continue; } // after 2 misses: wait for typing + Next
      misses = 0;
      if (step.kind === 'tel' && typeof said === 'string' && !COMMAND.test(said)) { // "9 8 7 6 ... 5 4 3 2 1 0" can arrive in pieces: ask only for the rest
        let d = toDigits(said);
        for (let k = 0; running && d.length > 0 && d.length < 10 && k < 3; k++) {
          const m = T().more(d.split('').join(' ')); cap(d, m); await say(m);
          const rest = await heardOrButton(undefined, true); if (!running) return;
          if (typeof rest !== 'string' || ['next', 'again', 'typed'].includes(rest)) break;
          d += toDigits(rest);
        }
        if (d) said = d;
      }
      const choice = ['drop', 'nselect', 'radio'].includes(step.kind);
      ambiguous = [];
      let shown = choice ? await applyAnswer(step, said, spell) : null, brained = false; // dropdowns: our own matcher first, it knows the real options
      if (shown === null && window.__think && !spell && !(choice && ambiguous.length) && (choice || needsBrain(step, said)) && !(typeof said === 'string' && said.length > 200)) { // the brain: what did they mean?
        const d = await think(step, said);
        if (d && d.intent === 'skip') { cap(said, T().skipped); return; }
        if (d && d.intent === 'home') { // leaving the page can lose what is typed: only after a clear yes
          const m = T().leave; cap(said, m); await say(m); const yn = await heardOrButton(SPEECH[lang]); if (!running) return;
          if (typeof yn === 'string' && YES.test(yn)) { running = false; location.href = location.origin + '/'; return; }
          continue;
        }
        if (d && d.intent === 'repeat') { if (d.say && (/\?/.test(said) || /[^\u0000-\u024f\s]/.test(said))) { talk.push([said, d.say]); talk = talk.slice(-4); cap(said, d.say); await say(d.say); } continue; } // the question is asked again in full
        if (d && (d.intent === 'help' || d.intent === 'chat')) { talk.push([said, d.say]); talk = talk.slice(-4); cap(said, d.say); await say(d.say); continue; } // answer them, then ask again
        // A plain text answer must really come from what was said ("my name is Asha" -> "Asha"). Email, phone and dates are rewritten, so those cannot be checked this way.
        const asking = step.kind === 'text' && (/^\s*(where|what|how|why|when|who|which|can|could|should|help|is|do|does|will)\b|\?/i.test(said) || /[^\u0000-\u024f\s]/.test(said)); // a question is never a name
        if (d && d.intent === 'answer' && asking) { const m = d.say || T().noCatch; cap(said, m); await say(m); continue; }
        const grounded = step.kind !== 'text' || (compact(d && d.value).length > 0 && compact(said).includes(compact(d && d.value)));
        if (d && d.intent === 'answer' && grounded) { said = d.value; brained = true; }
      }
      if (shown === null && (!choice || brained) && !(step.kind === 'text' && !brained && /[^\u0000-\u024f\s]/.test(said))) { ambiguous = []; shown = await applyAnswer(step, said, spell); } // Kannada / Hindi script is never typed into a name box
      if (shown === null) {
        const list = !choice ? [] : ambiguous.length ? ambiguous : step.kind === 'drop' ? lastList : step.names || [];
        if (choice && list.length && list.length <= 10) { // say what the choices are, never just "not found"
          pending = list; const m = list.length <= 3 ? (ambiguous.length ? T().which : T().options)(numbered(list)) : T().onScreen; cap(m, numbered(list)); await say(m); short = true; continue;
        }
        const m = choice ? T().noMatch : T().noCatch; cap(said, m); await say(m); short = true; continue;
      }
      if (!(step.kind === 'tel' || step.kind === 'email')) { cap(shown); return; } // easy-to-mishear answers are confirmed; the rest show in the box, say Repeat to redo
      const sure = T().sure(shown); cap(shown, sure); await say(sure); if (!running) return;
      const yn = await heardOrButton(SPEECH[lang]); if (!running) return;
      if (typeof yn === 'string' && NO.test(yn)) { // "no": ask again, spelling this time. Silence or "yes": keep it
        spell = true; short = true; cap(T().spell); await say(T().spell); continue;
      }
      return;
    }
  }
  const LABELS = {firstName: 'First name', lastName: 'Last name', mobile: 'Mobile number', email: 'Email', state: 'State', city: 'City', programme: 'Programme', specialization: 'Specialization'};
  const filled = st => !!val(st);
  async function run() {
    running = true; redo = false; ui();
    const {steps, skipped} = buildSteps(); allSteps = steps;
    if (!steps.length) { const m = T().noForm; cap(m); await say(m); running = false; $('go').textContent = T().start; return; }
    if (!hasVoice()) { cap(T().noVoice); await sleep(4500); } // shown, not spoken
    if (window.__prefetch && lang !== 'en') window.__prefetch(steps.map(st => st.ask[lang]), lang); // make the voices now, not when each question comes
    await say(T().greet);
    const c = isAtria() && input('country'), n = isAtria() && input('nationality');
    if (c && n && c.value && n.value) cap(T().keep(c.value, n.value)); // shown, not spoken: it is already filled
    const done0 = steps.filter(filled).length; // the assistant looks at the screen first: boxes already filled are kept, not asked again
    if (done0) { const m = T().resume(done0); cap(m); await say(m); }
    for (const step of steps) { if (!running) return; if (filled(step)) continue; if (step.el) step.el.scrollIntoView({block: 'center', behavior: 'smooth'}); await oneStep(step); }
    if (!running) return;
    const box = document.getElementById('consent-checkbox');
    if (box) { box.scrollIntoView({block: 'center', behavior: 'smooth'}); box.style.outline = '4px solid #fab932'; }
    const missing = steps.filter(st => !filled(st)).map(stepName);
    const m = (missing.length ? T().notDone(missing.join(', ')) : window.__remote ? T().doneRemote : T().done) + (skipped.length ? ' ' + T().left(skipped.slice(0, 6).join(', ')) : '');
    cap(m); await say(m); running = false; $('go').textContent = T().start; // keep the last message on the panel
  }

  root.addEventListener('click', e => {
    const b = e.target.closest('button'); if (!b) return;
    if (b.dataset.l) {
      const was = lang; lang = b.dataset.l; ui();
      if (running && lang !== was) { // keep the place: stop talking, ask the current question again in the new language
        redo = true; stopMic(); try { speechSynthesis.cancel(); } catch (x) {}
        if (window.__prefetch && lang !== 'en') window.__prefetch(allSteps.map(st => st.ask[lang]), lang);
        ctl && ctl('again');
      }
      return;
    }
    if (b.id === 'go') { running ? stopAll() : run(); }
    else if (b.id === 'again') { stopMic(); ctl && ctl('again'); }
    else if (b.id === 'next') { stopMic(); ctl && ctl('next'); }
  });

  window.__atriaVoice = {SENSITIVE, STEPS, TXT, buildSteps, toDate, toTime, matchOptions, numberIn, norm, bestOption, toDigits, toEmail, spellJoin, looksSpelled, setInput, pickDropdown, applyAnswer, input};
  if (window.__initLang) window.__initLang().then(l => { lang = l; ui(); }).catch(() => {}); // the language chosen on the start page
  const mount = () => { if (!host.isConnected && document.body) { document.documentElement.appendChild(host); ui(); } };
  new MutationObserver(mount).observe(document, {childList: true, subtree: true});
  document.addEventListener('DOMContentLoaded', mount); mount();
})();
