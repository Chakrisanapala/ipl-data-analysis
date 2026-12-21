"""Configuration and canonical team/venue mappings for CricIntel."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[3]
DATA_DIR = PROJECT_ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
OUTPUT_DIR = PROJECT_ROOT / "output"

TEAM_ALIASES: dict[str, str] = {
    "Delhi Daredevils": "Delhi Capitals",
    "Kings XI Punjab": "Punjab Kings",
    "Royal Challengers Bangalore": "Royal Challengers Bengaluru",
    "Rising Pune Supergiant": "Rising Pune Supergiants",
    "Deccan Chargers": "Sunrisers Hyderabad (Pre-2013: DC)",
}


class Settings(BaseSettings):
    """Runtime settings for CricIntel."""

    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "CricIntel — Cricket Analytics & Strategy Intelligence"
    app_version: str = "2.0.0"
    cricintel_host: str = "127.0.0.1"
    cricintel_port: int = 8000
    cricintel_log_level: str = "INFO"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    return Settings()
