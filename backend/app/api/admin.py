from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.db.models import User
from app.core.schemas import UserOut, UserCreate
from app.core.auth import require_admin
from app.auth.password import hash_password
from app.core.config import settings

router = APIRouter(prefix="/api/admin", tags=["admin"])


@router.get("/users", response_model=list[UserOut])
def list_users(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    return db.query(User).all()


@router.post("/users", response_model=UserOut)
def create_user(req: UserCreate, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.username == req.username).first()
    if existing:
        raise HTTPException(status_code=400, detail="Username already exists")
    user = User(
        username=req.username,
        password_hash=hash_password(req.password),
        role=req.role if req.role in ("admin", "user") else "user",
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    settings.ensure_user_dirs(user.id)
    return user


@router.patch("/users/{user_id}", response_model=UserOut)
def update_user(user_id: str, role: str = None, status_val: str = None, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if role and role in ("admin", "user"):
        user.role = role
    if status_val and status_val in ("active", "disabled"):
        user.status = status_val
    db.commit()
    db.refresh(user)
    return user


@router.get("/system/status")
def system_status(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    from app.db.models import AuditLog, Conversation, File
    return {
        "users": db.query(User).count(),
        "conversations": db.query(Conversation).count(),
        "files": db.query(File).count(),
        "audit_logs": db.query(AuditLog).count(),
        "ragflow_url": settings.RAGFLOW_BASE_URL,
    }
