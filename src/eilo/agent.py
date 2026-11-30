"""Bounded tool-using agent loop."""

import json
from typing import Any

from .config import settings
from .conversations import ConversationStore
from .llm import OpenAICompatibleClient
from .prompts import load_system_prompt
from .tools.registry import ToolRegistry


class EiloAgent:
    def __init__(
        self,
        llm: OpenAICompatibleClient | None = None,
        tools: ToolRegistry | None = None,
        conversations: ConversationStore | None = None,
    ) -> None:
        self.llm = llm or OpenAICompatibleClient()
        self.tools = tools or ToolRegistry()
        self.conversations = conversations

    async def run(self, user_message: str, session_id: str | None = None) -> str:
        if not isinstance(user_message, str) or not user_message.strip():
            raise ValueError("User message cannot be empty.")

        if session_id is not None and self.conversations is None:
            self.conversations = ConversationStore(settings.database_path)

        history = (
            self.conversations.load(session_id, settings.conversation_history_messages)
            if session_id is not None and self.conversations is not None
            else []
        )
        messages: list[dict[str, Any]] = [
            {"role": "system", "content": load_system_prompt()},
            *history,
            {"role": "user", "content": user_message},
        ]
        new_messages: list[dict[str, Any]] = [{"role": "user", "content": user_message}]
        for _ in range(settings.max_tool_rounds):
            response = await self.llm.chat(messages, self.tools.schemas())
            assistant = response["choices"][0].get("message", {})
            if not isinstance(assistant, dict):
                raise RuntimeError("Provider returned an invalid assistant message.")
            assistant = {"role": "assistant", **assistant}
            if assistant.get("role") != "assistant":
                raise RuntimeError("Provider returned a message with an invalid role.")
            messages.append(assistant)
            new_messages.append(assistant)
            calls = assistant.get("tool_calls") or []
            if not calls:
                content = assistant.get("content")
                answer = content if isinstance(content, str) else ""
                if session_id is not None and self.conversations is not None:
                    self.conversations.append(
                        session_id,
                        new_messages,
                        keep_last=settings.conversation_history_messages,
                    )
                return answer
            for call in calls:
                if not isinstance(call, dict) or not isinstance(call.get("function"), dict):
                    raise RuntimeError("Provider returned an invalid tool call.")
                call_id = call.get("id")
                if not isinstance(call_id, str) or not call_id:
                    raise RuntimeError("Provider returned a tool call without an ID.")
                function = call.get("function", {})
                name, arguments = function.get("name"), function.get("arguments", "{}")
                try:
                    result = await self.tools.execute(name, arguments)
                    output = json.dumps(result, default=str)
                except Exception as exc:
                    output = json.dumps({"error": type(exc).__name__, "message": str(exc)})
                tool_message = {"role": "tool", "tool_call_id": call_id, "content": output}
                messages.append(tool_message)
                new_messages.append(tool_message)
        raise RuntimeError("Maximum tool-call rounds reached.")
