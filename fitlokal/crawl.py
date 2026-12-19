"""Crawler katalog brand: sitemap -> halaman produk -> JSON-LD Product.

Sopan: robots.txt dihormati, jeda antar permintaan, jumlah produk per brand dibatasi.
Hanya harga berbahasa Rupiah yang diterima; data yang tidak terbaca dilewati, tidak ditebak.
Kolom Gaya/Occasion/Warna adalah PERKIRAAN dari nama produk (bukan data resmi brand).
"""
from __future__ import annotations

import html as htmllib
import json
import re
import time
from datetime import date
from urllib.parse import urlparse

import requests

from .webprice import UA, allowed, guess_category

DELAY = 1.2
CLOTHING_HINTS = re.compile(
    r"kaos|tee|t-shirt|kemeja|shirt|polo|jaket|jacket|hoodie|sweater|celana|pants|chino|short|jogger|"
    r"sepatu|sneaker|boots|sandal|koko|batik|topi|cap|tas|bag|belt|workpant|cargo|crewneck|vest", re.I)
COLORS = {
    "hitam": ("black", "hitam"), "navy": ("navy", "dongker"), "putih": ("white", "putih"),
    "abu": ("grey", "gray", "abu"), "olive": ("olive", "army"), "krem": ("cream", "beige", "krem", "sand"),
    "coklat": ("brown", "coklat", "cokelat", "khaki", "mocha"), "biru": ("blue", "biru"),
    "hijau": ("green", "hijau"), "merah": ("red", "merah", "maroon"),
}


NOT_MENS = re.compile(
    r"women|woman|wanita|ladies|lady|girl|kids|anak|junior|\bwmn\b|muslimah|gamis|hijab|khimar|abaya|"
    r"\bdress\b|\brok\b|blouse|blus|tunik|kebaya|mukena|jilbab|pashmina|\bscarf\b|cheongsam|kaftan",
    re.I,
)


def locs(xml: str) -> list[str]:
    return re.findall(r"<loc>\s*(.*?)\s*</loc>", xml)


def sitemap_product_urls(session: requests.Session, sitemap: str, pattern: str, limit: int, depth: int = 2) -> list[str]:
    """Kumpulkan URL produk dari sitemap (menelusuri sitemap-index), diprioritaskan yang berupa pakaian."""
    found: list[str] = []
    queue = [(sitemap, 0)]
    seen = set()
    while queue and len(found) < limit * 12:
        url, d = queue.pop(0)
        if url in seen:
            continue
        seen.add(url)
        if not allowed(url, session):
            continue
        try:
            r = session.get(url, timeout=45, headers={"User-Agent": UA})
        except requests.RequestException:
            continue
        time.sleep(DELAY)
        if r.status_code != 200:
            continue
        for u in locs(r.text):
            if u.endswith(".xml") and d < depth:
                if re.search(r"product|pdp|shop|sitemap", u, re.I) and not re.search(r"blog|categor|page|static|stories", u, re.I):
                    queue.append((u, d + 1))
            elif re.search(pattern, u):
                found.append(u)
    clothes = [u for u in found if CLOTHING_HINTS.search(urlparse(u).path)]
    rest = [u for u in found if u not in set(clothes)]
    return (clothes + rest)[:limit]


def product_from_jsonld(html: str) -> dict | None:
    for block in re.findall(r'<script[^>]+application/ld\+json[^>]*>(.*?)</script>', html, re.S | re.I):
        try:
            data = json.loads(block)
        except json.JSONDecodeError:
            continue
        stack = data if isinstance(data, list) else [data]
        while stack:
            n = stack.pop()
            if isinstance(n, dict):
                if n.get("@type") == "Product" and n.get("name"):
                    return n
                stack += [v for v in n.values() if isinstance(v, (dict, list))]
            elif isinstance(n, list):
                stack += n
    return None


def price_idr(node: dict) -> tuple[int | None, bool | None]:
    """(harga rupiah, tersedia?) dari offers. None bila bukan IDR atau tidak terbaca."""
    offers = node.get("offers")
    offers = offers if isinstance(offers, list) else [offers] if offers else []
    prices, avail = [], []
    for o in offers:
        if not isinstance(o, dict) or str(o.get("priceCurrency", "IDR")).upper() != "IDR":
            continue
        for key in ("price", "lowPrice"):
            try:
                prices.append(float(str(o[key]).replace(",", "")))
                break
            except (KeyError, ValueError):
                pass
        if o.get("availability"):
            avail.append("InStock" in str(o["availability"]))
    price = int(min(prices)) if prices and min(prices) > 0 else None
    return price, (any(avail) if avail else None)


