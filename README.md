# Trade Data Ingestion Pipeline

A deterministic **Bronze -> Silver -> Gold** data engineering pipeline for trade & logistics datasets keyed by **HS6** commodity code, corridor, and transport modal — featuring **Pydantic v2 data contracts**, **quarantine isolation**, **composite-key deduplication**, and **SHA-256 lineage manifests**.

## Architecture

```text
Bronze CSV (raw upstream trade records)
  │
  ▼
1. Contract Validation & Normalization (pipeline/contracts.py)
   ├─ Valid rows -> normalized (lowercase corridor/modal, uppercase ISO-2, Decimal quantities)
   └─ Invalid rows -> isolated in quarantine.jsonl with line number & reason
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

## Key Features

- **Zero-Crash Quarantine:** Malformed rows never abort batch ingestion; they are routed to `quarantine.jsonl` with exact validation errors.
- **Exact `Decimal` Aggregations:** Avoids floating-point rounding drift in weight (`net_kg`) and value (`fob_usd`) totals.
- **Byte-Deterministic & Idempotent:** Re-running the same input yields byte-identical CSVs and identical SHA-256 hashes (see [ADR-0001](docs/adr/0001-medallion-quarantine-and-sha256-lineage.md)).
- **Cryptographic Lineage (`LINEAGE.json`):** Full traceability from raw Bronze file hash to Silver, Quarantine, and Gold artifacts.

## Quickstart

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt

python -m pipeline.cli --input data/sample_bronze.csv --output ./out
```

## Running Tests & Lint

```bash
ruff check .
pytest -v
```

## Author

**Hiago Pereira** — Applied AI & Solutions Engineer  
[LinkedIn](https://www.linkedin.com/in/hiago-pereira-dev) · [Website](https://thpsystems.com.br)
