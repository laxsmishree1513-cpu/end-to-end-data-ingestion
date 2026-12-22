from __future__ import annotations
import hmac, os, secrets, time
from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone
from typing import Any
import jwt
from pwdlib import PasswordHash

password_hash = PasswordHash.recommended()
_DUMMY_PASSWORD_HASH = password_hash.hash(secrets.token_urlsafe(32))
JWT_SECRET = os.getenv("JWT_SECRET") or secrets.token_urlsafe(48)
JWT_ALGORITHM = "HS256"
TOKEN_TTL_MINUTES = 45
LOGIN_ATTEMPTS: dict[str, deque[float]] = defaultdict(deque)

def hash_password(password: str) -> str:
    return password_hash.hash(password)

def verify_password(password: str, hashed: str) -> bool:
    try: return password_hash.verify(password, hashed)
    except Exception: return False

def verify_unknown_user(password: str) -> None:
    verify_password(password, _DUMMY_PASSWORD_HASH)

def create_token(user_id: int) -> str:
    now = datetime.now(timezone.utc)
    return jwt.encode({"sub": str(user_id), "iat": now, "exp": now + timedelta(minutes=TOKEN_TTL_MINUTES)}, JWT_SECRET, algorithm=JWT_ALGORITHM)

def decode_token(token: str) -> int:
    payload: dict[str, Any] = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM], options={"require": ["sub", "exp", "iat"]})
    return int(payload["sub"])

def rate_limited(key: str) -> bool:
    now = time.monotonic(); attempts = LOGIN_ATTEMPTS[key]
    while attempts and now - attempts[0] > 600: attempts.popleft()
    return len(attempts) >= 8

def record_login_failure(key: str) -> None:
    LOGIN_ATTEMPTS[key].append(time.monotonic())

def clear_login_failures(key: str) -> None:
    LOGIN_ATTEMPTS.pop(key, None)

def csrf_valid(cookie: str | None, header: str | None) -> bool:
    return bool(cookie and header and hmac.compare_digest(cookie, header))
