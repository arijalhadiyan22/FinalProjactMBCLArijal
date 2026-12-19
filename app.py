"""FitLokal: kurator outfit pria brand lokal Indonesia (Streamlit)."""
from __future__ import annotations

import streamlit as st

from fitlokal import catalog, notion_store as ns
from fitlokal.body import body_analysis
from fitlokal.claude_rec import recommend_with_claude
from fitlokal.config import load_config
from fitlokal.feedback import FeedbackStore
from fitlokal.models import CATEGORIES, Profile
from fitlokal.recommender import OCCASIONS, STYLES, missing_slots, recommend, score

st.set_page_config(page_title="FitLokal", page_icon="👔", layout="wide")


def _secrets():
    try:
        return dict(st.secrets)
    except Exception:  # tidak ada secrets.toml
        return {}


CFG = load_config(_secrets())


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
    st.session_state.store = FeedbackStore(notion_client(CFG.notion_token), CFG.feedback_db)
store: FeedbackStore = st.session_state.store
profile: Profile = st.session_state.profile

st.sidebar.title("FitLokal")
page = st.sidebar.radio("Halaman", ["Rekomendasi", "Profil", "Katalog"])
st.sidebar.caption(
    f"Data: {'Notion' if FROM_NOTION else 'katalog contoh'} · "
    f"Rekomendasi: {'aturan + Claude opsional' if CFG.claude_enabled else 'aturan (gratis)'}"
)
for n in NOTES + ([store.warning] if store.warning else []):
    st.sidebar.warning(n)


def item_card(item, key: str):
    with st.container(border=True):
        st.markdown(f"**{item.brand} · {item.name}**  \n{item.category.title()}")
        st.caption(catalog.price_label(item))
        if not item.sizes:
            st.caption("Size belum dicatat, cek size chart di link.")
        else:
            st.caption("Size: " + ", ".join(item.sizes))
        st.link_button("Cek harga terbaru", item.link)
        vote = store.votes.get(item.id)
        c1, c2 = st.columns(2)
        if c1.button("👍 Suka", key=f"y{key}", type="primary" if vote == "suka" else "secondary"):
            store.vote(item, "suka")
            st.rerun()
        if c2.button("👎 Tidak", key=f"n{key}", type="primary" if vote == "tidak" else "secondary"):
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
    c = st.columns(3)
    profile.ukuran_atasan = c[0].text_input("Ukuran atasan", profile.ukuran_atasan)
    profile.ukuran_celana = c[1].text_input("Ukuran celana (angka)", profile.ukuran_celana)
    profile.ukuran_sepatu = c[2].text_input("Ukuran sepatu", profile.ukuran_sepatu)
    a = body_analysis(profile)
    c = st.columns(2)
    c[0].metric("BMI", a["bmi"])
    c[1].metric("Rasio perut/tinggi", a["whtr"])
    st.subheader("Aturan potongan untuk bentuk tubuh ini")
    for r in a["rules"]:
        st.markdown(f"- {r}")

elif page == "Katalog":
    st.header("Daftar produk")
    low, high = st.slider("Budget per item (Rp)", 0, 1_000_000, (150_000, 350_000), step=10_000)
    cat = st.multiselect("Kategori", CATEGORIES, default=list(CATEGORIES))
    shown = [i for i in catalog.filter_items(ITEMS, profile, low, high)
             if i.category in cat and store.votes.get(i.id) != "tidak"]
    st.caption(f"{len(shown)} item. Filter size mengikuti ukuran atasan {profile.ukuran_atasan} ke atas; "
               "item dengan harga/size belum dicatat tetap tampil.")
    cols = st.columns(3)
    for k, it in enumerate(shown):
        with cols[k % 3]:
            item_card(it, f"cat{k}")

else:
    st.header("Rekomendasi outfit")
    c = st.columns(3)
    occasion = c[0].selectbox("Occasion", list(OCCASIONS))
    style = c[1].selectbox("Gaya", list(STYLES))
    low, high = c[2].slider("Budget per item (Rp)", 0, 1_000_000, (150_000, 350_000), step=10_000)
    use_claude = False
    if CFG.claude_enabled:
        use_claude = st.checkbox("Sempurnakan dengan Claude (berbayar per token)", value=False)
    if st.button("Buat rekomendasi", type="primary"):
        pool = catalog.filter_items(ITEMS, profile, low, high)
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
        st.subheader(f"{o.title} ({'Claude' if o.source == 'claude' else 'aturan'})")
        cols = st.columns(len(o.items))
        for k, it in enumerate(o.items):
            with cols[k]:
                item_card(it, f"o{oi}_{k}")
        with st.expander("Kenapa outfit ini cocok untuk Anda?", expanded=True):
            for r in o.alasan:
                st.markdown(f"- {r}")
