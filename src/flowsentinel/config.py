"""Runtime configuration, loaded from environment / .env (pydantic-settings)."""
from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="FLOWSENTINEL_", env_file=".env")

    project_id: str = "mediaperf-rat-prod"
    location: str = "EU"
    monitoring_dataset: str = "monitoring"

    webhook_url: str = ""              # Slack / GitLab incoming webhook
    cooldown_s: float = 1800.0         # 30 min between repeat pages for one alert
    state_path: str = "/tmp/flowsentinel_state.json"  # GCS object in prod


settings = Settings()
