import secrets
from datetime import datetime, timedelta, timezone
from app.core.config import settings


def generate_session_token() -> str:
    return secrets.token_hex(32)


def session_expiry() -> datetime:
    return datetime.now(timezone.utc) + timedelta(hours=settings.SESSION_TTL_HOURS)


def is_session_valid(expires_at: datetime) -> bool:
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    return datetime.now(timezone.utc) < expires_at
