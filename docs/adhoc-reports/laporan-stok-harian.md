# Ad Hoc Report — Shipment Delay Summary

**Tanggal:** 2026-01-15
**Requested by:** Tim Logistics
**Analyst:** Muhammad Zainal Salim

## Pertanyaan Bisnis
Berapa persentase pengiriman yang terlambat (is_late=1) per carrier pada periode Januari 2026?

## Metodologi
Query dari `shipments_clean`:
```sql
SELECT carrier, COUNT(*) AS total,
       SUM(is_late) AS late,
       ROUND(100.0 * SUM(is_late) / COUNT(*), 1) AS pct_late
FROM shipments_clean
GROUP BY carrier
ORDER BY pct_late DESC;
```

## Temuan
- Anteraja: 0% late (semua in_transit, belum delivered)
- JNE: 50% late (SHP-0006 telat 4 hari)
- Sicepat: 0% late

## Rekomendasi
1. Investigasi JNE untuk pengiriman Bekasi.
2. Tambahkan alert otomatis jika delay_days > 3.

## Lampiran
Data tersedia di `projects/01-etl-pipeline/data/warehouse.db`.
