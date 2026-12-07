"""Profile, stage, validate, and join the source data."""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from src.config import (
    COMMODITIES, COUNTRY_NAME, END_YEAR, PROCESSED_DIR, RAW_DIR,
    START_YEAR, WORLD_BANK_INDICATORS,
)

FACT_KEY = ["date", "market_id", "commodity_id", "unit", "pricetype"]


def join_food_to_annual_indicators(food: pd.DataFrame, macro: pd.DataFrame) -> pd.DataFrame:
    """Join each food observation to no more than one annual macro row."""
    return food.merge(macro, on="year", how="left", validate="many_to_one")


def monthly_price_summary(food: pd.DataFrame) -> pd.DataFrame:
    """Return median market prices for each month and commodity."""
    frame = food.copy()
    frame["date"] = pd.to_datetime(frame["date"])
    frame["month"] = frame["date"].dt.to_period("M").dt.to_timestamp()
    return (
        frame.groupby(["month", "commodity", "unit"], as_index=False)
        .agg(price_lbp_median=("price_lbp", "median"), price_usd_median=("price_usd", "median"),
             markets_reporting=("market_id", "nunique"))
        .sort_values(["month", "commodity"])
        .reset_index(drop=True)
    )


def market_price_change(food: pd.DataFrame, start_year: int, end_year: int, price_column: str = "price_lbp") -> pd.DataFrame:
    """Compare each market's annual median price across two years."""
    frame = food.copy()
    frame["year"] = pd.to_numeric(frame["year"], errors="coerce")
    frame = frame[frame["year"].isin([start_year, end_year])]
    annual = frame.groupby(["market", "commodity", "year"], as_index=False)[price_column].median()
    wide = annual.pivot(index=["market", "commodity"], columns="year", values=price_column).reset_index()
    if start_year not in wide.columns or end_year not in wide.columns:
        return pd.DataFrame(columns=["market", "commodity", "start_price", "end_price", "change_pct"])
    wide = wide.dropna(subset=[start_year, end_year]).copy()
    wide["change_pct"] = (wide[end_year] / wide[start_year] - 1) * 100
    return wide.rename(columns={start_year: "start_price", end_year: "end_price"})[
        ["market", "commodity", "start_price", "end_price", "change_pct"]
    ].sort_values("change_pct", ascending=False).reset_index(drop=True)


def _read_world_bank(path: Path, indicator: str, metric: str) -> pd.DataFrame:
    document = json.loads(path.read_text(encoding="utf-8"))
    records = document[1] if isinstance(document, list) and len(document) > 1 else []
    output = []
    for row in records:
        country = row.get("country", {})
        year = row.get("date")
        if country.get("value") != COUNTRY_NAME or not year:
            continue
        output.append({
            "country": country.get("value"),
            "year": int(year),
            "indicator_code": indicator,
            "indicator_name": row.get("indicator", {}).get("value", indicator),
            "metric": metric,
            "value": row.get("value"),
        })
    frame = pd.DataFrame(output, columns=[
        "country", "year", "indicator_code", "indicator_name", "metric", "value"
    ])
    if not frame.empty:
        frame["value"] = pd.to_numeric(frame["value"], errors="coerce")
    return frame


