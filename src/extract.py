"""Download public sources and preserve their original responses unchanged."""
from __future__ import annotations

import json
import logging
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from src.config import RAW_DIR, START_YEAR, END_YEAR, WFP_URL, WORLD_BANK_BASE, WORLD_BANK_INDICATORS

USER_AGENT = "DSC620-Lebanon-Food-Prices/1.0 (student course project)"


def fetch_bytes(url: str, attempts: int = 3) -> bytes:
    """Fetch a URL with a clear User-Agent and retry transient failures."""
    request = Request(url, headers={"User-Agent": USER_AGENT, "Accept": "*/*"})
    last_error: Exception | None = None
    for attempt in range(attempts):
        try:
            with urlopen(request, timeout=60) as response:
                return response.read()
        except (HTTPError, URLError, TimeoutError) as exc:
            last_error = exc
            logging.warning("Request attempt %s/%s failed for %s: %s", attempt + 1, attempts, url, exc)
            if attempt + 1 < attempts:
                time.sleep(2 ** attempt)
    raise RuntimeError(f"Could not retrieve {url} after {attempts} attempts") from last_error


def extract_sources() -> dict:
    """Download the WFP CSV and two World Bank indicator responses."""
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    manifest = {"extracted_at_utc": datetime.now(timezone.utc).isoformat(), "sources": []}

    wfp_path = RAW_DIR / "wfp_food_prices_lbn.csv"
    wfp_bytes = fetch_bytes(WFP_URL)
    wfp_path.write_bytes(wfp_bytes)
    wfp_records = max(0, len(wfp_bytes.decode("utf-8-sig").splitlines()) - 1)
    manifest["sources"].append({
        "source": "WFP Lebanon food prices",
        "url": WFP_URL,
        "saved_as": str(wfp_path.relative_to(RAW_DIR.parent)),
        "format": "CSV",
        "records": wfp_records,
        "bytes": len(wfp_bytes),
    })
    logging.info("Downloaded %s WFP records", wfp_records)

    for indicator, metric_name in WORLD_BANK_INDICATORS.items():
        url = (
            WORLD_BANK_BASE.format(indicator=indicator)
            + f"?date={START_YEAR}:{END_YEAR}&format=json&per_page=20000"
        )
        response = fetch_bytes(url)
        data = json.loads(response.decode("utf-8"))
        wb_path = RAW_DIR / f"world_bank_{metric_name}.json"
        wb_path.write_bytes(response)
        records = data[1] if isinstance(data, list) and len(data) > 1 else []
        manifest["sources"].append({
            "source": f"World Bank indicator {indicator}",
            "url": url,
            "saved_as": str(wb_path.relative_to(RAW_DIR.parent)),
            "format": "JSON",
            "records": len(records),
            "bytes": len(response),
        })
        logging.info("Downloaded %s records for World Bank indicator %s", len(records), indicator)

    (RAW_DIR / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest

