# Template Notion tanpa skrip

Alternatif dari `scripts/setup_notion.py`: impor CSV lewat klik di Notion.

1. Di Notion: **Import** (sidebar kiri bawah) > **CSV** > pilih satu file di folder ini. Ulangi untuk ketiganya.
2. Notion mengimpor semua kolom sebagai teks. Ubah tipe tiap kolom (klik nama kolom > **Edit property** > **Type**):
   - Katalog: `Kategori` = Select; `Gaya`, `Occasion`, `Warna`, `Size` = Multi-select; `Harga` = Number; `Link` = URL; `Terakhir dicek` = Date; sisanya Text.
   - Profil: kolom `Berat`, `Tinggi`, `Lingkar perut` = Number.
   - Feedback: `Nilai` = Select; `Tanggal` = Date.
3. Nama kolom jangan diubah, aplikasi membacanya persis.
4. Buat integration, lalu sambungkan ke ketiga database lewat **⋯ > Connections**.
5. ID database ada di URL: 32 karakter sebelum `?v=`.
