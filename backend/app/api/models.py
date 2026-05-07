from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.db.models import User, ModelProvider
from app.core.schemas import ModelProviderCreate, ModelProviderOut, ModelTestRequest
from app.core.auth import get_current_user, require_admin
from app.core.audit import audit_logger

router = APIRouter(prefix="/api/models", tags=["models"])


@router.get("/providers", response_model=list[ModelProviderOut])
def list_providers(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return db.query(ModelProvider).filter(
        (ModelProvider.owner_user_id == user.id) | (ModelProvider.owner_user_id.is_(None))
    ).all()


@router.post("/providers", response_model=ModelProviderOut)
def create_provider(
    req: ModelProviderCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    provider = ModelProvider(
        owner_user_id=user.id,
        provider=req.provider,
        base_url=req.base_url,
        model_name=req.model_name,
        api_key_encrypted=req.api_key,
        config_json=req.config_json or {},
        enabled=req.enabled,
    )
    db.add(provider)
    db.commit()
    db.refresh(provider)

    audit_logger.log(
        db,
        user_id=user.id,
        event_type="model.provider.create",
        source="web",
        action="create_provider",
        input_summary=f"provider={req.provider}, model={req.model_name}",
    )

    return provider


@router.post("/test")
async def test_provider(
    req: ModelTestRequest,
    user: User = Depends(get_current_user),
):
    import httpx
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            headers = {"Content-Type": "application/json"}
            if req.api_key:
                headers["Authorization"] = f"Bearer {req.api_key}"

            resp = await client.post(
                f"{req.base_url}/v1/chat/completions",
                headers=headers,
                json={
                    "model": req.model_name,
                    "messages": [{"role": "user", "content": "Hello, respond with just 'OK'"}],
                    "max_tokens": 10,
                },
            )
            if resp.status_code == 200:
                return {"status": "ok", "detail": "Connection successful"}
            return {"status": "error", "detail": f"HTTP {resp.status_code}: {resp.text[:200]}"}
    except Exception as e:
        return {"status": "error", "detail": str(e)[:200]}


@router.get("/available")
def available_models(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    providers = db.query(ModelProvider).filter(
        ModelProvider.enabled == True,
        (ModelProvider.owner_user_id == user.id) | (ModelProvider.owner_user_id.is_(None)),
    ).all()
    return [
        {
            "id": p.id,
            "provider": p.provider,
            "model_name": p.model_name,
            "base_url": p.base_url,
            "supports_tools": p.config_json.get("supports_tools", False) if p.config_json else False,
            "supports_vision": p.config_json.get("supports_vision", False) if p.config_json else False,
        }
        for p in providers
    ]
