"""FitLokal: kurator outfit pria brand lokal Indonesia (Streamlit)."""
from __future__ import annotations

from urllib.parse import quote_plus

import streamlit as st

from fitlokal import catalog, notion_store as ns, ui
from fitlokal.body import body_analysis
from fitlokal.claude_rec import recommend_with_claude
from fitlokal.config import load_config
from fitlokal.feedback import FeedbackStore
from fitlokal.models import CATEGORIES, Profile
from fitlokal.recommender import OCCASIONS, STYLES, missing_slots, recommend, score

st.set_page_config(page_title="FitLokal", page_icon="👔", layout="wide")
st.markdown(ui.CSS, unsafe_allow_html=True)


def _secrets():
    try:
        return dict(st.secrets)
    except Exception:  # tidak ada secrets.toml
        return {}


CFG = load_config(_secrets())
IS_OWNER = CFG.is_owner(st.query_params.get("owner"))


@st.cache_resource
def notion_client(token: str):
    return ns.NotionClient(token) if token else None


@st.cache_data(ttl=300, show_spinner="Memuat dari Notion…")
def notion_catalog(token: str, db: str):
    return ns.load_catalog(ns.NotionClient(token), db)


@st.cache_data(ttl=300, show_spinner="Memuat profil…")
def notion_profile(token: str, db: str):
    return ns.load_profile(ns.NotionClient(token), db)


def load_data():
    notes = []
    items, profile = None, None
    if CFG.notion_enabled and CFG.catalog_db:
        try:
            items = notion_catalog(CFG.notion_token, CFG.catalog_db) or None
        except ns.NotionError as e:
            notes.append(f"Katalog Notion gagal dimuat ({e}); memakai katalog contoh.")
    if CFG.notion_enabled and CFG.profile_db:
        try:
            profile = notion_profile(CFG.notion_token, CFG.profile_db)
        except ns.NotionError as e:
            notes.append(f"Profil Notion gagal dimuat ({e}); memakai profil bawaan.")
    return items or catalog.load_brand_catalog() or catalog.load_seed(), profile or Profile(), notes, items is not None


ITEMS, PROFILE, NOTES, FROM_NOTION = load_data()
if "profile" not in st.session_state:
    st.session_state.profile = PROFILE
if "store" not in st.session_state:
    st.session_state.store = FeedbackStore(notion_client(CFG.notion_token), CFG.feedback_db,
                                           session_only=not IS_OWNER)
store: FeedbackStore = st.session_state.store
profile: Profile = st.session_state.profile

st.sidebar.title("👔 FitLokal")
st.sidebar.caption("Outfit pria dari brand lokal Indonesia, disesuaikan dengan bentuk tubuh Anda.")
page = st.sidebar.radio("Halaman", ["Rekomendasi", "Profil", "Katalog", "Brand plus-size"])

SIZE_CHOICES = ["S", "M", "L", "XL", "XXL", "3XL", "4XL", "5XL", "6XL", "7XL", "8XL"]
EXACT_LABEL, UP_LABEL = "Ukuran saya tersedia (tepat)", "Sama atau lebih besar"
with st.sidebar.expander("Ukuran saya", expanded=True):
    cur = catalog.norm_size(profile.ukuran_atasan)
    profile.ukuran_atasan = st.selectbox("Atasan / outer", SIZE_CHOICES,
                                         index=SIZE_CHOICES.index(cur) if cur in SIZE_CHOICES else SIZE_CHOICES.index("XL"))
    profile.ukuran_celana = st.text_input("Celana: pinggang (angka) atau huruf", profile.ukuran_celana,
                                          help="Contoh: 38, atau 3XL. Kosong = pakai ukuran atasan.").strip()
    profile.ukuran_sepatu = st.text_input("Sepatu (angka)", profile.ukuran_sepatu).strip()
    if not st.session_state.get("strict_touched"):  # ukuran besar: produk tanpa data ukuran tidak berguna
        st.session_state.strict = (catalog._letter_rank(profile.ukuran_atasan) or 0) >= catalog._letter_rank("XXL")
    MATCH = st.radio("Cara mencocokkan", [UP_LABEL, EXACT_LABEL],
                     help="Tepat: ukuran Anda harus tercantum. Lebih besar: produk yang tersedia sampai ukuran lebih besar ikut tampil.")
    STRICT = st.checkbox("Hanya produk dengan ukuran terkonfirmasi", key="strict",
                         on_change=lambda: st.session_state.update(strict_touched=True),
                         help="Menyembunyikan produk yang data ukurannya tidak tersedia, misalnya sepatu Brodo dan Kanky.")
