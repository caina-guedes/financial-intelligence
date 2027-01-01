from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    app_name: str = "Financial Intelligence"
    environment: str = "development"
    debug: bool = True

    database_url: str = f"sqlite:///{BASE_DIR / 'data' / 'financial.db'}"

    request_timeout: float = 20.0
    max_retries: int = 3
    max_retry_after_seconds: int = 300

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
