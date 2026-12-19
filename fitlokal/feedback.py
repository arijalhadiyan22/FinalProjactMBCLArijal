"""Penyimpanan feedback suka/tidak. Notion bila tersedia, kalau tidak berkas lokal."""
from __future__ import annotations

import json
from pathlib import Path

from .models import Item
from . import notion_store as ns

LOCAL_PATH = Path(__file__).resolve().parent.parent / "data" / "feedback.json"


class FeedbackStore:
    def __init__(self, client: ns.NotionClient | None = None, db_id: str = "", path: Path = LOCAL_PATH,
                 session_only: bool = False):
        """session_only: suara pengunjung hanya hidup selama sesi (tidak ke Notion/berkas)."""
        self.client, self.db_id, self.path, self.session_only = client, db_id, path, session_only
        self.votes: dict[str, str] = {}
        self.warning = ""
        self._load()

    @property
    def uses_notion(self) -> bool:
        return bool(self.client and self.db_id)

    def _load(self):
        if self.uses_notion:
            try:
                self.votes = ns.load_feedback(self.client, self.db_id)
                return
            except ns.NotionError as e:
                self.warning = f"Feedback Notion gagal dibaca ({e}); memakai penyimpanan lokal."
                self.client = None
        if self.path.exists() and not self.session_only:
            self.votes = json.loads(self.path.read_text(encoding="utf-8"))

    def vote(self, item: Item, nilai: str) -> None:
        if nilai not in ("suka", "tidak"):
            raise ValueError(nilai)
        self.votes[item.id] = nilai
        if self.session_only:
            return
        if self.uses_notion:
            try:
                ns.save_feedback(self.client, self.db_id, item, nilai)
                return
            except ns.NotionError as e:
                self.warning = f"Gagal menulis ke Notion ({e}); tersimpan lokal saja."
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text(json.dumps(self.votes, ensure_ascii=False), encoding="utf-8")
        except OSError:
            pass  # hosting read-only: feedback tetap berlaku selama sesi
