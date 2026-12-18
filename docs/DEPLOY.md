# Panduan deploy gratis ke Streamlit Community Cloud

Hanya butuh browser. Tanpa menjalankan skrip.

1. Buka **share.streamlit.io** lalu **Continue with GitHub** (login dengan akun GitHub pemilik repositori ini). Izinkan akses bila diminta, termasuk ke repositori privat.
2. Klik **Create app** > **Deploy a public app from GitHub** (atau "Yup, I have an app").
3. Isi form:
   - **Repository**: `arijalhadiyan22/FinalProjactMBCLArijal`
   - **Branch**: `claude/zen-feynman-l7cc0f` (atau `main` setelah kode digabung)
   - **Main file path**: `app.py`
4. Klik **Advanced settings** > kolom **Secrets**. Kosongkan dulu untuk mencoba tanpa Notion. Nanti tempel isi seperti `.streamlit/secrets.toml.example`.
5. Klik **Deploy**. Tunggu 2-5 menit. Anda mendapat link `https://....streamlit.app`.

Mengubah Secrets kemudian: buka app > **Manage app** > **Settings** > **Secrets** > Save. App restart sendiri.

Catatan: app gratis bisa "tidur" bila lama tidak dibuka; klik tombol "Wake up" saja.
