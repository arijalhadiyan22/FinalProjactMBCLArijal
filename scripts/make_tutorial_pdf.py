"""Buat docs/Tutorial-FitLokal.pdf (panduan pengguna). Hanya alat pengembang: butuh `pip install reportlab`."""
from pathlib import Path

from reportlab.graphics.shapes import Drawing, Line, Rect, String
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import (KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle)

DOCS = Path(__file__).resolve().parent.parent / "docs"
OUT_PUBLIC = DOCS / "Tutorial-FitLokal.pdf"  # untuk pengguna umum
OUT_OWNER = DOCS / "Tutorial-FitLokal-Pemilik.pdf"  # + bagian 8 (mengelola Notion)
NAVY, SAND, INK, MUTED, LINE = colors.HexColor("#1F3A5F"), colors.HexColor("#EFEAE2"), colors.HexColor("#1B1B1B"), colors.HexColor("#6b6458"), colors.HexColor("#D8D1C4")
GREEN, AMBER = colors.HexColor("#DDE8DD"), colors.HexColor("#F3E3C7")

S = {
    "title": ParagraphStyle("title", fontName="Helvetica-Bold", fontSize=30, leading=34, textColor=NAVY),
    "sub": ParagraphStyle("sub", fontName="Helvetica", fontSize=13, leading=18, textColor=MUTED),
    "h1": ParagraphStyle("h1", fontName="Helvetica-Bold", fontSize=18, leading=22, textColor=NAVY, spaceBefore=16, spaceAfter=6),
    "h2": ParagraphStyle("h2", fontName="Helvetica-Bold", fontSize=12.5, leading=16, textColor=INK, spaceBefore=10, spaceAfter=3),
    "p": ParagraphStyle("p", fontName="Helvetica", fontSize=10.5, leading=15, textColor=INK, spaceAfter=5, alignment=TA_LEFT),
    "li": ParagraphStyle("li", fontName="Helvetica", fontSize=10.5, leading=15, textColor=INK, leftIndent=14, bulletIndent=2, spaceAfter=2),
    "cell": ParagraphStyle("cell", fontName="Helvetica", fontSize=9.5, leading=13, textColor=INK),
    "cellb": ParagraphStyle("cellb", fontName="Helvetica-Bold", fontSize=9.5, leading=13, textColor=INK),
}


def p(t): return Paragraph(t, S["p"])
def h1(t): return Paragraph(t, S["h1"])
def h2(t): return Paragraph(t, S["h2"])
def bullets(items): return [Paragraph(i, S["li"], bulletText="\u2022") for i in items]
def steps(items): return [Paragraph(i, S["li"], bulletText=f"{n}.") for n, i in enumerate(items, 1)]


def callout(title, body, bg=SAND):
    t = Table([[Paragraph(f"<b>{title}</b><br/>{body}", S["cell"])]], colWidths=[16.4 * cm])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), bg), ("BOX", (0, 0), (-1, -1), 0.5, LINE),
                           ("LEFTPADDING", (0, 0), (-1, -1), 10), ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                           ("TOPPADDING", (0, 0), (-1, -1), 8), ("BOTTOMPADDING", (0, 0), (-1, -1), 8)]))
    return KeepTogether([Spacer(1, 4), t, Spacer(1, 6)])


def table(rows, widths, header=True):
    data = [[Paragraph(str(c), S["cellb"] if (header and i == 0) else S["cell"]) for c in r] for i, r in enumerate(rows)]
    t = Table(data, colWidths=widths, repeatRows=1 if header else 0)
    style = [("GRID", (0, 0), (-1, -1), 0.4, LINE), ("VALIGN", (0, 0), (-1, -1), "TOP"),
             ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5)]
    if header:
        style.append(("BACKGROUND", (0, 0), (-1, 0), SAND))
    t.setStyle(TableStyle(style))
    return t


