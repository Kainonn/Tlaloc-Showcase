"""Application settings."""

from functools import lru_cache
from typing import Literal

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Environment-backed settings."""

    # General
    app_name: str = Field(default="tlaloc", validation_alias="APP_NAME")
    version: str = Field(default="0.1.0", validation_alias="VERSION")
    environment: Literal["dev", "staging", "prod"] = Field(
        default="dev",
        validation_alias=AliasChoices("ENVIRONMENT", "APP_ENV"),
    )
    debug: bool = Field(default=True, validation_alias="DEBUG")

    # Server
    host: str = Field(default="0.0.0.0", validation_alias=AliasChoices("HOST", "APP_HOST"))
    port: int = Field(default=8000, validation_alias=AliasChoices("PORT", "APP_PORT"))

    # AI / LLM
    llm_provider: str = Field(default="aichat", validation_alias="LLM_PROVIDER")
    llm_endpoint: str = Field(default="http://localhost:7700", validation_alias="LLM_ENDPOINT")
    llm_model: str = Field(default="qwen3:14b", validation_alias="LLM_MODEL")
    enable_company_llm_refinement: bool = Field(
        default=False,
        validation_alias="ENABLE_COMPANY_LLM_REFINEMENT",
    )
    timeout_seconds: int = Field(default=60, validation_alias="TIMEOUT_SECONDS")
    aichat_base_url: str = Field(
        default="http://localhost:7700",
        validation_alias="AICHAT_BASE_URL",
    )
    aichat_stateless_path: str = Field(
        default="/api/chat/stateless",
        validation_alias="AICHAT_STATELESS_PATH",
    )
    aichat_timeout_seconds: int = Field(
        default=45,
        validation_alias="AICHAT_TIMEOUT_SECONDS",
    )
    tlaloc_conversation_model: str = Field(
        default="qwen3:14b",
        validation_alias="TLALOC_CONVERSATION_MODEL",
    )
    enable_conversation_llm: bool = Field(
        default=False,
        validation_alias="ENABLE_CONVERSATION_LLM",
    )

    # System
    enable_logs: bool = Field(default=True, validation_alias="ENABLE_LOGS")
    log_level: str = Field(default="INFO", validation_alias="LOG_LEVEL")
    max_request_size: int | None = Field(default=None, validation_alias="MAX_REQUEST_SIZE")

    # Security placeholders
    api_key: str | None = Field(default=None, validation_alias="API_KEY")
    internal_token: str | None = Field(default=None, validation_alias="INTERNAL_TOKEN")

    # Optional API behavior
    api_prefix: str = Field(default="/", validation_alias="API_PREFIX")
    allowed_origins: str = Field(default="*", validation_alias="ALLOWED_ORIGINS")

    # Backward-compatible aliases for existing app code.
    @property
    def app_env(self) -> str:
        return self.environment

    @property
    def app_host(self) -> str:
        return self.host

    @property
    def app_port(self) -> int:
        return self.port

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()
