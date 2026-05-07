import json
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from app.db.models import Memory
from app.core.config import settings


# In-memory short-term store
_short_term_store: dict[str, dict] = {}


class MemoryManager:
    def get_active_memories(self, db: Session, user_id: str, limit: int = 20) -> list[Memory]:
        return db.query(Memory).filter(
            Memory.user_id == user_id,
            Memory.status == "active",
        ).order_by(Memory.updated_at.desc()).limit(limit).all()

    def create_memory(
        self,
        db: Session,
        user_id: str,
        memory_type: str,
        content: str,
        sensitivity: str = "low",
        user_confirmed: bool = False,
        source_conversation_id: str = None,
        confidence: float = 0.8,
    ) -> Memory:
        memory = Memory(
            user_id=user_id,
            type=memory_type,
            content=content,
            sensitivity=sensitivity,
            confidence=confidence,
            user_confirmed=user_confirmed,
            source_conversation_id=source_conversation_id,
        )
        db.add(memory)
        db.commit()
        db.refresh(memory)
        return memory

    def auto_classify_and_store(
        self,
        db: Session,
        user_id: str,
        conversation_id: str,
        user_message: str,
        assistant_response: str,
    ) -> Memory | None:
        # Simple heuristic-based classification for MVP
        # In production, use LLM-based MemoryClassifier

        low_sensitivity_keywords = {
            "偏好": "preference",
            "喜欢": "preference",
            "习惯": "preference",
            "风格": "preference",
            "语言": "preference",
            "记住": "fact",
            "我是": "profile",
        }

        high_sensitivity_keywords = [
            "邮箱", "手机", "电话", "地址", "密码", "token", "api_key",
            "身份证", "护照", "银行卡", "信用卡", "工资", "薪资",
        ]

        # Check for high sensitivity - skip auto-storage
        for kw in high_sensitivity_keywords:
            if kw in user_message:
                return None

        # Check for low sensitivity patterns
        for kw, mem_type in low_sensitivity_keywords.items():
            if kw in user_message:
                # Check if similar memory already exists
                existing = db.query(Memory).filter(
                    Memory.user_id == user_id,
                    Memory.type == mem_type,
                    Memory.status == "active",
                    Memory.content.contains(kw),
                ).first()

                if not existing:
                    return self.create_memory(
                        db=db,
                        user_id=user_id,
                        memory_type=mem_type,
                        content=user_message[:500],
                        sensitivity="low",
                        user_confirmed=True,
                        source_conversation_id=conversation_id,
                        confidence=0.6,
                    )
        return None

    # Short-term memory
    def set_short_term(self, key: str, value: dict, ttl_seconds: int = None):
        ttl = ttl_seconds or settings.SHORT_TERM_TTL_HOURS * 3600
        _short_term_store[key] = {
            "value": value,
            "expires_at": datetime.now(timezone.utc).timestamp() + ttl,
        }

    def get_short_term(self, key: str) -> dict | None:
        entry = _short_term_store.get(key)
        if not entry:
            return None
        if datetime.now(timezone.utc).timestamp() > entry["expires_at"]:
            del _short_term_store[key]
            return None
        return entry["value"]

    def clear_short_term(self, key: str):
        _short_term_store.pop(key, None)

    def cleanup_expired_short_term(self):
        now = datetime.now(timezone.utc).timestamp()
        expired = [k for k, v in _short_term_store.items() if now > v["expires_at"]]
        for k in expired:
            del _short_term_store[k]


memory_manager = MemoryManager()
