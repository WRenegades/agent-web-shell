from app.core.audit import audit_logger, redact_sensitive, compute_hash


def test_audit_log_write(db, normal_user):
    entry = audit_logger.log(
        db, user_id=normal_user.id, event_type="test.event",
        source="test", action="test_action", input_summary="test input",
    )
    assert entry.id is not None
    assert entry.event_type == "test.event"
    assert entry.hash is not None


def test_redact_sensitive():
    data = {
        "username": "testuser",
        "password": "secret123",
        "api_key": "sk-abc123",
        "content": "normal text",
    }
    redacted = redact_sensitive(data)
    assert redacted["username"] == "testuser"
    assert redacted["password"] == "[REDACTED]"
    assert redacted["api_key"] == "[REDACTED]"
    assert redacted["content"] == "normal text"


def test_hash_computation():
    h1 = compute_hash("test:data")
    h2 = compute_hash("test:data")
    h3 = compute_hash("test:other")
    assert h1 == h2
    assert h1 != h3
    assert len(h1) == 16


def test_user_can_only_see_own_logs(client, user_session, normal_user, db):
    audit_logger.log(db, user_id=normal_user.id, event_type="user.event", source="test")
    audit_logger.log(db, user_id="other_user", event_type="other.event", source="test")
    resp = client.get("/api/logs", cookies={"session_token": user_session})
    assert resp.status_code == 200
    logs = resp.json()
    for log in logs:
        assert log["user_id"] == normal_user.id
