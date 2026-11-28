# Operations Analyst — Data & Automation Portfolio

Kumpulan proyek praktis untuk mendemonstrasikan kemampuan dalam menangani alur data, alat web internal, skema basis data, laporan analitik, dan alur kerja bantuan AI untuk kebutuhan operasional logistik.

## Daftar Isi Proyek

Berikut adalah lima proyek utama yang dibangun dalam repositori ini, beserta fokus dan ruang lingkupnya:

| No. | Nama Proyek | Fokus Utama | Deskripsi Singkat |
|---|---|---|---|
| **1** | **ETL Pipeline** | Alur data | Menghubungkan data ekstraksi → transformasi → pemuatan → reconciliasi dengan validasi hasil. |
| **2** | **Data Entry Tool** | Alat web | Menerima input data operasional, memvalidasi, mencatat audit trail, dan menyimpannya. |
| **3** | **Database Schema** | Desain database | Mendefinisikan tabel, relasi, constraint, dan indeks yang menjamin kualitas data. |
| **4** | **Dashboard Report** | Analitik & visualisasi | Menyediakan laporan data, statistik, dan grafik dari hasil data platform. |
| **5** | **AI Workflow** | Bantuan AI | Mengklasifikasikan data operasional dengan alur validasi, serta memeriksa konsistensi hasil. |

### Detail Proyek

**01 — ETL Pipeline**
- Ekstraksi: membaca data sumber (CSV)
- Transformasi: pembersihan, normalisasi, validasi
- Load: menyimpan hasil ke penyimpanan permanen
- Reconciliasi: memastikan jumlah dan data konsisten dengan ekspektasi

**02 — Data Entry Tool**
- Form input web (Flask)
- Validasi input
- Audit trail aktivitas
- Penyimpanan data

**03 — Database Schema**
- DDL: tabel utama, primary key, foreign key, CHECK/NOT NULL
- Indeks dan constraint untuk integritas

**04 — Dashboard Report**
- Backend Flask + endpoint API
- Dashboard statistik + grafik
- Laporan visual

**05 — AI Workflow**
- Klasifikasi data (normal / priority / delayed / anomaly)
- Validator untuk memeriksa konsistensi hasil
- Pipeline lengkap dengan laporan

## Struktur Repositori

```
operations-analyst-portfolio/
├── README.md
├── pyproject.toml
├── .gitignore
├── .github/workflows/ci.yml
├── docs/
├── projects/
│   ├── 01-etl-pipeline/
│   ├── 02-data-entry-tool/
│   ├── 03-database-schema/
│   ├── 04-dashboard-report/
│   └── 05-ai-workflow/
└── templates/
```

## Cara Menjalankan

```bash
python -m venv .venv
source .venv/bin/activate      # Linux/Mac
.venv\Scripts\activate           # Windows
pip install -e ".[dev]"
pytest -q
```

## Catatan

- Semua data demo adalah **data sintetis** (logistik) untuk keperluan demonstrasi.
- Tidak ada secret/kredensial di dalam repositori.

## Kaitan dengan Peran (Ops Analyst)

Setiap proyek disusun agar dapat dihubungkan dengan tanggung jawab utama pada peran **Operations Analyst (Data & Automation)**, antara lain: membangun dan memelihara alur ETL, mengoperasikan alat input internal, menjamin integritas skema database, menyusun laporan dashboard, serta mengimplementasikan alur bantuan AI dengan validasi.