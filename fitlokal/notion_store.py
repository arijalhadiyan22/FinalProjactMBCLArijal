"""Klien Notion minimal lewat REST (gratis). Tanpa SDK agar dependensi kecil."""
from __future__ import annotations

from datetime import date

import requests

from .models import Item, Profile

API = "https://api.notion.com/v1"
VERSION = "2022-06-28"


class NotionError(RuntimeError):
    pass


class NotionClient:
    def __init__(self, token: str, session: requests.Session | None = None):
        self.s = session or requests.Session()
        self.s.headers.update({
            "Authorization": f"Bearer {token}",
            "Notion-Version": VERSION,
            "Content-Type": "application/json",
        })

    def _call(self, method: str, path: str, **kw):
        r = self.s.request(method, f"{API}{path}", timeout=20, **kw)
        if r.status_code >= 400:
            raise NotionError(f"Notion {r.status_code}: {r.json().get('message', r.text)[:200]}")
        return r.json()

    def query_all(self, db_id: str) -> list[dict]:
        out, cursor = [], None
        while True:
            body = {"page_size": 100, **({"start_cursor": cursor} if cursor else {})}
            data = self._call("POST", f"/databases/{db_id}/query", json=body)
            out += data["results"]
            if not data.get("has_more"):
                return out
            cursor = data["next_cursor"]

    def get_database(self, db_id: str) -> dict:
        return self._call("GET", f"/databases/{db_id}")

    def create_database(self, parent_page_id: str, title: str, properties: dict) -> dict:
        return self._call("POST", "/databases", json={
            "parent": {"type": "page_id", "page_id": parent_page_id},
            "title": [{"type": "text", "text": {"content": title}}],
            "properties": properties,
        })

    def create_page(self, db_id: str, properties: dict) -> dict:
        return self._call("POST", "/pages", json={"parent": {"database_id": db_id}, "properties": properties})


def read_prop(prop: dict | None):
    """Ambil nilai Python dari satu properti Notion."""
    if not prop:
        return None
    t = prop.get("type")
    v = prop.get(t)
    if t in ("title", "rich_text"):
        return "".join(x.get("plain_text", "") for x in v).strip()
    if t in ("select", "status"):
        return v["name"] if v else None
    if t == "multi_select":
        return [x["name"] for x in v]
    if t == "date":
        return v["start"] if v else None
    return v  # number, url, checkbox, dll.


def _lower_list(v) -> list[str]:
    return [x.strip().lower() for x in (v or [])]


def page_to_item(page: dict) -> Item | None:
    p = page["properties"]
    name = read_prop(p.get("Nama"))
    if not name:
        return None
    price = read_prop(p.get("Harga"))
    return Item(
        id=page["id"],
        name=name,
        brand=read_prop(p.get("Brand")) or "",
        category=(read_prop(p.get("Kategori")) or "atasan").lower(),
        styles=_lower_list(read_prop(p.get("Gaya"))),
        occasions=_lower_list(read_prop(p.get("Occasion"))),
        colors=_lower_list(read_prop(p.get("Warna"))),
        fit=read_prop(p.get("Catatan fit")) or "",
        price=int(price) if isinstance(price, (int, float)) else None,
        sizes=[s.strip() for s in (read_prop(p.get("Size")) or [])],
        url=read_prop(p.get("Link")) or "",
        last_checked=(read_prop(p.get("Terakhir dicek")) or "")[:10],
        image=read_prop(p.get("Gambar")) or "",
    )


def load_catalog(client: NotionClient, db_id: str) -> list[Item]:
    items = (page_to_item(pg) for pg in client.query_all(db_id))
    return [i for i in items if i]


def load_profile(client: NotionClient, db_id: str) -> Profile | None:
    rows = client.query_all(db_id)
    if not rows:
        return None
    p = rows[0]["properties"]
    d = Profile()
    num = lambda k, default: read_prop(p.get(k)) if isinstance(read_prop(p.get(k)), (int, float)) else default
    txt = lambda k, default="": str(read_prop(p.get(k)) or default)
    return Profile(
        nama=txt("Nama", d.nama),
        berat_kg=num("Berat (kg)", d.berat_kg),
        tinggi_cm=num("Tinggi (cm)", d.tinggi_cm),
        perut_cm=num("Lingkar perut (cm)", d.perut_cm),
        ukuran_atasan=txt("Ukuran atasan", d.ukuran_atasan),
        ukuran_celana=txt("Ukuran celana"),
        ukuran_sepatu=txt("Ukuran sepatu"),
    )


def load_feedback(client: NotionClient, db_id: str) -> dict[str, str]:
    """Peta item_id -> 'suka'/'tidak'. Entri terbaru menang."""
    rows = sorted(client.query_all(db_id), key=lambda r: r["created_time"])
    out = {}
    for r in rows:
        props = r["properties"]
        title = next((p for p in props.values() if p.get("type") == "title"), None)
        item_id, nilai = read_prop(title), read_prop(props.get("Nilai"))
        if item_id and isinstance(nilai, str) and nilai.lower() in ("suka", "tidak"):
            out[item_id] = nilai.lower()
    return out


def save_feedback(client: NotionClient, db_id: str, item: Item, nilai: str) -> None:
    """Tulis satu baris feedback. Hanya kolom yang benar-benar ada (dan bertipe cocok) yang diisi,
    jadi database dengan kolom kurang/berbeda tetap bisa menerima 'Item ID' dan 'Nilai'."""
    schema = client.get_database(db_id)["properties"]

    def has(name: str, kind: str) -> bool:
        return schema.get(name, {}).get("type") == kind

    title_prop = next((n for n, p in schema.items() if p["type"] == "title"), None)
    if title_prop is None:
        raise NotionError("Database Feedback tidak punya kolom judul (Title).")
    props: dict = {title_prop: {"title": [{"text": {"content": item.id[:2000]}}]}}
    if has("Nama item", "rich_text"):
        props["Nama item"] = {"rich_text": [{"text": {"content": item.name[:200]}}]}
    if has("Nilai", "select"):
        props["Nilai"] = {"select": {"name": nilai}}
    elif has("Nilai", "rich_text"):
        props["Nilai"] = {"rich_text": [{"text": {"content": nilai}}]}
    if has("Tanggal", "date"):
        props["Tanggal"] = {"date": {"start": date.today().isoformat()}}
    client.create_page(db_id, props)
