import json
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.db.models import User, Conversation, Message
from app.core.schemas import ChatRequest, MessageOut, ConversationOut
from app.core.auth import get_current_user
from app.core.audit import audit_logger
from app.agent.orchestrator import orchestrator

router = APIRouter(prefix="/api/chat", tags=["chat"])


@router.post("")
async def chat(
    req: ChatRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    # Get or create conversation
    conversation = None
    if req.conversation_id:
        conversation = db.query(Conversation).filter(
            Conversation.id == req.conversation_id,
            Conversation.user_id == user.id,
        ).first()

    if not conversation:
        conversation = Conversation(user_id=user.id, title=req.message[:50])
        db.add(conversation)
        db.commit()
        db.refresh(conversation)

    # Save user message
    user_msg = Message(
        conversation_id=conversation.id,
        user_id=user.id,
        role="user",
        content=req.message,
        content_summary=req.message[:200],
    )
    db.add(user_msg)
    db.commit()

    # Process through orchestrator
    result = await orchestrator.process_message(
        db=db,
        user_id=user.id,
        conversation_id=conversation.id,
        user_message=req.message,
        model_id=req.model_id,
    )

    # Save assistant message
    assistant_msg = Message(
        conversation_id=conversation.id,
        user_id=user.id,
        role="assistant",
        content=result.content,
        content_summary=result.content[:200],
        source_refs=[s for s in result.sources],
    )
    db.add(assistant_msg)
    db.commit()

    return {
        "conversation_id": conversation.id,
        "message": result.content,
        "sources": result.sources,
        "needs_confirmation": result.needs_confirmation,
        "confirmation_id": result.confirmation_id,
    }


@router.post("/stream")
async def chat_stream(
    req: ChatRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    conversation = None
    if req.conversation_id:
        conversation = db.query(Conversation).filter(
            Conversation.id == req.conversation_id,
            Conversation.user_id == user.id,
        ).first()

    if not conversation:
        conversation = Conversation(user_id=user.id, title=req.message[:50])
        db.add(conversation)
        db.commit()
        db.refresh(conversation)

    user_msg = Message(
        conversation_id=conversation.id,
        user_id=user.id,
        role="user",
        content=req.message,
        content_summary=req.message[:200],
    )
    db.add(user_msg)
    db.commit()

    async def generate():
        # For MVP, use non-streaming orchestrator and send as single chunk
        result = await orchestrator.process_message(
            db=db,
            user_id=user.id,
            conversation_id=conversation.id,
            user_message=req.message,
            model_id=req.model_id,
        )

        if result.needs_confirmation:
            yield f"data: {json.dumps({'type': 'confirmation', 'confirmation_id': result.confirmation_id, 'content': result.content})}\n\n"
        else:
            yield f"data: {json.dumps({'type': 'token', 'content': result.content})}\n\n"
            if result.sources:
                yield f"data: {json.dumps({'type': 'source', 'sources': result.sources})}\n\n"

        yield f"data: {json.dumps({'type': 'done', 'conversation_id': conversation.id})}\n\n"

        assistant_msg = Message(
            conversation_id=conversation.id,
            user_id=user.id,
            role="assistant",
            content=result.content,
            content_summary=result.content[:200],
            source_refs=[s for s in result.sources],
        )
        db.add(assistant_msg)
        db.commit()

    return StreamingResponse(generate(), media_type="text/event-stream")


@router.get("/conversations", response_model=list[ConversationOut])
def list_conversations(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return db.query(Conversation).filter(
        Conversation.user_id == user.id,
    ).order_by(Conversation.updated_at.desc()).limit(50).all()


@router.get("/conversations/{conversation_id}", response_model=list[MessageOut])
def get_messages(conversation_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    conv = db.query(Conversation).filter(
        Conversation.id == conversation_id,
        Conversation.user_id == user.id,
    ).first()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return db.query(Message).filter(
        Message.conversation_id == conversation_id,
    ).order_by(Message.created_at).all()