def card_anatomy():
    """Diagram kartu produk dengan keterangan (digambar, bukan tangkapan layar)."""
    d = Drawing(16.4 * cm, 8.6 * cm)
    x0, y0, w, h = 10, 8, 150, 232
    d.add(Rect(x0, y0, w, h, rx=8, ry=8, strokeColor=LINE, fillColor=colors.HexColor("#FAF8F5")))
    d.add(Rect(x0 + 8, y0 + 102, w - 16, 120, rx=6, ry=6, strokeColor=None, fillColor=SAND))
    d.add(String(x0 + w / 2, y0 + 158, "FOTO PRODUK", textAnchor="middle", fontName="Helvetica", fontSize=8, fillColor=MUTED))
    d.add(String(x0 + 8, y0 + 88, "BRAND", fontName="Helvetica", fontSize=6.5, fillColor=MUTED))
    d.add(String(x0 + 8, y0 + 76, "Nama produk", fontName="Helvetica-Bold", fontSize=9, fillColor=INK))
    d.add(String(x0 + 8, y0 + 60, "Rp299.000", fontName="Helvetica-Bold", fontSize=11, fillColor=NAVY))
    d.add(Rect(x0 + 8, y0 + 40, 78, 13, rx=6, ry=6, strokeColor=None, fillColor=GREEN))
    d.add(String(x0 + 13, y0 + 44, "Size XL tersedia", fontName="Helvetica", fontSize=6.5, fillColor=colors.HexColor("#254a2a")))
    d.add(Rect(x0 + 8, y0 + 22, w - 16, 14, rx=4, ry=4, strokeColor=LINE, fillColor=colors.white))
    d.add(String(x0 + w / 2, y0 + 26, "Lihat di toko", textAnchor="middle", fontName="Helvetica", fontSize=7, fillColor=INK))
    d.add(Rect(x0 + 8, y0 + 4, 64, 14, rx=4, ry=4, strokeColor=LINE, fillColor=colors.white))
    d.add(Rect(x0 + 78, y0 + 4, 64, 14, rx=4, ry=4, strokeColor=LINE, fillColor=colors.white))
    d.add(String(x0 + 40, y0 + 8, "Suka", textAnchor="middle", fontName="Helvetica", fontSize=7, fillColor=INK))
    d.add(String(x0 + 110, y0 + 8, "Tidak", textAnchor="middle", fontName="Helvetica", fontSize=7, fillColor=INK))
    notes = [(160, "Foto dari situs brand"), (90, "Nama brand dan produk"), (68, "Harga (dibaca dari situs brand)"),
             (47, "Lencana ukuran dan kesegaran harga"), (29, "Buka halaman produk di toko resmi"), (11, "Beri tahu aplikasi: cocok atau tidak")]
    for y, text in notes:
        d.add(Line(x0 + w + 6, y0 + y, 215, y0 + y, strokeColor=NAVY, strokeWidth=0.6))
        d.add(String(220, y0 + y - 3, text, fontName="Helvetica", fontSize=9, fillColor=INK))
    return d


def footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(MUTED)
    canvas.drawString(2 * cm, 1.2 * cm, "FitLokal - Panduan penggunaan")
    canvas.drawRightString(A4[0] - 2 * cm, 1.2 * cm, f"Halaman {doc.page}")
    canvas.restoreState()


