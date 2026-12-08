import sqlite3
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app import content
from app.main import create_app
from app.models import AuthToken, PasswordReset, User, utcnow
from app.notifier import MemoryNotifier

from conftest import DEFAULT_PASSWORD, answer, correct_id, register, signed_in_client, target_distractor_id


def login(c, identifier, password=DEFAULT_PASSWORD):
    return c.post("/api/auth/login", json={"identifier": identifier, "password": password})


def code_of(r):
    return r.json()["detail"]["code"]


def bearer(token):
    return {"Authorization": f"Bearer {token}"}


# ---------------------------------------------------------------------------
# Sign-up
# ---------------------------------------------------------------------------


def test_register_with_email_returns_token_and_no_secrets(anon):
    data = register(anon, name="  Meena   R ", email="Meena@Example.com ")
    assert data["token"]
    u = data["user"]
    assert u["display_name"] == "Meena R"
    assert u["email"] == "meena@example.com"  # normalised
    assert u["role"] == "student"
    assert "password" not in str(u).lower()
    me = anon.get("/api/auth/me", headers=bearer(data["token"]))
    assert me.status_code == 200 and me.json()["user"]["id"] == u["id"]


def test_register_with_mobile_only(anon):
    data = register(anon, name="Arun", mobile="98765 43210")
    assert data["user"]["mobile"] == "9876543210"
    assert data["user"]["email"] is None


def test_passwords_are_stored_hashed(anon, app):
    register(anon, email="hash@example.com", password="secretPass9")
    with app.state.SessionLocal() as db:
        u = db.scalar(select(User).where(User.email == "hash@example.com"))
        assert u.password_hash != "secretPass9"
        assert "secretPass9" not in u.password_hash
        assert u.password_hash.startswith("scrypt$")
    # Same password twice -> different hashes (random salt).
    register(anon, email="hash2@example.com", password="secretPass9")
    with app.state.SessionLocal() as db:
        h1, h2 = db.scalars(select(User.password_hash).where(User.email.like("hash%"))).all()
        assert h1 != h2


@pytest.mark.parametrize("variant", ["dup@example.com", "DUP@example.com", "  dup@EXAMPLE.com  "])
def test_duplicate_email_is_rejected(anon, variant):
    register(anon, email="dup@example.com")
    r = anon.post("/api/auth/register", json={"display_name": "X", "email": variant, "password": DEFAULT_PASSWORD})
    assert r.status_code == 409
    assert code_of(r) == "EMAIL_EXISTS"
    assert "already exists" in r.json()["detail"]["message"]


def test_duplicate_mobile_is_rejected(anon):
    register(anon, mobile="+91 98765 43210")
    r = anon.post("/api/auth/register", json={"display_name": "X", "mobile": "+919876543210", "password": DEFAULT_PASSWORD})
    assert r.status_code == 409 and code_of(r) == "MOBILE_EXISTS"


@pytest.mark.parametrize(
    "body, code",
    [
        ({"display_name": "A", "password": DEFAULT_PASSWORD}, "CONTACT_REQUIRED"),
        ({"display_name": "A", "email": "not-an-email", "password": DEFAULT_PASSWORD}, "EMAIL_INVALID"),
        ({"display_name": "A", "mobile": "12345", "password": DEFAULT_PASSWORD}, "MOBILE_INVALID"),
        ({"display_name": "A", "email": "a@b.co", "password": "short1"}, "PASSWORD_LENGTH"),
        ({"display_name": "A", "email": "a@b.co", "password": "onlyletters"}, "PASSWORD_WEAK"),
        ({"display_name": "A", "email": "a@b.co", "password": "12345678"}, "PASSWORD_WEAK"),
        ({"display_name": "   ", "email": "a@b.co", "password": DEFAULT_PASSWORD}, "NAME_REQUIRED"),
    ],
)
def test_register_validation(anon, body, code):
    r = anon.post("/api/auth/register", json=body)
    assert r.status_code == 422 and code_of(r) == code


def test_teacher_code_is_enforced_when_configured(anon, monkeypatch):
    monkeypatch.setenv("FRACTIONPULSE_TEACHER_CODE", "maths-dept")
    r = anon.post(
        "/api/auth/register",
        json={"display_name": "T", "email": "t@example.com", "password": DEFAULT_PASSWORD, "role": "teacher"},
    )
    assert r.status_code == 403 and code_of(r) == "TEACHER_CODE_INVALID"
    ok = register(anon, email="t@example.com", role="teacher", teacher_code="maths-dept")
    assert ok["user"]["role"] == "teacher"
    # Students never need the code.
    assert register(anon, email="s@example.com")["user"]["role"] == "student"


