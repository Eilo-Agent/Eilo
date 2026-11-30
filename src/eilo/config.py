"""Application configuration."""

from ipaddress import ip_address
from urllib.parse import urlsplit

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

DEFAULT_MODEL_MAP = {"eilo/qwen3.5-4b": "qwen3.5:4b"}


def _is_loopback(host: str) -> bool:
    if host.lower() == "localhost":
        return True
    try:
        return ip_address(host).is_loopback
    except ValueError:
        return False


class Settings(BaseSettings):
    # The agent client uses Eilo's local gateway by default. These settings can
    # still point directly at any OpenAI-compatible endpoint when desired.
    api_base_url: str = "http://127.0.0.1:8000/v1"
    api_key: str = ""
    model: str = "eilo/qwen3.5-4b"
    timeout_seconds: float = Field(default=60.0, gt=0, le=600)
    max_tool_rounds: int = 8
    conversation_history_messages: int = Field(default=100, ge=1, le=1000)
    database_path: str = "./data/eilo-memory.sqlite3"
    system_prompt_path: str = ""

    # Eilo's local OpenAI-compatible provider proxies a configured upstream.
    # Keep its listener on loopback; expose it remotely only through an
    # authenticated TLS-terminating reverse proxy.
    provider_upstream_base_url: str = "http://127.0.0.1:11434/v1"
    provider_upstream_api_key: str = ""
    provider_models: dict[str, str] = Field(default_factory=lambda: DEFAULT_MODEL_MAP.copy())
    provider_port: int = Field(default=8000, ge=1, le=65535)

    model_config = SettingsConfigDict(
        env_prefix="EILO_", env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    @field_validator("api_base_url")
    @classmethod
    def validate_api_base_url(cls, value: str) -> str:
        parsed = urlsplit(value)
        if parsed.scheme not in {"http", "https"} or not parsed.hostname:
            raise ValueError("EILO_API_BASE_URL must be an HTTP(S) URL.")
        if parsed.username or parsed.password:
            raise ValueError("Do not embed credentials in EILO_API_BASE_URL.")
        if parsed.scheme != "https" and not _is_loopback(parsed.hostname):
            raise ValueError("Non-loopback API URLs must use HTTPS.")
        return value.rstrip("/")

    @field_validator("provider_upstream_base_url")
    @classmethod
    def validate_provider_upstream_base_url(cls, value: str) -> str:
        parsed = urlsplit(value)
        if parsed.scheme not in {"http", "https"} or not parsed.hostname:
            raise ValueError("EILO_PROVIDER_UPSTREAM_BASE_URL must be an HTTP(S) URL.")
        if parsed.username or parsed.password:
            raise ValueError("Do not embed credentials in EILO_PROVIDER_UPSTREAM_BASE_URL.")
        if parsed.scheme != "https" and not _is_loopback(parsed.hostname):
            raise ValueError("Non-loopback upstream URLs must use HTTPS.")
        return value.rstrip("/")

    @field_validator("provider_models")
    @classmethod
    def validate_provider_models(cls, value: dict[str, str]) -> dict[str, str]:
        if not value:
            raise ValueError("At least one Eilo model alias must be configured.")
        if any(not alias.strip() or not target.strip() for alias, target in value.items()):
            raise ValueError("Eilo model aliases and upstream model names cannot be blank.")
        return value


settings = Settings()
