"""Analisis proporsi tubuh dan aturan potongan pakaian."""
from __future__ import annotations

from .models import Profile


def body_analysis(p: Profile) -> dict:
    m = p.tinggi_cm / 100 if p.tinggi_cm else 0
    bmi = round(p.berat_kg / (m * m), 1) if m and p.berat_kg else None
    whtr = round(p.perut_cm / p.tinggi_cm, 2) if p.tinggi_cm and p.perut_cm else None
    rules = [
        "Potongan regular atau relaxed; hindari slim/skinny karena menekan perut.",
        "Warna gelap dan solid di area tengah tubuh; warna terang atau motif besar di area bahu/wajah.",
        "Garis vertikal (kancing terbuka, outer terbuka, strip halus) memanjangkan siluet.",
        "Atasan jatuh di pangkal paha, tidak terlalu ketat dan tidak terlalu kebesaran.",
        "Celana mid-rise lurus dengan pinggang elastis atau adjustable; hindari low-rise.",
        "Dengan tinggi sekitar 168 cm, usahakan warna senada dari celana ke sepatu agar kaki tampak panjang.",
        "Bahan jatuh dan agak tebal (katun tebal, linen, piqué) lebih rapi daripada bahan tipis menempel.",
    ]
    if whtr and whtr > 0.6:
        rules.append("Rasio perut/tinggi tinggi: ukuran ikuti lingkar perut, bukan bahu, dan utamakan kenyamanan.")
    return {"bmi": bmi, "whtr": whtr, "rules": rules}