EXACT = MATCH == EXACT_LABEL
st.sidebar.caption(
    f"Data: {'Notion' if FROM_NOTION else 'katalog brand (lokal)' if catalog.load_brand_catalog() else 'katalog contoh'} · "
    f"Rekomendasi: {'aturan + Claude opsional' if CFG.claude_enabled else 'aturan (gratis)'}"
)
if not IS_OWNER:
    st.sidebar.info("Mode publik: pilihan 👍/👎 Anda hanya berlaku di sesi ini.")
for n in NOTES + ([store.warning] if store.warning else []):
    st.sidebar.warning(n)


def item_card(item, key: str, slot: str | None = None):
    with st.container(border=True):
        if slot:
            st.markdown(f'<p class="fl-slot">{ui.SLOT_LABEL.get(slot, slot)}</p>', unsafe_allow_html=True)
        if item.image:
            st.image(item.image, use_container_width=True)
        st.markdown(ui.card_html(item, profile.ukuran_atasan), unsafe_allow_html=True)
        st.link_button("Lihat di toko", item.link, use_container_width=True)
        vote = store.votes.get(item.id)
        c1, c2 = st.columns(2)
        if c1.button("👍", key=f"y{key}", help="Suka", type="primary" if vote == "suka" else "secondary", use_container_width=True):
            store.vote(item, "suka")
            st.rerun()
        if c2.button("👎", key=f"n{key}", help="Tidak cocok", type="primary" if vote == "tidak" else "secondary", use_container_width=True):
            store.vote(item, "tidak")
            st.rerun()


if page == "Profil":
    st.header("Profil fashion")
    if FROM_NOTION and CFG.profile_db:
        st.caption("Profil dibaca dari Notion. Ubah di Notion, lalu muat ulang halaman (cache 5 menit).")
    else:
        st.caption("Notion belum disambungkan: nilai di bawah hanya berlaku selama sesi ini.")
    c = st.columns(3)
    profile.berat_kg = c[0].number_input("Berat (kg)", 30.0, 250.0, float(profile.berat_kg))
    profile.tinggi_cm = c[1].number_input("Tinggi (cm)", 120.0, 220.0, float(profile.tinggi_cm))
    profile.perut_cm = c[2].number_input("Lingkar perut (cm)", 50.0, 200.0, float(profile.perut_cm))
    st.caption("Ukuran (atasan, celana, sepatu) diatur di panel kiri bagian Ukuran saya.")
    a = body_analysis(profile)
    c = st.columns(2)
    c[0].metric("BMI", a["bmi"])
    c[1].metric("Rasio perut/tinggi", a["whtr"])
    st.subheader("Aturan potongan untuk bentuk tubuh ini")
    for r in a["rules"]:
        st.markdown(f"- {r}")

elif page == "Katalog":
    st.header("Daftar produk")
    low, high = st.slider("Budget per item (Rp)", 0, 900_000, (150_000, 900_000), step=10_000)
    cat = st.multiselect("Kategori", CATEGORIES, default=list(CATEGORIES))
    shown = [i for i in catalog.filter_items(ITEMS, profile, low, high, exact=EXACT, strict=STRICT)
             if i.category in cat and store.votes.get(i.id) != "tidak"]
    unknown = sum(catalog.size_status(i, profile, EXACT) == "unknown" for i in shown)
    st.caption(f"{len(shown)} item untuk ukuran {profile.ukuran_atasan}"
               + (f" · {unknown} di antaranya belum punya data ukuran (cek size chart di link)." if unknown else ".")
               + ("" if STRICT else " Nyalakan \"Hanya produk dengan ukuran terkonfirmasi\" di panel kiri untuk menyembunyikannya."))
    cols = st.columns(4)
    for k, it in enumerate(shown):
        with cols[k % 4]:
            item_card(it, f"cat{k}")

