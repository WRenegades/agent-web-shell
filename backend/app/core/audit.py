import hashlib
import json
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from app.db.models import AuditLog


SENSITIVE_KEYS = {
    "password", "token", "api_key", "secret", "cookie", "authorization",
    "credit_card", "ssn", "passport", "api_key_encrypted",
}

SENSITIVE_PATTERNS = [
    "sk-", "Bearer ", "eyJ", "AKIA",
]


def _redact_value(key: str, value: str) -> str:
    if not isinstance(value, str):
        return value
    lower_key = key.lower()
    for sk in SENSITIVE_KEYS:
        if sk in lower_key:
            return "[REDACTED]"
    for pattern in SENSITIVE_PATTERNS:
        if pattern in value:
            return "[REDACTED]"
    return value


def redact_sensitive(data: dict) -> dict:
    if not isinstance(data, dict):
        return data
    return {k: _redact_value(k, v) if isinstance(v, str) else v for k, v in data.items()}


def compute_hash(data: str) -> str:
    return hashlib.sha256(data.encode("utf-8")).hexdigest()[:16]


class AuditLogger:
    def log(
        self,
        db: Session,
        *,
        user_id: str = None,
        conversation_id: str = None,
        task_id: str = None,
        event_type: str,
        risk_level: str = "low",
        source: str = "system",
        action: str = None,
        input_summary: str = None,
        output_summary: str = None,
        status: str = "success",
        error: str = None,
        ip_address: str = None,
        user_agent: str = None,
    ):
        log_data = f"{user_id}:{event_type}:{action}:{input_summary}:{datetime.now(timezone.utc).isoformat()}"
        entry = AuditLog(
            user_id=user_id,
            conversation_id=conversation_id,
            task_id=task_id,
            event_type=event_type,
            risk_level=risk_level,
            source=source,
            action=action,
            input_summary=input_summary[:500] if input_summary else None,
            output_summary=output_summary[:500] if output_summary else None,
            status=status,
            error=error[:500] if error else None,
            hash=compute_hash(log_data),
            ip_address=ip_address,
            user_agent=user_agent,
        )
        db.add(entry)
        db.commit()
        return entry


audit_logger = AuditLogger()
