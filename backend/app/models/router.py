import httpx
from sqlalchemy.orm import Session
from app.db.models import ModelProvider
from app.core.config import settings
from app.core.audit import audit_logger


class ModelRouter:
    async def call(
        self,
        db: Session,
        model_id: str = None,
        user_id: str = None,
        messages: list[dict] = None,
        temperature: float = None,
        max_tokens: int = None,
        stream: bool = False,
    ) -> dict:
        # Find provider
        provider = None
        if model_id:
            provider = db.query(ModelProvider).filter(ModelProvider.id == model_id).first()

        if not provider:
            provider = db.query(ModelProvider).filter(ModelProvider.enabled == True).first()

        if not provider:
            return {"success": False, "error": "No model provider configured"}

        temperature = temperature or provider.config_json.get("temperature", settings.DEFAULT_MODEL_TEMPERATURE)
        max_tokens = max_tokens or provider.config_json.get("max_tokens", settings.DEFAULT_MODEL_MAX_TOKENS)

        try:
            headers = {"Content-Type": "application/json"}
            if provider.api_key_encrypted:
                headers["Authorization"] = f"Bearer {provider.api_key_encrypted}"

            payload = {
                "model": provider.model_name,
                "messages": messages,
                "temperature": temperature,
                "max_tokens": max_tokens,
                "stream": stream,
            }

            if provider.config_json.get("supports_tools"):
                payload["tools"] = provider.config_json.get("tools", [])

            async with httpx.AsyncClient(timeout=120) as client:
                resp = await client.post(
                    f"{provider.base_url}/v1/chat/completions",
                    headers=headers,
                    json=payload,
                )

                if resp.status_code != 200:
                    error_text = resp.text[:300]
                    audit_logger.log(
                        db,
                        user_id=user_id,
                        event_type="model.call",
                        source="model",
                        action="call",
                        status="failed",
                        error=error_text,
                        input_summary=f"provider={provider.provider}, model={provider.model_name}",
                    )
                    return {"success": False, "error": f"Model API error: {resp.status_code}"}

                data = resp.json()
                content = data.get("choices", [{}])[0].get("message", {}).get("content", "")
                usage = data.get("usage", {})

                audit_logger.log(
                    db,
                    user_id=user_id,
                    event_type="model.call",
                    source="model",
                    action="call",
                    input_summary=f"provider={provider.provider}, model={provider.model_name}",
                    output_summary=f"tokens={usage.get('total_tokens', 0)}",
                )

                return {
                    "success": True,
                    "content": content,
                    "model": f"{provider.provider}/{provider.model_name}",
                    "usage": usage,
                }

        except Exception as e:
            audit_logger.log(
                db,
                user_id=user_id,
                event_type="model.call",
                source="model",
                action="call",
                status="failed",
                error=str(e)[:200],
            )
            return {"success": False, "error": str(e)[:200]}

    async def stream_call(
        self,
        db: Session,
        model_id: str = None,
        user_id: str = None,
        messages: list[dict] = None,
    ):
        provider = None
        if model_id:
            provider = db.query(ModelProvider).filter(ModelProvider.id == model_id).first()
        if not provider:
            provider = db.query(ModelProvider).filter(ModelProvider.enabled == True).first()
        if not provider:
            yield {"error": "No model provider configured"}
            return

        headers = {"Content-Type": "application/json"}
        if provider.api_key_encrypted:
            headers["Authorization"] = f"Bearer {provider.api_key_encrypted}"

        payload = {
            "model": provider.model_name,
            "messages": messages,
            "temperature": settings.DEFAULT_MODEL_TEMPERATURE,
            "max_tokens": settings.DEFAULT_MODEL_MAX_TOKENS,
            "stream": True,
        }

        try:
            async with httpx.AsyncClient(timeout=120) as client:
                async with client.stream(
                    "POST",
                    f"{provider.base_url}/v1/chat/completions",
                    headers=headers,
                    json=payload,
                ) as resp:
                    async for line in resp.aiter_lines():
                        if line.startswith("data: "):
                            data = line[6:]
                            if data.strip() == "[DONE]":
                                yield {"done": True}
                                break
                            try:
                                chunk = __import__("json").loads(data)
                                delta = chunk.get("choices", [{}])[0].get("delta", {})
                                if "content" in delta:
                                    yield {"token": delta["content"]}
                            except Exception:
                                continue
        except Exception as e:
            yield {"error": str(e)[:200]}


model_router = ModelRouter()
