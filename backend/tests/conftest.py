import os
import sys
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

# Make `app` importable and keep the module-level app off the real database.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
_scratch = Path(tempfile.mkdtemp(prefix="fractionpulse-test-"))
os.environ["FRACTIONPULSE_DATABASE_URL"] = f"sqlite:///{_scratch / 'import.db'}"
os.environ.pop("FRACTIONPULSE_TEACHER_CODE", None)
os.environ.pop("FRACTIONPULSE_SMTP_HOST", None)

from app import content  # noqa: E402
from app.main import create_app  # noqa: E402
from app.notifier import MemoryNotifier  # noqa: E402

DEFAULT_PASSWORD = "fractions123"


@pytest.fixture
def db_url(tmp_path):
    return f"sqlite:///{tmp_path / 'fractionpulse_test.db'}"


@pytest.fixture
def app(db_url):
    return create_app(db_url, notifier=MemoryNotifier())


@pytest.fixture
def anon(app):
    """A browser that is not signed in."""
    with TestClient(app) as c:
        yield c


def register(client, *, name="Kavya", email=None, mobile=None, password=DEFAULT_PASSWORD, role="student", expect=201, **extra):
    body = {"display_name": name, "password": password, "role": role, **extra}
    if email is not None:
        body["email"] = email
    if mobile is not None:
        body["mobile"] = mobile
    r = client.post("/api/auth/register", json=body)
    assert r.status_code == expect, r.text
    return r.json()


def signed_in_client(app, **kwargs) -> TestClient:
    c = TestClient(app)
    data = register(c, **kwargs)
    c.headers["Authorization"] = f"Bearer {data['token']}"
    c.user = data["user"]
    return c


@pytest.fixture
def client(app):
    """Signed in as a teacher (can run diagnostics and see analytics)."""
    c = signed_in_client(app, name="Ms Kavya", email="kavya.teacher@example.com", role="teacher")
    with c:
        yield c


def correct_id(question_id: str) -> str:
    q = content.get_question(question_id)
    return next(o["id"] for o in q["options"] if o["correct"])


def wrong_id(question_id: str) -> str:
    q = content.get_question(question_id)
    return next(o["id"] for o in q["options"] if not o["correct"])


def target_distractor_id(question_id: str) -> str:
    q = content.get_question(question_id)
    return next(o["id"] for o in q["options"] if o.get("misconception") == q["target_misconception"])


def start(client, name="Kavya", language="en"):
    r = client.post("/api/sessions", json={"student_name": name, "language": language})
    assert r.status_code == 201, r.text
    return r.json()


def answer(client, session_id, question_id, option_id, expect=200):
    r = client.post(
        f"/api/sessions/{session_id}/answer",
        json={"question_id": question_id, "option_id": option_id},
    )
    assert r.status_code == expect, r.text
    return r.json()
