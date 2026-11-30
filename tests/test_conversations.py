import os
import stat

import pytest

from eilo.conversations import ConversationStore


def test_conversation_store_round_trips_messages_in_order(tmp_path):
    database_path = str(tmp_path / "conversations.sqlite3")
    store = ConversationStore(database_path)
    messages = [
        {"role": "user", "content": "Remember the number 42."},
        {"role": "assistant", "content": "I will keep it in this session."},
    ]

    store.append("session-a", messages)
    store.close()

    reopened_store = ConversationStore(database_path)
    assert reopened_store.load("session-a") == messages


def test_conversations_are_isolated_by_session(tmp_path):
    store = ConversationStore(str(tmp_path / "conversations.sqlite3"))
    store.append("session-a", [{"role": "user", "content": "private A"}])
    store.append("session-b", [{"role": "user", "content": "private B"}])

    assert store.load("session-a") == [{"role": "user", "content": "private A"}]
    assert store.load("session-b") == [{"role": "user", "content": "private B"}]


def test_append_prunes_old_messages(tmp_path):
    store = ConversationStore(str(tmp_path / "conversations.sqlite3"))
    store.append(
        "session-a",
        [
            {"role": "user", "content": "first"},
            {"role": "assistant", "content": "second"},
        ],
        keep_last=2,
    )
    store.append(
        "session-a",
        [{"role": "user", "content": "third"}],
        keep_last=2,
    )

    assert store.load("session-a") == [
        {"role": "user", "content": "third"},
    ]


def test_load_discards_history_without_a_complete_user_turn(tmp_path):
    store = ConversationStore(str(tmp_path / "conversations.sqlite3"))
    store.append(
        "session-a",
        [
            {"role": "user", "content": "question"},
            {
                "role": "assistant",
                "tool_calls": [{"id": "call-1", "type": "function"}],
            },
            {"role": "tool", "tool_call_id": "call-1", "content": "result"},
            {"role": "assistant", "content": "answer"},
        ],
    )

    assert store.load("session-a", limit=2) == []


def test_system_messages_are_not_persisted(tmp_path):
    store = ConversationStore(str(tmp_path / "conversations.sqlite3"))

    with pytest.raises(ValueError, match="Only user, assistant, and tool"):
        store.append("session-a", [{"role": "system", "content": "do not store"}])


def test_invalid_session_ids_and_limits_are_rejected(tmp_path):
    store = ConversationStore(str(tmp_path / "conversations.sqlite3"))

    with pytest.raises(ValueError, match="cannot be empty"):
        store.load(" ")
    with pytest.raises(ValueError, match="128 characters"):
        store.load("x" * 129)
    with pytest.raises(ValueError, match="at least 1"):
        store.load("session-a", limit=0)


def test_in_memory_conversation_store_survives_between_operations():
    store = ConversationStore(":memory:")
    store.append("session-a", [{"role": "user", "content": "ephemeral"}])

    assert store.load("session-a") == [{"role": "user", "content": "ephemeral"}]
    store.close()


@pytest.mark.skipif(os.name != "posix", reason="POSIX file-mode assertion")
def test_conversation_database_file_is_private(tmp_path):
    database_path = tmp_path / "conversations.sqlite3"
    ConversationStore(str(database_path))
    assert stat.S_IMODE(database_path.stat().st_mode) == 0o600

    os.chmod(database_path, 0o644)
    ConversationStore(str(database_path))
    assert stat.S_IMODE(database_path.stat().st_mode) == 0o600
