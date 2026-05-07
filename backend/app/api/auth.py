from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.db.models import User, Session as UserSession
from app.core.schemas import LoginRequest, LoginResponse, UserOut, UserCreate
from app.auth.password import hash_password, verify_password
from app.auth.sessions import generate_session_token, session_expiry
from app.core.auth import get_current_user, require_admin
from app.core.config import settings
from app.core.audit import audit_logger

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/login", response_model=LoginResponse)
def login(req: LoginRequest, response: Response, request: Request, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == req.username).first()
    if not user or not verify_password(req.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    if user.status != "active":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account disabled")

    token = generate_session_token()
    session = UserSession(user_id=user.id, token=token, expires_at=session_expiry())
    db.add(session)
    db.commit()

    response.set_cookie(
        key="session_token",
        value=token,
        httponly=True,
        samesite="lax",
        max_age=settings.SESSION_TTL_HOURS * 3600,
    )

    audit_logger.log(
        db,
        user_id=user.id,
        event_type="auth.login",
        source="web",
        action="login",
        input_summary=f"user={user.username}",
        ip_address=request.client.host if request.client else None,
    )

    return LoginResponse(user_id=user.id, username=user.username, role=user.role)


@router.post("/logout")
def logout(response: Response, request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    token = request.cookies.get("session_token")
    if token:
        db.query(UserSession).filter(UserSession.token == token).delete()
        db.commit()
    response.delete_cookie("session_token")

    audit_logger.log(
        db,
        user_id=user.id,
        event_type="auth.logout",
        source="web",
        action="logout",
    )

    return {"detail": "Logged out"}


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user
