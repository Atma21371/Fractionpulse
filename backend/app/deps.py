"""Shared FastAPI dependencies: DB session, current user, role checks."""

from __future__ import annotations

from fastapi import Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import AuthToken, User, utcnow
from .security import hash_token


def api_error(status: int, code: str, message: str, **extra) -> HTTPException:
    """Errors carry a stable `code` so the UI can show them in English or Tamil."""
    return HTTPException(status_code=status, detail={"code": code, "message": message, **extra})


def get_db(request: Request):
    db = request.app.state.SessionLocal()
    try:
        yield db
    finally:
        db.close()


def _bearer(request: Request) -> str | None:
    header = request.headers.get("Authorization", "")
    scheme, _, token = header.partition(" ")
    return token.strip() if scheme.lower() == "bearer" and token.strip() else None


def current_token(request: Request, db: Session = Depends(get_db)) -> AuthToken:
    raw = _bearer(request)
    if raw:
        tok = db.scalar(select(AuthToken).where(AuthToken.token_hash == hash_token(raw)))
        if tok and tok.revoked_at is None and tok.expires_at > utcnow():
            return tok
    raise api_error(401, "NOT_AUTHENTICATED", "Please sign in to continue.")


def current_user(tok: AuthToken = Depends(current_token), db: Session = Depends(get_db)) -> User:
    user = db.get(User, tok.user_id)
    if user is None:
        raise api_error(401, "NOT_AUTHENTICATED", "Please sign in to continue.")
    return user


def require_teacher(user: User = Depends(current_user)) -> User:
    if user.role != "teacher":
        raise api_error(403, "TEACHER_ONLY", "Only teacher accounts can see class analytics.")
    return user
