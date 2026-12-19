from pathlib import Path

from streamlit.testing.v1 import AppTest


def test_app_runs_and_recommends(monkeypatch, tmp_path):
    for k in ("NOTION_TOKEN", "ANTHROPIC_API_KEY"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setattr("fitlokal.feedback.LOCAL_PATH", tmp_path / "fb.json")
    monkeypatch.setattr("fitlokal.catalog.BRAND_PATH", tmp_path / "tidak-ada.json")  # uji dengan katalog contoh
    at = AppTest.from_file(str(Path(__file__).parent.parent / "app.py"), default_timeout=30).run()
    assert not at.exception
    at.button[0].click().run()  # "Buat rekomendasi"
    assert not at.exception
    assert any("Outfit 1" in s.value for s in at.subheader)
    assert at.expander  # penjelasan kenapa cocok
    for page in ("Profil", "Katalog", "Brand plus-size"):
        at.sidebar.radio[0].set_value(page).run()
        assert not at.exception
