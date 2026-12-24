# Trade Data Ingestion Pipeline

[![CI](https://github.com/TheOneHP/trade-data-ingestion-pipeline/actions/workflows/ci.yml/badge.svg)](https://github.com/TheOneHP/trade-data-ingestion-pipeline/actions/workflows/ci.yml)

A deterministic **Bronze -> Silver -> Gold** data engineering pipeline for trade & logistics datasets keyed by **HS6** commodity code, corridor, and transport modal — featuring **Pydantic v2 data contracts**, **quarantine isolation**, **composite-key deduplication**, and **SHA-256 lineage manifests**.

## Architecture

```text
Bronze CSV (raw upstream trade records)
  │
  ▼
1. Contract Validation & Normalization (pipeline/contracts.py)
   ├─ Valid rows -> normalized (lowercase corridor/modal, uppercase ISO-2, Decimal quantities)
   └─ Invalid rows -> isolated in quarantine.jsonl with line number & validation reason
  │
  ▼
2. Silver Deduplication (pipeline/stages.py)
   └─ Composite key (year_month, corridor, modal, hs6, partner_iso2) + deterministic sort
  │
  ▼
3. Gold Aggregation & Lineage (pipeline/stages.py & pipeline/lineage.py)
   ├─ gold_corridor_hs6.csv (aggregated by year_month, corridor, hs6)
   └─ LINEAGE.json (SHA-256 digests linking Bronze input to all outputs)
```

## Run in 1 Command

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt && .venv/bin/python -m pipeline.cli --input data/sample_bronze.csv --output ./out
```

## Trade-offs & Design Decisions

- **Row-level quarantine (`quarantine.jsonl`) vs. fail-fast batch abort:** Public trade feeds frequently contain malformed HS6 codes or negative quantities; isolating bad rows preserves pipeline availability while keeping every rejected record auditable (see [ADR-0001](docs/adr/0001-medallion-quarantine-and-sha256-lineage.md)).
- **Pure Python + Pydantic v2 vs. Spark/Polars:** Prioritizes strict per-row schema validation, zero-infra reproducibility, and exact `Decimal` sums; multi-GB partitions can swap the Bronze->Silver reader for DuckDB or Polars while keeping the same contract rules.
- **Deterministic CSV/JSONL outputs vs. Parquet:** Guarantees byte-identical outputs across runs so `LINEAGE.json` SHA-256 digests are reproducibly verifiable in CI.

## Test Status

- **CI:** Passing on `main` (`ruff check .` + `pytest -v` — **2/2 tests passing**, verifying quarantine isolation, composite deduplication, Gold `Decimal` totals, SHA-256 lineage, and CLI execution).
- Run locally:

```bash
.venv/bin/ruff check . && .venv/bin/pytest -v
```

## Author

**Hiago Pereira** — Applied AI & Solutions Engineer  
[LinkedIn](https://www.linkedin.com/in/hiago-pereira-dev) · [Website](https://thpsystems.com.br)
