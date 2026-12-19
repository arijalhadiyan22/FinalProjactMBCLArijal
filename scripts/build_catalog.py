"""Bangun katalog dari website brand. Hasil: data/brand_catalog.json + CSV impor Notion.

  python scripts/build_catalog.py --limit 20
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from fitlokal.crawl import NOT_MENS, crawl_brand  # noqa: E402
from fitlokal.webprice import UA, fetch_shopify  # noqa: E402

BRANDS = [
    ("Eiger", "sitemap", "https://www.eigeradventure.com/sitemap-pdp-index.xml", r"/d/[^/]+$"),
    ("Kanky", "sitemap", "https://www.kanky.com/sitemap.xml", r"/products/\d+/"),
    ("Brodo", "sitemap", "https://www.bro.do/sitemap.xml", r"/products/\d+/"),
    ("KASUAL", "sitemap", "https://kasual.id/sitemap-index.xml", r"^https://kasual\.id/shop/[^/]+$"),
    ("Bodypack", "sitemap", "https://www.bodypack.com/sitemap-id.xml", r"/(products?|produk)/"),
    ("Human Greatness", "shopify", "https://hgbasiclabs.com", ""),
]
HEAD = ["Nama", "Brand", "Kategori", "Gaya", "Occasion", "Warna", "Catatan fit", "Harga", "Size", "Link", "Terakhir dicek"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=20, help="maks. produk per brand")
    ap.add_argument("--only", help="nama brand tertentu")
    a = ap.parse_args()
    s = requests.Session()
    s.headers["User-Agent"] = UA
    out_json = ROOT / "data" / "brand_catalog.json"
    old = json.loads(out_json.read_text(encoding="utf-8")) if out_json.exists() else []
    rows = []
    ran = set()
    for brand, kind, url, pat in BRANDS:
        if a.only and a.only.lower() != brand.lower():
            continue
        try:
            if kind == "shopify":
                from datetime import date
                got = [dict(r, id=r["url"], styles=["casual", "street"], occasions=["harian", "hangout"],
                            colors=[], fit="", last_checked=date.today().isoformat())
                       for r in fetch_shopify(url, brand, pages=1, session=s)
                       if r["price"] and not NOT_MENS.search(r["name"])][: a.limit]
            else:
                got = crawl_brand(s, brand, url, pat, a.limit)
        except requests.RequestException as e:
            print(f"{brand}: GAGAL ({type(e).__name__})")
            continue
        print(f"{brand}: {len(got)} produk")
        if got:  # brand yang gagal/kosong mempertahankan data lama
            ran.add(brand)
            rows += got
    rows = [r for r in old if r["brand"] not in ran] + rows
    (ROOT / "data").mkdir(exist_ok=True)
    out_json.write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    with open(ROOT / "templates" / "notion" / "FitLokal-Katalog-brand.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(HEAD)
        for r in rows:
            w.writerow([r["name"], r["brand"], r["category"], ", ".join(r["styles"]), ", ".join(r["occasions"]),
                        ", ".join(r["colors"]), r["fit"], r["price"], ", ".join(r["sizes"]), r["url"], r["last_checked"]])
    print(f"Total {len(rows)} produk")


if __name__ == "__main__":
    main()
