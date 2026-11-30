import pytest

from eilo.agent import EiloAgent
from eilo.approvals import RiskLevel
from eilo.conversations import ConversationStore
from eilo.tools.registry import Tool, ToolRegistry


class FakeLLM:
    def __init__(self, responses):
        self.responses = iter(responses)
        self.requests = []

    async def chat(self, messages, tools=None):
        self.requests.append(messages)
        return next(self.responses)


def completion(message):
    return {"choices": [{"message": message}]}


@pytest.mark.asyncio
async def test_agent_resumes_saved_session_history(tmp_path):
    llm = FakeLLM(
        [
            completion({"role": "assistant", "content": "The project is Eilo."}),
            completion({"role": "assistant", "content": "Yes, we are discussing Eilo."}),
        ]
    )
    store = ConversationStore(str(tmp_path / "conversations.sqlite3"))
    agent = EiloAgent(llm=llm, conversations=store)

    assert await agent.run("My project is Eilo.", session_id="project") == "The project is Eilo."
    assert await agent.run("What project did I mention?", session_id="project") == (
        "Yes, we are discussing Eilo."
    )

    second_request = llm.requests[1]
    assert [message["role"] for message in second_request] == [
        "system",
        "user",
        "assistant",
        "user",
        "assistant",
    ]
    assert second_request[1]["content"] == "My project is Eilo."
    assert second_request[3]["content"] == "What project did I mention?"


@pytest.mark.asyncio
async def test_agent_persists_assistant_tool_exchange(tmp_path):
    async def return_value(_: dict):
        return {"value": 7}

    registry = ToolRegistry()
    registry.register(
        Tool(
            "read_value",
            "Return a test value.",
            {"type": "object", "properties": {}, "additionalProperties": False},
            RiskLevel.LOW,
            return_value,
        )
    )
    llm = FakeLLM(
        [
            completion(
                {
                    "role": "assistant",
                    "tool_calls": [
                        {
                            "id": "call-1",
                            "type": "function",
                            "function": {"name": "read_value", "arguments": "{}"},
                        }
                    ],
                }
            ),
            completion({"role": "assistant", "content": "The value is 7."}),
        ]
    )
    store = ConversationStore(str(tmp_path / "conversations.sqlite3"))
    agent = EiloAgent(llm=llm, tools=registry, conversations=store)

    assert await agent.run("Read the value.", session_id="tool-session") == "The value is 7."
    history = store.load("tool-session")
    assert [message["role"] for message in history] == [
        "user",
        "assistant",
        "tool",
        "assistant",
    ]
    assert history[2]["tool_call_id"] == "call-1"
    assert history[2]["content"] == '{"value": 7}'


@pytest.mark.asyncio
async def test_agent_does_not_persist_without_session_id(tmp_path):
    llm = FakeLLM([completion({"role": "assistant", "content": "No history saved."})])
    store = ConversationStore(str(tmp_path / "conversations.sqlite3"))
    agent = EiloAgent(llm=llm, conversations=store)

    assert await agent.run("Hello") == "No history saved."
    assert store.load("unrelated-session") == []


@pytest.mark.asyncio
async def test_agent_rejects_blank_messages_before_provider_call():
    llm = FakeLLM([])
    agent = EiloAgent(llm=llm)

    with pytest.raises(ValueError, match="cannot be empty"):
        await agent.run("  ")
    assert llm.requests == []
