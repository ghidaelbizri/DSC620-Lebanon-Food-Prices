import pandas as pd
import sqlite3

from src import load as load_module
from src.load import _observation_id
from src.transform import join_food_to_annual_indicators, market_price_change, monthly_price_summary


def test_monthly_price_summary_uses_market_median():
    food = pd.DataFrame({
        "date": ["2020-01-15", "2020-01-15", "2020-01-15"],
        "commodity": ["Oil (sunflower)"] * 3,
        "unit": ["5 L"] * 3,
        "market_id": ["1", "2", "3"],
        "price_lbp": [100, 200, 900],
        "price_usd": [1, 2, 9],
    })
    result = monthly_price_summary(food)
    assert result.loc[0, "price_usd_median"] == 2
    assert result.loc[0, "markets_reporting"] == 3


def test_market_price_change_uses_median_and_percent_change():
    food = pd.DataFrame({
        "year": [2019, 2019, 2024, 2024],
        "market": ["A", "A", "A", "A"],
        "commodity": ["Lentils"] * 4,
        "price_lbp": [2, 4, 3, 9],
        "price_usd": [2, 4, 3, 9],
    })
    result = market_price_change(food, 2019, 2024)
    assert result.loc[0, "start_price"] == 3
    assert result.loc[0, "end_price"] == 6
    assert result.loc[0, "change_pct"] == 100


def test_annual_join_preserves_food_row_count():
    food = pd.DataFrame({"year": [2019, 2019, 2020], "price_usd": [1, 2, 3]})
    macro = pd.DataFrame({"year": [2019, 2020], "cpi": [2.0, 3.0]})
    joined = join_food_to_annual_indicators(food, macro)
    assert len(joined) == len(food)
    assert joined["cpi"].tolist() == [2.0, 2.0, 3.0]


def test_observation_id_is_stable():
    row = pd.Series({
        "date": "2024-01-15", "market_id": "5", "commodity_id": "12", "unit": "KG", "price_type": "Retail"
    })
    assert _observation_id(row) == _observation_id(row.copy())


def test_warehouse_load_is_idempotent(tmp_path, monkeypatch):
    data_dir = tmp_path / "data"
    monkeypatch.setattr(load_module, "DATA_DIR", data_dir)
    monkeypatch.setattr(load_module, "DB_PATH", data_dir / "warehouse.sqlite")
    food = pd.DataFrame([{
        "date": "2020-02-15", "market_id": "100", "commodity_id": "20", "unit": "KG",
        "market": "Beirut", "governorate": "Beirut", "district": "Beirut",
        "latitude": 33.89, "longitude": 35.50, "commodity": "Lentils (red)",
        "category": "pulses", "price_lbp": 10000.0, "price_usd": 6.5,
        "currency": "LBP", "price_type": "Retail",
    }])
    economy = pd.DataFrame([
        {"year": 2020, "metric": "cpi_inflation_pct", "value": 84.8},
        {"year": 2020, "metric": "official_lcu_per_usd", "value": 1507.5},
    ])
    first = load_module.load_warehouse(food, economy, [], [])
    second = load_module.load_warehouse(food, economy, [], [])
    assert first == second
    with sqlite3.connect(load_module.DB_PATH) as connection:
        assert connection.execute("SELECT COUNT(*) FROM fact_food_prices").fetchone()[0] == 1
        assert connection.execute("SELECT COUNT(*) FROM fact_annual_economy").fetchone()[0] == 1

