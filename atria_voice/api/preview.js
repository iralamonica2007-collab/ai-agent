// FILE: atria_voice/api/preview.js  (Raju)
// What it does : On the online preview (Vercel) there is no Python server, so this stands in for it.
//                Guests can come in (name, gender, age), kept in a cookie for one day, because a guest needs no account.
//                Email/phone sign-in and the voice assistant explain that they run on the person's own computer.
// The real app (accounts, the voice assistant) runs with: python atria_voice/server.py
const WHERE = 'This is the online preview of FormMitra. Email and phone sign-in and the voice assistant run on your own computer: ' +
  'download it from github.com/iralamonica2007-collab/ai-agent and double-click start_voice_assistant.bat. You can continue as a guest here.';
const GENDERS = ['female', 'male', 'other', 'prefer not to say'];
const DAY = 24 * 3600;
// shortcut: the guest cookie is not signed, so a guest could edit their own name in it. It grants nothing beyond a guest view; sign it when real accounts come online.
const COOKIE = 'fm_guest';

function readGuest(req) {
  const m = (req.headers.cookie || '').match(/(?:^|;\s*)fm_guest=([^;]+)/);
  if (!m) return null;
  try {
    const g = JSON.parse(Buffer.from(m[1], 'base64url').toString('utf8'));
    return typeof g.name === 'string' && GENDERS.includes(g.gender) && Number.isInteger(g.age) ? g : null;
  } catch (e) { return null; }
}

function checkGuest(body) {
  const name = String(body.name || '').replace(/\s+/g, ' ').trim();
  if (name.length < 2 || name.length > 60) return {error: 'Enter your name (2 to 60 letters).'};
  const gender = String(body.gender || '').trim().toLowerCase();
  if (!GENDERS.includes(gender)) return {error: 'Choose your gender.'};
  const age = Number(String(body.age || '').trim());
  if (!Number.isInteger(age)) return {error: 'Enter your age in numbers.'};
  if (age < 5 || age > 120) return {error: 'Enter an age between 5 and 120.'};
  return {guest: {name, gender, age, lang: ['en', 'hi', 'kn'].includes(body.lang) ? body.lang : 'en'}};
}

const asUser = g => ({id: 0, name: g.name, email: null, phone: null, method: 'guest', isGuest: true, lang: g.lang || 'en', created: g.created || 0, gender: g.gender, age: g.age});
const setGuest = (res, g) => res.setHeader('Set-Cookie', `${COOKIE}=${Buffer.from(JSON.stringify(g)).toString('base64url')}; HttpOnly; Secure; SameSite=Strict; Path=/; Max-Age=${DAY}`);
const clearGuest = res => res.setHeader('Set-Cookie', `${COOKIE}=; HttpOnly; Secure; SameSite=Strict; Path=/; Max-Age=0`);

async function readBody(req) {
  if (req.body && typeof req.body === 'object') return req.body; // Vercel parses JSON bodies
  let raw = '';
  for await (const chunk of req) { raw += chunk; if (raw.length > 10000) break; }
  try { const b = JSON.parse(raw || '{}'); return b && typeof b === 'object' ? b : {}; } catch (e) { return {}; }
}

module.exports = async (req, res) => {
  const path = (req.url || '').split('?')[0];
  const send = (obj) => { res.setHeader('Content-Type', 'application/json; charset=utf-8'); res.setHeader('Cache-Control', 'no-store'); res.end(JSON.stringify(obj)); };
  const guest = readGuest(req);
  if (req.method === 'GET') {
    if (path.endsWith('/api/config')) return send({googleClientId: null, demoCode: false, preview: true});
    if (path.endsWith('/api/me')) return send({user: guest ? asUser(guest) : null, history: []});
    return send({ok: false, error: 'Not found.'});
  }
  // the same rule as the real server: only our own pages, only JSON
  const origin = req.headers.origin, host = req.headers.host;
  if ((origin && origin.split('://').pop() !== host) || !String(req.headers['content-type'] || '').includes('application/json')) return send({ok: false, error: 'Not allowed.'});
  const body = await readBody(req);
  if (path.endsWith('/api/guest')) {
    const r = checkGuest(body);
    if (r.error) return send({ok: false, error: r.error});
    setGuest(res, {...r.guest, created: Math.floor(Date.now() / 1000)});
    return send({ok: true});
  }
  if (path.endsWith('/api/signout') || path.endsWith('/api/delete-account')) { clearGuest(res); return send({ok: true}); }
  if (path.endsWith('/api/profile') && guest) { // a guest can only change the language
    const g = {...guest, lang: ['en', 'hi', 'kn'].includes(body.lang) ? body.lang : guest.lang};
    setGuest(res, g);
    return send({ok: true, user: asUser(g)});
  }
  if (path.endsWith('/api/open')) { // the assistant needs the person's own Chrome and microphone: the page shows how to run it
    if (!guest) return send({ok: false, error: 'Please sign in first.'});
    let link; try { link = new URL(/^[a-z]+:\/\//i.test(String(body.url || '').trim()) ? String(body.url).trim() : 'https://' + String(body.url || '').trim()); } catch (e) { link = null; }
    if (!link || !['http:', 'https:'].includes(link.protocol) || !link.hostname.includes('.')) return send({ok: false, error: 'That is not a website link. Example: https://example.gov.in/apply'});
    return send({ok: false, needsApp: true, url: link.href});
  }
  return send({ok: false, error: WHERE});
};

module.exports.checkGuest = checkGuest; // for the tests
