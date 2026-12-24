"""SHA-256 lineage manifest generation for Medallion pipeline runs."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path


def sha256_file(path: Path) -> str:
    """Compute SHA-256 hex digest of a file."""
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def write_lineage_manifest(
    *,
    output_dir: Path,
    bronze_path: Path,
    silver_path: Path,
    quarantine_path: Path,
    gold_path: Path,
    stats: dict[str, int],
) -> Path:
    """Write LINEAGE.json linking the Bronze source hash to all derived outputs."""
    manifest = {
        "bronze": {
            "path": bronze_path.name,
            "sha256": sha256_file(bronze_path),
        },
        "outputs": {
            "silver": {"path": silver_path.name, "sha256": sha256_file(silver_path)},
            "quarantine": {"path": quarantine_path.name, "sha256": sha256_file(quarantine_path)},
            "gold": {"path": gold_path.name, "sha256": sha256_file(gold_path)},
        },
        "stats": stats,
    }
    manifest_path = output_dir / "LINEAGE.json"
    manifest_path.write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return manifest_path
