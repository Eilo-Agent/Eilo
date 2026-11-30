"""Command-line interface."""

import asyncio
import uuid

import typer
from rich.console import Console

from .agent import EiloAgent
from .config import settings
from .conversations import ConversationStore
from .memory import MemoryStore
from .tools.basic import register_basic_tools
from .tools.registry import ToolRegistry

app = typer.Typer(help="Eilo AI agent")
console = Console()


def build_agent(conversations: ConversationStore | None = None) -> EiloAgent:
    registry = ToolRegistry()
    register_basic_tools(registry)
    return EiloAgent(tools=registry, conversations=conversations)


@app.command()
def chat(
    message: str | None = typer.Argument(None, help="Message to send to Eilo"),
    session: str | None = typer.Option(None, "--session", help="Resume and save this chat session"),
    interactive: bool = typer.Option(False, "--interactive", "-i", help="Start an interactive chat"),
) -> None:
    if interactive and message is not None:
        raise typer.BadParameter("Do not pass a message when using --interactive.")
    if not interactive and message is None:
        raise typer.BadParameter("Provide a message or use --interactive.")

    session_id = session or (uuid.uuid4().hex[:12] if interactive else None)
    conversations = None

    try:
        conversations = ConversationStore(settings.database_path) if session_id else None
        agent = build_agent(conversations)
        if interactive:
            console.print(f"Eilo session: {session_id} (type /exit to quit)")
            while True:
                try:
                    user_message = console.input("[bold cyan]You> [/]")
                except EOFError:
                    break
                if user_message.strip().lower() in {"/exit", "/quit"}:
                    break
                if not user_message.strip():
                    continue
                try:
                    answer = asyncio.run(agent.run(user_message, session_id=session_id))
                    console.print(f"[bold green]Eilo>[/] {answer}")
                except Exception as exc:
                    console.print(f"[red]Eilo error:[/red] {type(exc).__name__}: {exc}")
        else:
            answer = asyncio.run(agent.run(message, session_id=session_id))
            console.print(answer)
    except Exception as exc:
        console.print(f"[red]Eilo error:[/red] {type(exc).__name__}: {exc}")
        raise typer.Exit(code=1) from exc
    finally:
        if conversations is not None:
            conversations.close()


@app.command()
def remember(content: str = typer.Argument(..., help="A non-sensitive note to store")) -> None:
    memory = MemoryStore(settings.database_path)
    console.print(f"Stored memory #{memory.add(content)}")


@app.command()
def recall(query: str = typer.Argument(..., help="Keywords to search")) -> None:
    for item in MemoryStore(settings.database_path).search(query):
        console.print(f"#{item['id']} — {item['content']}")


if __name__ == "__main__":
    app()
