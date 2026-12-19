from __future__ import annotations

from dataclasses import dataclass, field
from urllib.parse import quote_plus

CATEGORIES = ("atasan", "outer", "bawahan", "alas kaki", "aksesori")
LETTER_SIZES = ["XS", "S", "M", "L", "XL", "XXL", "3XL", "4XL", "5XL", "6XL", "7XL", "8XL", "9XL", "10XL"]
SIZE_ALIASES = {"2XL": "XXL", "XXXL": "3XL", "XXXXL": "4XL", "XXXXXL": "5XL", "3XXL": "3XL", "XXXXXXL": "6XL"}


@dataclass
class Profile:
    nama: str = "Saya"
    berat_kg: float = 90
    tinggi_cm: float = 168
    perut_cm: float = 110
    ukuran_atasan: str = "XL"
    ukuran_celana: str = ""
    ukuran_sepatu: str = ""


@dataclass
class Item:
    id: str
    name: str
    brand: str = ""
    category: str = "atasan"
    styles: list[str] = field(default_factory=list)
    occasions: list[str] = field(default_factory=list)
    colors: list[str] = field(default_factory=list)
    fit: str = ""
    price: int | None = None
    sizes: list[str] = field(default_factory=list)
    url: str = ""
    query: str = ""
    last_checked: str = ""  # ISO date, YYYY-MM-DD
    image: str = ""  # URL foto produk (ditampilkan dari server brand)

    @property
    def link(self) -> str:
        """Link produk; bila kosong, pencarian Shopee dari kata kunci (tanpa scraping)."""
        if self.url:
            return self.url
        q = self.query or f"{self.brand} {self.name}"
        return f"https://shopee.co.id/search?keyword={quote_plus(q)}"


@dataclass
class Outfit:
    title: str
    items: list[Item]
    alasan: list[str]
    source: str = "aturan"  # "aturan" atau "claude"