def build(owner: bool = False):
    out = OUT_OWNER if owner else OUT_PUBLIC
    doc = SimpleDocTemplate(str(out), pagesize=A4, leftMargin=2.3 * cm, rightMargin=2.3 * cm, topMargin=2 * cm,
                            bottomMargin=2 * cm, title="FitLokal - Panduan penggunaan" + (" (pemilik)" if owner else ""), author="FitLokal")
    W = 16.4 * cm
    f = [Spacer(1, 3.5 * cm), Paragraph("FitLokal", S["title"]), Spacer(1, 6),
         Paragraph("Panduan penggunaan web app rekomendasi outfit pria dari brand lokal Indonesia", S["sub"]),
         Spacer(1, 1.2 * cm)]
    f.append(table([["Isi panduan"],
                    ["1. Apa itu FitLokal dan cara membukanya"], ["2. Membuat rekomendasi outfit"],
                    ["3. Membaca kartu produk"], ["4. Memberi feedback: Suka dan Tidak"],
                    ["5. Ukuran saya, Katalog, Profil, dan Brand plus-size"], ["6. Hal yang perlu diingat soal harga dan ukuran"],
                    ["7. Pertanyaan yang sering muncul"]]
                   + ([["8. Untuk pemilik: mengelola data di Notion"]] if owner else []), [W]))
    f.append(PageBreak())

    f += [h1("1. Apa itu FitLokal"),
          p("FitLokal membantu Anda menemukan dan memilih pakaian pria dari brand lokal Indonesia yang sesuai dengan bentuk tubuh "
            "dan kebutuhan Anda. Aplikasi menyusun kombinasi atasan, bawahan, dan alas kaki, lalu menjelaskan <b>kenapa kombinasi itu cocok</b>. "
            "Setiap produk dilengkapi foto, harga, dan link ke toko resmi brand."),
          h2("Cara membuka"),
          *steps(["Buka link aplikasi yang dibagikan kepada Anda di browser (HP atau laptop).",
                  "Kalau muncul tombol <b>Wake up</b>, klik dan tunggu sebentar. Aplikasi gratis tidur kalau lama tidak dibuka.",
                  "Menu ada di panel kiri: <b>Rekomendasi</b>, <b>Profil</b>, dan <b>Katalog</b>. Di HP, buka panel itu lewat ikon panah di kiri atas."]),
          callout("Catatan", "FitLokal tidak menjual barang. Pembelian dilakukan di situs atau toko resmi brand lewat tombol <b>Lihat di toko</b>.")]

    f += [h1("2. Membuat rekomendasi outfit"),
          *steps(["Pilih <b>Rekomendasi</b> di panel kiri.",
                  "Pilih <b>Occasion</b>: Harian/kerja, Nongkrong/date, Acara formal, atau Olahraga/traveling.",
                  "Pilih <b>Gaya</b>: Casual/streetwear, Smart casual, Formal/kantor, atau Koko modern.",
                  "Atur <b>Budget per item</b> dengan menggeser kedua ujung slider (bawaan Rp150.000 sampai Rp900.000).",
                  "Klik <b>Buat rekomendasi</b>. Rekomendasi hanya muncul saat tombol ini ditekan."]),
          p("Hasilnya berupa satu sampai tiga outfit. Tiap outfit menampilkan kartu atasan, outer (bila ada), bawahan, dan alas kaki, "
            "<b>perkiraan total harga</b>, serta kotak <b>Kenapa outfit ini cocok untuk Anda?</b> yang menjelaskan alasannya, misalnya "
            "warna gelap yang menyamarkan perut atau warna senada dari celana ke sepatu agar kaki tampak lebih panjang."),
          callout("Kalau hasilnya kosong", "Aplikasi menyebut kategori mana yang tidak ada dalam budget dan ukuran Anda. "
                  "Naikkan batas atas budget, atau pilih occasion dan gaya lain.", AMBER)]

    f += [KeepTogether([h1("3. Membaca kartu produk"), card_anatomy()]), Spacer(1, 4),
          table([["Lencana", "Artinya"],
                 ["Size XL tersedia (hijau)", "Ukuran Anda ada di daftar ukuran produk saat data diambil."],
                 ["Size: S, M, L (abu-abu)", "Ukuran yang tercatat, tetapi ukuran Anda tidak ada di daftar itu. Cek link produk."],
                 ["Size: cek di link", "Ukuran produk belum tercatat. Buka size chart di halaman produk sebelum membeli."],
                 ["Harga dicek ... hari lalu (kuning)", "Data sudah lebih dari 30 hari. Harga mungkin berubah, jadi cek di toko."]],
                [5.4 * cm, 11 * cm])]

    f += [h1("4. Memberi feedback: Suka dan Tidak"),
          p("Tombol <b>Suka</b> dan <b>Tidak</b> ada di setiap kartu. Aplikasi memakainya untuk menyesuaikan rekomendasi berikutnya:"),
          *bullets(["<b>Tidak</b>: produk itu tidak akan muncul lagi di rekomendasi dan katalog.",
                    "<b>Suka</b>: produk itu mendapat prioritas lebih tinggi di rekomendasi berikutnya.",
                    "Tombol yang aktif berwarna biru tua. Klik tombol lain untuk mengganti pilihan."]),
          callout("Mode publik", "Kalau Anda membuka aplikasi lewat link umum, pilihan Suka/Tidak hanya berlaku selama Anda membuka aplikasi dan "
                  "tidak tersimpan permanen. Pemilik aplikasi memakai link khusus agar pilihannya tersimpan.")]

    f += [h1("5. Ukuran saya, Katalog, Profil, dan Brand plus-size"),
          h2("Ukuran saya (panel kiri)"),
          p("Atur ukuran Anda di panel kiri sebelum mencari: <b>Atasan/outer</b> (S sampai 8XL), <b>Celana</b> (angka pinggang atau huruf), dan <b>Sepatu</b>. "
            "Filter ini berlaku di Rekomendasi dan Katalog."),
          *bullets(["<b>Cara mencocokkan:</b> <i>Sama atau lebih besar</i> menampilkan produk yang tersedia sampai ukuran Anda atau lebih besar. "
                    "<i>Ukuran saya tersedia (tepat)</i> hanya menampilkan produk yang mencantumkan ukuran Anda.",
                    "<b>Hanya produk dengan ukuran terkonfirmasi:</b> menyembunyikan produk yang data ukurannya tidak ada. Untuk ukuran XXL ke atas, "
                    "pilihan ini otomatis menyala karena banyak produk tidak punya data ukuran. Anda bisa mematikannya sendiri."]),
          h2("Katalog"),
          p("Menampilkan seluruh produk dalam bentuk grid. Atur <b>Budget</b> dan <b>Kategori</b> (atasan, outer, bawahan, alas kaki, aksesori) "
            "untuk menyaring. Aplikasi menyembunyikan produk yang ukurannya tidak cocok dan produk yang pernah Anda tandai Tidak. "
            "Produk yang data ukurannya belum ada tetap tampil, kecuali pilihan ukuran terkonfirmasi menyala."),
          h2("Profil"),
          p("Berisi berat badan dan tinggi serta lingkar perut. Aplikasi menghitung BMI dan rasio perut/tinggi, "
            "lalu menampilkan <b>aturan potongan</b> untuk bentuk tubuh itu: memilih potongan regular atau relaxed, warna gelap di area tengah, "
            "garis vertikal, celana mid-rise lurus, dan bahan yang jatuh."),
          p("Mengubah angka di halaman Profil hanya memengaruhi sesi Anda. Profil tetap yang tersimpan ada di Notion milik pemilik aplikasi."),
          h2("Brand plus-size"),
          p("Daftar brand dan toko yang menyediakan ukuran besar (sampai 8XL atau lebih), lengkap dengan rentang ukuran dan tautan ke toko. "
            "Sebagian besar adalah penjual di marketplace, dan daftarnya berasal dari hasil pencarian yang <b>belum diverifikasi langsung</b>. "
            "Cek size chart dan harga sebelum membeli.")]

    f += [h1("6. Hal yang perlu diingat soal harga dan ukuran"),
          *bullets(["<b>Harga dibaca dari situs brand pada tanggal tertentu.</b> Harga final, promo, dan ongkos kirim bisa berbeda. Selalu cek di halaman produk.",
                    "<b>Total outfit hanyalah perkiraan</b> dari penjumlahan harga tiap item.",
                    "<b>Ukuran dibaca dari halaman brand</b>, dan ketersediaan bisa berubah. Beberapa brand, seperti sepatu Brodo dan Kanky, belum menyediakan ukuran yang bisa dibaca. Cek size chart sebelum membeli.",
                    "<b>Gaya, occasion, dan warna</b> pada produk brand adalah perkiraan otomatis dari nama produk, bukan data resmi brand.",
                    "Foto dan produk adalah milik masing-masing brand. FitLokal hanya menampilkan dan menautkannya."])]

    f += [h1("7. Pertanyaan yang sering muncul"),
          table([["Pertanyaan", "Jawaban"],
                 ["Foto tidak muncul.", "Foto dimuat dari server brand. Muat ulang halaman, atau periksa koneksi internet."],
                 ["Rekomendasi kosong.", "Budget terlalu rendah, ukuran Anda tidak tersedia, atau tidak ada kombinasi yang cocok. Naikkan budget, ganti gaya, atau matikan pilihan ukuran terkonfirmasi."],
                 ["Produk untuk ukuran besar sedikit.", "Brand lokal yang menyediakan ukuran jumbo memang terbatas. Lihat halaman Brand plus-size."],
                 ["Kenapa produk yang saya tandai Tidak hilang?", "Memang begitu. Di mode publik, produk itu kembali muncul begitu Anda membuka ulang aplikasi."],
                 ["Harga di toko berbeda.", "Harga di aplikasi dibaca pada tanggal tertentu. Pakai harga di toko sebagai acuan."],
                 ["Brand favorit saya tidak ada.", "Katalog hanya berisi brand yang sudah ditambahkan pemilik. Minta pemilik menambahkannya."],
                 ["Aplikasi lambat saat pertama dibuka.", "Aplikasi gratis tidur kalau lama tidak dipakai. Klik Wake up dan tunggu."]],
                [5.2 * cm, 11.2 * cm])]

    if owner:
        f += [PageBreak(), h1("8. Untuk pemilik: mengelola data di Notion"),
              p("Data profil, katalog, dan feedback disimpan di tiga database Notion. Aplikasi menyimpan salinannya selama sekitar 5 menit, "
                "jadi perubahan di Notion muncul di aplikasi setelah beberapa menit atau setelah halaman dimuat ulang."),
              table([["Tugas", "Cara"],
                     ["Menambah produk", "Tambah baris di database Katalog. Isi Nama, Brand, Kategori, Gaya, Occasion, Warna, Harga, Size, Link, Terakhir dicek, dan Gambar (URL foto)."],
                     ["Memperbarui harga", "Ubah kolom Harga dan isi Terakhir dicek dengan tanggal hari ini. Atau jalankan ulang skrip pengambil katalog."],
                     ["Mengubah profil", "Ubah baris di database Profil (berat, tinggi, lingkar perut, ukuran)."],
                     ["Menyimpan feedback Anda", "Buka aplikasi lewat link <b>?owner=KUNCI</b> milik Anda. Jangan bagikan link ini."],
                     ["Mengganti pengaturan", "Streamlit Cloud: Manage app, Settings, Secrets. Ada NOTION_TOKEN, ID tiga database, PUBLIC_MODE, dan OWNER_KEY."]],
                    [4.2 * cm, 12.2 * cm]),
              Spacer(1, 6),
              callout("Jaga kerahasiaan", "NOTION_TOKEN, OWNER_KEY, dan kunci API lain adalah rahasia. Simpan hanya di Secrets Streamlit. "
                      "Jangan tempel di chat, dokumen, atau GitHub.")]
    doc.build(f, onFirstPage=footer, onLaterPages=footer)
    print("OK", out)


if __name__ == "__main__":
    build(owner=False)
    build(owner=True)
