"""Accounts: register, sign in, sign out, current user, forgot/reset password."""

from __future__ import annotations

import hmac
import os
from datetime import timedelta
from typing import Literal

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from . import security
from .deps import api_error, current_token, current_user, get_db
from .models import AuthToken, PasswordReset, User, utcnow

router = APIRouter(prefix="/api/auth", tags=["auth"])

TOKEN_TTL = timedelta(days=int(os.getenv("FRACTIONPULSE_TOKEN_DAYS", "7")))
MAX_FAILED_LOGINS = 5
LOCKOUT = timedelta(minutes=5)
RESET_TTL_MINUTES = 15
RESET_MAX_ATTEMPTS = 5
RESET_COOLDOWN = timedelta(seconds=60)

INVALID_CREDENTIALS = ("INVALID_CREDENTIALS", "The email/mobile number or password is incorrect.")


# ---------------------------------------------------------------------------
# Request bodies
# ---------------------------------------------------------------------------


class RegisterBody(BaseModel):
    display_name: str = Field(min_length=1, max_length=60)
    email: str | None = Field(default=None, max_length=254)
    mobile: str | None = Field(default=None, max_length=24)
    password: str = Field(max_length=security.PASSWORD_MAX)
    role: Literal["student", "teacher"] = "student"
    teacher_code: str | None = Field(default=None, max_length=100)


class LoginBody(BaseModel):
    identifier: str = Field(min_length=1, max_length=254)
    password: str = Field(min_length=1, max_length=security.PASSWORD_MAX)


class ForgotBody(BaseModel):
    identifier: str = Field(min_length=1, max_length=254)


class ResetBody(BaseModel):
    identifier: str = Field(min_length=1, max_length=254)
    code: str = Field(min_length=6, max_length=6, pattern=r"^\d{6}$")
    new_password: str = Field(max_length=security.PASSWORD_MAX)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def public_user(u: User) -> dict:
    return {
        "id": u.id,
        "display_name": u.display_name,
        "email": u.email,
        "mobile": u.mobile,
        "role": u.role,
        "created_at": u.created_at.isoformat(timespec="seconds") + "Z",
    }


def _issue_token(db: Session, user: User) -> str:
    raw, digest = security.new_token()
    db.add(AuthToken(user_id=user.id, token_hash=digest, expires_at=utcnow() + TOKEN_TTL))
    return raw


def _find_user(db: Session, identifier: str) -> tuple[User | None, str | None]:
    parsed = security.classify_identifier(identifier)
    if parsed is None:
        return None, None
    kind, value = parsed
    column = User.email if kind == "email" else User.mobile
    return db.scalar(select(User).where(column == value)), kind


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------


@router.post("/register", status_code=201)
def register(body: RegisterBody, db: Session = Depends(get_db)):
    name = " ".join(body.display_name.split())
    if not name:
        raise api_error(422, "NAME_REQUIRED", "Enter your name.", field="display_name")
    try:
        email = security.normalize_email(body.email)
    except ValueError:
        raise api_error(422, "EMAIL_INVALID", "Enter a valid email address.", field="email")
    try:
        mobile = security.normalize_mobile(body.mobile)
    except ValueError:
        raise api_error(422, "MOBILE_INVALID", "Enter a valid mobile number (10 to 15 digits).", field="mobile")
    if not email and not mobile:
        raise api_error(422, "CONTACT_REQUIRED", "Enter an email address or a mobile number.", field="email")
    problem = security.password_problem(body.password)
    if problem:
        raise api_error(
            422, problem, "Use at least 8 characters, with at least one letter and one number.", field="password"
        )

    if body.role == "teacher":
        required = os.getenv("FRACTIONPULSE_TEACHER_CODE")
        if required and not hmac.compare_digest((body.teacher_code or "").strip(), required):
            raise api_error(403, "TEACHER_CODE_INVALID", "The teacher sign-up code is incorrect.", field="teacher_code")

    if email and db.scalar(select(User.id).where(User.email == email)):
        raise api_error(409, "EMAIL_EXISTS", "An account with this email already exists. Sign in instead.", field="email")
    if mobile and db.scalar(select(User.id).where(User.mobile == mobile)):
        raise api_error(
            409, "MOBILE_EXISTS", "An account with this mobile number already exists. Sign in instead.", field="mobile"
        )

    user = User(
        display_name=name,
        email=email,
        mobile=mobile,
        password_hash=security.hash_password(body.password),
        role=body.role,
        last_login_at=utcnow(),
    )
    db.add(user)
    try:
        db.flush()
    except IntegrityError:  # two sign-ups racing for the same email/mobile
        db.rollback()
        raise api_error(409, "ACCOUNT_EXISTS", "An account with these details already exists. Sign in instead.")
    token = _issue_token(db, user)
    db.commit()
    return {"token": token, "user": public_user(user)}


