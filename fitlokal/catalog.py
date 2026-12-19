"""Katalog produk: muat, normalisasi, dan filter (size, budget, kesegaran data)."""
from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path

from .models import LETTER_SIZES, SIZE_ALIASES, Item, Profile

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


def norm_size(size: str) -> str:
    """Samakan penulisan ukuran: 'xxxl' / '2xl' / ' L/XL ' -> 'XXL', '3XL', 'L/XL'."""
    s = re.sub(r"\s+", "", str(size)).upper()
    return "/".join(SIZE_ALIASES.get(p, p) for p in s.split("/"))


def _letter_rank(size: str) -> int | None:
    s = norm_size(size)
    return LETTER_SIZES.index(s) if s in LETTER_SIZES else None


def item_letter_ranks(item: Item) -> list[int]:
    """Peringkat ukuran huruf produk; ukuran gabungan 'L/XL' dihitung dua-duanya."""
    out = []
    for raw in item.sizes:
        for part in norm_size(raw).split("/"):
            if part in LETTER_SIZES:
                out.append(LETTER_SIZES.index(part))
    return out


def size_status(item: Item, profile: Profile, exact: bool = False) -> str:
    """'ok' = ukuran Anda tersedia, 'no' = tidak tersedia, 'unknown' = data ukuran produk tidak ada/tidak terbaca.

    exact=False: ukuran yang sama atau lebih besar dianggap cocok. exact=True: ukuran Anda harus tercantum.
    """
    if item.category == "aksesori":
        return "ok"
    if item.category == "alas kaki":
        want = profile.ukuran_sepatu.strip()
        nums = [s.strip() for s in item.sizes if s.strip().isdigit()]
        if not want or not nums:
            return "unknown"
        if exact or not want.isdigit():
            return "ok" if want in nums else "no"
        return "ok" if max(map(int, nums)) >= int(want) else "no"
    if item.category == "bawahan" and profile.ukuran_celana.strip().isdigit():
        nums = [int(s) for s in item.sizes if s.strip().isdigit()]
        if nums:
            want = int(profile.ukuran_celana)
            return "ok" if (want in nums if exact else max(nums) >= want) else "no"
    # atasan, outer, dan bawahan berukuran huruf: dicocokkan dengan ukuran huruf profil
    ref = profile.ukuran_celana if item.category == "bawahan" and _letter_rank(profile.ukuran_celana) is not None else profile.ukuran_atasan
    need = _letter_rank(ref)
    ranks = item_letter_ranks(item)
    if need is None or not ranks:
        return "unknown"
    return "ok" if (need in ranks if exact else max(ranks) >= need) else "no"


def size_ok(item: Item, profile: Profile) -> bool:
    """Kompatibilitas: tidak 'no'. Ukuran yang tidak diketahui dianggap lolos."""
    return size_status(item, profile) != "no"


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


def filter_items(items: list[Item], profile: Profile, low: int, high: int,
                 exact: bool = False, strict: bool = False) -> list[Item]:
    """Saring berdasarkan ukuran dan budget.

    strict=True membuang produk yang data ukurannya tidak ada (hanya yang ukurannya terkonfirmasi).
    """
    keep = ("ok",) if strict else ("ok", "unknown")
    return [i for i in items if size_status(i, profile, exact) in keep and budget_ok(i, low, high)]


def load_brand_catalog(path: Path | None = None) -> list[Item]:
    """Katalog hasil crawl website brand (harga nyata, tanggal cek tercatat). Kosong bila belum dibuat."""
    path = path or BRAND_PATH
    if not path.exists():
        return []
    return [
        Item(id=r["id"], name=r["name"], brand=r["brand"], category=r["category"], styles=r["styles"],
             occasions=r["occasions"], colors=r["colors"], fit=r.get("fit", ""), price=r["price"],
             sizes=[norm_size(s) for s in r.get("sizes", [])], url=r["url"], last_checked=r["last_checked"],
             image=r.get("image", ""))
        for r in json.loads(path.read_text(encoding="utf-8"))
    ]


PLUS_PATH = SEED_PATH.with_name("plus_size_brands.json")


def load_plus_brands(path: Path | None = None) -> list[dict]:
    return json.loads((path or PLUS_PATH).read_text(encoding="utf-8"))["brands"]


def plus_brand_covers(brand: dict, size: str) -> bool | None:
    """True/False bila rentang ukuran brand diketahui, None bila tidak tercantum."""
    need = _letter_rank(size)
    lo, hi = _letter_rank(brand.get("ukuran_min", "")), _letter_rank(brand.get("ukuran_max", ""))
    if need is None or hi is None:
        return None
    return (lo is None or need >= lo) and need <= hi
