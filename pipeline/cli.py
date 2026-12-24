"""CLI entrypoint for the Bronze-Silver-Gold trade ingestion pipeline."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from pipeline.stages import run_pipeline


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Run deterministic Bronze -> Silver -> Gold trade data ingestion."
    )
    parser.add_argument("--input", required=True, type=Path, help="Path to Bronze CSV file")
    parser.add_argument("--output", required=True, type=Path, help="Output directory")
    args = parser.parse_args(argv)

    res = run_pipeline(args.input, args.output)
    print(
        json.dumps(
            {
                "total_rows": res.total_rows,
                "silver_rows": res.silver_rows,
                "quarantined_rows": res.quarantined_rows,
                "duplicate_rows": res.duplicate_rows,
                "gold_groups": res.gold_groups,
                "lineage_manifest": str(res.lineage_path),
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
