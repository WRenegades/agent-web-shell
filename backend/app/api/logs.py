from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc
from app.db.database import get_db
from app.db.models import User, AuditLog
from app.core.schemas import AuditLogOut
from app.core.auth import get_current_user, require_admin

router = APIRouter(prefix="/api/logs", tags=["logs"])


@router.get("", response_model=list[AuditLogOut])
def list_logs(
    user_id: str = Query(None),
    event_type: str = Query(None),
    risk_level: str = Query(None),
    limit: int = Query(50, le=200),
    offset: int = Query(0),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(AuditLog)

    if user.role != "admin":
        q = q.filter(AuditLog.user_id == user.id)
    elif user_id:
        q = q.filter(AuditLog.user_id == user_id)

    if event_type:
        q = q.filter(AuditLog.event_type == event_type)
    if risk_level:
        q = q.filter(AuditLog.risk_level == risk_level)

    return q.order_by(desc(AuditLog.timestamp)).offset(offset).limit(limit).all()
