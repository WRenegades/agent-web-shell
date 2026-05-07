from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
from enum import Enum


# --- Enums ---

class UserRole(str, Enum):
    admin = "admin"
    user = "user"


class RiskLevel(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"
    critical = "critical"


class FileStatus(str, Enum):
    uploaded = "uploaded"
    parsing = "parsing"
    parsed = "parsed"
    indexed = "indexed"
    failed = "failed"
    rejected = "rejected"
    pending_confirmation = "pending_confirmation"


class ConfirmationStatus(str, Enum):
    pending = "pending"
    approved = "approved"
    rejected = "rejected"
    expired = "expired"


class MemoryType(str, Enum):
    profile = "profile"
    fact = "fact"
    preference = "preference"
    procedure = "procedure"
    workflow = "workflow"


class Sensitivity(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"


# --- Auth ---

class LoginRequest(BaseModel):
    username: str
    password: str


class LoginResponse(BaseModel):
    user_id: str
    username: str
    role: str


class UserOut(BaseModel):
    id: str
    username: str
    role: str
    status: str
    created_at: datetime

    class Config:
        from_attributes = True


class UserCreate(BaseModel):
    username: str = Field(min_length=2, max_length=64)
    password: str = Field(min_length=4, max_length=128)
    role: str = "user"


# --- Conversation ---

class ConversationOut(BaseModel):
    id: str
    title: str
    status: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class MessageOut(BaseModel):
    id: str
    role: str
    content: str
    content_summary: Optional[str] = None
    source_refs: Optional[list] = None
    model_used: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


# --- Chat ---

class ChatRequest(BaseModel):
    conversation_id: Optional[str] = None
    message: str = Field(min_length=1, max_length=32000)
    model_id: Optional[str] = None
    ragflow_dataset_ids: Optional[list[str]] = None


class ChatStreamChunk(BaseModel):
    type: str  # token | source | confirmation | done | error
    content: Optional[str] = None
    sources: Optional[list] = None
    confirmation_id: Optional[str] = None
    error: Optional[str] = None


# --- Files ---

class FileOut(BaseModel):
    id: str
    original_name: str
    mime_type: Optional[str] = None
    sha256: Optional[str] = None
    size: Optional[int] = None
    status: str
    metadata_json: Optional[dict] = None
    created_at: datetime

    class Config:
        from_attributes = True


# --- Memory ---

class MemoryCreate(BaseModel):
    type: MemoryType = MemoryType.fact
    content: str = Field(min_length=1, max_length=10000)
    sensitivity: Sensitivity = Sensitivity.low
    source_conversation_id: Optional[str] = None


class MemoryUpdate(BaseModel):
    content: Optional[str] = None
    status: Optional[str] = None


class MemoryOut(BaseModel):
    id: str
    type: str
    content: str
    sensitivity: str
    confidence: float
    user_confirmed: bool
    source_conversation_id: Optional[str] = None
    status: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# --- Model Provider ---

class ModelProviderCreate(BaseModel):
    provider: str = "openai"
    base_url: str
    model_name: str
    api_key: Optional[str] = None
    config_json: Optional[dict] = None
    enabled: bool = True


class ModelProviderOut(BaseModel):
    id: str
    provider: str
    base_url: str
    model_name: str
    config_json: Optional[dict] = None
    enabled: bool
    created_at: datetime

    class Config:
        from_attributes = True


class ModelTestRequest(BaseModel):
    provider: str = "openai"
    base_url: str
    model_name: str
    api_key: Optional[str] = None


# --- RAGFlow ---

class RagflowSearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=2000)
    dataset_ids: Optional[list[str]] = None
    top_k: int = 5


class RagflowDatasetCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    scope: str = "user"


class RagflowChunkOut(BaseModel):
    citation_id: str
    chunk_id: str
    dataset_id: str
    document_id: str
    file_id: Optional[str] = None
    file_name: Optional[str] = None
    page: Optional[int] = None
    section: Optional[str] = None
    score: float
    text: str
    source_type: str


# --- MCP ---

class McpServerCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    type: str = "stdio"
    command: Optional[str] = None
    args_json: Optional[list] = None
    env_json: Optional[dict] = None
    enabled: bool = False
    risk_profile: str = "medium"
    notes: Optional[str] = None


class McpServerOut(BaseModel):
    id: str
    name: str
    type: str
    command: Optional[str] = None
    args_json: Optional[list] = None
    env_json: Optional[dict] = None
    enabled: bool
    risk_profile: str
    notes: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class McpCallRequest(BaseModel):
    server_name: str
    tool_name: str
    arguments: dict = {}


# --- Confirmation ---

class ConfirmationOut(BaseModel):
    id: str
    user_id: str
    conversation_id: Optional[str] = None
    task_id: Optional[str] = None
    operation_type: str
    risk_level: str
    proposal_json: dict
    status: str
    created_at: datetime
    approved_at: Optional[datetime] = None

    class Config:
        from_attributes = True


# --- Audit Log ---

class AuditLogOut(BaseModel):
    id: str
    timestamp: datetime
    user_id: Optional[str] = None
    conversation_id: Optional[str] = None
    task_id: Optional[str] = None
    event_type: str
    risk_level: str
    source: Optional[str] = None
    action: Optional[str] = None
    input_summary: Optional[str] = None
    output_summary: Optional[str] = None
    status: str
    error: Optional[str] = None
    ip_address: Optional[str] = None

    class Config:
        from_attributes = True


# --- DSL ---

class DSLCommand(BaseModel):
    command_type: str
    args: dict = {}
    description: Optional[str] = None


class PlanStep(BaseModel):
    step_id: str
    type: str
    description: str
    dsl_command: DSLCommand
    risk_level: str = "low"
    requires_confirmation: bool = False


class ExecutionPlan(BaseModel):
    task_id: str
    intent: str
    user_id: str
    requires_rag: bool = False
    requires_file_access: bool = False
    requires_mcp: bool = False
    requires_office: bool = False
    requires_model: bool = True
    steps: list[PlanStep] = []
    expected_sources: list[str] = []
    refusal_allowed: bool = True


# --- Security ---

class SecurityCheckInput(BaseModel):
    user_id: str
    operation: str
    dsl_command: Optional[DSLCommand] = None
    mcp_server: Optional[str] = None
    mcp_tool: Optional[str] = None
    target_files: list[str] = []
    external_services: list[str] = []
    uses_user_data: bool = False
    leaves_local_network: bool = False


class SecurityCheckOutput(BaseModel):
    allowed: bool
    risk_level: RiskLevel = RiskLevel.low
    requires_confirmation: bool = False
    requires_strong_confirmation: bool = False
    reason: str = ""
    redacted_preview: Optional[str] = None
