"""Settings read from environment variables (.env). No secrets in code."""

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    db_path: str
    classifier_model: str
    confidence_threshold: float
    maintenance_email: str
    human_queue_email: str


def load_settings() -> Settings:
    return Settings(
        db_path=os.getenv("PAUSA_DB_PATH", "pausa.db"),
        classifier_model=os.getenv("PAUSA_CLASSIFIER_MODEL", "claude-haiku-5-5"),
        confidence_threshold=float(os.getenv("PAUSA_CONFIDENCE_THRESHOLD", "0.7")),
        maintenance_email=os.getenv("PAUSA_MAINTENANCE_EMAIL", "maintenance@example.com"),
        human_queue_email=os.getenv("PAUSA_HUMAN_EMAIL", "team@example.com"),
    )