elif page == "Brand plus-size":
    st.header("Brand plus-size")
    st.info("Brand lokal yang menyediakan ukuran besar masih sedikit, dan sebagian besar menjual lewat marketplace, bukan situs sendiri. "
            "Daftar ini berasal dari hasil pencarian dan **belum diverifikasi langsung**. Cek size chart dan harga di tiap toko sebelum membeli.")
    only = st.checkbox(f"Hanya yang mencakup ukuran {profile.ukuran_atasan}")
    for b in catalog.load_plus_brands():
        covers = catalog.plus_brand_covers(b, profile.ukuran_atasan)
        if only and covers is not True:
            continue
        with st.container(border=True):
            c = st.columns([3, 2, 2])
            c[0].markdown(f"**{b['nama']}**  \n{b['jenis']}")
            rng = f"{b['ukuran_min'] or '?'} - {b['ukuran_max']}" if b["ukuran_max"] else "Ukuran: cek size chart"
            c[1].markdown(f"{rng}  \n{b['harga'] or 'Harga: cek di toko'}")
            tag = {True: "Mencakup ukuran Anda", False: "Di luar ukuran Anda", None: "Rentang belum jelas"}[covers]
            c[1].caption(tag)
            link = b["url"] or f"https://shopee.co.id/search?keyword={quote_plus(b['nama'])}"
            c[2].link_button("Buka toko" if b["url"] else "Cari di Shopee", link, use_container_width=True)
            if b["keterangan"]:
                st.caption(b["keterangan"])
    st.caption("Tips: pilih potongan regular atau relaxed, bahan katun tebal, dan warna gelap. Cocokkan dengan lingkar dada dan perut di size chart, bukan hanya label ukuran.")

else:
    st.header("Rekomendasi outfit")
    c = st.columns(3)
    occasion = c[0].selectbox("Occasion", list(OCCASIONS))
    style = c[1].selectbox("Gaya", list(STYLES))
    low, high = c[2].slider("Budget per item (Rp)", 0, 900_000, (150_000, 900_000), step=10_000)
    use_claude = False
    if CFG.claude_enabled and IS_OWNER:  # Claude berbayar: tidak ditawarkan ke pengunjung publik
        use_claude = st.checkbox("Sempurnakan dengan Claude (berbayar per token)", value=False)
    if st.button("Buat rekomendasi", type="primary"):
        pool = catalog.filter_items(ITEMS, profile, low, high, exact=EXACT, strict=STRICT)
        outfits = recommend(pool, profile, occasion, style, store.votes)
        if use_claude and outfits:
            ranked = sorted(pool, key=lambda i: -score(i, OCCASIONS[occasion], STYLES[style], store.votes))
            cand = [i for i in ranked if score(i, OCCASIONS[occasion], STYLES[style], store.votes) > 0]
            try:
                better = recommend_with_claude(CFG.anthropic_key, CFG.model, profile, occasion, style,
                                               cand, store.votes)
                outfits = better or outfits
                if not better:
                    st.info("Claude tidak mengembalikan hasil valid; memakai mesin aturan.")
            except Exception as e:  # jaringan, kuota, kunci salah
                st.warning(f"Claude gagal ({type(e).__name__}); memakai mesin aturan.")
        st.session_state.outfits = outfits
        st.session_state.empty = not outfits
        st.session_state.missing = missing_slots(pool)
    if st.session_state.get("empty"):
        miss = st.session_state.get("missing")
        if miss:
            st.warning(f"Tidak ada item **{', '.join(miss)}** dalam budget Rp{low:,}–Rp{high:,} dan size Anda. "
                       "Naikkan batas budget di atas, atau tambahkan item murah ke katalog.")
        else:
            st.info("Item ada, tapi tidak ada kombinasi yang cocok dengan occasion dan gaya ini. "
                    "Coba occasion atau gaya lain.")
    for oi, o in enumerate(st.session_state.get("outfits", [])):
        st.subheader(o.title)
        if o.source == "claude":
            st.caption("Disempurnakan oleh Claude")
        cols = st.columns(len(o.items))
        for k, it in enumerate(o.items):
            with cols[k]:
                item_card(it, f"o{oi}_{k}", slot=it.category)
        priced = [i.price for i in o.items]
        if all(p is not None for p in priced):
            st.markdown(f"**Perkiraan total:** Rp{sum(priced):,}".replace(",", ".") + " &nbsp;·&nbsp; harga bisa berubah, cek di toko")
        with st.expander("Kenapa outfit ini cocok untuk Anda?", expanded=True):
            for r in o.alasan:
                st.markdown(f"- {r}")
