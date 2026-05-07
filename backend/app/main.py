from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.db.database import init_db, SessionLocal
from app.db.models import User
from app.auth.password import hash_password


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    settings.data_path.mkdir(parents=True, exist_ok=True)
    settings.users_path.mkdir(parents=True, exist_ok=True)
    init_db()

    # Ensure admin user exists
    db = SessionLocal()
    try:
        admin = db.query(User).filter(User.username == settings.ADMIN_USERNAME).first()
        if not admin:
            admin = User(
                username=settings.ADMIN_USERNAME,
                password_hash=hash_password(settings.ADMIN_PASSWORD),
                role="admin",
            )
            db.add(admin)
            db.commit()
            settings.ensure_user_dirs(admin.id)
    finally:
        db.close()

    yield
    # Shutdown


app = FastAPI(
    title=settings.APP_NAME,
    version="0.1.0",
    lifespan=lifespan,
)

# CORS
origins = [o.strip() for o in settings.CORS_ORIGINS.split(",")]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Import and mount routers
from app.api.auth import router as auth_router
from app.api.chat import router as chat_router
from app.api.files import router as files_router
from app.api.models import router as models_router
from app.api.memory import router as memory_router
from app.api.ragflow import router as ragflow_router
from app.api.mcp import router as mcp_router
from app.api.logs import router as logs_router
from app.api.confirmations import router as confirmations_router
from app.api.admin import router as admin_router

app.include_router(auth_router)
app.include_router(chat_router)
app.include_router(files_router)
app.include_router(models_router)
app.include_router(memory_router)
app.include_router(ragflow_router)
app.include_router(mcp_router)
app.include_router(logs_router)
app.include_router(confirmations_router)
app.include_router(admin_router)


@app.get("/api/health")
def health():
    return {"status": "ok", "app": settings.APP_NAME}
