"""Run the full extract -> transform -> quality -> load pipeline."""
from __future__ import annotations

import json
import logging
from datetime import datetime, timezone

import pandas as pd

from src.config import LOG_DIR, PROCESSED_DIR, RAW_DIR
from src.extract import extract_sources
from src.load import load_warehouse
from src.quality import enforce_stop_checks, run_data_quality
from src.transform import stage_sources


def main() -> None:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        filename=LOG_DIR / "pipeline.log",
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        force=True,
    )
    started = datetime.now(timezone.utc)
    logging.info("Pipeline started")

    manifest = extract_sources()
    food, wb_long, quarantine, profile = stage_sources()
    quality = run_data_quality(food, profile["macro"], profile["counts"])
    enforce_stop_checks(quality)
    failed_critical = [item["test"] for item in quality if item["status"] == "failed" and item["severity"] == "quarantine"]
    if failed_critical:
        raise RuntimeError(f"Clean staging data still failed quarantine checks: {failed_critical}")

    quarantine_df = pd.DataFrame(quarantine, columns=["source", "source_row", "reason", "payload"])
    quarantine_df.to_csv(PROCESSED_DIR / "quarantine.csv", index=False)
    (PROCESSED_DIR / "data_quality_tests.json").write_text(json.dumps(quality, indent=2), encoding="utf-8")
    (PROCESSED_DIR / "row_counts.json").write_text(json.dumps(profile["counts"], indent=2), encoding="utf-8")

    warehouse_counts = load_warehouse(food, wb_long, quarantine, quality)
    finished = datetime.now(timezone.utc)
    summary = {
        "started_at_utc": started.isoformat(),
        "finished_at_utc": finished.isoformat(),
        "duration_seconds": round((finished - started).total_seconds(), 2),
        "source_manifest": manifest,
        "row_counts": profile["counts"],
        "warehouse_counts": warehouse_counts,
        "quarantine_rows": len(quarantine),
        "quality_checks_passed": sum(item["status"] == "passed" for item in quality),
        "quality_checks_total": len(quality),
    }
    (PROCESSED_DIR / "run_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    logging.info("Pipeline completed: %s", json.dumps(summary))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()

