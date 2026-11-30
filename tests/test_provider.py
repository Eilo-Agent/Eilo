import json

import httpx
import pytest
from fastapi.testclient import TestClient

from eilo.config import Settings
from eilo.provider import create_provider_app


ALIAS = "eilo/qwen3.5-4b"


def make_settings(**overrides):
    options = {
        "_env_file": None,
        "provider_upstream_base_url": "http://127.0.0.1:11434/v1",
        "provider_upstream_api_key": "upstream-secret",
        "provider_models": {ALIAS: "qwen3.5:4b"},
    }
    options.update(overrides)
    return Settings(**options)


def test_lists_only_eilo_model_aliases():
    app = create_provider_app(make_settings())
    with TestClient(app) as client:
        response = client.get("/v1/models")

    assert response.status_code == 200
    assert response.json() == {
        "object": "list",
        "data": [{"id": ALIAS, "object": "model", "owned_by": "eilo"}],
    }


@pytest.mark.asyncio
async def test_chat_maps_alias_and_preserves_tools_and_upstream_auth():
    captured = {}

    async def upstream(request: httpx.Request) -> httpx.Response:
        captured["url"] = str(request.url)
        captured["authorization"] = request.headers.get("authorization")
        captured["payload"] = json.loads(request.content)
        return httpx.Response(
            200,
            json={"id": "chatcmpl-test", "choices": [{"message": {"content": "hello"}}]},
        )

    app = create_provider_app(
        make_settings(), upstream_transport=httpx.MockTransport(upstream)
    )
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://eilo.test"
    ) as client:
        response = await client.post(
            "/v1/chat/completions",
            json={
                "model": ALIAS,
                "messages": [{"role": "user", "content": "hello"}],
                "tools": [{"type": "function", "function": {"name": "lookup"}}],
                "tool_choice": "auto",
            },
        )

    assert response.status_code == 200
    assert response.json()["model"] == ALIAS
    assert captured["url"] == "http://127.0.0.1:11434/v1/chat/completions"
    assert captured["authorization"] == "Bearer upstream-secret"
    assert captured["payload"]["model"] == "qwen3.5:4b"
    assert captured["payload"]["tools"][0]["function"]["name"] == "lookup"
    assert captured["payload"]["tool_choice"] == "auto"


@pytest.mark.asyncio
async def test_unknown_alias_and_streaming_are_rejected_before_upstream_call():
    calls = 0

    async def upstream(_: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return httpx.Response(200, json={"choices": [{"message": {"content": "ok"}}]})

    app = create_provider_app(
        make_settings(), upstream_transport=httpx.MockTransport(upstream)
    )
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://eilo.test"
    ) as client:
        unknown = await client.post(
            "/v1/chat/completions", json={"model": "not-an-eilo-model", "messages": [{"role": "user"}]}
        )
        streaming = await client.post(
            "/v1/chat/completions",
            json={"model": ALIAS, "messages": [{"role": "user"}], "stream": True},
        )

    assert unknown.status_code == 400
    assert streaming.status_code == 501
    assert calls == 0


@pytest.mark.asyncio
async def test_upstream_failure_is_sanitized():
    async def upstream(_: httpx.Request) -> httpx.Response:
        return httpx.Response(401, json={"error": "secret upstream diagnostic"})

    app = create_provider_app(
        make_settings(), upstream_transport=httpx.MockTransport(upstream)
    )
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://eilo.test"
    ) as client:
        response = await client.post(
            "/v1/chat/completions",
            json={"model": ALIAS, "messages": [{"role": "user", "content": "hi"}]},
        )

    assert response.status_code == 502
    assert "secret upstream diagnostic" not in response.text
    assert "upstream-secret" not in response.text


def test_direct_remote_http_api_is_rejected():
    with pytest.raises(ValueError, match="must use HTTPS"):
        Settings(_env_file=None, api_base_url="http://api.example/v1")


def test_credentials_in_upstream_url_are_rejected():
    with pytest.raises(ValueError, match="Do not embed credentials"):
        make_settings(provider_upstream_base_url="http://user:password@127.0.0.1/v1")


def test_non_loopback_http_upstream_is_rejected():
    with pytest.raises(ValueError, match="must use HTTPS"):
        make_settings(provider_upstream_base_url="http://models.example/v1")
