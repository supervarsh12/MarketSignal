"""Configuration, environment loading and connection diagnostics for MarketSignal AI 2.0.

All settings are read from the local .env file (never committed). This module does
NOT contain any API keys — it only reads them via os.getenv / python-dotenv.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
ENV_PATH = Path(os.environ.get("MARKETSIGNAL_ENV_FILE") or ROOT / ".env")

# Load .env explicitly so behavior is identical whether run as `streamlit run app.py`
# or imported from tests. Existing .env is preserved and never overwritten here.
load_dotenv(ENV_PATH, override=False)

# Recommended Groq models per the hackathon statement.
RECOMMENDED_GROQ_MODELS = [
    "openai/gpt-oss-120b",
    "qwen/qwen3-32b",
]


def getenv(name: str, default: Optional[str] = None) -> Optional[str]:
    return os.getenv(name, default)


@dataclass
class HindsightConfig:
    api_key: Optional[str]
    base_url: str
    bank_id: str
    feedback_bank_id: str
    offline_mode: bool = False

    @property
    def configured(self) -> bool:
        return bool(self.api_key)


@dataclass
class GroqConfig:
    api_key: Optional[str]
    model: str

    @property
    def configured(self) -> bool:
        return bool(self.api_key)


@dataclass
class AppConfig:
    env: str
    log_level: str
    offline_mode: bool
    hindsight: HindsightConfig
    groq: GroqConfig

    @property
    def hindsight_ready(self) -> bool:
        return self.hindsight.configured and not self.offline_mode

    @property
    def groq_ready(self) -> bool:
        return self.groq.configured and not self.offline_mode


def load_config() -> AppConfig:
    """Load configuration from .env / environment. Never raises on missing keys;
    instead it records readiness flags so the UI can show diagnostics."""
    offline_mode = getenv("APP_OFFLINE_MODE", "false").strip().lower() == "true"

    hindsight = HindsightConfig(
        api_key=getenv("HINDSIGHT_API_KEY"),
        offline_mode=offline_mode,
        base_url=(getenv("HINDSIGHT_BASE_URL", "https://api.hindsight.ai") or "https://api.hindsight.ai").rstrip("/"),
        bank_id=getenv("HINDSIGHT_BANK_ID") or "market-signal-events",
        feedback_bank_id=getenv("HINDSIGHT_FEEDBACK_BANK_ID") or "market-signal-preferences",
    )

    groq = GroqConfig(
        api_key=getenv("GROQ_API_KEY"),
        model=getenv("GROQ_MODEL") or "openai/gpt-oss-120b",
    )

    return AppConfig(
        env=getenv("APP_ENV", "development"),
        log_level=getenv("LOG_LEVEL", "INFO"),
        offline_mode=offline_mode,
        hindsight=hindsight,
        groq=groq,
    )


def connection_diagnostics(config: AppConfig) -> dict:
    """Return a plain-language, secret-free connection status for the UI."""
    return {
        "hindsight_configured": bool(config.hindsight.api_key),
        "hindsight_base_url": config.hindsight.base_url,
        "hindsight_bank": config.hindsight.bank_id,
        "feedback_bank": config.hindsight.feedback_bank_id,
        "hindsight_ready": config.hindsight_ready,
        "groq_configured": bool(config.groq.api_key),
        "groq_model": config.groq.model,
        "groq_ready": config.groq_ready,
        "offline_mode": config.offline_mode,
        "env_file_exists": ENV_PATH.exists(),
        "note": "API key presence is not a verified connection. Use 'Test connections' to verify.",
    }


def redact_key(value: Optional[str]) -> str:
    """Return a masked representation of a secret for logging/UI. Never log raw keys."""
    if not value:
        return "not set"
    if len(value) <= 8:
        return "****"
    return f"{value[:4]}…{value[-4:]} (len {len(value)})"
