from pydantic_settings import BaseSettings
from pathlib import Path
import os


class Settings(BaseSettings):
    APP_NAME: str = "Agent Web Shell"
    DEBUG: bool = False

    # Database
    DATABASE_URL: str = "sqlite:///./data/agent.db"

    # Auth
    SECRET_KEY: str = "change-me-in-production-use-openssl-rand-hex-32"
    SESSION_TTL_HOURS: int = 24
    ADMIN_USERNAME: str = "admin"
    ADMIN_PASSWORD: str = "admin"

    # File storage
    DATA_ROOT: str = "./data"
    MAX_UPLOAD_SIZE_MB: int = 100
    MAX_FILES_PER_UPLOAD: int = 20

    # RAGFlow
    RAGFLOW_BASE_URL: str = "http://127.0.0.1:9380"
    RAGFLOW_API_KEY: str = ""
    RAGFLOW_DEFAULT_DATASET_ID: str = ""
    RAGFLOW_INTERNAL_DATASET_IDS: str = ""
    RAGFLOW_ENABLE_USER_DATASET: bool = True
    RAGFLOW_TIMEOUT_SECONDS: int = 60

    # Model defaults
    DEFAULT_MODEL_TEMPERATURE: float = 0.2
    DEFAULT_MODEL_MAX_TOKENS: int = 4096
    DEFAULT_MODEL_CONTEXT_WINDOW: int = 32768

    # Confirmation
    CONFIRMATION_TIMEOUT_MINUTES: int = 5

    # Memory
    SHORT_TERM_TTL_HOURS: int = 2

    # MCP
    MCP_TIMEOUT_SECONDS: int = 30

    # CORS
    CORS_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:3000"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

    @property
    def data_path(self) -> Path:
        return Path(self.DATA_ROOT)

    @property
    def users_path(self) -> Path:
        return self.data_path / "users"

    @property
    def db_path(self) -> Path:
        return self.data_path / "agent.db"

    def get_user_workspace(self, user_id: str) -> Path:
        return self.users_path / user_id / "workspace"

    def get_user_uploads(self, user_id: str) -> Path:
        return self.users_path / user_id / "uploads"

    def get_user_temp(self, user_id: str) -> Path:
        return self.users_path / user_id / "temp"

    def ensure_user_dirs(self, user_id: str) -> None:
        for d in [
            self.get_user_workspace(user_id),
            self.get_user_uploads(user_id),
            self.get_user_temp(user_id),
            self.users_path / user_id / "memory",
            self.users_path / user_id / "logs",
            self.users_path / user_id / "exports",
        ]:
            d.mkdir(parents=True, exist_ok=True)


settings = Settings()