def stage_sources() -> tuple[pd.DataFrame, pd.DataFrame, list[dict], dict]:
    """Create one staging table per source and quarantine invalid in-scope rows."""
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    wfp_path = RAW_DIR / "wfp_food_prices_lbn.csv"
    raw = pd.read_csv(wfp_path, dtype={"market_id": "string", "commodity_id": "string"})
    raw_count = len(raw)
    required = {
        "date", "market", "market_id", "admin1", "admin2", "latitude", "longitude",
        "category", "commodity", "commodity_id", "unit", "pricetype", "currency", "price", "usdprice",
    }
    missing = required - set(raw.columns)
    if missing:
        raise ValueError(f"WFP source is missing required columns: {sorted(missing)}")

    in_scope = raw[raw["commodity"].isin(COMMODITIES)].copy()
    in_scope["date"] = pd.to_datetime(in_scope["date"], errors="coerce")
    valid_date_range = in_scope["date"].dt.year.between(START_YEAR, END_YEAR)
    in_scope = in_scope[valid_date_range | in_scope["date"].isna()].copy()
    in_scope["price"] = pd.to_numeric(in_scope["price"], errors="coerce")
    in_scope["usdprice"] = pd.to_numeric(in_scope["usdprice"], errors="coerce")
    for col in ["latitude", "longitude"]:
        in_scope[col] = pd.to_numeric(in_scope[col], errors="coerce")
    in_scope["year"] = in_scope["date"].dt.year

    quarantine: list[dict] = []
    valid_mask = in_scope["date"].notna()
    for idx in in_scope.index[~valid_mask]:
        quarantine.append({"source": "WFP", "source_row": int(idx) + 2, "reason": "invalid_date", "payload": raw.loc[idx].to_json()})
    checks = [
        (in_scope["price"].notna() & (in_scope["price"] > 0), "price_missing_or_nonpositive"),
        (in_scope["usdprice"].notna() & (in_scope["usdprice"] > 0), "usdprice_missing_or_nonpositive"),
        (in_scope["currency"].eq("LBP"), "unexpected_currency"),
        (in_scope["market"].notna() & in_scope["market"].astype(str).str.strip().ne(""), "missing_market"),
        (in_scope["unit"].eq(in_scope["commodity"].map(COMMODITIES)), "unexpected_unit"),
    ]
    for mask, reason in checks:
        bad = in_scope.index[~mask & in_scope["date"].notna()]
        for idx in bad:
            quarantine.append({"source": "WFP", "source_row": int(idx) + 2, "reason": reason, "payload": raw.loc[idx].to_json()})
        valid_mask &= mask

    staged = in_scope.loc[valid_mask].copy()
    # One row represents the WFP market/food/date/unit/price-type observation.
    duplicates = staged.duplicated(FACT_KEY, keep="first")
    for idx in staged.index[duplicates]:
        quarantine.append({"source": "WFP", "source_row": int(idx) + 2, "reason": "duplicate_fact_key", "payload": raw.loc[idx].to_json()})
    staged = staged.loc[~duplicates].copy()
    staged["date"] = staged["date"].dt.strftime("%Y-%m-%d")
    staged = staged.rename(columns={
        "admin1": "governorate", "admin2": "district", "price": "price_lbp",
        "usdprice": "price_usd", "pricetype": "price_type",
    })
    stg_wfp = staged[[
        "date", "year", "market", "market_id", "governorate", "district", "latitude", "longitude",
        "commodity", "commodity_id", "category", "unit", "price_type", "currency", "price_lbp", "price_usd",
    ]].copy()
    stg_wfp.to_csv(PROCESSED_DIR / "stg_wfp_food_prices.csv", index=False)

    wb_parts = []
    for indicator, metric in WORLD_BANK_INDICATORS.items():
        wb_parts.append(_read_world_bank(RAW_DIR / f"world_bank_{metric}.json", indicator, metric))
    stg_wb_long = pd.concat(wb_parts, ignore_index=True)
    stg_wb_long = stg_wb_long[stg_wb_long["year"].between(START_YEAR, END_YEAR)].copy()
    stg_wb_long = stg_wb_long.dropna(subset=["value"])
    stg_wb_long.to_csv(PROCESSED_DIR / "stg_world_bank_indicators.csv", index=False)
    macro = stg_wb_long.pivot_table(index="year", columns="metric", values="value", aggfunc="first").reset_index()
    for metric in WORLD_BANK_INDICATORS.values():
        if metric not in macro.columns:
            macro[metric] = pd.NA

    before_join = len(stg_wfp)
    joined = join_food_to_annual_indicators(stg_wfp, macro)
    after_join = len(joined)
    if before_join != after_join:
        raise AssertionError(f"Join changed WFP row count: before={before_join}, after={after_join}")
    joined.to_csv(PROCESSED_DIR / "analysis_joined.csv", index=False)

    if quarantine:
        grouped_issues = {}
        for issue in quarantine:
            key = (issue["source"], issue["source_row"])
            grouped_issues.setdefault(key, {**issue, "reasons": []})["reasons"].append(issue["reason"])
        quarantine = [
            {**item, "reason": ";".join(sorted(set(item["reasons"])))}
            for item in grouped_issues.values()
        ]

    counts = {
        "wfp_extracted": raw_count,
        "wfp_staple_rows_2019_2024_before_checks": len(in_scope),
        "food_price_rows_loaded": len(stg_wfp),
        "quarantine_rows": len(quarantine),
        "world_bank_lebanon_indicator_rows_loaded": len(stg_wb_long),
        "join_rows_before": before_join,
        "join_rows_after": after_join,
        "join_preserved_rows": before_join == after_join,
    }
    return stg_wfp, stg_wb_long, quarantine, {"macro": macro, "counts": counts, "wfp_columns": list(raw.columns)}

