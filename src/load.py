"""Load a rerunnable SQLite star schema."""
from __future__ import annotations

import hashlib
import sqlite3
from pathlib import Path

import pandas as pd

from src.config import DB_PATH, DATA_DIR


SCHEMA = """
PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS dim_date (
  date_key INTEGER PRIMARY KEY,
  full_date TEXT NOT NULL UNIQUE,
  year INTEGER NOT NULL,
  month INTEGER NOT NULL,
  month_name TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS dim_market (
  market_key INTEGER PRIMARY KEY,
  source_market_id TEXT NOT NULL UNIQUE,
  market_name TEXT NOT NULL,
  governorate TEXT,
  district TEXT,
  latitude REAL,
  longitude REAL
);
CREATE TABLE IF NOT EXISTS dim_commodity (
  commodity_key INTEGER PRIMARY KEY,
  source_commodity_id TEXT NOT NULL,
  commodity_name TEXT NOT NULL,
  category TEXT,
  unit TEXT NOT NULL,
  UNIQUE(source_commodity_id, unit)
);
CREATE TABLE IF NOT EXISTS fact_food_prices (
  observation_id TEXT PRIMARY KEY,
  date_key INTEGER NOT NULL REFERENCES dim_date(date_key),
  market_key INTEGER NOT NULL REFERENCES dim_market(market_key),
  commodity_key INTEGER NOT NULL REFERENCES dim_commodity(commodity_key),
  price_lbp REAL NOT NULL,
  price_usd REAL NOT NULL,
  currency TEXT NOT NULL,
  price_type TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS fact_annual_economy (
  year INTEGER PRIMARY KEY,
  date_key INTEGER NOT NULL REFERENCES dim_date(date_key),
  cpi_inflation_pct REAL,
  official_lcu_per_usd REAL
);
CREATE TABLE IF NOT EXISTS quarantine (
  source TEXT NOT NULL,
  source_row INTEGER NOT NULL,
  reason TEXT NOT NULL,
  payload TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS data_quality_tests (
  test TEXT NOT NULL,
  status TEXT NOT NULL,
  severity TEXT NOT NULL,
  details TEXT NOT NULL
);
"""


def _date_key(date_value: str) -> int:
    return int(pd.Timestamp(date_value).strftime("%Y%m%d"))


def _observation_id(row: pd.Series) -> str:
    natural_key = "|".join(str(row[field]) for field in ["date", "market_id", "commodity_id", "unit", "price_type"])
    return hashlib.sha256(natural_key.encode("utf-8")).hexdigest()


def load_warehouse(food: pd.DataFrame, wb_long: pd.DataFrame, quarantine: list[dict], quality: list[dict]) -> dict:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DB_PATH) as con:
        con.executescript(SCHEMA)
        con.execute("PRAGMA foreign_keys = ON")
        con.execute("BEGIN")
        for table in ["fact_food_prices", "fact_annual_economy", "quarantine", "data_quality_tests", "dim_date", "dim_market", "dim_commodity"]:
            con.execute(f"DELETE FROM {table}")

        dates = set(food["date"].astype(str).tolist())
        if not wb_long.empty:
            dates.update(f"{int(year):04d}-01-01" for year in wb_long["year"].unique())
        for date_text in sorted(dates):
            stamp = pd.Timestamp(date_text)
            con.execute(
                "INSERT INTO dim_date VALUES (?, ?, ?, ?, ?)",
                (_date_key(date_text), date_text, stamp.year, stamp.month, stamp.strftime("%B")),
            )

        markets = food[["market_id", "market", "governorate", "district", "latitude", "longitude"]].drop_duplicates("market_id")
        market_keys = {}
        for key, row in enumerate(markets.itertuples(index=False), 1):
            market_keys[str(row.market_id)] = key
            con.execute("INSERT INTO dim_market VALUES (?, ?, ?, ?, ?, ?, ?)", (key, str(row.market_id), row.market, row.governorate, row.district, row.latitude, row.longitude))

        commodities = food[["commodity_id", "commodity", "category", "unit"]].drop_duplicates(["commodity_id", "unit"])
        commodity_keys = {}
        for key, row in enumerate(commodities.itertuples(index=False), 1):
            commodity_keys[(str(row.commodity_id), row.unit)] = key
            con.execute("INSERT INTO dim_commodity VALUES (?, ?, ?, ?, ?)", (key, str(row.commodity_id), row.commodity, row.category, row.unit))

        for _, row in food.iterrows():
            con.execute(
                "INSERT INTO fact_food_prices VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (_observation_id(row), _date_key(row["date"]), market_keys[str(row["market_id"])],
                 commodity_keys[(str(row["commodity_id"]), row["unit"])], float(row["price_lbp"]),
                 float(row["price_usd"]), row["currency"], row["price_type"]),
            )

        if not wb_long.empty:
            annual = wb_long.pivot_table(index="year", columns="metric", values="value", aggfunc="first").reset_index()
            for _, row in annual.iterrows():
                year = int(row["year"])
                con.execute(
                    "INSERT INTO fact_annual_economy VALUES (?, ?, ?, ?)",
                    (year, _date_key(f"{year:04d}-01-01"), row.get("cpi_inflation_pct"), row.get("official_lcu_per_usd")),
                )

        con.executemany("INSERT INTO quarantine VALUES (?, ?, ?, ?)", [
            (row["source"], row["source_row"], row["reason"], row["payload"]) for row in quarantine
        ])
        con.executemany("INSERT INTO data_quality_tests VALUES (?, ?, ?, ?)", [
            (row["test"], row["status"], row["severity"], row["details"]) for row in quality
        ])
        con.commit()
        counts = {
            table: con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            for table in ["dim_date", "dim_market", "dim_commodity", "fact_food_prices", "fact_annual_economy", "quarantine", "data_quality_tests"]
        }
    return counts

