# Decision Record: Struktur Repo Portfolio

- **Status:** Accepted
- **Date:** 2026-01-01

## Context
Membangun portfolio GitHub untuk membuktikan kemampuan Operations Analyst (Data & Automation).

## Decision
Struktur repo terdiri dari:

```
README.md                  # overview + mapping requirement
docs/                      # SOP, requirement, ad hoc report, ADR
projects/                  # 5 proyek end-to-end (ETL, web tool, schema, dashboard, AI)
templates/                 # template reusable
.github/workflows/ci.yml   # automated testing
```

## Rationale
- Setiap requirement lowongan dipetakan ke satu proyek konkret.
- Kode berjalan + tests membuktikan klaim.
- Template menunjukkan reusability (extend live tools).

## Consequences
- Repo menjadi showcase kerja nyata, bukan sekadar daftar skill.
