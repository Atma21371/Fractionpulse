"""Password hashing, tokens and identifier normalisation (Python stdlib only)."""

from __future__ import annotations

import base64
import hashlib
import hmac
import re
import secrets

# scrypt: memory-hard, built into Python's hashlib (OpenSSL), no extra packages.
_SCRYPT_N = 2**14
_SCRYPT_R = 8
_SCRYPT_P = 1
_SCRYPT_LEN = 32

PASSWORD_MIN = 8
PASSWORD_MAX = 128

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_MOBILE_RE = re.compile(r"^\+?\d{10,15}$")


def _b64(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).decode().rstrip("=")


def _unb64(s: str) -> bytes:
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    dk = hashlib.scrypt(password.encode(), salt=salt, n=_SCRYPT_N, r=_SCRYPT_R, p=_SCRYPT_P, dklen=_SCRYPT_LEN)
    return f"scrypt${_SCRYPT_N}${_SCRYPT_R}${_SCRYPT_P}${_b64(salt)}${_b64(dk)}"


def verify_password(password: str, stored: str) -> bool:
    try:
        algo, n, r, p, salt, expected = stored.split("$")
        if algo != "scrypt":
            return False
        dk = hashlib.scrypt(
            password.encode(), salt=_unb64(salt), n=int(n), r=int(r), p=int(p), dklen=len(_unb64(expected))
        )
        return hmac.compare_digest(dk, _unb64(expected))
    except (ValueError, TypeError):
        return False


# Used to spend the same time on "unknown account" as on "wrong password".
DUMMY_PASSWORD_HASH = hash_password("fractionpulse-timing-guard")


def password_problem(password: str) -> str | None:
    """Return an error code if the password is too weak, else None."""
    if len(password) < PASSWORD_MIN or len(password) > PASSWORD_MAX:
        return "PASSWORD_LENGTH"
    if not re.search(r"[A-Za-z]", password) or not re.search(r"\d", password):
        return "PASSWORD_WEAK"
    return None


def new_token() -> tuple[str, str]:
    raw = secrets.token_urlsafe(32)
    return raw, hash_token(raw)


def hash_token(raw: str) -> str:
    return hashlib.sha256(raw.encode()).hexdigest()


def new_reset_code() -> str:
    return f"{secrets.randbelow(1_000_000):06d}"


def hash_code(code: str) -> str:
    salt = secrets.token_hex(8)
    return f"{salt}${hashlib.sha256((salt + code).encode()).hexdigest()}"


def verify_code(code: str, stored: str) -> bool:
    salt, digest = stored.split("$", 1)
    return hmac.compare_digest(hashlib.sha256((salt + code).encode()).hexdigest(), digest)


def normalize_email(value: str | None) -> str | None:
    if value is None:
        return None
    v = value.strip().lower()
    if not v:
        return None
    if len(v) > 254 or not _EMAIL_RE.match(v):
        raise ValueError("EMAIL_INVALID")
    return v


def normalize_mobile(value: str | None) -> str | None:
    if value is None:
        return None
    v = re.sub(r"[\s\-().]", "", value)
    if not v:
        return None
    if not _MOBILE_RE.match(v):
        raise ValueError("MOBILE_INVALID")
    return v


def classify_identifier(value: str) -> tuple[str, str] | None:
    """'a@b.com' -> ('email', ...), '98765 43210' -> ('mobile', ...), junk -> None."""
    try:
        if "@" in value:
            return "email", normalize_email(value)
        m = normalize_mobile(value)
        return ("mobile", m) if m else None
    except ValueError:
        return None
