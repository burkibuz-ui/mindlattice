# passwords: scrypt from the stdlib, stored as "scrypt$n$r$p$salt$hash"
# tokens: HS256 JWT with the user id in `sub`

import base64
import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone

import jwt
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import Student, User

SCRYPT_N, SCRYPT_R, SCRYPT_P = 2**14, 8, 1
ALGORITHM = "HS256"
ROLES = ("student", "teacher")


class EmailTaken(ValueError):
    pass


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode().rstrip("=")


def _unb64(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    key = hashlib.scrypt(password.encode(), salt=salt, n=SCRYPT_N, r=SCRYPT_R, p=SCRYPT_P, dklen=32)
    return f"scrypt${SCRYPT_N}${SCRYPT_R}${SCRYPT_P}${_b64(salt)}${_b64(key)}"


def verify_password(password: str, stored: str) -> bool:
    try:
        scheme, n, r, p, salt, key = stored.split("$")
    except ValueError:
        return False
    if scheme != "scrypt":
        return False
    expected = _unb64(key)
    actual = hashlib.scrypt(password.encode(), salt=_unb64(salt), n=int(n), r=int(r), p=int(p),
                            dklen=len(expected))
    return hmac.compare_digest(actual, expected)


def create_token(user: User, secret: str, ttl_minutes: int, now: datetime | None = None) -> str:
    now = now or datetime.now(timezone.utc)
    payload = {"sub": str(user.id), "role": user.role, "iat": now,
               "exp": now + timedelta(minutes=ttl_minutes)}
    return jwt.encode(payload, secret, algorithm=ALGORITHM)


def decode_token(token: str, secret: str) -> int:
    # returns the user id, raises jwt.PyJWTError if the token is bad or expired
    payload = jwt.decode(token, secret, algorithms=[ALGORITHM], options={"require": ["sub", "exp"]})
    return int(payload["sub"])


def normalize_email(email: str) -> str:
    return email.strip().lower()


def find_user(db: Session, email: str) -> User | None:
    return db.scalars(select(User).where(User.email == normalize_email(email))).first()


def create_user(db: Session, email: str, password: str, role: str, student: Student | None = None) -> User:
    # the caller commits
    if role not in ROLES:
        raise ValueError(f"Unknown role '{role}'")
    if (role == "student") != (student is not None):
        raise ValueError("student users need a Student row, teachers must not have one")
    if find_user(db, email) is not None:
        raise EmailTaken(email)
    user = User(email=normalize_email(email), password_hash=hash_password(password), role=role, student=student)
    db.add(user)
    return user


def authenticate(db: Session, email: str, password: str) -> User | None:
    user = find_user(db, email)
    if user is None:
        # still do the work so response time doesn't leak which emails exist
        verify_password(password, hash_password("x"))
        return None
    return user if verify_password(password, user.password_hash) else None


def ensure_teacher(db: Session, email: str, password: str) -> bool:
    # create the first teacher from env vars. Returns True if a new account was made
    if not email or not password or find_user(db, email) is not None:
        return False
    create_user(db, email, password, "teacher")
    db.commit()
    return True
