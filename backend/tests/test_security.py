from app.core.security import security_engine, SecurityCheckInput
from app.core.schemas import DSLCommand, RiskLevel


def test_chat_is_low_risk():
    result = security_engine.check(SecurityCheckInput(
        user_id="u1", operation="chat",
    ))
    assert result.allowed is True
    assert result.risk_level == RiskLevel.low
    assert result.requires_confirmation is False


def test_file_read_requires_confirmation():
    result = security_engine.check(SecurityCheckInput(
        user_id="u1", operation="file.read",
        target_files=["/data/agent/users/u1/workspace/doc.txt"],
    ))
    assert result.allowed is True
    assert result.risk_level == RiskLevel.high
    assert result.requires_confirmation is True


def test_file_delete_is_critical():
    result = security_engine.check(SecurityCheckInput(
        user_id="u1", operation="file.delete",
        target_files=["/data/agent/users/u1/workspace/doc.txt"],
    ))
    assert result.allowed is True
    assert result.risk_level == RiskLevel.critical
    assert result.requires_strong_confirmation is True


def test_cross_user_workspace_blocked():
    result = security_engine.check(SecurityCheckInput(
        user_id="u1", operation="file.read",
        target_files=["/data/agent/users/u2/workspace/doc.txt"],
    ))
    assert result.allowed is False
    assert result.risk_level == RiskLevel.critical


def test_dotenv_access_blocked():
    result = security_engine.check(SecurityCheckInput(
        user_id="u1", operation="file.read",
        target_files=["/data/agent/users/u1/workspace/.env"],
    ))
    assert result.allowed is False


def test_mcp_filesystem_high_risk():
    result = security_engine.check(SecurityCheckInput(
        user_id="u1", operation="mcp.call",
        mcp_server="filesystem", mcp_tool="read_text_file",
    ))
    assert result.allowed is True
    assert result.risk_level == RiskLevel.high
    assert result.requires_confirmation is True


def test_mcp_office_send_critical():
    result = security_engine.check(SecurityCheckInput(
        user_id="u1", operation="mcp.call",
        mcp_server="microsoft_workiq", mcp_tool="send_email",
    ))
    assert result.risk_level == RiskLevel.critical
    assert result.requires_strong_confirmation is True


def test_cloud_upload_critical():
    result = security_engine.check(SecurityCheckInput(
        user_id="u1", operation="model.upload_file",
        uses_user_data=True, leaves_local_network=True,
    ))
    assert result.risk_level == RiskLevel.critical
    assert result.requires_strong_confirmation is True


def test_memory_read_low_risk():
    result = security_engine.check(SecurityCheckInput(
        user_id="u1", operation="memory.read",
    ))
    assert result.risk_level == RiskLevel.low
    assert result.requires_confirmation is False
