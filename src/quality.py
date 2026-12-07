"""Repeatable data checks that run on every pipeline execution."""
from __future__ import annotations

from src.config import COMMODITIES


def run_data_quality(food, macro, counts: dict) -> list[dict]:
    key_columns = ["date", "market_id", "commodity_id", "unit", "price_type"]
    checks = [
        ("required_food_keys", food[key_columns].notna().all(axis=1).all(), "stop", "Date, market, commodity, unit, and price type are present."),
        ("positive_lbp_prices", (food["price_lbp"] > 0).all(), "quarantine", "Every loaded LBP price is positive."),
        ("positive_reported_usd_prices", (food["price_usd"] > 0).all(), "quarantine", "Every loaded reported USD price is positive."),
        ("accepted_currency", food["currency"].eq("LBP").all(), "quarantine", "All WFP source prices use LBP."),
        ("accepted_commodities", food["commodity"].isin(COMMODITIES).all(), "quarantine", "All loaded foods are in the selected staple list."),
        ("accepted_units", food["unit"].eq(food["commodity"].map(COMMODITIES)).all(), "quarantine", "Each selected commodity uses its expected source unit."),
        ("unique_fact_grain", not food.duplicated(key_columns).any(), "quarantine", "One observation exists per date, market, commodity, unit, and price type."),
        ("join_preserves_food_rows", counts["join_rows_before"] == counts["join_rows_after"], "stop", "The many-to-one annual indicator join did not add or remove food rows."),
        ("world_bank_indicators_present", not macro.empty, "warn", "At least one Lebanon World Bank observation was retrieved."),
    ]
    return [
        {"test": name, "status": "passed" if bool(ok) else "failed", "severity": severity, "details": detail}
        for name, ok, severity, detail in checks
    ]


def enforce_stop_checks(results: list[dict]) -> None:
    failed = [item["test"] for item in results if item["status"] == "failed" and item["severity"] == "stop"]
    if failed:
        raise RuntimeError(f"Stop-level data checks failed: {', '.join(failed)}")

