from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.db.models import User, Memory
from app.core.schemas import MemoryCreate, MemoryUpdate, MemoryOut
from app.core.auth import get_current_user
from app.core.audit import audit_logger

router = APIRouter(prefix="/api/memory", tags=["memory"])


@router.get("", response_model=list[MemoryOut])
def list_memories(
    type: str = None,
    status: str = "active",
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(Memory).filter(Memory.user_id == user.id)
    if type:
        q = q.filter(Memory.type == type)
    if status:
        q = q.filter(Memory.status == status)
    return q.order_by(Memory.created_at.desc()).all()


@router.post("", response_model=MemoryOut)
def create_memory(
    req: MemoryCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    memory = Memory(
        user_id=user.id,
        type=req.type.value,
        content=req.content,
        sensitivity=req.sensitivity.value,
        user_confirmed=req.sensitivity.value != "high",
        source_conversation_id=req.source_conversation_id,
    )
    db.add(memory)
    db.commit()
    db.refresh(memory)

    audit_logger.log(
        db,
        user_id=user.id,
        event_type="memory.create",
        source="web",
        action="create_memory",
        input_summary=f"type={req.type}, sensitivity={req.sensitivity}",
        risk_level="low" if req.sensitivity.value == "low" else "high",
    )

    return memory


@router.patch("/{memory_id}", response_model=MemoryOut)
def update_memory(
    memory_id: str,
    req: MemoryUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    memory = db.query(Memory).filter(Memory.id == memory_id, Memory.user_id == user.id).first()
    if not memory:
        raise HTTPException(status_code=404, detail="Memory not found")
    if req.content is not None:
        memory.content = req.content
    if req.status is not None:
        memory.status = req.status
    db.commit()
    db.refresh(memory)
    return memory


@router.delete("/{memory_id}")
def delete_memory(
    memory_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    memory = db.query(Memory).filter(Memory.id == memory_id, Memory.user_id == user.id).first()
    if not memory:
        raise HTTPException(status_code=404, detail="Memory not found")
    memory.status = "deleted"
    db.commit()

    audit_logger.log(
        db,
        user_id=user.id,
        event_type="memory.delete",
        source="web",
        action="delete_memory",
        input_summary=f"memory_id={memory_id}",
    )

    return {"detail": "Deleted"}
