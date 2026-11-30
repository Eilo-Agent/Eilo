"""Local OpenAI-compatible Eilo model gateway."""

from typing import Any

import httpx
from fastapi import Body, FastAPI, HTTPException

from .config import Settings, settings


def create_provider_app(
    config: Settings | None = None,
    *,
    upstream_transport: httpx.AsyncBaseTransport | None = None,
) -> FastAPI:
    """Create the Eilo gateway app; the CLI binds it to loopback only."""
    provider_settings = config or settings
    app = FastAPI(title="Eilo Provider", version="0.1.0", docs_url=None, redoc_url=None)

    @app.get("/v1/models")
    async def list_models() -> dict[str, Any]:
        return {
            "object": "list",
            "data": [
                {"id": alias, "object": "model", "owned_by": "eilo"}
                for alias in sorted(provider_settings.provider_models)
            ],
        }

    @app.post("/v1/chat/completions")
    async def chat_completions(payload: dict[str, Any] = Body(...)) -> dict[str, Any]:
        alias = payload.get("model")
        if not isinstance(alias, str) or alias not in provider_settings.provider_models:
            raise HTTPException(status_code=400, detail="Unknown Eilo model alias.")
        if payload.get("stream") is True:
            raise HTTPException(
                status_code=501,
                detail="Streaming chat completions are not supported by this Eilo provider yet.",
            )
        if not isinstance(payload.get("messages"), list) or not payload["messages"]:
            raise HTTPException(status_code=400, detail="A non-empty messages array is required.")

        upstream_payload = {**payload, "model": provider_settings.provider_models[alias]}
        headers = {"Content-Type": "application/json"}
        if provider_settings.provider_upstream_api_key:
            headers["Authorization"] = f"Bearer {provider_settings.provider_upstream_api_key}"

        try:
            async with httpx.AsyncClient(
                timeout=provider_settings.timeout_seconds,
                transport=upstream_transport,
                follow_redirects=False,
            ) as client:
                response = await client.post(
                    f"{provider_settings.provider_upstream_base_url}/chat/completions",
                    headers=headers,
                    json=upstream_payload,
                )
                response.raise_for_status()
                result = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise HTTPException(
                status_code=502,
                detail="Configured upstream model request failed.",
            ) from exc

        if not isinstance(result, dict) or not isinstance(result.get("choices"), list) or not result[
            "choices"
        ]:
            raise HTTPException(status_code=502, detail="Upstream returned an invalid chat response.")
        result["model"] = alias
        return result

    return app
