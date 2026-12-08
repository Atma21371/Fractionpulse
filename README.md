# FractionPulse

A five-question adaptive fractions diagnostic for middle school, in English and Tamil (தமிழ்).
When a student picks a wrong answer, the server identifies the misconception behind it,
switches the session into a **Remediation Check**, and then returns to the diagnostic.
Every diagnostic belongs to a signed-in account, and teachers get class-level analytics.

It runs entirely on your own machine: FastAPI + SQLite on the backend and React + Vite + Tailwind on the frontend.
There are no paid services, no cloud database, and no AI/LLM calls.

## Requirements (Windows)

- Python 3.10+ (`python --version`)
- Node.js 18+ (`node --version`)

## 1. Backend: first-time setup (PowerShell)

```powershell
cd backend
python -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass   # lets this window run the activate script
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## 2. Run the backend (PowerShell window 1)

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
uvicorn app.main:app --reload --port 8000
```

`backend\fractionpulse.db` is created automatically on first start.
API docs: http://localhost:8000/docs

## 3. Run the tests

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
python -m pytest
```

The tests use throwaway temporary databases and never touch `fractionpulse.db`.

## 4. Frontend (PowerShell window 2)

```powershell
cd frontend
npm install
npm run dev
```

Open http://localhost:5173.

The frontend calls the API at `http://localhost:8000` by default. To use a different address, create
`frontend\.env.local` containing `VITE_API_BASE=http://127.0.0.1:8000`.

To reset all data, stop the backend and delete `backend\fractionpulse.db`.
Databases from the first version are upgraded automatically on startup. Sessions created before
accounts existed are kept, and they appear only in Teacher Analytics.

## Accounts

- **Sign up** with a name, an email and/or a mobile number, and a password (at least 8 characters, with a letter and a number).
  Choose *Student* or *Teacher*. A sign-up that reuses an existing email or mobile number is refused:
  *"An account with this email already exists."*
- **Sign in** with the email *or* the mobile number plus the password. An unknown account and a wrong password
  get the same message, so nobody can use the form to discover accounts. After 5 wrong passwords in a row,
  the account is locked for 5 minutes.
- **Show password:** every password box has an eye button that reveals what you typed.
- **Log out** is in the top bar. It ends the sign-in on the server, not just in the browser.
- **Your own work only:** each account sees only its own diagnostics, both in progress and finished.
  Another account's session returns "not found". Teacher accounts also see the **Teacher Analytics** tab
  for the whole class.
- **Forgot password:**
  1. Enter your email or mobile number to get a 6-digit code. The code expires in 15 minutes, works only once,
     and is cancelled after 5 wrong guesses.
  2. Enter the code and a new password. Setting a new password signs that account out everywhere.

Passwords are hashed with **scrypt** (built into Python, with a random salt for each password).
Sign-in tokens and reset codes are stored only as hashes. No extra packages are needed.

### Where reset codes go

Sending SMS costs money, so by default the code is **printed in the backend PowerShell window**:

```
================================================================
 FractionPulse password reset (email: meena@example.com)
 Code: 464769   (expires in 15 min)
================================================================
```

To have codes **emailed** for free (for example from a Gmail account with an App Password), set these variables
in the backend window before starting `uvicorn`:

```powershell
$env:FRACTIONPULSE_SMTP_HOST = "smtp.gmail.com"
$env:FRACTIONPULSE_SMTP_PORT = "587"
$env:FRACTIONPULSE_SMTP_USER = "yourschool@gmail.com"
$env:FRACTIONPULSE_SMTP_PASSWORD = "your-16-character-app-password"
uvicorn app.main:app --reload --port 8000
```

Codes requested with a mobile number still appear in the console. If an email fails to send,
the code is printed in the console instead.

### Optional settings

| Variable | Effect |
|---|---|
| `FRACTIONPULSE_TEACHER_CODE` | If set, picking *Teacher* at sign-up requires this code, so students can't make themselves teachers. |
| `FRACTIONPULSE_TOKEN_DAYS` | How many days a sign-in lasts (default 7). |
| `FRACTIONPULSE_SMTP_*` | Email delivery for reset codes (see above). |

Set any of them in PowerShell with `$env:NAME = "value"` before running `uvicorn`.

## How it works

| Piece | Where |
|---|---|
| Questions, options, hints, feedback, misconception labels (EN + TA) | `backend/app/content.py` |
| UI labels (EN + TA) | `frontend/src/i18n.js` |
| State machine (`DIAGNOSTIC` → `REMEDIATION` → `COMPLETED`) | `backend/app/state.py` |
| SQLite schema (`users`, `auth_tokens`, `password_resets`, `sessions`, `attempts`) | `backend/app/models.py` |
| Sign-up, sign-in, sign-out, forgot/reset password | `backend/app/auth.py` |
| Hashing, tokens, email/mobile checks | `backend/app/security.py` |
| Reset-code delivery (console / SMTP) | `backend/app/notifier.py` |
| API routes, CORS, app factory | `backend/app/main.py` |

