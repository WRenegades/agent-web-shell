import pytest
from app.core.schemas import DSLCommand, ExecutionPlan, PlanStep
from app.agent.dsl import dsl_validator, VALID_COMMAND_TYPES
from app.agent.source_attribution import source_engine


def test_dsl_valid_command():
    cmd = DSLCommand(command_type="rag.search", args={"query": "test"})
    valid, err = dsl_validator.validate_command(cmd)
    assert valid is True
    assert err == ""


def test_dsl_invalid_command():
    cmd = DSLCommand(command_type="invalid.command", args={})
    valid, err = dsl_validator.validate_command(cmd)
    assert valid is False
    assert "Unknown" in err


def test_all_command_types_valid():
    for ct in VALID_COMMAND_TYPES:
        cmd = DSLCommand(command_type=ct, args={})
        valid, _ = dsl_validator.validate_command(cmd)
        assert valid is True, f"Command type {ct} should be valid"


def test_source_attribution_with_sources():
    sources = [
        {"type": "memory", "memory_id": "m1"},
        {"type": "ragflow", "citation_id": "KB-1", "file_name": "doc.pdf"},
        {"type": "user_upload", "file_name": "data.csv"},
    ]
    text = source_engine.build_sources_text(sources)
    assert "KB-1" in text
    assert "doc.pdf" in text
    assert "data.csv" in text
    assert "memory_id=m1" in text


def test_source_attribution_empty():
    text = source_engine.build_sources_text([])
    assert "模型通用知识" in text


def test_format_response():
    response = source_engine.format_response("Hello world", [{"type": "model_prior"}])
    assert "Hello world" in response
    assert "数据来源" in response
    assert "模型通用知识" in response


def test_format_refusal():
    refusal = source_engine.format_refusal("资料不足", ["记忆: 无", "知识库: 无"])
    assert "无法可靠回答" in refusal
    assert "资料不足" in refusal
    assert "记忆: 无" in refusal


def test_plan_schema():
    plan = ExecutionPlan(
        task_id="t1", intent="test", user_id="u1",
        steps=[
            PlanStep(
                step_id="1", type="rag.search", description="search",
                dsl_command=DSLCommand(command_type="rag.search", args={"query": "test"}),
                risk_level="medium",
            )
        ],
    )
    assert len(plan.steps) == 1
    assert plan.steps[0].dsl_command.command_type == "rag.search"