# ---------------------------------------------------------------------------
# Sign-in / sign-out
# ---------------------------------------------------------------------------


def test_login_with_email_or_mobile(anon):
    register(anon, email="both@example.com", mobile="9876500000")
    for ident in ("both@example.com", "  BOTH@example.com", "98765-00000", "9876500000"):
        r = login(anon, ident)
        assert r.status_code == 200, ident
        assert r.json()["token"]


def test_wrong_password_or_unknown_account_cannot_login(anon):
    register(anon, email="real@example.com")
    wrong_pw = login(anon, "real@example.com", "wrongPass1")
    unknown = login(anon, "someone.else@example.com")
    garbage = login(anon, "not a login")
    for r in (wrong_pw, unknown, garbage):
        assert r.status_code == 401
        assert code_of(r) == "INVALID_CREDENTIALS"
        assert "token" not in r.json()
    # Same message whether the account exists or not.
    assert wrong_pw.json() == unknown.json()


def test_repeated_wrong_passwords_lock_the_account(anon):
    register(anon, email="lock@example.com")
    for _ in range(5):
        assert login(anon, "lock@example.com", "badPass99").status_code == 401
    locked = login(anon, "lock@example.com")  # even the right password
    assert locked.status_code == 429 and code_of(locked) == "ACCOUNT_LOCKED"


def test_logout_revokes_the_token(app):
    c = signed_in_client(app, email="out@example.com")
    assert c.get("/api/auth/me").status_code == 200
    assert c.post("/api/auth/logout").status_code == 200
    after = c.get("/api/auth/me")
    assert after.status_code == 401 and code_of(after) == "NOT_AUTHENTICATED"
    assert c.post("/api/sessions", json={"language": "en"}).status_code == 401


def test_bad_or_expired_tokens_are_rejected(app, anon):
    assert anon.get("/api/auth/me").status_code == 401
    assert anon.get("/api/auth/me", headers=bearer("made-up")).status_code == 401
    c = signed_in_client(app, email="exp@example.com")
    with app.state.SessionLocal() as db:
        for t in db.scalars(select(AuthToken)).all():
            t.expires_at = utcnow() - timedelta(seconds=1)
        db.commit()
    assert c.get("/api/auth/me").status_code == 401


# ---------------------------------------------------------------------------
# Every session belongs to its account
# ---------------------------------------------------------------------------


def test_sessions_require_sign_in(anon):
    assert anon.post("/api/sessions", json={"language": "en"}).status_code == 401
    assert anon.get("/api/me/sessions").status_code == 401
    assert anon.get("/api/analytics/summary").status_code == 401


def test_each_user_sees_only_their_own_sessions(app):
    asha = signed_in_client(app, name="Asha", email="asha@example.com")
    ravi = signed_in_client(app, name="Ravi", mobile="9000000001")

    s = asha.post("/api/sessions", json={"language": "ta"}).json()
    assert s["student_name"] == "Asha"
    answer(asha, s["session_id"], "D1", target_distractor_id("D1"))

    # Ravi can't read or answer Asha's session; it looks like it doesn't exist.
    assert ravi.get(f"/api/sessions/{s['session_id']}").status_code == 404
    r = ravi.post(f"/api/sessions/{s['session_id']}/answer", json={"question_id": "R_ADD_NUM_DENOM", "option_id": "B"})
    assert r.status_code == 404

    mine = asha.get("/api/me/sessions").json()["sessions"]
    assert [m["session_id"] for m in mine] == [s["session_id"]]
    assert mine[0]["status"] == "REMEDIATION"
    assert mine[0]["misconceptions"][0]["code"] == "ADD_NUM_DENOM"
    assert ravi.get("/api/me/sessions").json()["sessions"] == []

    # Progress survives signing out and back in.
    asha.post("/api/auth/logout")
    token = login(asha, "asha@example.com").json()["token"]
    again = asha.get(f"/api/sessions/{s['session_id']}", headers=bearer(token)).json()
    assert again["status"] == "REMEDIATION"
    assert again["current_question"]["id"] == "R_ADD_NUM_DENOM"


def test_analytics_is_teacher_only(app, client):
    student = signed_in_client(app, email="stu@example.com")
    r = student.get("/api/analytics/summary")
    assert r.status_code == 403 and code_of(r) == "TEACHER_ONLY"
    sid = student.post("/api/sessions", json={"language": "en"}).json()["session_id"]
    for q in content.DIAGNOSTIC_QUESTIONS:
        answer(student, sid, q["id"], correct_id(q["id"]))
    data = client.get("/api/analytics/summary").json()  # `client` is a teacher
    assert data["total_sessions"] == 1 and data["completed_sessions"] == 1
    assert data["recent_sessions"][0]["student_name"] == "Kavya"


