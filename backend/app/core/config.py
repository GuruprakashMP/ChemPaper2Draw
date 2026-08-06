"""Application settings.

All values can be overridden with environment variables prefixed with ``CP2D_``
(e.g. ``CP2D_DATABASE_URL``) or a ``.env`` file in the backend directory.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="CP2D_", env_file=".env", extra="ignore")

    app_name: str = "ChemPaper2Draw"
    debug: bool = False

    # Storage. Everything the app produces lives under data_dir; swap for an
    # S3-backed implementation of Storage in production if needed.
    data_dir: Path = Path(__file__).resolve().parents[2] / "data"

    # Database. Defaults to SQLite inside data_dir; set CP2D_DATABASE_URL to a
    # PostgreSQL URL (postgresql+psycopg://...) in production.
    database_url: str = ""

    cors_origins: list[str] = ["http://localhost:3000", "http://127.0.0.1:3000"]

    max_upload_mb: int = 300
    render_dpi: int = 300

    # Background processing
    max_workers: int = 2
    sync_jobs: bool = False  # run jobs inline (used by tests)

    # Pipeline backends: "auto" picks the best available implementation.
    detection_backend: str = "auto"  # auto | decimer | opencv
    recognition_engine: str = "auto"  # auto | molscribe | decimer | none

    # Detections below this confidence are dropped.
    min_detection_confidence: float = 0.5

    @property
    def effective_database_url(self) -> str:
        if self.database_url:
            return self.database_url
        return f"sqlite:///{(self.data_dir / 'chempaper2draw.db').as_posix()}"


@lru_cache
def get_settings() -> Settings:
    return Settings()