@router.post("/login")
def login(body: LoginBody, db: Session = Depends(get_db)):
    user, _ = _find_user(db, body.identifier)
    now = utcnow()

    if user is None:
        security.verify_password(body.password, security.DUMMY_PASSWORD_HASH)  # equal timing
        raise api_error(401, *INVALID_CREDENTIALS)

    if user.locked_until and user.locked_until > now:
        wait = int((user.locked_until - now).total_seconds()) + 1
        raise api_error(
            429, "ACCOUNT_LOCKED", "Too many incorrect attempts. Try again in a few minutes.", retry_after_seconds=wait
        )

    if not security.verify_password(body.password, user.password_hash):
        user.failed_logins += 1
        if user.failed_logins >= MAX_FAILED_LOGINS:
            user.failed_logins = 0
            user.locked_until = now + LOCKOUT
        db.commit()
        raise api_error(401, *INVALID_CREDENTIALS)

    user.failed_logins = 0
    user.locked_until = None
    user.last_login_at = now
    token = _issue_token(db, user)
    db.commit()
    return {"token": token, "user": public_user(user)}


@router.post("/logout")
def logout(tok: AuthToken = Depends(current_token), db: Session = Depends(get_db)):
    tok.revoked_at = utcnow()
    db.commit()
    return {"ok": True}


@router.get("/me")
def me(user: User = Depends(current_user)):
    return {"user": public_user(user)}


@router.post("/forgot-password")
def forgot_password(body: ForgotBody, request: Request, db: Session = Depends(get_db)):
    """Always answers the same way, so it can't be used to discover accounts."""
    user, kind = _find_user(db, body.identifier)
    now = utcnow()
    if user is not None:
        latest = db.scalar(
            select(PasswordReset)
            .where(PasswordReset.user_id == user.id, PasswordReset.used_at.is_(None))
            .order_by(PasswordReset.id.desc())
        )
        if latest is None or now - latest.created_at >= RESET_COOLDOWN:
            db.execute(
                update(PasswordReset)
                .where(PasswordReset.user_id == user.id, PasswordReset.used_at.is_(None))
                .values(used_at=now)
            )
            code = security.new_reset_code()
            db.add(
                PasswordReset(
                    user_id=user.id,
                    code_hash=security.hash_code(code),
                    channel=kind,
                    expires_at=now + timedelta(minutes=RESET_TTL_MINUTES),
                )
            )
            db.commit()
            request.app.state.notifier.send(
                channel=kind,
                destination=user.email if kind == "email" else user.mobile,
                name=user.display_name,
                code=code,
                minutes=RESET_TTL_MINUTES,
            )
    return {
        "ok": True,
        "message": "If an account matches, a 6-digit reset code has been sent.",
        "expires_in_minutes": RESET_TTL_MINUTES,
    }


@router.post("/reset-password")
def reset_password(body: ResetBody, db: Session = Depends(get_db)):
    invalid = api_error(400, "RESET_CODE_INVALID", "That code is incorrect or has expired. Request a new code.")
    user, _ = _find_user(db, body.identifier)
    if user is None:
        raise invalid
    now = utcnow()
    reset = db.scalar(
        select(PasswordReset)
        .where(PasswordReset.user_id == user.id, PasswordReset.used_at.is_(None))
        .order_by(PasswordReset.id.desc())
    )
    if reset is None or reset.expires_at <= now:
        raise invalid
    if not security.verify_code(body.code, reset.code_hash):
        reset.attempts += 1
        if reset.attempts >= RESET_MAX_ATTEMPTS:
            reset.used_at = now  # burn the code after too many guesses
        db.commit()
        raise invalid

    problem = security.password_problem(body.new_password)
    if problem:  # checked after the code so the code isn't consumed by a weak password
        raise api_error(
            422, problem, "Use at least 8 characters, with at least one letter and one number.", field="password"
        )

    reset.used_at = now
    user.password_hash = security.hash_password(body.new_password)
    user.failed_logins = 0
    user.locked_until = None
    db.execute(
        update(AuthToken)
        .where(AuthToken.user_id == user.id, AuthToken.revoked_at.is_(None))
        .values(revoked_at=now)
    )
    db.commit()
    return {"ok": True, "message": "Password updated. Sign in with your new password."}
