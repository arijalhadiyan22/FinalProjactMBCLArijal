"""Membuat 3 database Notion (Profil, Katalog, Feedback) + mengisi data awal.

Pakai:
  1. Buat integration di notion.com/my-integrations, salin token.
  2. Buat satu halaman kosong di Notion, klik ... > Connections > tambahkan integration itu.
  3. Salin ID halaman (32 karakter terakhir dari URL).
  4. NOTION_TOKEN=... python scripts/setup_notion.py <PAGE_ID>
Hasil: ID tiga database untuk ditempel ke secrets. Skrip ini gratis dan tidak menyentuh Claude.
Harga, size, dan link sengaja dikosongkan: isi sendiri dari halaman produk asli.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fitlokal import catalog  # noqa: E402
from fitlokal.models import Profile  # noqa: E402
from fitlokal.notion_store import NotionClient  # noqa: E402

text = {"rich_text": {}}
num = {"number": {"format": "number"}}

SCHEMAS = {
    "FitLokal Profil": {
        "Nama": {"title": {}}, "Berat (kg)": num, "Tinggi (cm)": num, "Lingkar perut (cm)": num,
        "Ukuran atasan": text, "Ukuran celana": text, "Ukuran sepatu": text,
    },
    "FitLokal Katalog": {
        "Nama": {"title": {}}, "Brand": text, "Kategori": {"select": {}}, "Gaya": {"multi_select": {}},
        "Occasion": {"multi_select": {}}, "Warna": {"multi_select": {}}, "Catatan fit": text,
        "Harga": {"number": {"format": "rupiah"}}, "Size": {"multi_select": {}}, "Link": {"url": {}},
        "Terakhir dicek": {"date": {}}, "Gambar": {"url": {}},
    },
    "FitLokal Feedback": {
        "Item ID": {"title": {}}, "Nama item": text, "Nilai": {"select": {}}, "Tanggal": {"date": {}},
    },
}


def _rt(v: str) -> dict:
    return {"rich_text": [{"text": {"content": v[:2000]}}]}


def item_props(i) -> dict:
    ms = lambda vals: {"multi_select": [{"name": v} for v in vals]}
    return {
        "Nama": {"title": [{"text": {"content": i.name}}]}, "Brand": _rt(i.brand),
        "Kategori": {"select": {"name": i.category}}, "Gaya": ms(i.styles), "Occasion": ms(i.occasions),
        "Warna": ms(i.colors), "Catatan fit": _rt(i.fit),
    }


def profile_props(p: Profile) -> dict:
    return {
        "Nama": {"title": [{"text": {"content": p.nama}}]}, "Berat (kg)": {"number": p.berat_kg},
        "Tinggi (cm)": {"number": p.tinggi_cm}, "Lingkar perut (cm)": {"number": p.perut_cm},
        "Ukuran atasan": _rt(p.ukuran_atasan), "Ukuran celana": _rt(p.ukuran_celana),
        "Ukuran sepatu": _rt(p.ukuran_sepatu),
    }


def setup(client: NotionClient, parent_page_id: str) -> dict[str, str]:
    ids = {t: client.create_database(parent_page_id, t, props)["id"] for t, props in SCHEMAS.items()}
    client.create_page(ids["FitLokal Profil"], profile_props(Profile()))
    for it in catalog.load_seed():
        client.create_page(ids["FitLokal Katalog"], item_props(it))
    return {
        "NOTION_PROFILE_DB": ids["FitLokal Profil"],
        "NOTION_CATALOG_DB": ids["FitLokal Katalog"],
        "NOTION_FEEDBACK_DB": ids["FitLokal Feedback"],
    }


if __name__ == "__main__":
    if len(sys.argv) != 2 or not os.environ.get("NOTION_TOKEN"):
        sys.exit("Pakai: NOTION_TOKEN=... python scripts/setup_notion.py <PAGE_ID>")
    for k, v in setup(NotionClient(os.environ["NOTION_TOKEN"]), sys.argv[1]).items():
        print(f'{k} = "{v}"')
