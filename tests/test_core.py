from datetime import date

from fitlokal import catalog, notion_store as ns
from fitlokal.claude_rec import parse_outfits
from fitlokal.models import Item, Profile
from fitlokal.recommender import recommend

P = Profile()  # XL


def mk(id, cat, sizes=None, price=None, **kw):
    return Item(id=id, name=id, brand="B", category=cat, sizes=sizes or [], price=price,
                colors=kw.pop("colors", ["hitam"]), occasions=kw.pop("occasions", ["harian"]),
                styles=kw.pop("styles", ["casual"]), **kw)


def test_size_xl_and_up():
    assert catalog.size_ok(mk("a", "atasan", ["XL", "XXL"]), P)
    assert not catalog.size_ok(mk("b", "atasan", ["S", "M", "L"]), P)
    assert catalog.size_ok(mk("c", "atasan"), P)  # tidak diketahui -> lolos


def test_budget_and_unknown_price():
    assert catalog.budget_ok(mk("a", "atasan", price=200_000), 150_000, 350_000)
    assert not catalog.budget_ok(mk("a", "atasan", price=500_000), 150_000, 350_000)
    assert catalog.budget_ok(mk("a", "atasan"), 150_000, 350_000)


def test_price_label_staleness():
    it = mk("a", "atasan", price=199000, last_checked="2026-12-01")
    assert "Rp199.000" in catalog.price_label(it, date(2026, 12, 10))
    assert "mungkin berubah" in catalog.price_label(it, date(2027, 2, 1))
    assert "belum dicatat" in catalog.price_label(mk("x", "atasan"))


def test_seed_recommendation_for_every_occasion_and_style():
    from fitlokal.recommender import OCCASIONS, STYLES
    seed = catalog.load_seed()
    assert len(recommend(seed, P, "Harian / kerja", "Casual / streetwear")) >= 1
    for o in OCCASIONS:
        for s in STYLES:
            for out in recommend(seed, P, o, s):
                assert {i.category for i in out.items} >= {"atasan", "bawahan", "alas kaki"}
                assert out.alasan


def test_disliked_item_never_recommended():
    seed = catalog.load_seed()
    first = recommend(seed, P, "Harian / kerja", "Casual / streetwear")[0]
    bad = first.items[0].id
    for out in recommend(seed, P, "Harian / kerja", "Casual / streetwear", {bad: "tidak"}):
        assert bad not in [i.id for i in out.items]


def test_claude_output_rejects_unknown_ids_and_incomplete_outfits():
    cands = [mk("t", "atasan"), mk("b", "bawahan"), mk("s", "alas kaki")]
    good = '{"outfits":[{"item_ids":["t","b","s"],"alasan":["ok"]}]}'
    assert len(parse_outfits("teks " + good, cands, 3)) == 1
    assert parse_outfits('{"outfits":[{"item_ids":["t","b","hantu"],"alasan":[]}]}', cands, 3) == []
    assert parse_outfits('{"outfits":[{"item_ids":["t","b"],"alasan":[]}]}', cands, 3) == []
    assert parse_outfits("bukan json", cands, 3) == []


def test_notion_page_mapping():
    page = {"id": "abc", "properties": {
        "Nama": {"type": "title", "title": [{"plain_text": "Kaos"}]},
        "Brand": {"type": "rich_text", "rich_text": [{"plain_text": "Erigo"}]},
        "Kategori": {"type": "select", "select": {"name": "Atasan"}},
        "Gaya": {"type": "multi_select", "multi_select": [{"name": "Casual"}]},
        "Harga": {"type": "number", "number": 189000},
        "Size": {"type": "multi_select", "multi_select": [{"name": "XL"}]},
        "Link": {"type": "url", "url": "https://x.id/p"},
        "Terakhir dicek": {"type": "date", "date": {"start": "2026-12-10"}},
    }}
    it = ns.page_to_item(page)
    assert (it.id, it.category, it.price, it.sizes, it.styles) == ("abc", "atasan", 189000, ["XL"], ["casual"])
    assert it.link == "https://x.id/p"
    assert ns.page_to_item({"id": "z", "properties": {}}) is None