def infer_colors(name: str) -> list[str]:
    n = name.lower()
    return [c for c, words in COLORS.items() if any(re.search(rf"\b{w}\b", n) for w in words)]


def infer_style_occasion(name: str, category: str, brand: str) -> tuple[list[str], list[str]]:
    n = name.lower()
    if re.search(r"koko|syar", n):
        return ["koko"], ["kondangan", "harian"]
    if "batik" in n:
        return ["batik"], ["kondangan", "kerja"]
    if re.search(r"derby|pantofel|oxford|loafer|slacks|formal|blazer", n):
        return ["formal", "smart casual"], ["kerja", "kondangan"]
    if re.search(r"polo|kemeja|shirt|chino|workpant|boots", n) and not re.search(r"t-shirt|tee", n):
        return ["smart casual"], ["kerja", "harian", "hangout"]
    if re.search(r"sport|active|running|training|jogger|short", n):
        return ["sporty", "casual"], ["olahraga", "harian"]
    if brand == "Eiger" and category in ("outer", "bawahan", "aksesori"):
        return ["outdoor", "casual"], ["harian", "olahraga"]
    return ["casual", "street"], ["harian", "hangout"]


def _norm_size(v: str) -> str:
    v = v.strip().upper()
    return {"2XL": "XXL", "XXXL": "3XL"}.get(v, v)


def sizes_from_html(html: str, brand: str) -> list[str]:
    """Ukuran yang tersedia, dibaca dari data di halaman. Kosong bila brand belum didukung atau tidak terbaca."""
    out: list[str] = []
    if brand == "Eiger":  # varian dengan stok > 0
        pairs = re.findall(r'"size":"([^"]+)","sizeSlug":"[^"]*".{0,500}?"stock":(\d+)', html)
        out = [sz for sz, stock in pairs if int(stock) > 0]
    elif brand == "Bodypack":  # varian Shopify yang availableForSale
        for avail, opts in re.findall(r'"availableForSale":(true|false).{0,1500}?"selectedOptions":\[([^\]]*)\]', html):
            m = re.search(r'"name":"Size","value":"([^"]+)"', opts)
            if avail == "true" and m:
                out.append(m.group(1))
    elif brand == "KASUAL":  # tombol ukuran; stok per ukuran tidak terbaca di halaman
        out = re.findall(r'data-tryon-size="([^"]+)"', html)
    seen: list[str] = []
    for sz in map(_norm_size, out):
        if sz and sz not in seen:
            seen.append(sz)
    return seen


def image_url(node: dict) -> str:
    """URL foto pertama dari JSON-LD (string, daftar, atau objek ImageObject). Hanya https."""
    img = node.get("image")
    if isinstance(img, list):
        img = img[0] if img else None
    if isinstance(img, dict):
        img = img.get("url")
    return img if isinstance(img, str) and img.startswith("https://") else ""


def row_from_product(node: dict, url: str, brand: str, today: str | None = None) -> dict | None:
    price, in_stock = price_idr(node)
    name = re.sub(r"\s+", " ", htmllib.unescape(str(node["name"]))).strip()
    if NOT_MENS.search(name):
        return None  # hanya pakaian pria/unisex
    category = guess_category(name, str(node.get("category", "")))
    if not category or price is None or in_stock is False:
        return None
    styles, occasions = infer_style_occasion(name, category, brand)
    return {
        "id": url, "name": name, "brand": brand, "category": category, "styles": styles,
        "occasions": occasions, "colors": infer_colors(name), "fit": "", "price": price,
        "sizes": [], "url": url, "image": image_url(node), "last_checked": today or date.today().isoformat(),
    }


def crawl_brand(session: requests.Session, brand: str, sitemap: str, pattern: str, limit: int) -> list[dict]:
    rows = []
    for u in sitemap_product_urls(session, sitemap, pattern, limit):
        if not allowed(u, session):
            continue
        try:
            r = session.get(u, timeout=45, headers={"User-Agent": UA})
        except requests.RequestException:
            continue
        time.sleep(DELAY)
        if r.status_code != 200:
            continue
        node = product_from_jsonld(r.text)
        row = node and row_from_product(node, u, brand)
        if row:
            row["sizes"] = sizes_from_html(r.text, brand)
            rows.append(row)
    return rows
