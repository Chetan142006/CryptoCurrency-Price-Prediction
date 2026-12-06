"""Local email/password authentication with revocable server-side sessions."""

import hashlib
import hmac
import re
import secrets
import threading
import time
from collections import defaultdict, deque
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.app.db.models import User, UserSession

router = APIRouter(prefix="/api/auth", tags=["authentication"])
COOKIE = "crypto_session"
SESSION_DAYS = 30
EMAIL_PATTERN = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
_attempts = defaultdict(deque)
_attempt_lock = threading.Lock()


def database(request: Request):
    factory = getattr(request.app.state, "session_factory", None)
    if factory is None:
        raise HTTPException(503, "Database is not configured")
    with factory() as session:
        yield session


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=16384, r=8, p=1, dklen=32)
    return f"scrypt$16384$8$1${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        algorithm, n, r, p, salt, expected = stored.split("$")
        if (algorithm, n, r, p) != ("scrypt", "16384", "8", "1"):
            return False
        actual = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=int(n), r=int(r), p=int(p), dklen=32)
        return hmac.compare_digest(actual, bytes.fromhex(expected))
    except (ValueError, TypeError):
        return False


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


class Registration(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    email: str = Field(min_length=3, max_length=320)
    password: str = Field(min_length=12, max_length=128)


class Login(BaseModel):
    email: str = Field(min_length=3, max_length=320)
    password: str = Field(min_length=1, max_length=128)


def require_same_origin(request: Request):
    """Reject browser cross-origin mutations; non-browser clients omit Origin."""
    origin = request.headers.get("origin")
    allowed = getattr(request.app.state, "frontend_origin", "http://localhost:3000")
    if origin and origin.rstrip("/") != allowed.rstrip("/"):
        raise HTTPException(403, "Origin not allowed")


def current_user(request: Request, session: Session = Depends(database)) -> User:
    token = request.cookies.get(COOKIE)
    if not token or len(token) > 256:
        raise HTTPException(401, "Please log in")
    record = session.scalar(select(UserSession).where(UserSession.refresh_token_hash == token_hash(token)))
    expires_at = record.expires_at if record else None
    if expires_at and expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=UTC)
    if record is None or record.revoked_at is not None or expires_at <= datetime.now(UTC):
        raise HTTPException(401, "Session expired or invalid")
    user = session.get(User, record.user_id)
    if user is None or not user.is_active:
        raise HTTPException(401, "Session expired or invalid")
    return user


@router.post("/register", status_code=201, dependencies=[Depends(require_same_origin)])
def register(body: Registration, session: Session = Depends(database)):
    email = body.email.strip().lower()
    name = body.name.strip()
    if not name or not EMAIL_PATTERN.fullmatch(email):
        raise HTTPException(422, "Enter a valid name and email")
    user = User(name=name, email=email, password_hash=hash_password(body.password))
    session.add(user)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise HTTPException(409, "Email is already registered")
    return {"id": user.id, "name": user.name, "email": user.email}


@router.post("/login", dependencies=[Depends(require_same_origin)])
def login(body: Login, request: Request, response: Response, session: Session = Depends(database)):
    # Per-process protection for a local demo; use shared rate limiting in production.
    address = request.client.host if request.client else "unknown"
    now = time.monotonic()
    with _attempt_lock:
        for key in list(_attempts):
            while _attempts[key] and _attempts[key][0] <= now - 60:
                _attempts[key].popleft()
            if not _attempts[key]:
                del _attempts[key]
        attempts = _attempts[address]
        if len(attempts) >= 10:
            raise HTTPException(429, "Too many login attempts. Try again later.")
        attempts.append(now)
    user = session.scalar(select(User).where(User.email == body.email.strip().lower()))
    if user is None or not user.is_active or not verify_password(body.password, user.password_hash):
        raise HTTPException(401, "Invalid email or password")
    token = secrets.token_urlsafe(32)
    session.add(UserSession(user_id=user.id, refresh_token_hash=token_hash(token), expires_at=datetime.now(UTC) + timedelta(days=SESSION_DAYS)))
    session.commit()
    secure = getattr(request.app.state, "secure_cookies", False)
    response.set_cookie(COOKIE, token, httponly=True, secure=secure, samesite="strict", max_age=SESSION_DAYS * 86400, path="/")
    return {"id": user.id, "name": user.name, "email": user.email}


@router.get("/me")
def me(user: User = Depends(current_user)):
    return {"id": user.id, "name": user.name, "email": user.email}


@router.post("/logout", dependencies=[Depends(require_same_origin)])
def logout(request: Request, response: Response, user: User = Depends(current_user), session: Session = Depends(database)):
    record = session.scalar(select(UserSession).where(UserSession.refresh_token_hash == token_hash(request.cookies[COOKIE]), UserSession.user_id == user.id))
    if record:
        record.revoked_at = datetime.now(UTC)
        session.commit()
    response.delete_cookie(COOKIE, path="/")
    return {"status": "logged_out"}
