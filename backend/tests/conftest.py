import os
import pytest
from pathlib import Path
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.db.database import Base, get_db
from app.main import app
from app.core.config import settings
from app.auth.password import hash_password
from app.db.models import User

TEST_DB_URL = "sqlite:///./test_agent.db"
engine = create_engine(TEST_DB_URL, connect_args={"check_same_thread": False})
TestSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    db = TestSession()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture(autouse=True)
def setup_db():
    # Ensure test data directories exist
    Path(settings.DATA_ROOT).mkdir(parents=True, exist_ok=True)
    settings.ensure_user_dirs("admin_001")
    settings.ensure_user_dirs("user_001")

    Base.metadata.create_all(bind=engine)
    app.dependency_overrides[get_db] = override_get_db
    yield
    Base.metadata.drop_all(bind=engine)
    app.dependency_overrides.clear()
    # Cleanup test db (ignore on Windows where file may be locked)
    try:
        if os.path.exists("./test_agent.db"):
            os.remove("./test_agent.db")
    except PermissionError:
        pass


@pytest.fixture
def db():
    db = TestSession()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def admin_user(db):
    user = User(id="admin_001", username="testadmin", password_hash=hash_password("admin123"), role="admin")
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@pytest.fixture
def normal_user(db):
    user = User(id="user_001", username="testuser", password_hash=hash_password("user123"), role="user")
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@pytest.fixture
def admin_session(client, admin_user):
    resp = client.post("/api/auth/login", json={"username": "testadmin", "password": "admin123"})
    assert resp.status_code == 200
    return resp.cookies.get("session_token")


@pytest.fixture
def user_session(client, normal_user):
    resp = client.post("/api/auth/login", json={"username": "testuser", "password": "user123"})
    assert resp.status_code == 200
    return resp.cookies.get("session_token")
