"""Modal deployment for a private Eilo agent API backed by local vLLM.

Run from the repository root. Install the project and a current Modal SDK first:
    python -m pip install -e . "modal>=1.1"
    modal setup
    modal secret create eilo-app-auth EILO_HOSTED_API_KEY=<long-random-secret>
    modal deploy deploy/modal_eilo.py

Create a separate Modal Proxy Token in the Modal dashboard. Requests must send
that token for Modal's outer proxy authentication and EILO_HOSTED_API_KEY in the
X-Eilo-API-Key header for application-level authentication.

This starter intentionally accepts only one user message per request and does
not persist chat history. It exposes only Eilo's built-in calculator and UTC
clock tools. Do not treat it as a multi-user production deployment.
"""

from __future__ import annotations

import asyncio
import hmac
import logging
import os
import subprocess
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Literal
from uuid import uuid4

import modal
import uvicorn
from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field

# The Modal image receives the src-layout package below. The local deployment
# process does not need Eilo installed merely to define the Modal app.
REPO_ROOT = Path(__file__).resolve().parents[1]
SRC_ROOT = REPO_ROOT / "src"


APP_NAME = "eilo-agent-vllm"
MODEL_ID = "Qwen/Qwen3.5-4B"
MODEL_ALIAS = "eilo/qwen3.5-4b"
API_PORT = 8000
VLLM_PORT = 8001
API_KEY_SECRET_NAME = "eilo-app-auth"
HF_CACHE_VOLUME_NAME = "eilo-hf-cache"
VLLM_CACHE_VOLUME_NAME = "eilo-vllm-cache"
STARTUP_TIMEOUT_SECONDS = 15 * 60
INFERENCE_TIMEOUT_SECONDS = 5 * 60
MAX_REQUEST_BYTES = 64 * 1024
MAX_USER_CHARS = 16_000

# EiloAgent's OpenAI-compatible client talks only to this container's local
# vLLM process. These image variables are set before Eilo's Settings load.
image = (
    modal.Image.from_registry(
        "nvidia/cuda:12.9.0-devel-ubuntu22.04",
        add_python="3.12",
    )
    .entrypoint([])
    .uv_pip_install(
        "vllm",
        "fastapi>=0.115,<1",
        "uvicorn>=0.30,<1",
        "httpx>=0.27,<1",
        "pydantic>=2.7,<3",
        "pydantic-settings>=2.2,<3",
        "jsonschema>=4.22,<5",
        extra_index_url="https://wheels.vllm.ai/nightly",
        pre=True,
        extra_options="--torch-backend=auto",
    )
    .add_local_dir(SRC_ROOT / "eilo", remote_path="/root/eilo-src/eilo", copy=True)
    .env(
        {
            "PYTHONPATH": "/root/eilo-src",
            "EILO_API_BASE_URL": f"http://127.0.0.1:{VLLM_PORT}/v1",
            "EILO_API_KEY": "",
            "EILO_MODEL": MODEL_ALIAS,
            "EILO_TIMEOUT_SECONDS": str(INFERENCE_TIMEOUT_SECONDS),
            "EILO_MAX_TOOL_ROUNDS": "8",
        }
    )
)

hf_cache = modal.Volume.from_name(HF_CACHE_VOLUME_NAME, create_if_missing=True)
vllm_cache = modal.Volume.from_name(VLLM_CACHE_VOLUME_NAME, create_if_missing=True)
app = modal.App(APP_NAME)
logger = logging.getLogger("eilo.modal")


class ChatMessage(BaseModel):
    model_config = ConfigDict(extra="forbid")

    role: Literal["user"]
    content: str = Field(min_length=1, max_length=MAX_USER_CHARS)


class ChatCompletionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    model: str = MODEL_ALIAS
    messages: list[ChatMessage] = Field(min_length=1, max_length=1)
    stream: bool = False


class RequestBodyLimitMiddleware:
    """Reject oversized chat request bodies before JSON parsing."""

    def __init__(self, asgi_app, max_bytes: int) -> None:
        self.asgi_app = asgi_app
        self.max_bytes = max_bytes

    async def __call__(self, scope, receive, send) -> None:
        if scope["type"] != "http" or scope.get("path") != "/v1/chat/completions":
            await self.asgi_app(scope, receive, send)
            return

        content_length = next(
            (
                value
                for key, value in scope.get("headers", [])
                if key.lower() == b"content-length"
            ),
            None,
        )
        if content_length is not None:
            try:
                if int(content_length) > self.max_bytes:
                    await self._too_large(send)
                    return
            except ValueError:
                await self._bad_content_length(send)
                return

        body = bytearray()
        more_body = True
        while more_body:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            if message["type"] != "http.request":
                continue
            body.extend(message.get("body", b""))
            if len(body) > self.max_bytes:
                await self._too_large(send)
                return
            more_body = message.get("more_body", False)

        body_sent = False

        async def replay_body():
            nonlocal body_sent
            if not body_sent:
                body_sent = True
                return {"type": "http.request", "body": bytes(body), "more_body": False}
            return await receive()

        await self.asgi_app(scope, replay_body, send)

    @staticmethod
    async def _too_large(send) -> None:
        payload = b'{"detail":"Request body is too large."}'
        await send(
            {
                "type": "http.response.start",
                "status": 413,
                "headers": [(b"content-type", b"application/json")],
            }
        )
        await send({"type": "http.response.body", "body": payload})

    @staticmethod
    async def _bad_content_length(send) -> None:
        payload = b'{"detail":"Invalid Content-Length header."}'
        await send(
            {
                "type": "http.response.start",
                "status": 400,
                "headers": [(b"content-type", b"application/json")],
            }
        )
        await send({"type": "http.response.body", "body": payload})


