"""Mesin aturan (gratis): pilih item, susun outfit, tulis alasan cocok."""
from __future__ import annotations

import re

from .body import body_analysis
from .models import Item, Outfit, Profile

OCCASIONS = {"Harian / kerja": ["harian", "kerja"], "Nongkrong / date": ["hangout"],
             "Acara formal": ["kondangan"], "Olahraga / traveling": ["olahraga"]}
STYLES = {"Casual / streetwear": ["casual", "street", "minimalis"], "Smart casual": ["smart casual"],
          "Formal / kantor": ["formal"], "Koko modern": ["koko", "batik"]}
DARK = {"hitam", "navy", "abu", "olive", "coklat"}
SLOTS = ("atasan", "bawahan", "alas kaki")


def score(item: Item, occasions: list[str], styles: list[str], votes: dict[str, str]) -> float:
    if votes.get(item.id) == "tidak":
        return -1
    s = 2.0 * any(o in item.occasions for o in occasions) + 2.0 * any(x in item.styles for x in styles)
    s -= 3.0 * bool(re.search(r"slim|skinny|tapered", item.name, re.I))  # menekan perut
    s += 1.5 * (styles[0] in item.styles)  # gaya utama (mis. koko) menang atas gaya pendamping (batik)
    s += 1.0 * bool(set(item.colors) & DARK)  # warna gelap menyamarkan perut
    s += 1.5 * (votes.get(item.id) == "suka")
    return s


def _pairing(a: Item, b: Item) -> float:
    return 1.0 if set(a.colors) & set(b.colors) else 0.0


def _explain(items: list[Item], profile: Profile) -> list[str]:
    a = body_analysis(profile)
    out = [f"{i.brand} {i.name}: {i.fit}" for i in items if i.fit]
    shoes = next((i for i in items if i.category == "alas kaki"), None)
    pants = next((i for i in items if i.category == "bawahan"), None)
    if shoes and pants and set(shoes.colors) & set(pants.colors):
        out.append("Warna celana dan sepatu senada sehingga kaki tampak lebih panjang untuk tinggi "
                   f"{profile.tinggi_cm:.0f} cm.")
    if all(set(i.colors) & DARK for i in items if i.category in ("atasan", "bawahan")):
        out.append(f"Dominasi warna gelap membantu menyamarkan area perut ({profile.perut_cm:.0f} cm).")
    if a["whtr"] and a["whtr"] > 0.6:
        out.append("Pilih ukuran berdasarkan lingkar perut agar nyaman bergerak seharian.")
    return out


def missing_slots(pool: list[Item]) -> list[str]:
    """Kategori wajib (atasan/bawahan/alas kaki) yang tidak punya satu pun item di pool."""
    return [s for s in SLOTS if not any(i.category == s for i in pool)]


def recommend(pool: list[Item], profile: Profile, occasion: str, style: str,
              votes: dict[str, str] | None = None, n: int = 3) -> list[Outfit]:
    votes = votes or {}
    occ, sty = OCCASIONS[occasion], STYLES[style]
    ranked: dict[str, list[tuple[float, Item]]] = {}
    for slot in SLOTS + ("outer",):
        scored = [(score(i, occ, sty, votes), i) for i in pool if i.category == slot]
        ranked[slot] = sorted([x for x in scored if x[0] > 0], key=lambda x: -x[0])
    # Hanya item yang cocok dengan occasion ATAU gaya yang masuk; slot kosong = outfit tidak mungkin.
    if not all(ranked[s] for s in SLOTS):
        return []
    outfits: list[Outfit] = []
    used: set[str] = set()
    for _ in range(n):
        best = None
        for ts, top in ranked["atasan"]:
            for bs, bot in ranked["bawahan"]:
                for ss, shoe in ranked["alas kaki"]:
                    # Variasi: tiap outfit harus beda atasan atau bawahan dari outfit sebelumnya.
                    key = f"{top.id}|{bot.id}"
                    if key in used:
                        continue
                    total = ts + bs + ss + _pairing(bot, shoe)
                    if best is None or total > best[0]:
                        best = (total, top, bot, shoe, key)
        if not best:
            break
        _, top, bot, shoe, key = best
        used.add(key)
        parts = [top, bot, shoe]
        if ranked["outer"] and occasion != "Olahraga / traveling":
            parts.insert(1, ranked["outer"][0][1])
        outfits.append(Outfit(title=f"Outfit {len(outfits) + 1}", items=parts,
                              alasan=_explain(parts, profile)))
    return outfits
