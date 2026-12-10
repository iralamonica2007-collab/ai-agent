# Raju's part: demo forms, form filler, tests and eval

```
sample_forms/          3 demo forms our agent fills (NOT real government sites)
  pension.html         name, dob, aadhaar_last4, address
  scholarship.html     name, dob, father_name, aadhaar_last4
  ration.html          name, aadhaar_last4, address
  form.js, style.css   shared code + look (shows a reference number after submit)
form_filler.py         Playwright opens the form, types the approved answers, clicks Submit
tests/
  test_backend.py      12 tests for Jyoshna's backend
  test_form_filler.py  6 tests for the form filler and the demo forms
evals/run_evals.py     50 fake users through the whole app
requirements.txt
```

## How my part is connected to the team

```
Thammiksha's website  ->  Jyoshna's backend  POST /submit/{id}  ->  fill_form()  (form_filler.py)  ->  demo form
```

| What | Starting point |
|---|---|
| `form_filler.py` | Jyoshna's `main.py` route `/submit` calls `fill_form(url, answers)` after the user's final Yes |
| `tests/` | `python -m pytest` runs every `test_` function |
| `evals/run_evals.py` | `python -m evals.run_evals` runs `run()` |
| `sample_forms/` | `python -m http.server 8001` serves them; each page calls `startForm()` in `form.js` |

The field names (`name`, `dob`, `father_name`, `address`, `aadhaar_last4`) are the same as
Monica's agent, Jyoshna's backend and Thammiksha's website, so the answers go straight into the form boxes.

## Where to put the files

Put everything in the project folder, next to Jyoshna's `main.py`, `functions.py`
and Monica's `agent/` folder:

```
project/
├── main.py, functions.py      (Jyoshna)
├── agent/                     (Monica)
├── form_filler.py             (Raju)
├── sample_forms/              (Raju)
├── tests/                     (Raju + Monica's test_agent.py)
└── evals/                     (Raju)
```

## Setup (one time)

```powershell
pip install -r requirements.txt
playwright install chromium
```

## Run the tests

```powershell
python -m pytest tests/test_backend.py tests/test_form_filler.py
```

## Run the eval (2 windows)

```powershell
# window 1: the demo forms
cd sample_forms
python -m http.server 8001
```

```powershell
# window 2: the eval
python -m evals.run_evals
```

Our result: **18 tests passed**, and the eval:

```
users: 50
field accuracy: 100.0 %  (goal 100%)
Aadhaar leak rate: 0.0 %  (goal 0%)
forms submitted: 50 / 50
guest data deleted after submit: 50 / 50
```

## Demo form links (for Thammiksha's form buttons)

Allowed by the backend only when `DEMO_MODE=true`:

| Button | URL |
|---|---|
| Pension | http://127.0.0.1:8001/pension.html |
| Scholarship | http://127.0.0.1:8001/scholarship.html |
| Ration | http://127.0.0.1:8001/ration.html |

## Safety in the form filler

- Runs only after the user said Yes to every answer and gave the final Yes.
- Refuses any answer with 12 or more digits (a full Aadhaar number).
- Types only into boxes the form has; extra details (like gender) are skipped.
- If a required answer is missing, the form does not submit (no half-filled forms).

The tests make `test.db` and the eval makes `eval.db` in the project folder (fake data only).
Do not push them to git: add `*.db` to `.gitignore`.

Use only fake data. Never a real person's Aadhaar.