# ---------------------------------------------------------------------------
# Forgot password
# ---------------------------------------------------------------------------


def forgot(c, ident):
    r = c.post("/api/auth/forgot-password", json={"identifier": ident})
    assert r.status_code == 200
    return r.json()


def reset(c, ident, code, new_password="brandNew42"):
    return c.post("/api/auth/reset-password", json={"identifier": ident, "code": code, "new_password": new_password})


def test_forgot_password_full_flow(app, anon):
    notifier: MemoryNotifier = app.state.notifier
    c = signed_in_client(app, name="Divya", email="divya@example.com")

    unknown = forgot(anon, "nobody@example.com")
    known = forgot(anon, "divya@example.com")
    assert unknown == known  # never reveals whether the account exists
    assert len(notifier.messages) == 1
    msg = notifier.messages[0]
    assert msg["channel"] == "email" and msg["destination"] == "divya@example.com"
    code = msg["code"]
    assert len(code) == 6 and code.isdigit()

    wrong = "000000" if code != "000000" else "111111"
    assert reset(anon, "divya@example.com", wrong).status_code == 400
    weak = reset(anon, "divya@example.com", code, new_password="weak")
    assert weak.status_code == 422  # weak password doesn't burn the code
    ok = reset(anon, "divya@example.com", code)
    assert ok.status_code == 200

    assert login(anon, "divya@example.com").status_code == 401  # old password is gone
    assert login(anon, "divya@example.com", "brandNew42").status_code == 200
    assert c.get("/api/auth/me").status_code == 401  # old sign-ins were signed out
    assert reset(anon, "divya@example.com", code, "another99").status_code == 400  # single use


def test_reset_code_by_mobile_expiry_and_attempt_limit(app, anon):
    notifier = app.state.notifier
    register(anon, name="Mani", mobile="9123456789")

    forgot(anon, "91234 56789")
    assert notifier.messages[-1]["channel"] == "mobile"
    code = notifier.messages[-1]["code"]
    with app.state.SessionLocal() as db:
        pr = db.scalar(select(PasswordReset))
        assert code not in pr.code_hash  # stored hashed
        pr.expires_at = utcnow() - timedelta(seconds=1)
        pr.created_at = utcnow() - timedelta(minutes=20)
        db.commit()
    assert reset(anon, "9123456789", code).status_code == 400  # expired

    forgot(anon, "9123456789")
    code = notifier.messages[-1]["code"]
    wrong = "000000" if code != "000000" else "111111"
    for _ in range(5):
        assert reset(anon, "9123456789", wrong).status_code == 400
    assert reset(anon, "9123456789", code).status_code == 400  # burned after 5 bad guesses


def test_forgot_password_cooldown(app, anon):
    register(anon, email="cool@example.com")
    forgot(anon, "cool@example.com")
    forgot(anon, "cool@example.com")
    assert len(app.state.notifier.messages) == 1


# ---------------------------------------------------------------------------
# Upgrading a database from the first release
# ---------------------------------------------------------------------------


def test_old_database_is_upgraded_in_place(tmp_path):
    path = tmp_path / "old.db"
    con = sqlite3.connect(path)
    con.executescript(
        """
        CREATE TABLE sessions (
            id VARCHAR(32) PRIMARY KEY, student_name VARCHAR(80), language VARCHAR(2), status VARCHAR(16),
            current_index INTEGER, pending_misconception VARCHAR(40), difficulty_level INTEGER,
            next_review_at DATETIME, created_at DATETIME, updated_at DATETIME, completed_at DATETIME
        );
        INSERT INTO sessions VALUES ('legacy1', 'Old Student', 'en', 'COMPLETED', 5, NULL, 1, NULL,
                                     '2026-12-01 10:00:00', '2026-12-01 10:05:00', '2026-12-01 10:05:00');
        """
    )
    con.commit()
    con.close()

    upgraded = create_app(f"sqlite:///{path}", notifier=MemoryNotifier())
    cols = [r[1] for r in sqlite3.connect(path).execute("PRAGMA table_info(sessions)")]
    assert "user_id" in cols

    teacher = signed_in_client(upgraded, email="t@example.com", role="teacher")
    data = teacher.get("/api/analytics/summary").json()
    assert data["total_sessions"] == 1  # legacy rows are kept
    assert teacher.get("/api/me/sessions").json()["sessions"] == []  # but belong to nobody
    assert teacher.get("/api/sessions/legacy1").status_code == 404
    with TestClient(upgraded, headers=dict(teacher.headers)) as c:
        assert c.post("/api/sessions", json={"language": "en"}).status_code == 201
