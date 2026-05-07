from app.memory.manager import memory_manager
from app.db.models import Memory


def test_create_memory(db, normal_user):
    memory = memory_manager.create_memory(
        db=db, user_id=normal_user.id,
        memory_type="preference", content="User prefers Chinese responses",
        sensitivity="low", user_confirmed=True,
    )
    assert memory.id is not None
    assert memory.type == "preference"
    assert memory.sensitivity == "low"
    assert memory.user_confirmed is True


def test_get_active_memories(db, normal_user):
    memory_manager.create_memory(db=db, user_id=normal_user.id, memory_type="fact", content="Fact 1")
    memory_manager.create_memory(db=db, user_id=normal_user.id, memory_type="fact", content="Fact 2")
    memories = memory_manager.get_active_memories(db, normal_user.id)
    assert len(memories) == 2


def test_auto_classify_low_sensitivity(db, normal_user):
    result = memory_manager.auto_classify_and_store(
        db=db, user_id=normal_user.id, conversation_id="conv1",
        user_message="我喜欢用中文回答", assistant_response="好的",
    )
    assert result is not None
    assert result.sensitivity == "low"
    assert result.user_confirmed is True


def test_auto_classify_high_sensitivity_skipped(db, normal_user):
    result = memory_manager.auto_classify_and_store(
        db=db, user_id=normal_user.id, conversation_id="conv1",
        user_message="我的邮箱是test@example.com", assistant_response="好的",
    )
    assert result is None


def test_short_term_memory():
    memory_manager.set_short_term("key1", {"data": "value1"})
    result = memory_manager.get_short_term("key1")
    assert result == {"data": "value1"}
    memory_manager.clear_short_term("key1")
    assert memory_manager.get_short_term("key1") is None


def test_memory_not_shared_between_users(db, normal_user, admin_user):
    memory_manager.create_memory(db=db, user_id=normal_user.id, memory_type="fact", content="User1 fact")
    memory_manager.create_memory(db=db, user_id=admin_user.id, memory_type="fact", content="Admin fact")
    user1_memories = memory_manager.get_active_memories(db, normal_user.id)
    admin_memories = memory_manager.get_active_memories(db, admin_user.id)
    assert len(user1_memories) == 1
    assert len(admin_memories) == 1
    assert user1_memories[0].content == "User1 fact"
    assert admin_memories[0].content == "Admin fact"
