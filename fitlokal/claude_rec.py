"""Penyempurnaan opsional dengan Claude API (berbayar per token).

Aturan keselamatan data: Claude hanya boleh memilih ID dari daftar kandidat dan menulis alasan.
Harga, size, dan link TIDAK pernah diambil dari keluaran model.
"""
from __future__ import annotations

import json
import re

from .body import body_analysis
from .models import Item, Outfit, Profile

MAX_CANDIDATES = 24


def build_prompt(profile: Profile, occasion: str, style: str, candidates: list[Item],
                 votes: dict[str, str], n: int) -> str:
    a = body_analysis(profile)
    cat = [{"id": i.id, "brand": i.brand, "nama": i.name, "kategori": i.category,
            "warna": i.colors, "catatan_fit": i.fit} for i in candidates]
    return (
        f"Profil: tinggi {profile.tinggi_cm:.0f} cm, berat {profile.berat_kg:.0f} kg, "
        f"lingkar perut {profile.perut_cm:.0f} cm, ukuran atasan {profile.ukuran_atasan}.\n"
        f"Occasion: {occasion}. Gaya: {style}.\n"
        f"Aturan potongan:\n- " + "\n- ".join(a["rules"]) + "\n"
        f"Feedback pengguna (id -> nilai): {json.dumps(votes)}\n"
        f"Kandidat (satu-satunya item yang boleh dipakai):\n{json.dumps(cat, ensure_ascii=False)}\n\n"
        f"Susun {n} outfit. Tiap outfit wajib punya satu atasan, satu bawahan, satu alas kaki, "
        "opsional satu outer. JANGAN menyebut harga, ukuran, stok, atau item di luar daftar. "
        "Jelaskan dalam bahasa Indonesia kenapa cocok untuk tubuh ini.\n"
        'Balas HANYA JSON: {"outfits":[{"item_ids":["..."],"alasan":["...","..."]}]}'
    )


def parse_outfits(text: str, candidates: list[Item], n: int) -> list[Outfit]:
    """Validasi ketat: ID tak dikenal atau slot tidak lengkap membuat outfit dibuang."""
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        return []
    try:
        data = json.loads(m.group(0))
    except json.JSONDecodeError:
        return []
    by_id = {i.id: i for i in candidates}
    out: list[Outfit] = []
    for o in data.get("outfits", [])[:n]:
        ids = o.get("item_ids", [])
        if not ids or any(x not in by_id for x in ids):
            continue
        items = [by_id[x] for x in ids]
        cats = [i.category for i in items]
        if any(cats.count(s) != 1 for s in SLOTS_REQUIRED):
            continue
        reasons = [str(r) for r in o.get("alasan", []) if isinstance(r, str)][:5]
        out.append(Outfit(title=f"Outfit {len(out) + 1}", items=items, alasan=reasons, source="claude"))
    return out


SLOTS_REQUIRED = ("atasan", "bawahan", "alas kaki")


def recommend_with_claude(api_key: str, model: str, profile: Profile, occasion: str, style: str,
                          candidates: list[Item], votes: dict[str, str], n: int = 3) -> list[Outfit]:
    import anthropic  # impor malas: paket opsional

    candidates = candidates[:MAX_CANDIDATES]
    client = anthropic.Anthropic(api_key=api_key)
    msg = client.messages.create(
        model=model, max_tokens=1200,
        messages=[{"role": "user", "content": build_prompt(profile, occasion, style, candidates, votes, n)}],
    )
    text = "".join(b.text for b in msg.content if getattr(b, "type", "") == "text")
    return parse_outfits(text, candidates, n)
