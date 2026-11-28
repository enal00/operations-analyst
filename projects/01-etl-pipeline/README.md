# 01 — ETL Pipeline (Shipment Reconciliation)

Pipeline ETL deterministik yang mengubah CSV pengiriman mentah menjadi tabel bersih di SQLite, lalu **merekonsiliasi** output terhadap sumber data.

## Tujuan (mapping ke lowongan)
- Build & maintain data transformation (ETL) flows → `src/pipeline.py`
- Output deterministik & verifiable → hasil diurutkan + idempotent (re-run = hasil sama)
- Reconciled against source data → `reconcile()` membandingkan row count, total berat, checksum

## Alur

```
data/raw/shipments.csv  ──extract──►  validate  ──transform──►  data/warehouse.db  ──►  reconciliation report
```

### Transformasi
1. Parse tanggal; buang baris dengan `shipment_id` kosong.
2. Validasi `weight_kg > 0`; baris invalid dipisah ke `rejects`.
3. Deduplikasi `shipment_id` (ambil yang paling baru berdasarkan `updated_at`).
4. Hitung `delay_days = delivered_date - promised_date` dan `is_late`.

### Reconciliation
- `source_rows` vs `target_rows` harus sama (setelah dedupe & rejects).
- `source_weight` (valid) vs `target_weight` harus sama (toleransi 0.01).
- `checksum` = SHA-256 dari baris terurut → dibandingkan sumber vs target.

## Jalankan

```bash
cd projects/01-etl-pipeline
python -m src.pipeline            # create warehouse + report
pytest -q                         # tests
```

Output: `data/warehouse.db` (tabel `shipments_clean`, `rejects`) dan `data/reconciliation.json`.

## Input & Output
- **Input**: `data/raw/shipments.csv` (kolom: shipment_id, order_date, destination_city, weight_kg, carrier, status, promised_date, delivered_date, updated_at)
- **Output**: `shipments_clean` (bersih), `rejects` (invalid), `reconciliation.json` (bukti rekonsiliasi)

## Deploy
Cron harian: `python -m src.pipeline` setelah file CSV dari vendor masuk ke `data/raw/`.
