from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings for the procurement research service."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    openai_model: str = Field(default="gpt-5.5", alias="OPENAI_MODEL")
    service_name: str = Field(default="Procurement Research Agent", alias="SERVICE_NAME")
    default_minimum_vendor_count: int = Field(default=5, ge=5, alias="DEFAULT_MINIMUM_VENDOR_COUNT")
    request_timeout_seconds: int = Field(default=180, ge=30, alias="REQUEST_TIMEOUT_SECONDS")
    max_agent_turns: int = Field(default=60, ge=10, alias="MAX_AGENT_TURNS")
    enable_hosted_web_search: bool = Field(default=True, alias="ENABLE_HOSTED_WEB_SEARCH")
    enable_artifact_saving: bool = Field(default=True, alias="ENABLE_ARTIFACT_SAVING")
    output_directory: str = Field(default="outputs/proposals", alias="OUTPUT_DIRECTORY")


@lru_cache
def get_settings() -> Settings:
    """Return cached service settings."""

    return Settings()
