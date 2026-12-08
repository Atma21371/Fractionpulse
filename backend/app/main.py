"""FractionPulse FastAPI application.

Run:  uvicorn app.main:app --reload --port 8000   (from the backend/ folder)
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Literal

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker

from . import migrations, state
from .auth import router as auth_router
from .deps import api_error, current_user, get_db, require_teacher
from .models import Base, StudySession, User
from .notifier import notifier_from_env

DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / "fractionpulse.db"


# ---------------------------------------------------------------------------
# Request bodies
# ---------------------------------------------------------------------------


class CreateSessionBody(BaseModel):
    # Optional: defaults to the signed-in account's name.
    student_name: str | None = Field(default=None, max_length=60)
    language: Literal["en", "ta"] = "en"


class AnswerBody(BaseModel):
    question_id: str = Field(min_length=1, max_length=40)
    option_id: str = Field(min_length=1, max_length=8)


# ---------------------------------------------------------------------------
# App factory
# ---------------------------------------------------------------------------


def create_app(database_url: str | None = None, notifier=None) -> FastAPI:
    url = database_url or os.getenv("FRACTIONPULSE_DATABASE_URL") or f"sqlite:///{DEFAULT_DB_PATH}"
    engine = create_engine(url, connect_args={"check_same_thread": False})

    @event.listens_for(engine, "connect")
    def _sqlite_pragmas(dbapi_conn, _):  # pragma: no cover - trivial
        cur = dbapi_conn.cursor()
        cur.execute("PRAGMA foreign_keys=ON")
        cur.close()

    Base.metadata.create_all(engine)  # auto-create fractionpulse.db on startup
    migrations.upgrade(engine)  # add columns introduced after the first release
    SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)

    app = FastAPI(title="FractionPulse API", version="1.1.0")
    app.state.engine = engine
    app.state.SessionLocal = SessionLocal
    app.state.notifier = notifier or notifier_from_env()

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Content-Type", "Authorization"],
    )
    app.include_router(auth_router)

    def owned_session(session_id: str, user: User, db: Session) -> StudySession:
        s = db.get(StudySession, session_id)
        # Someone else's session looks exactly like a missing one.
        if s is None or s.user_id != user.id:
            raise api_error(404, "SESSION_NOT_FOUND", "Session not found.")
        return s

    @app.get("/api/health")
    def health():
        return {"ok": True}

    @app.post("/api/sessions", status_code=201)
    def create_session(body: CreateSessionBody, user: User = Depends(current_user), db: Session = Depends(get_db)):
        name = " ".join((body.student_name or "").split()) or user.display_name
        s = StudySession(user_id=user.id, student_name=name, language=body.language)
        db.add(s)
        db.commit()
        db.refresh(s)
        return state.serialize_session(s)

    @app.get("/api/sessions/{session_id}")
    def get_session(session_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
        return state.serialize_session(owned_session(session_id, user, db))

    @app.post("/api/sessions/{session_id}/answer")
    def answer(
        session_id: str, body: AnswerBody, user: User = Depends(current_user), db: Session = Depends(get_db)
    ):
        s = owned_session(session_id, user, db)
        try:
            return state.submit_answer(db, s, body.question_id, body.option_id)
        except state.AnswerError as e:
            raise api_error(e.status_code, "ANSWER_REJECTED", e.detail) from e

    @app.get("/api/me/sessions")
    def my_sessions(user: User = Depends(current_user), db: Session = Depends(get_db)):
        return {"sessions": state.user_sessions(db, user.id)}

    @app.get("/api/analytics/summary")
    def analytics(_: User = Depends(require_teacher), db: Session = Depends(get_db)):
        return state.analytics_summary(db)

    return app


app = create_app()
