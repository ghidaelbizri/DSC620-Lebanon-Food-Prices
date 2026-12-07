"""Interactive Dash application backed by the SQLite warehouse."""
from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from dash import Dash, Input, Output, dcc, html

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))
from src.config import DB_PATH, START_YEAR, END_YEAR  # noqa: E402
from src.transform import market_price_change  # noqa: E402


def read_food_prices() -> pd.DataFrame:
    with sqlite3.connect(DB_PATH) as connection:
        return pd.read_sql_query(
            """SELECT d.full_date AS date, d.year, m.market_name AS market,
                      c.commodity_name AS commodity, c.unit, f.price_lbp, f.price_usd
               FROM fact_food_prices f
               JOIN dim_date d ON f.date_key=d.date_key
               JOIN dim_market m ON f.market_key=m.market_key
               JOIN dim_commodity c ON f.commodity_key=c.commodity_key""",
            connection,
        )


def read_economy() -> pd.DataFrame:
    with sqlite3.connect(DB_PATH) as connection:
        return pd.read_sql_query(
            "SELECT year, cpi_inflation_pct, official_lcu_per_usd FROM fact_annual_economy ORDER BY year",
            connection,
        )


food = read_food_prices()
economy = read_economy()
commodities = sorted(food["commodity"].dropna().unique())
app = Dash(__name__, title="Lebanon Food Price Explorer")
app.layout = html.Div(
    [
        html.H1("Food prices across Lebanese markets"),
        html.P(
            "Monthly market medians for WFP-reported eggs and sunflower oil, compared with World Bank annual indicators. "
            "USD prices are shown as reported by WFP, not recalculated using the official rate."
        ),
        html.Label("Choose foods"),
        dcc.Dropdown(
            id="commodity-filter",
            options=[{"label": item, "value": item} for item in commodities],
            value=commodities,
            multi=True,
            clearable=False,
        ),
        html.Label("Choose years"),
        dcc.RangeSlider(
            id="year-filter", min=START_YEAR, max=END_YEAR, step=1,
            value=[START_YEAR, END_YEAR], marks={year: str(year) for year in range(START_YEAR, END_YEAR + 1)},
            allowCross=False,
        ),
        dcc.Graph(id="price-trend-lbp"),
        dcc.Graph(id="price-trend-usd"),
        dcc.Graph(id="market-change"),
        dcc.Graph(id="macro-trend"),
        html.P(
            "Coverage note: WFP reports 23 markets in 2019 and 8 in 2024. The endpoint comparison includes only the 7 markets with observations in both years. "
            "The source-reported USD value may reflect changing conversion rules and is not a parallel-market quote."
        ),
        html.Footer("Sources: WFP Lebanon Food Prices; World Bank Indicators API. Prices retain source units."),
    ],
    style={"maxWidth": "1150px", "margin": "24px auto", "fontFamily": "Arial, sans-serif", "padding": "0 18px"},
)


@app.callback(
    Output("price-trend-lbp", "figure"),
    Output("price-trend-usd", "figure"),
    Output("market-change", "figure"),
    Output("macro-trend", "figure"),
    Input("commodity-filter", "value"),
    Input("year-filter", "value"),
)
def update_charts(selected_commodities, selected_years):
    selected_commodities = selected_commodities or []
    start_year, end_year = selected_years or [START_YEAR, END_YEAR]
    scoped = food[
        food["commodity"].isin(selected_commodities)
        & food["year"].between(start_year, end_year)
    ].copy()
    if scoped.empty:
        trend_lbp = px.line(title="No food-price records for this selection")
        trend_usd = px.line(title="No food-price records for this selection")
        market = px.bar(title="No market records for this selection")
    else:
        scoped["month"] = pd.to_datetime(scoped["date"]).dt.to_period("M").dt.to_timestamp()
        monthly = scoped.groupby(["month", "commodity", "unit"], as_index=False).agg(
            price_usd=("price_usd", "median"), price_lbp=("price_lbp", "median")
        )
        monthly["food_label"] = monthly["commodity"] + " (" + monthly["unit"] + ")"
        baseline = food[food["year"].eq(2019)].groupby("commodity")[["price_lbp", "price_usd"]].median()
        monthly = monthly.join(baseline, on="commodity", rsuffix="_baseline")
        monthly["lbp_index"] = monthly["price_lbp"] / monthly["price_lbp_baseline"] * 100
        monthly["usd_index"] = monthly["price_usd"] / monthly["price_usd_baseline"] * 100
        trend_lbp = px.line(
            monthly, x="month", y="lbp_index", color="food_label", markers=True,
            title="Market median LBP price index (2019 annual median = 100)",
            labels={"month": "Month", "lbp_index": "Index", "food_label": "Food and source unit"},
        )
        trend_usd = px.line(
            monthly, x="month", y="usd_index", color="food_label", markers=True,
            title="WFP-reported USD price index (2019 annual median = 100)",
            labels={"month": "Month", "usd_index": "Index", "food_label": "Food and source unit"},
        )
        market_data = market_price_change(scoped, int(start_year), int(end_year), "price_lbp")
        market_data = market_data[market_data["commodity"].isin(selected_commodities)]
        if market_data.empty:
            market = px.bar(title=f"No markets have records in both {start_year} and {end_year}")
        else:
            market_data["food_label"] = market_data["commodity"]
            market_data = market_data.sort_values("change_pct").groupby("commodity", group_keys=False).tail(10)
            market = px.bar(
                market_data, x="change_pct", y="market", color="food_label", orientation="h",
                title=f"Market median LBP price change, common markets, {start_year} to {end_year}",
                labels={"change_pct": "% change", "market": "Market", "food_label": "Food"},
                barmode="group",
            )

    economics = economy[economy["year"].between(start_year, end_year)]
    macro = go.Figure()
    macro.add_trace(go.Bar(x=economics["year"], y=economics["cpi_inflation_pct"], name="CPI inflation (%)", yaxis="y"))
    macro.add_trace(go.Scatter(x=economics["year"], y=economics["official_lcu_per_usd"], name="Official LBP per USD", mode="lines+markers", yaxis="y2"))
    macro.update_layout(
        title="Annual inflation and official exchange rate",
        xaxis_title="Year", yaxis={"title": "CPI inflation (%)"},
        yaxis2={"title": "LBP per USD (official)", "overlaying": "y", "side": "right"},
        legend={"orientation": "h", "y": -0.2},
    )
    for figure in [trend_lbp, trend_usd, market, macro]:
        figure.update_layout(template="plotly_white", margin={"l": 60, "r": 35, "t": 70, "b": 55})
    return trend_lbp, trend_usd, market, macro


if __name__ == "__main__":
    app.run(debug=False)

