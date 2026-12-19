"""Gaya dan komponen tampilan kartu produk."""
from __future__ import annotations

from html import escape

from . import catalog
from .models import Item

CSS = """
<style>
.block-container {padding-top: 2rem; max-width: 1200px;}
h1, h2, h3 {letter-spacing: -0.01em;}
[data-testid="stImage"] img {aspect-ratio: 4 / 5; object-fit: cover; border-radius: 10px; background: #EFEAE2;}
.fl-brand {font-size: 0.72rem; letter-spacing: 0.08em; text-transform: uppercase; color: #6b6458; margin: 0.2rem 0 0;}
.fl-name {font-weight: 600; line-height: 1.25; margin: 0.1rem 0 0.25rem; min-height: 2.5em;}
.fl-price {font-size: 1.15rem; font-weight: 700; color: #1F3A5F; margin: 0;}
.fl-badges {display: flex; flex-wrap: wrap; gap: 0.3rem; margin: 0.35rem 0 0.5rem;}
.fl-badge {font-size: 0.7rem; padding: 0.1rem 0.5rem; border-radius: 999px; background: #E3DDD2; color: #3b362e;}
.fl-badge.ok {background: #DDE8DD; color: #254a2a;}
.fl-badge.warn {background: #F3E3C7; color: #6b4a0b;}
.fl-slot {font-size: 0.7rem; letter-spacing: 0.1em; text-transform: uppercase; color: #6b6458; margin-bottom: 0.2rem;}
</style>
"""

SLOT_LABEL = {"atasan": "Atasan", "outer": "Outer", "bawahan": "Bawahan", "alas kaki": "Alas kaki", "aksesori": "Aksesori"}


def badges(item: Item, profile_size: str, today=None) -> list[tuple[str, str]]:
    """(teks, jenis) lencana: ok / warn / info. Hanya klaim yang didukung data."""
    out: list[tuple[str, str]] = []
    sizes = [part.strip() for s in item.sizes for part in s.upper().split("/")]  # "L/XL" -> L, XL
    if not sizes:
        out.append(("Size: cek di link", "info"))
    elif profile_size.upper() in sizes:
        out.append((f"Size {profile_size.upper()} tersedia", "ok"))
    else:
        out.append(("Size: " + ", ".join(item.sizes[:4]), "info"))
    age = catalog.days_since_checked(item, today)
    if age is not None and age > catalog.STALE_DAYS:
        out.append((f"Harga dicek {age} hari lalu", "warn"))
    return out


def card_html(item: Item, profile_size: str, today=None) -> str:
    chips = "".join(f'<span class="fl-badge {k}">{escape(t)}</span>' for t, k in badges(item, profile_size, today))
    return (
        f'<p class="fl-brand">{escape(item.brand)}</p>'
        f'<p class="fl-name">{escape(item.name)}</p>'
        f'<p class="fl-price">{escape(catalog.price_short(item))}</p>'
        f'<div class="fl-badges">{chips}</div>'
    )
