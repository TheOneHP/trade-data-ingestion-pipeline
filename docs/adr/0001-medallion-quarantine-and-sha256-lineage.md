# ADR-0001: Medallion Quarantine & SHA-256 Lineage Manifests

## Status
Accepted

## Context
Public trade and logistics datasets frequently arrive with schema drift, malformed HS6 commodity codes, duplicate rows, and silent encoding errors. Failing the entire ingestion batch on a single bad row blocks downstream analytics, while silently dropping bad rows destroys auditability.

## Decision
1. **Strict Pydantic v2 Contracts with Quarantine (`pipeline/contracts.py`):** Every Bronze row is validated against `TradeRecord` (HS6 regex, ISO-2 partner code, positive `Decimal` quantities). Invalid rows are isolated in `quarantine.jsonl` with line numbers and validation reasons.
2. **Composite-Key Deduplication & Deterministic Sorting (`pipeline/stages.py`):** Valid Silver rows are deduplicated by `(year_month, corridor, modal, hs6, partner_iso2)` and sorted deterministically before Gold aggregation.
3. **SHA-256 Lineage Manifest (`pipeline/lineage.py`):** Every run emits `LINEAGE.json` recording the Bronze input SHA-256, all output SHA-256 digests, and row-count stats.

## Consequences
- Re-running the pipeline on the same Bronze input produces byte-identical Gold outputs and identical SHA-256 digests.
- Bad upstream records never corrupt Gold aggregations and remain inspectable in quarantine.