**Misconception codes:** `ADD_NUM_DENOM`, `LARGER_DENOM_LARGER_FRAC`, `IGNORE_COMMON_DENOM`,
`WHOLE_NUM_BIAS_EQUIV`, `INVERT_PART_WHOLE`. Each diagnostic item has one correct option and three
distractors, and its primary distractor maps to its target code. Each code has exactly one remediation item.

**Flow:**
- Correct diagnostic answer: move to the next item.
- Wrong diagnostic answer: switch to `REMEDIATION` with the targeted check question. The response includes bilingual feedback and fraction-bar data (your answer vs. the correct answer).
- Remediation answer, passed or not: the attempt is logged with `remediation_passed`, and the session moves to the next diagnostic item, or to `COMPLETED` after item 5.

Answer keys and misconception codes never appear in question payloads. Every attempt is logged.
`difficulty_level` and `next_review_at` columns are already in the schema for future difficulty tiers
and spaced repetition.

### API

Every route except sign-up, sign-in and the password-reset routes needs `Authorization: Bearer <token>`.

| Method | Path | Purpose |
|---|---|---|
| POST | `/api/auth/register` | `{display_name, email?, mobile?, password, role, teacher_code?}` → `{token, user}`. `409 EMAIL_EXISTS` / `MOBILE_EXISTS` |
| POST | `/api/auth/login` | `{identifier, password}` → `{token, user}`. `401 INVALID_CREDENTIALS`, `429 ACCOUNT_LOCKED` |
| POST | `/api/auth/logout` | Revokes the current token |
| GET | `/api/auth/me` | The signed-in account |
| POST | `/api/auth/forgot-password` | `{identifier}`; always the same reply, whether or not the account exists |
| POST | `/api/auth/reset-password` | `{identifier, code, new_password}` |
| GET | `/api/me/sessions` | Your own diagnostics, newest first |
| POST | `/api/sessions` | `{language, student_name?}` → `{session_id, status, progress, current_question}` |
| GET | `/api/sessions/{id}` | Restore state after a reload: status, progress, sanitized question, remediation context, or summary |
| POST | `/api/sessions/{id}/answer` | `{question_id, option_id}` → `{is_correct, triggered_misconception, feedback_en, feedback_ta, visual_hint, status, progress, next_question, summary}` |
| GET | `/api/analytics/summary` | Teacher accounts only. Totals, first-attempt accuracy, remediation recovery rate, ranked misconceptions (EN/TA labels), recent sessions |

Errors come back as `{"detail": {"code", "message", "field"?}}`, and the UI shows each code in English or Tamil.
`404` means an unknown session or someone else's session, `409` a wrong `question_id` or an already-completed session,
and `422` an invalid option or body.

## File tree

```
fractionpulse/
├── README.md
├── backend/
│   ├── requirements.txt
│   ├── pytest.ini
│   ├── app/
│   │   ├── __init__.py
│   │   ├── content.py        # bilingual content bank + answer keys (server-only)
│   │   ├── models.py         # SQLAlchemy 2.x models
│   │   ├── state.py          # state machine, summaries, history, analytics
│   │   ├── auth.py           # accounts: register/login/logout/forgot/reset
│   │   ├── security.py       # scrypt hashing, tokens, email/mobile checks
│   │   ├── notifier.py       # reset-code delivery (console / SMTP)
│   │   ├── deps.py           # DB session, current user, teacher-only guard
│   │   ├── migrations.py     # upgrades older fractionpulse.db files
│   │   └── main.py           # FastAPI app + routes
│   └── tests/
│       ├── conftest.py
│       ├── test_api.py       # diagnostic state machine (13 tests)
│       └── test_auth.py      # accounts and isolation (27 tests)
└── frontend/
    ├── package.json
    ├── vite.config.js
    ├── index.html
    ├── public/favicon.svg
    └── src/
        ├── main.jsx
        ├── App.jsx           # sign-in state, nav: EN/தமிழ், Student/Teacher, Log out
        ├── api.js
        ├── i18n.js           # UI dictionary (en, ta)
        ├── index.css         # Tailwind v4 + design tokens
        └── components/
            ├── AuthScreen.jsx    # sign in / create account / forgot password
            ├── FormBits.jsx      # fields, show-password input, segmented control
            ├── StudentHome.jsx   # "Hello, name" + continue + my diagnostics
            ├── StudentView.jsx
            ├── SixthsSum.jsx
            ├── MasteryCard.jsx
            ├── TeacherView.jsx
            ├── Fraction.jsx      # stacked fractions + inline math text
            ├── FractionBars.jsx  # SVG comparison bars
            ├── PartsFigure.jsx
            ├── ProgressStrip.jsx
            └── ErrorNote.jsx
```
