# SOP — Daily ETL Run

**Purpose:** Menjalankan dan memverifikasi pipeline ETL harian untuk data pengiriman logistik.

**Owner:** Operations Analyst (Data & Automation)
**Frequency:** Harian, setelah file CSV dari vendor masuk ke `data/raw/`

## Langkah-langkah

1. **Terima file CSV** dari vendor/operasional → simpan ke `projects/01-etl-pipeline/data/raw/shipments.csv`.
2. **Jalankan pipeline**:
   ```bash
   cd projects/01-etl-pipeline
   python -m src.pipeline
   ```
3. **Periksa laporan rekonsiliasi** (`data/reconciliation.json`):
   - `ok: true` → lanjut.
   - `ok: false` → jangan deploy; cek `rejects` dan laporkan ke tim.
4. **Verifikasi** jumlah baris clean + total berat cocok dengan sumber.
5. **Catat** hasil di log operasional harian.

## Rollback
Jika rekonsiliasi gagal, data lama tetap di `warehouse.db` (load idempotent: DELETE + INSERT). Rerun setelah file diperbaiki.

## Eskalasi
Hubungi Business Analyst jika vendor mengirim format berbeda.
