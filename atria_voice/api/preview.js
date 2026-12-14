// FILE: atria_voice/api/preview.js  (Raju)
// What it does : On the online preview (Vercel) there is no Python server, so this stands in for it.
//                Pages keep working: nobody is signed in, and every action explains where the real app runs.
// The real app (sign-in, the voice assistant) runs with: python atria_voice/server.py
const WHERE = 'This is the online preview of FormMitra. Sign-in and the voice assistant run on your own computer: ' +
  'download it from github.com/iralamonica2007-collab/ai-agent and double-click start_voice_assistant.bat.';

module.exports = (req, res) => {
  const path = (req.url || '').split('?')[0];
  res.setHeader('Content-Type', 'application/json; charset=utf-8');
  res.setHeader('Cache-Control', 'no-store');
  if (req.method === 'GET' && path.endsWith('/api/config')) return res.end(JSON.stringify({googleClientId: null, demoCode: false, preview: true}));
  if (req.method === 'GET' && path.endsWith('/api/me')) return res.end(JSON.stringify({user: null, history: []}));
  res.end(JSON.stringify({ok: false, error: WHERE}));
};
