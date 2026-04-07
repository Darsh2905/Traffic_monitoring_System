"""
Central configuration via environment variables / .env file.
Supports SQLite (dev) → PostgreSQL (prod) and optional Redis caching.
"""
from __future__ import annotations
from functools import lru_cache
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── Database ───────────────────────────────────────────────────────────────
    # SQLite (dev):   sqlite:///./anpr.db
    # PostgreSQL:     postgresql+psycopg2://user:pass@host:5432/anpr
    DATABASE_URL: str = "sqlite:///./anpr.db"

    # ── Redis (optional — gracefully disabled when absent) ────────────────────
    REDIS_URL: str = "redis://localhost:6379/0"
    REDIS_ENABLED: bool = False          # set True when Redis is running
    STATS_CACHE_TTL: int = 10           # seconds to cache /api/stats

    # ── ML models ─────────────────────────────────────────────────────────────
    YOLO_VEHICLE_MODEL: str = "yolov8s.pt"
    PLATE_WEIGHTS_PATH: str = "weights/best.pt"
    OCR_USE_GPU: bool = False

    # ── Inference ─────────────────────────────────────────────────────────────
    VEHICLE_CONF_THRESHOLD: float = 0.35
    PLATE_CONF_THRESHOLD:   float = 0.20
    OCR_CONFIDENCE_TARGET:  float = 0.88   # stop trying variants above this

    # ── API / security ────────────────────────────────────────────────────────
    RATE_LIMIT_PER_MINUTE: int = 60
    MAX_IMAGE_SIZE_MB: int = 20
    SECRET_KEY: str = "change-me-in-production-with-32-random-chars"
    CORS_ORIGINS: List[str] = ["*"]

    # ── Storage ───────────────────────────────────────────────────────────────
    # "db" = base64 in SQLite/Postgres column (simple, default)
    # "local" = save to STORAGE_PATH/<id>.jpg
    # "s3"    = upload to AWS S3 (requires boto3 + AWS_* vars)
    IMAGE_STORAGE: str = "db"
    STORAGE_PATH: str = "outputs/images"
    S3_BUCKET: str = ""
    AWS_REGION: str = "us-east-1"

    # ── Workers ───────────────────────────────────────────────────────────────
    UVICORN_WORKERS: int = 1    # bump to cpu_count() behind Nginx

    # ── Logging ───────────────────────────────────────────────────────────────
    LOG_LEVEL: str = "INFO"
    LOG_JSON: bool = False       # True → structured JSON logs for ELK/Datadog

    # ── Feature flags ─────────────────────────────────────────────────────────
    ENABLE_AUTO_SEED: bool = True


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
