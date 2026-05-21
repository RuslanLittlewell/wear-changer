from functools import lru_cache
from pathlib import Path
from typing import Optional

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    fashn_weights_dir: Path = Field(default=Path("weights"), alias="FASHN_WEIGHTS_DIR")
    fashn_device: Optional[str] = Field(default=None, alias="FASHN_DEVICE")
    request_timeout_seconds: int = Field(default=7200, alias="REQUEST_TIMEOUT_SECONDS")
    max_upload_mb: int = Field(default=25, alias="MAX_UPLOAD_MB")


@lru_cache
def get_settings() -> Settings:
    return Settings()
