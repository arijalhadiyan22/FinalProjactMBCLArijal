"""Baca produk/harga dari website brand: Shopify /products.json atau JSON-LD di halaman produk.

Sopan: cek robots.txt, User-Agent jelas, jeda antar permintaan. Tidak menebak harga:
bila tidak terbaca, mengembalikan None.
"""
from __future__ import annotations

import json
import re
import time
import urllib.robotparser
from urllib.parse import urljoin, urlparse

import requests

UA = "FitLokalBot/1.0 (proyek pribadi; referensi fashion)"
DELAY = 1.5


def _offers_price(node) -> int | None:
    offers = node.get("offers")
    offers = offers if isinstance(offers, list) else [offers] if offers else []
    prices = []
    for o in offers:
        if not isinstance(o, dict):
            continue
        for key in ("price", "lowPrice"):
            try:
                prices.append(float(str(o[key]).replace(",", "")))
                break
            except (KeyError, ValueError):
                continue
    return int(min(prices)) if prices else None


def parse_jsonld_price(html: str) -> int | None:
    """Harga (rupiah) dari blok JSON-LD bertipe Product, atau None."""
    for block in re.findall(r'<script[^>]+application/ld\+json[^>]*>(.*?)</script>', html, re.S | re.I):
        try:
            data = json.loads(block)
        except json.JSONDecodeError:
            continue
        stack = data if isinstance(data, list) else [data]
        while stack:
            n = stack.pop()
            if isinstance(n, dict):
                if n.get("@type") in ("Product", ["Product"]):
                    p = _offers_price(n)
                    if p:
                        return p
                stack += [v for v in n.values() if isinstance(v, (dict, list))]
            elif isinstance(n, list):
                stack += n
    return None


def guess_category(title: str, product_type: str = "") -> str | None:
    t = f"{title} {product_type}".lower()
    t = re.sub(r"(short|long|half)[- ]?sleeves?", " ", t)  # lengan pendek/panjang bukan celana pendek
    rules = [
        ("alas kaki", r"sepatu|sneakers?|sandal|boots?|shoes?|slip[- ]on|loafers?|pantofel"),
        ("atasan", r"kaos|t-?shirt|\btee\b|kemeja|shirt|polo|koko|henley|longsleeve"),
        ("outer", r"jaket|jacket|coach|hoodie|cardigan|blazer|\bvest\b|sweater|crewneck|\bouter\b|overshirt"),
        ("bawahan", r"celana|pants?|chino|jogger|shorts?\b|cargo|jeans|workpant|trousers?"),
        ("aksesori", r"\btas\b|\bbags?\b|\btopi\b|\bcap\b|\bbelt\b|ikat pinggang|dompet|backpack|ransel"),
    ]
    for cat, pat in rules:
        if re.search(pat, t):
            return cat
    return None


def parse_shopify_products(payload: dict, base_url: str, brand: str) -> list[dict]:
    """Ubah JSON /products.json Shopify jadi baris katalog. Harga hanya dari varian yang ada."""
    rows = []
    for p in payload.get("products", []):
        cat = guess_category(p.get("title", ""), p.get("product_type", ""))
        if not cat:
            continue
        variants = p.get("variants", [])
        prices = []
        for v in variants:
            try:
                prices.append(float(v["price"]))
            except (KeyError, ValueError, TypeError):
                pass
        sizes = []
        for opt in p.get("options", []):
            if str(opt.get("name", "")).lower() in ("size", "ukuran"):
                idx = opt["position"]
                for v in variants:
                    if v.get("available") and v.get(f"option{idx}") and v[f"option{idx}"] not in sizes:
                        sizes.append(v[f"option{idx}"])
        rows.append({
            "name": p["title"].strip(), "brand": brand, "category": cat,
            "price": int(min(prices)) if prices else None, "sizes": sizes,
            "in_stock": any(v.get("available") for v in variants),
            "image": next((i["src"] for i in p.get("images", []) if str(i.get("src", "")).startswith("https://")), ""),
            "url": urljoin(base_url, f"/products/{p['handle']}"),
        })
    return rows


def allowed(url: str, session: requests.Session) -> bool:
    parts = urlparse(url)
    rp = urllib.robotparser.RobotFileParser()
    try:
        r = session.get(f"{parts.scheme}://{parts.netloc}/robots.txt", timeout=15, headers={"User-Agent": UA})
        rp.parse(r.text.splitlines() if r.status_code == 200 else [])
    except requests.RequestException:
        return False
    return rp.can_fetch(UA, url)


def fetch_shopify(base_url: str, brand: str, pages: int = 3, session: requests.Session | None = None) -> list[dict]:
    s = session or requests.Session()
    out: list[dict] = []
    for page in range(1, pages + 1):
        url = f"{base_url.rstrip('/')}/products.json?limit=100&page={page}"
        if not allowed(url, s):
            break
        r = s.get(url, timeout=20, headers={"User-Agent": UA})
        if r.status_code != 200 or "json" not in r.headers.get("content-type", ""):
            break
        rows = parse_shopify_products(r.json(), base_url, brand)
        if not r.json().get("products"):
            break
        out += rows
        time.sleep(DELAY)
    return out
