import uuid
from datetime import datetime, timezone
from sqlalchemy import (
    Column, String, Integer, Text, Boolean, DateTime, Float, ForeignKey, JSON
)
from sqlalchemy.orm import relationship
from app.db.database import Base


def gen_id() -> str:
    return str(uuid.uuid4())[:12]


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"
    id = Column(String, primary_key=True, default=gen_id)
    username = Column(String, unique=True, nullable=False, index=True)
    password_hash = Column(String, nullable=False)
    role = Column(String, nullable=False, default="user")  # admin | user
    status = Column(String, nullable=False, default="active")  # active | disabled
    created_at = Column(DateTime, default=utcnow)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)

    sessions = relationship("Session", back_populates="user", cascade="all, delete-orphan")
    conversations = relationship("Conversation", back_populates="user", cascade="all, delete-orphan")
    files = relationship("File", back_populates="user", cascade="all, delete-orphan")
    memories = relationship("Memory", back_populates="user", cascade="all, delete-orphan")


class Session(Base):
    __tablename__ = "sessions"
    id = Column(String, primary_key=True, default=gen_id)
    user_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    token = Column(String, unique=True, nullable=False, index=True)
    expires_at = Column(DateTime, nullable=False)
    created_at = Column(DateTime, default=utcnow)

    user = relationship("User", back_populates="sessions")


class Conversation(Base):
    __tablename__ = "conversations"
    id = Column(String, primary_key=True, default=gen_id)
    user_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    title = Column(String, default="New Conversation")
    status = Column(String, default="active")  # active | archived
    created_at = Column(DateTime, default=utcnow)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)

    user = relationship("User", back_populates="conversations")
    messages = relationship("Message", back_populates="conversation", cascade="all, delete-orphan")


class Message(Base):
    __tablename__ = "messages"
    id = Column(String, primary_key=True, default=gen_id)
    conversation_id = Column(String, ForeignKey("conversations.id"), nullable=False, index=True)
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    role = Column(String, nullable=False)  # user | assistant | system
    content = Column(Text, nullable=False)
    content_summary = Column(String)
    source_refs = Column(JSON)  # list of citation references
    model_used = Column(String)
    token_usage = Column(JSON)
    created_at = Column(DateTime, default=utcnow)

    conversation = relationship("Conversation", back_populates="messages")


class File(Base):
    __tablename__ = "files"
    id = Column(String, primary_key=True, default=gen_id)
    user_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    conversation_id = Column(String, ForeignKey("conversations.id"))
    original_name = Column(String, nullable=False)
    storage_path = Column(String, nullable=False)
    mime_type = Column(String)
    sha256 = Column(String)
    size = Column(Integer)
    status = Column(String, default="uploaded")  # uploaded|parsing|parsed|indexed|failed|rejected|pending_confirmation
    metadata_json = Column(JSON)
    created_at = Column(DateTime, default=utcnow)

    user = relationship("User", back_populates="files")


class RagflowDataset(Base):
    __tablename__ = "ragflow_datasets"
    id = Column(String, primary_key=True, default=gen_id)
    user_id = Column(String, ForeignKey("users.id"), nullable=True, index=True)
    ragflow_dataset_id = Column(String, nullable=False)
    name = Column(String, nullable=False)
    scope = Column(String, default="user")  # user | internal
    created_at = Column(DateTime, default=utcnow)


class RagflowDocument(Base):
    __tablename__ = "ragflow_documents"
    id = Column(String, primary_key=True, default=gen_id)
    user_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    file_id = Column(String, ForeignKey("files.id"))
    ragflow_dataset_id = Column(String, nullable=False)
    ragflow_document_id = Column(String)
    status = Column(String, default="pending")  # pending|parsing|parsed|failed
    created_at = Column(DateTime, default=utcnow)


class Memory(Base):
    __tablename__ = "memories"
    id = Column(String, primary_key=True, default=gen_id)
    user_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    type = Column(String, nullable=False)  # profile|fact|preference|procedure|workflow
    content = Column(Text, nullable=False)
    sensitivity = Column(String, default="low")  # low|medium|high
    confidence = Column(Float, default=0.0)
    user_confirmed = Column(Boolean, default=False)
    source_conversation_id = Column(String, ForeignKey("conversations.id"))
    status = Column(String, default="active")  # active|archived|deleted
    created_at = Column(DateTime, default=utcnow)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)

    user = relationship("User", back_populates="memories")


class McpServer(Base):
    __tablename__ = "mcp_servers"
    id = Column(String, primary_key=True, default=gen_id)
    name = Column(String, unique=True, nullable=False)
    type = Column(String, default="stdio")  # stdio|http|sse
    command = Column(String)
    args_json = Column(JSON)
    env_json = Column(JSON)
    enabled = Column(Boolean, default=False)
    risk_profile = Column(String, default="medium")  # low|medium|high|critical
    notes = Column(Text)
    created_at = Column(DateTime, default=utcnow)


class McpPermission(Base):
    __tablename__ = "mcp_permissions"
    id = Column(String, primary_key=True, default=gen_id)
    user_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    server_id = Column(String, ForeignKey("mcp_servers.id"), nullable=False)
    allowed_tools_json = Column(JSON, default=list)
    denied_tools_json = Column(JSON, default=list)
    created_at = Column(DateTime, default=utcnow)


class Confirmation(Base):
    __tablename__ = "confirmations"
    id = Column(String, primary_key=True, default=gen_id)
    user_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    conversation_id = Column(String, ForeignKey("conversations.id"))
    task_id = Column(String)
    operation_type = Column(String, nullable=False)
    risk_level = Column(String, nullable=False)
    proposal_json = Column(JSON, nullable=False)
    status = Column(String, default="pending")  # pending|approved|rejected|expired
    created_at = Column(DateTime, default=utcnow)
    approved_at = Column(DateTime)


class AuditLog(Base):
    __tablename__ = "audit_logs"
    id = Column(String, primary_key=True, default=gen_id)
    timestamp = Column(DateTime, default=utcnow, index=True)
    user_id = Column(String, index=True)
    conversation_id = Column(String)
    task_id = Column(String)
    event_type = Column(String, nullable=False, index=True)
    risk_level = Column(String, default="low")
    source = Column(String)
    action = Column(String)
    input_summary = Column(String)
    output_summary = Column(String)
    status = Column(String, default="success")
    error = Column(Text)
    hash = Column(String)
    ip_address = Column(String)
    user_agent = Column(String)


class ModelProvider(Base):
    __tablename__ = "model_providers"
    id = Column(String, primary_key=True, default=gen_id)
    owner_user_id = Column(String, ForeignKey("users.id"), nullable=True)
    provider = Column(String, nullable=False)  # ollama|openai|anthropic|custom
    base_url = Column(String, nullable=False)
    model_name = Column(String, nullable=False)
    api_key_encrypted = Column(String)
    config_json = Column(JSON, default=dict)
    enabled = Column(Boolean, default=True)
    created_at = Column(DateTime, default=utcnow)
