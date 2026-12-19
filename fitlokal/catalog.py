"""Katalog produk: muat, normalisasi, dan filter (size, budget, kesegaran data)."""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from .models import LETTER_SIZES, Item, Profile

SEED_PATH = Path(__file__).resolve().parent.parent / "data" / "catalog.json"
BRAND_PATH = SEED_PATH.with_name("brand_catalog.json")
STALE_DAYS = 30


def load_seed(path: Path = SEED_PATH) -> list[Item]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    return [
        Item(
            id=i["id"], name=i["name"], brand=i.get("brand", ""), category=i["category"],
            styles=i.get("styles", []), occasions=i.get("occasions", []),
            colors=i.get("colors", []), fit=i.get("fit", ""), query=i.get("query", ""),
        )
        for i in raw["items"]
    ]


def _letter_rank(size: str) -> int | None:
    s = size.strip().upper()
    return LETTER_SIZES.index(s) if s in LETTER_SIZES else None


def size_ok(item: Item, profile: Profile) -> bool:
    """True bila ukuran item cocok. Ukuran tidak diketahui dianggap lolos (ditandai di UI)."""
    if not item.sizes:
        return True
    if item.category in ("atasan", "outer"):
        need = _letter_rank(profile.ukuran_atasan)
        if need is None:
            return True
        ranks = [r for r in map(_letter_rank, item.sizes) if r is not None]
        return not ranks or max(ranks) >= need  # "XL ke atas"
    if item.category == "bawahan" and profile.ukuran_celana.isdigit():
        nums = [int(s) for s in item.sizes if s.strip().isdigit()]
        return not nums or max(nums) >= int(profile.ukuran_celana)
    if item.category == "alas kaki" and profile.ukuran_sepatu:
        return profile.ukuran_sepatu.strip() in [s.strip() for s in item.sizes]
    return True


def budget_ok(item: Item, low: int, high: int) -> bool:
    """Harga tidak diketahui dianggap lolos; ditampilkan sebagai 'cek di link'."""
    return item.price is None or low <= item.price <= high


def days_since_checked(item: Item, today: date | None = None) -> int | None:
    if not item.last_checked:
        return None
    try:
        return ((today or date.today()) - date.fromisoformat(item.last_checked[:10])).days
    except ValueError:
        return None


def price_label(item: Item, today: date | None = None) -> str:
    """Teks harga dengan penanda kesegaran. Harga selalu dari data, bukan dari model."""
    if item.price is None:
        return "Harga belum dicatat, cek di link"
    rupiah = f"Rp{item.price:,}".replace(",", ".")
    age = days_since_checked(item, today)
    if age is None:
        return f"{rupiah} (tanggal cek tidak diketahui)"
    if age > STALE_DAYS:
        return f"{rupiah} (dicek {age} hari lalu, mungkin berubah)"
    return f"{rupiah} (dicek {item.last_checked[:10]})"


def price_short(item: Item) -> str:
    """Harga ringkas untuk kartu; kesegaran data ditampilkan terpisah sebagai lencana."""
    return "Cek harga di link" if item.price is None else f"Rp{item.price:,}".replace(",", ".")


def filter_items(items: list[Item], profile: Profile, low: int, high: int) -> list[Item]:
    return [i for i in items if size_ok(i, profile) and budget_ok(i, low, high)]


def load_brand_catalog(path: Path | None = None) -> list[Item]:
    """Katalog hasil crawl website brand (harga nyata, tanggal cek tercatat). Kosong bila belum dibuat."""
    path = path or BRAND_PATH
    if not path.exists():
        return []
    return [
        Item(id=r["id"], name=r["name"], brand=r["brand"], category=r["category"], styles=r["styles"],
             occasions=r["occasions"], colors=r["colors"], fit=r.get("fit", ""), price=r["price"],
             sizes=r.get("sizes", []), url=r["url"], last_checked=r["last_checked"],
             image=r.get("image", ""))
        for r in json.loads(path.read_text(encoding="utf-8"))
    ]
