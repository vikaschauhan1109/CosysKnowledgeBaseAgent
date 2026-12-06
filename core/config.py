from pathlib import Path

from pydantic import Field, HttpUrl, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


PROJECT_ROOT = Path(__file__).resolve().parents[1]


class Settings(BaseSettings):
    app_name: str = "Cosys Knowledge Assistant"
    app_env: str = "development"
    api_url: HttpUrl
    api_key: SecretStr = Field(min_length=1)
    model_name: str = Field(min_length=1)

    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="forbid",
    )


settings = Settings()