# Deploying

The project has three parts that go to different places. The voice assistant (`atria_voice`) is **not deployed**: it opens Chrome windows and uses a microphone, so it runs on the person's own computer.

| Part | Where | Why |
|---|---|---|
| React app (`frontend/`) | Vercel | Static pages |
| Demo forms (`sample_forms/`) | Vercel (a second project) | Static pages the form filler opens |
| Backend (`main.py`, `Dockerfile`) | A container host such as Render or Railway | It needs a real browser for the form filler, which Vercel functions cannot run |
| Database | Hosted Postgres (Supabase, Neon, Render) | A local SQLite file is lost when a container restarts |

## Order (each step needs the address from the one before)
1. **Database.** Create a Postgres database. Copy its connection address (`postgres://user:password@host:5432/dbname`).
2. **Demo forms.** In Vercel, import this repo as a new project with **Root Directory** `sample_forms`. Note its address, for example `my-forms.vercel.app`.
3. **Backend.** On Render or Railway, create a service from this repo using the `Dockerfile`. Set these environment variables:

   | Variable | Value |
   |---|---|
   | `JWT_SECRET` | a new random value: `python -c "import secrets; print(secrets.token_urlsafe(48))"` (at least 32 characters) |
   | `DATABASE_URL` | the address from step 1 |
   | `DEMO_MODE` | `false` |
   | `DEMO_FORM_HOSTS` | the demo forms host from step 2, for example `my-forms.vercel.app` |
   | `ALLOWED_ORIGINS` | the React app address from step 4 (set it after step 4, then redeploy) |
   | `NVIDIA_API_KEY`, `ELEVENLABS_API_KEY` | your keys (Aadhaar photo reader, speech) |

   Check `https://<backend address>/health` answers `{"status": "ok"}`.
4. **React app.** In Vercel, import this repo as another project with **Root Directory** `frontend`. Set:
   `VITE_API_URL` = the backend address (no slash at the end) and `VITE_DEMO_FORMS` = `https://my-forms.vercel.app`.
   The build stops with a clear message if either is missing.
5. Put the React app's address into the backend's `ALLOWED_ORIGINS` and redeploy the backend.

## Rules
- Never put a real key in the code or in git. `.env` is ignored by git; set secrets in the host's settings.
- Use a new `JWT_SECRET`. With `DEMO_MODE` not `true` the backend refuses a short or example secret.
- Serve everything over https.

## Known limits
- Login lockouts and rate limits are kept in memory, so they reset when the backend restarts.
- The form filler launches Chromium inside the container: use a plan with enough memory (about 1 GB).
