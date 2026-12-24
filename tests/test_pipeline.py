"""Tests for Bronze-Silver-Gold pipeline, quarantine, deduplication, and SHA-256 lineage."""

from __future__ import annotations

import csv
import json
from pathlib import Path

from pipeline.cli import main as cli_main
from pipeline.lineage import sha256_file
from pipeline.stages import run_pipeline


def test_medallion_pipeline_quarantine_dedup_and_lineage(tmp_path: Path) -> None:
    sample_csv = Path(__file__).resolve().parent.parent / "data" / "sample_bronze.csv"
    out_dir = tmp_path / "run_1"

    res = run_pipeline(sample_csv, out_dir)
    assert res.total_rows == 6
    assert res.silver_rows == 3
    assert res.duplicate_rows == 1
    assert res.quarantined_rows == 2
    assert res.gold_groups == 2

    # Verify quarantine contents
    quarantine_lines = res.quarantine_path.read_text(encoding="utf-8").strip().splitlines()
    assert len(quarantine_lines) == 2

    # Verify Gold aggregation
    with res.gold_path.open("r", encoding="utf-8") as fh:
        gold_rows = list(csv.DictReader(fh))
    assert len(gold_rows) == 2
    assert gold_rows[0]["corridor"] == "north-corridor"
    assert gold_rows[0]["shipment_count"] == "2"
    assert gold_rows[0]["total_net_kg"] == "75000.00"
    assert gold_rows[0]["total_fob_usd"] == "32250.75"

    # Verify LINEAGE.json hashes match actual files
    lineage = json.loads(res.lineage_path.read_text(encoding="utf-8"))
    assert lineage["bronze"]["sha256"] == sha256_file(sample_csv)
    assert lineage["outputs"]["gold"]["sha256"] == sha256_file(res.gold_path)

    # Verify deterministic reproducibility across runs
    out_dir_2 = tmp_path / "run_2"
    res_2 = run_pipeline(sample_csv, out_dir_2)
    assert sha256_file(res.gold_path) == sha256_file(res_2.gold_path)


def test_cli_entrypoint(tmp_path: Path) -> None:
    sample_csv = Path(__file__).resolve().parent.parent / "data" / "sample_bronze.csv"
    out_dir = tmp_path / "cli_out"
    code = cli_main(["--input", str(sample_csv), "--output", str(out_dir)])
    assert code == 0
    assert (out_dir / "LINEAGE.json").exists()
