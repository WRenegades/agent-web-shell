from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.db.models import User, Confirmation
from app.core.schemas import ConfirmationOut
from app.core.auth import get_current_user
from app.core.audit import audit_logger

router = APIRouter(prefix="/api/confirmations", tags=["confirmations"])


@router.get("", response_model=list[ConfirmationOut])
def list_confirmations(
    status: str = "pending",
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(Confirmation).filter(Confirmation.user_id == user.id)
    if status:
        q = q.filter(Confirmation.status == status)
    return q.order_by(Confirmation.created_at.desc()).all()


@router.post("/{confirmation_id}/approve", response_model=ConfirmationOut)
def approve_confirmation(
    confirmation_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    conf = db.query(Confirmation).filter(
        Confirmation.id == confirmation_id,
        Confirmation.user_id == user.id,
    ).first()
    if not conf:
        raise HTTPException(status_code=404, detail="Confirmation not found")
    if conf.status != "pending":
        raise HTTPException(status_code=400, detail=f"Already {conf.status}")

    conf.status = "approved"
    conf.approved_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(conf)

    audit_logger.log(
        db,
        user_id=user.id,
        event_type="confirmation.approve",
        source="web",
        action="approve",
        input_summary=f"confirmation_id={confirmation_id}, op={conf.operation_type}",
        risk_level=conf.risk_level,
    )

    return conf


@router.post("/{confirmation_id}/reject", response_model=ConfirmationOut)
def reject_confirmation(
    confirmation_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    conf = db.query(Confirmation).filter(
        Confirmation.id == confirmation_id,
        Confirmation.user_id == user.id,
    ).first()
    if not conf:
        raise HTTPException(status_code=404, detail="Confirmation not found")
    if conf.status != "pending":
        raise HTTPException(status_code=400, detail=f"Already {conf.status}")

    conf.status = "rejected"
    db.commit()
    db.refresh(conf)

    audit_logger.log(
        db,
        user_id=user.id,
        event_type="confirmation.reject",
        source="web",
        action="reject",
        input_summary=f"confirmation_id={confirmation_id}, op={conf.operation_type}",
    )

    return conf