api = FastAPI(title="Eilo Agent API", version="0.1.0", docs_url=None, redoc_url=None)
api.add_middleware(RequestBodyLimitMiddleware, max_bytes=MAX_REQUEST_BYTES)


def require_api_key(
    supplied_key: str | None = Header(default=None, alias="X-Eilo-API-Key"),
) -> None:
    expected_key = os.environ.get("EILO_HOSTED_API_KEY", "")
    if not expected_key:
        raise HTTPException(status_code=503, detail="Hosted API authentication is not configured.")
    if not supplied_key or not hmac.compare_digest(supplied_key, expected_key):
        raise HTTPException(status_code=401, detail="Invalid API credentials.")


@api.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@api.post("/v1/chat/completions")
async def chat_completions(
    request: ChatCompletionRequest,
    _: None = Depends(require_api_key),
) -> JSONResponse:
    if request.stream:
        raise HTTPException(status_code=501, detail="Streaming is not supported.")
    if request.model != MODEL_ALIAS:
        raise HTTPException(status_code=400, detail="Unknown Eilo model alias.")

    # Deliberately accept a single user message only. The server owns its system
    # prompt and tool definitions, so clients cannot inject system/tool history.
    message = request.messages[0].content.strip()
    if not message:
        raise HTTPException(status_code=400, detail="A non-empty user message is required.")

    from eilo.agent import EiloAgent
    from eilo.tools.basic import register_basic_tools
    from eilo.tools.registry import ToolRegistry

    tools = ToolRegistry()
    register_basic_tools(tools)
    agent = EiloAgent(tools=tools)
    try:
        answer = await asyncio.wait_for(
            agent.run(message),
            timeout=INFERENCE_TIMEOUT_SECONDS,
        )
    except TimeoutError as exc:
        raise HTTPException(status_code=504, detail="Agent request timed out.") from exc
    except Exception as exc:
        # Keep upstream details and user content out of public error responses/logs.
        logger.error("Eilo agent request failed (%s)", type(exc).__name__)
        raise HTTPException(status_code=502, detail="Agent request failed.") from exc

    return JSONResponse(
        {
            "id": f"chatcmpl-{uuid4().hex}",
            "object": "chat.completion",
            "created": int(time.time()),
            "model": MODEL_ALIAS,
            "choices": [
                {
                    "index": 0,
                    "message": {"role": "assistant", "content": answer},
                    "finish_reason": "stop",
                }
            ],
        }
    )


@app.server(
    image=image,
    gpu="L4",
    port=API_PORT,
    secrets=[modal.Secret.from_name(API_KEY_SECRET_NAME)],
    volumes={
        "/root/.cache/huggingface": hf_cache,
        "/root/.cache/vllm": vllm_cache,
    },
    startup_timeout=STARTUP_TIMEOUT_SECONDS,
    scaledown_window=10 * 60,
    target_concurrency=1,
    max_concurrency=1,
    max_containers=1,
    exit_grace_period=60,
    unauthenticated=False,
)
class EiloServer:
    @modal.enter()
    def start(self) -> None:
        if not os.environ.get("EILO_HOSTED_API_KEY"):
            raise RuntimeError(
                f"Modal Secret {API_KEY_SECRET_NAME!r} must define EILO_HOSTED_API_KEY."
            )

        command = [
            "vllm",
            "serve",
            MODEL_ID,
            "--host",
            "127.0.0.1",
            "--port",
            str(VLLM_PORT),
            "--served-model-name",
            MODEL_ALIAS,
            # This starter only accepts text, so omit the vision encoder.
            "--language-model-only",
            # Keep the KV cache footprint modest for a single L4 GPU.
            "--max-model-len",
            "8192",
            "--reasoning-parser",
            "qwen3",
            "--enable-auto-tool-choice",
            "--tool-call-parser",
            "qwen3_coder",
        ]
        self.vllm_process = subprocess.Popen(command)
        self._wait_for_vllm()

        self.uvicorn_server = uvicorn.Server(
            uvicorn.Config(
                api,
                host="0.0.0.0",
                port=API_PORT,
                log_level="info",
                access_log=False,
            )
        )
        self.api_thread = threading.Thread(
            target=self.uvicorn_server.run,
            name="eilo-api",
            daemon=True,
        )
        self.api_thread.start()
        self._wait_for_api()

    def _wait_for_vllm(self) -> None:
        deadline = time.monotonic() + STARTUP_TIMEOUT_SECONDS
        health_url = f"http://127.0.0.1:{VLLM_PORT}/health"
        while time.monotonic() < deadline:
            if self.vllm_process.poll() is not None:
                raise RuntimeError("vLLM exited before becoming healthy.")
            try:
                with urllib.request.urlopen(health_url, timeout=2) as response:
                    if response.status == 200:
                        return
            except (urllib.error.URLError, TimeoutError, OSError):
                time.sleep(2)
        raise TimeoutError("Timed out waiting for vLLM to become healthy.")

    @staticmethod
    def _wait_for_api() -> None:
        deadline = time.monotonic() + 30
        health_url = f"http://127.0.0.1:{API_PORT}/health"
        while time.monotonic() < deadline:
            try:
                with urllib.request.urlopen(health_url, timeout=2) as response:
                    if response.status == 200:
                        return
            except (urllib.error.URLError, TimeoutError, OSError):
                time.sleep(0.25)
        raise TimeoutError("Timed out waiting for the Eilo API to become healthy.")

    @modal.exit()
    def stop(self) -> None:
        server = getattr(self, "uvicorn_server", None)
        if server is not None:
            server.should_exit = True
        thread = getattr(self, "api_thread", None)
        if thread is not None:
            thread.join(timeout=20)

        process = getattr(self, "vllm_process", None)
        if process is not None and process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=20)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)