def test_setup_notion_creates_schema_and_seed_rows():
    import sys, importlib.util
    from pathlib import Path
    spec = importlib.util.spec_from_file_location("setup_notion", Path(__file__).parent.parent / "scripts" / "setup_notion.py")
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)

    class Fake:
        def __init__(self): self.dbs, self.pages = [], []
        def create_database(self, parent, title, props):
            self.dbs.append((title, props)); return {"id": f"db{len(self.dbs)}"}
        def create_page(self, db, props): self.pages.append((db, props))

    f = Fake()
    out = mod.setup(f, "parent")
    assert set(out) == {"NOTION_PROFILE_DB", "NOTION_CATALOG_DB", "NOTION_FEEDBACK_DB"}
    assert len(f.dbs) == 3 and all(any("title" in v for v in p.values()) for _, p in f.dbs)
    n_seed = len(catalog.load_seed())
    assert len([p for p in f.pages if p[0] == out["NOTION_CATALOG_DB"]]) == n_seed
    assert all("Harga" not in p for _, p in f.pages)  # tidak mengarang harga
    # properti yang ditulis harus ada di skema
    cat_schema = dict(f.dbs)["FitLokal Katalog"]
    for db, props in f.pages:
        if db == out["NOTION_CATALOG_DB"]:
            assert set(props) <= set(cat_schema)


def test_primary_style_beats_companion_style():
    from fitlokal.recommender import recommend
    out = recommend(catalog.load_seed(), P, "Acara formal", "Koko modern", n=1)[0]
    assert any("koko" in i.styles for i in out.items)


def test_brand_catalog_loads_and_missing_slots_reported():
    from fitlokal.recommender import missing_slots
    b = catalog.load_brand_catalog()
    assert b and all(i.price and i.url.startswith("http") and i.last_checked for i in b)
    assert missing_slots([i for i in b if i.category == "atasan"]) == ["bawahan", "alas kaki"]
    assert not any("women" in i.name.lower() for i in b)


def test_save_feedback_adapts_to_missing_columns():
    class Fake:
        def __init__(self, props): self.props, self.written = props, None
        def get_database(self, db): return {"properties": self.props}
        def create_page(self, db, props): self.written = props

    it = Item(id="abc", name="Kaos")
    full = Fake({"Item ID": {"type": "title"}, "Nama item": {"type": "rich_text"},
                 "Nilai": {"type": "select"}, "Tanggal": {"type": "date"}})
    ns.save_feedback(full, "db", it, "suka")
    assert set(full.written) == {"Item ID", "Nama item", "Nilai", "Tanggal"}
    minimal = Fake({"Name": {"type": "title"}, "Nilai": {"type": "rich_text"}, "Nama item": {"type": "title"}})
    ns.save_feedback(minimal, "db", it, "tidak")  # tidak ada 'Item ID'/'Tanggal'; 'Nama item' salah tipe
    assert set(minimal.written) == {"Name", "Nilai"}


def test_load_feedback_uses_any_title_column():
    class Fake:
        def query_all(self, db):
            mk = lambda t, n, c: {"created_time": c, "properties": {
                "Name": {"type": "title", "title": [{"plain_text": t}]},
                "Nilai": {"type": "select", "select": {"name": n}}}}
            return [mk("x", "tidak", "2"), mk("x", "suka", "3"), mk("y", "tidak", "1")]
    assert ns.load_feedback(Fake(), "db") == {"x": "suka", "y": "tidak"}


def test_badges_only_claim_what_data_supports():
    from fitlokal import ui
    xl = Item(id="a", name="n", sizes=["M", "XL"], last_checked="2026-12-01")
    assert ui.badges(xl, "XL", date(2026, 12, 10)) == [("Size XL tersedia", "ok")]
    big = Item(id="b", name="n", sizes=["XXL"])
    assert ui.badges(big, "XL") == [("Size: XXL", "info")]
    assert ui.badges(Item(id="c", name="n"), "XL") == [("Size: cek di link", "info")]
    assert ("Harga dicek 40 hari lalu", "warn") in ui.badges(Item(id="d", name="n", last_checked="2026-11-01"), "XL", date(2026, 12, 11))
    assert "&lt;b&gt;" in ui.card_html(Item(id="e", name="<b>x", brand="B"), "XL")  # HTML di-escape


def test_badge_understands_combined_sizes():
    from fitlokal import ui
    assert ui.badges(Item(id="x", name="n", sizes=["M/L", "L/XL"]), "XL") == [("Size XL tersedia", "ok")]


