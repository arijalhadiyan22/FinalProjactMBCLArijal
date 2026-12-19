# FitLokal

Kurator outfit pria dari brand lokal Indonesia, disesuaikan dengan profil tubuh (contoh: 168 cm, 90 kg, perut 110 cm, size XL).
Python + Streamlit, data di Notion, Claude opsional. **Seluruh jalur utama gratis.**

## Fitur
1. **Personal Fashion Profile**: halaman Profil (dari Notion) + aturan potongan per bentuk tubuh.
2. **Notion Database Integration**: profil, katalog produk, dan feedback dibaca/ditulis lewat Notion API.
3. **AI Outfit Recommendation**: mesin aturan (gratis) + penjelasan "kenapa cocok"; Claude opsional.
4. **Local Brand & Marketplace Finder**: katalog brand lokal, filter size XL ke atas dan budget, link produk atau pencarian Shopee.
5. **Feedback & Learning**: 👍/👎 ditulis ke Notion. Item "tidak" tidak muncul lagi, item "suka" diprioritaskan (dan dikirim ke prompt Claude).

## Akurasi harga
Harga, size, dan link **selalu dari katalog Notion**, tidak pernah dari keluaran model. Claude hanya memilih ID dari daftar kandidat (validasi ketat di `fitlokal/claude_rec.py`). Kolom `Terakhir dicek` memicu peringatan bila data lebih dari 30 hari. Tanpa scraping Shopee.

## Jalankan lokal
```bash
pip install -r requirements.txt
streamlit run app.py
```
Tanpa konfigurasi apa pun, app memakai katalog contoh `data/catalog.json` (tanpa harga/size) dan mesin aturan.

## Skema Notion

**Cara cepat (gratis):** skrip membuat ketiga database dan mengisi 25 item katalog contoh.
```bash
NOTION_TOKEN=secret_xxx python scripts/setup_notion.py <PAGE_ID>
```
Page tujuan harus sudah di-share ke integration Anda. Skrip mencetak `NOTION_*_DB` untuk ditempel ke secrets. Setelah itu isi `Harga`, `Size`, `Link`, dan `Terakhir dicek` langsung di Notion.

**Cara manual:** buat integration di notion.com/my-integrations, lalu bagikan ketiga database ke integration itu.

| Database | Properti (nama persis) |
|---|---|
| Profil (1 baris) | `Nama` (title), `Berat (kg)`, `Tinggi (cm)`, `Lingkar perut (cm)` (number), `Ukuran atasan`, `Ukuran celana`, `Ukuran sepatu` (text) |
| Katalog | `Nama` (title), `Brand` (text), `Kategori` (select: atasan/outer/bawahan/alas kaki/aksesori), `Gaya` (multi: casual, street, minimalis, smart casual, formal, koko, batik, sporty, outdoor), `Occasion` (multi: harian, kerja, hangout, kondangan, olahraga), `Warna` (multi), `Catatan fit` (text), `Harga` (number), `Size` (multi: M, L, XL, XXL, 3XL, atau angka), `Link` (url), `Terakhir dicek` (date) |
| Feedback | `Item ID` (title), `Nama item` (text), `Nilai` (select: suka, tidak), `Tanggal` (date) |

## Deploy gratis (Streamlit Community Cloud)
Panduan langkah demi langkah: [docs/DEPLOY.md](docs/DEPLOY.md).

Hubungkan repositori ini, set `app.py` sebagai entrypoint, lalu isi Settings > Secrets sesuai `.streamlit/secrets.toml.example`.
Penyimpanan berkas di Cloud tidak permanen; karena itu feedback ditulis ke Notion.

## Mode publik
Untuk link yang dibagikan ke umum, set `PUBLIC_MODE = "true"` di Secrets. Pilihan 👍/👎 pengunjung hanya berlaku di sesi mereka (tidak ditulis ke Notion) dan Claude tidak ditawarkan. Pemilik membuka `https://<app>.streamlit.app/?owner=<OWNER_KEY>` untuk menulis feedback ke Notion seperti biasa.

## Claude (opsional, berbayar per token)
Isi `ANTHROPIC_API_KEY` untuk mengaktifkan kotak centang "Sempurnakan dengan Claude". Biaya ditekan dengan model kecil (`claude-haiku-5-5`), maksimal 24 kandidat, keluaran dibatasi, dan hanya berjalan saat tombol ditekan. Pasang batas pengeluaran di console Anthropic.

## Tes
```bash
pip install pytest && python -m pytest -q
```
