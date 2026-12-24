"""Bronze -> Silver -> Gold deterministic ingestion stages with quarantine isolation."""

from __future__ import annotations

import csv
import json
from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

from pydantic import ValidationError

from pipeline.contracts import TradeRecord
from pipeline.lineage import write_lineage_manifest


@dataclass(frozen=True)
class PipelineResult:
    total_rows: int
    silver_rows: int
    quarantined_rows: int
    duplicate_rows: int
    gold_groups: int
    silver_path: Path
    quarantine_path: Path
    gold_path: Path
    lineage_path: Path


def run_pipeline(bronze_csv: Path, output_dir: Path) -> PipelineResult:
    """Execute Bronze -> Silver (validate + quarantine + dedupe) -> Gold aggregation."""
    output_dir.mkdir(parents=True, exist_ok=True)
    silver_path = output_dir / "silver_trade.csv"
    quarantine_path = output_dir / "quarantine.jsonl"
    gold_path = output_dir / "gold_corridor_hs6.csv"

    seen_keys: set[tuple[str, str, str, str, str]] = set()
    valid_records: list[TradeRecord] = []
    quarantined: list[dict[str, object]] = []
    total_rows = 0
    duplicate_rows = 0

    with bronze_csv.open("r", encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        for line_no, raw_row in enumerate(reader, start=2):
            total_rows += 1
            try:
                rec = TradeRecord.model_validate(raw_row)
            except (ValidationError, ValueError) as exc:
                quarantined.append(
                    {
                        "line": line_no,
                        "reason": str(exc),
                        "raw": raw_row,
                    }
                )
                continue

            key = rec.composite_key()
            if key in seen_keys:
                duplicate_rows += 1
                continue
            seen_keys.add(key)
            valid_records.append(rec)

    # Sort Silver deterministically
    valid_records.sort(key=lambda r: r.composite_key())

    with silver_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow(
            ["year_month", "corridor", "modal", "hs6", "partner_iso2", "net_kg", "fob_usd"]
        )
        for rec in valid_records:
            writer.writerow(
                [
                    rec.year_month,
                    rec.corridor,
                    rec.modal,
                    rec.hs6,
                    rec.partner_iso2,
                    str(rec.net_kg),
                    str(rec.fob_usd),
                ]
            )

    with quarantine_path.open("w", encoding="utf-8") as fh:
        for item in quarantined:
            fh.write(json.dumps(item, sort_keys=True) + "\n")

    # Gold aggregation by (year_month, corridor, hs6)
    agg: dict[tuple[str, str, str], dict[str, Decimal | int]] = defaultdict(
        lambda: {"total_net_kg": Decimal("0"), "total_fob_usd": Decimal("0"), "shipment_count": 0}
    )
    for rec in valid_records:
        bucket = agg[(rec.year_month, rec.corridor, rec.hs6)]
        bucket["total_net_kg"] = Decimal(bucket["total_net_kg"]) + rec.net_kg
        bucket["total_fob_usd"] = Decimal(bucket["total_fob_usd"]) + rec.fob_usd
        bucket["shipment_count"] = int(bucket["shipment_count"]) + 1

    with gold_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow(
            ["year_month", "corridor", "hs6", "shipment_count", "total_net_kg", "total_fob_usd"]
        )
        for (ym, corridor, hs6), metrics in sorted(agg.items()):
            writer.writerow(
                [
                    ym,
                    corridor,
                    hs6,
                    metrics["shipment_count"],
                    str(metrics["total_net_kg"]),
                    str(metrics["total_fob_usd"]),
                ]
            )

    stats = {
        "total_rows": total_rows,
        "silver_rows": len(valid_records),
        "quarantined_rows": len(quarantined),
        "duplicate_rows": duplicate_rows,
        "gold_groups": len(agg),
    }
    lineage_path = write_lineage_manifest(
        output_dir=output_dir,
        bronze_path=bronze_csv,
        silver_path=silver_path,
        quarantine_path=quarantine_path,
        gold_path=gold_path,
        stats=stats,
    )

    return PipelineResult(
        total_rows=total_rows,
        silver_rows=len(valid_records),
        quarantined_rows=len(quarantined),
        duplicate_rows=duplicate_rows,
        gold_groups=len(agg),
        silver_path=silver_path,
        quarantine_path=quarantine_path,
        gold_path=gold_path,
        lineage_path=lineage_path,
    )
