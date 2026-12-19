"""Konfigurasi dari st.secrets (Streamlit Cloud) atau variabel lingkungan."""
from __future__ import annotations

import hmac
import os
from dataclasses import dataclass

KEYS = (
    "NOTION_TOKEN",
    "NOTION_PROFILE_DB",
    "NOTION_CATALOG_DB",
    "NOTION_FEEDBACK_DB",
    "ANTHROPIC_API_KEY",
    "CLAUDE_MODEL",
    "PUBLIC_MODE",
    "OWNER_KEY",
)


@dataclass(frozen=True)
class Config:
    notion_token: str = ""
    profile_db: str = ""
    catalog_db: str = ""
    feedback_db: str = ""
    anthropic_key: str = ""
    model: str = "claude-haiku-5-5"
    public_mode: bool = False
    owner_key: str = ""

    @property
    def notion_enabled(self) -> bool:
        return bool(self.notion_token)

    @property
    def claude_enabled(self) -> bool:
        return bool(self.anthropic_key)

    def is_owner(self, supplied_key: str | None) -> bool:
        """Pemilik: bukan mode publik, atau membawa OWNER_KEY yang benar (?owner=...)."""
        if not self.public_mode:
            return True
        return bool(self.owner_key and supplied_key and hmac.compare_digest(self.owner_key, supplied_key))


def load_config(secrets=None, env=None) -> Config:
    secrets = secrets if secrets is not None else {}
    env = env if env is not None else os.environ

    def get(key: str, default: str = "") -> str:
        try:
            value = secrets[key]
        except Exception:
            value = None
        return str(value or env.get(key) or default).strip()

    return Config(
        notion_token=get("NOTION_TOKEN"),
        profile_db=get("NOTION_PROFILE_DB"),
        catalog_db=get("NOTION_CATALOG_DB"),
        feedback_db=get("NOTION_FEEDBACK_DB"),
        anthropic_key=get("ANTHROPIC_API_KEY"),
        model=get("CLAUDE_MODEL", "claude-haiku-5-5"),
        public_mode=get("PUBLIC_MODE").lower() in ("1", "true", "yes", "ya"),
        owner_key=get("OWNER_KEY"),
    )