def test_public_mode_owner_check_and_session_only_votes(tmp_path):
    from fitlokal.config import load_config
    from fitlokal.feedback import FeedbackStore
    assert load_config({}, {}).is_owner(None)  # bukan mode publik -> pemilik
    pub = load_config({"PUBLIC_MODE": "true", "OWNER_KEY": "rahasia"}, {})
    assert pub.public_mode and not pub.is_owner(None) and not pub.is_owner("salah") and pub.is_owner("rahasia")
    assert not load_config({"PUBLIC_MODE": "true"}, {}).is_owner("")  # tanpa OWNER_KEY tidak ada pemilik

    class Boom:  # klien Notion yang tidak boleh dipanggil untuk menulis
        def query_all(self, db): return []
        def get_database(self, db): raise AssertionError("tidak boleh menulis")
        def create_page(self, *a): raise AssertionError("tidak boleh menulis")

    path = tmp_path / "fb.json"
    st = FeedbackStore(Boom(), "db", path, session_only=True)
    st.vote(Item(id="a", name="n"), "tidak")
    assert st.votes == {"a": "tidak"} and not path.exists()


def test_size_precision_for_jumbo_user():
    big = Profile(ukuran_atasan="XXXL")  # ditulis XXXL = 3XL
    only_xl = mk("a", "atasan", ["S", "M", "L", "XL"])
    has_3xl = mk("b", "atasan", ["XL", "XXXL"])
    to_5xl = mk("c", "atasan", ["4XL", "5XL"])
    unknown = mk("d", "atasan")
    st = lambda i, **k: catalog.size_status(i, big, **k)
    assert st(only_xl) == "no" and st(has_3xl) == "ok" and st(unknown) == "unknown"
    assert st(to_5xl) == "ok" and st(to_5xl, exact=True) == "no"  # tepat: 3XL harus tercantum
    assert st(has_3xl, exact=True) == "ok"
    pool = [only_xl, has_3xl, to_5xl, unknown]
    ids = lambda **k: [i.id for i in catalog.filter_items(pool, big, 0, 10**9, **k)]
    assert ids() == ["b", "c", "d"]
    assert ids(strict=True) == ["b", "c"]  # produk tanpa data ukuran dibuang
    assert ids(exact=True, strict=True) == ["b"]


def test_size_aliases_combined_and_numeric():
    assert catalog.norm_size(" xxxl ") == "3XL" and catalog.norm_size("2xl") == "XXL" and catalog.norm_size("l/xl") == "L/XL"
    p = Profile(ukuran_atasan="XL")
    assert catalog.size_status(mk("e", "atasan", ["M/L", "L/XL"]), p, exact=True) == "ok"  # 'L/XL' memuat XL
    pants = Profile(ukuran_celana="38")
    assert catalog.size_status(mk("f", "bawahan", ["30", "32", "34"]), pants) == "no"
    assert catalog.size_status(mk("g", "bawahan", ["34", "40"]), pants) == "ok"
    assert catalog.size_status(mk("h", "bawahan", ["34", "40"]), pants, exact=True) == "no"
    shoes = Profile(ukuran_sepatu="44")
    assert catalog.size_status(mk("i", "alas kaki", ["42", "44"]), shoes) == "ok"
    assert catalog.size_status(mk("j", "alas kaki"), shoes) == "unknown"
    letter_pants = Profile(ukuran_atasan="XXL")
    assert catalog.size_status(mk("k", "bawahan", ["S", "XXL", "3XL"]), letter_pants) == "ok"


def test_plus_size_brand_data_integrity():
    brands = catalog.load_plus_brands()
    assert len(brands) >= 5
    for b in brands:
        assert b["nama"] and b["kanal"]
        assert b["url"] == "" or b["url"].startswith("https://")
        for k in ("ukuran_min", "ukuran_max"):
            assert b[k] == "" or catalog._letter_rank(b[k]) is not None, (b["nama"], k)
    by = {b["nama"]: b for b in brands}
    assert catalog.plus_brand_covers(by["BIG JORDAN"], "XXXL") is True
    assert catalog.plus_brand_covers(by["Big Apparel House (BAH)"], "6XL") is False
    assert catalog.plus_brand_covers(by["XLUNO by Laskala"], "3XL") is None
