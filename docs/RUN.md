# How to run the whole app (3 windows)

One time: `pip install -r requirements.txt`, then `cd frontend` and `npm install`. Copy `.env.example` to `.env` and set
`JWT_SECRET=anything-long` and `DEMO_MODE=true` (the demo forms run on this computer).

1. **Demo forms** (the pages the app fills):
   `python -m http.server 8001 --directory sample_forms`
2. **Backend** (Jyoshna's API, port 8000), from the project folder:
   `python -m uvicorn main:app --port 8000`
3. **Website** (Thammiksha's React app, port 5173), from the `frontend` folder:
   `npm run dev`

Open http://localhost:5173, choose a language and a form, enter the details, press Continue, then Confirm and Submit.
The backend approves each answer, fills the demo form in a browser and the receipt shows the form's reference number.

Separate from this: the FormMitra site (any website, by voice) runs with `python atria_voice/server.py` at http://localhost:8765.

Tests: `python -m pytest`. The 50-user evaluation: start the demo forms (step 1), then `python -m evals.run_evals`.
