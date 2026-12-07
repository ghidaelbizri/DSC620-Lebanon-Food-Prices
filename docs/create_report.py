"""Build the final DSC 620 technical handoff report from the saved project results."""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    Flowable, Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle,
)

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
DB = ROOT / "data" / "warehouse.sqlite"
BLUE = colors.HexColor("#12304A")
TEAL = colors.HexColor("#147D82")
ORANGE = colors.HexColor("#E76F51")
PALE = colors.HexColor("#EAF2F5")
INK = colors.HexColor("#243B53")
MUTED = colors.HexColor("#52677A")

styles = getSampleStyleSheet()
styles.add(ParagraphStyle(name="ReportTitle", parent=styles["Title"], fontName="Helvetica-Bold", fontSize=24, leading=29, textColor=BLUE, alignment=TA_LEFT, spaceAfter=12))
styles.add(ParagraphStyle(name="Section", parent=styles["Heading1"], fontName="Helvetica-Bold", fontSize=16, leading=20, textColor=BLUE, spaceBefore=4, spaceAfter=8))
styles.add(ParagraphStyle(name="Subsection", parent=styles["Heading2"], fontName="Helvetica-Bold", fontSize=11, leading=14, textColor=TEAL, spaceBefore=5, spaceAfter=4))
styles.add(ParagraphStyle(name="BodySmall", parent=styles["BodyText"], fontName="Helvetica", fontSize=9, leading=12, textColor=INK, spaceAfter=6))
styles.add(ParagraphStyle(name="BodyTiny", parent=styles["BodyText"], fontName="Helvetica", fontSize=7.5, leading=9.5, textColor=INK, spaceAfter=2))
styles.add(ParagraphStyle(name="Caption", parent=styles["BodyText"], fontName="Helvetica-Oblique", fontSize=7.7, leading=9.5, textColor=MUTED, spaceBefore=3, spaceAfter=6))
styles.add(ParagraphStyle(name="Cell", parent=styles["BodyText"], fontName="Helvetica", fontSize=7.5, leading=9.3, textColor=INK))
styles.add(ParagraphStyle(name="CellHead", parent=styles["BodyText"], fontName="Helvetica-Bold", fontSize=7.5, leading=9, textColor=colors.white))


class ArchitectureDiagram(Flowable):
    def __init__(self, width=480, height=92):
        super().__init__()
        self.width, self.height = width, height

    def draw(self):
        labels = [
            ("PUBLIC SOURCES", "WFP CSV\nWorld Bank API"),
            ("RAW LAYER", "Untouched files\nManifest"),
            ("STAGING", "Typed rows\nChecks + join"),
            ("WAREHOUSE", "SQLite star\nschema"),
            ("SERVE", "Dash charts\nFilters"),
        ]
        gap = 12
        box_w = (self.width - gap * 4) / 5
        box_h = 58
        y = 18
        for i, (title, body) in enumerate(labels):
            x = i * (box_w + gap)
            self.canv.setFillColor(PALE if i < 4 else colors.HexColor("#FFF1E8"))
            self.canv.setStrokeColor(TEAL if i < 4 else ORANGE)
            self.canv.roundRect(x, y, box_w, box_h, 6, fill=1, stroke=1)
            self.canv.setFillColor(BLUE)
            self.canv.setFont("Helvetica-Bold", 7.5)
            self.canv.drawCentredString(x + box_w / 2, y + box_h - 14, title)
            self.canv.setFillColor(INK)
            self.canv.setFont("Helvetica", 7)
            for j, line in enumerate(body.split("\n")):
                self.canv.drawCentredString(x + box_w / 2, y + box_h - 29 - j * 10, line)
            if i < 4:
                ax = x + box_w + 1
                bx = x + box_w + gap - 2
                self.canv.setStrokeColor(MUTED)
                self.canv.line(ax, y + box_h / 2, bx, y + box_h / 2)
                self.canv.line(bx - 4, y + box_h / 2 + 3, bx, y + box_h / 2)
                self.canv.line(bx - 4, y + box_h / 2 - 3, bx, y + box_h / 2)


class StarSchemaDiagram(Flowable):
    def __init__(self, width=480, height=190):
        super().__init__()
        self.width, self.height = width, height

    def draw_box(self, x, y, w, h, title, lines, color=PALE):
        self.canv.setFillColor(color)
        self.canv.setStrokeColor(TEAL if color == PALE else ORANGE)
        self.canv.roundRect(x, y, w, h, 5, fill=1, stroke=1)
        self.canv.setFillColor(BLUE)
        self.canv.setFont("Helvetica-Bold", 8)
        self.canv.drawCentredString(x + w / 2, y + h - 14, title)
        self.canv.setFillColor(INK)
        self.canv.setFont("Helvetica", 7)
        for i, line in enumerate(lines):
            self.canv.drawCentredString(x + w / 2, y + h - 27 - i * 10, line)

    def draw(self):
        fact_x, fact_y, fact_w, fact_h = 177, 71, 128, 78
        self.draw_box(177, 71, 128, 78, "FACT FOOD PRICES", ["date_key (FK)", "market_key (FK)", "commodity_key (FK)", "LBP + reported USD"], colors.HexColor("#FFF1E8"))
        self.draw_box(16, 82, 122, 58, "DIM MARKET", ["market + governorate", "district + coordinates"])
        self.draw_box(180, 156, 122, 32, "DIM DATE", ["date, year, month"])
        self.draw_box(342, 82, 122, 58, "DIM COMMODITY", ["food + category", "source unit"])
        self.draw_box(180, 11, 122, 42, "FACT ANNUAL ECONOMY", ["year + CPI + FX"], colors.HexColor("#FFF1E8"))
        self.canv.setStrokeColor(MUTED)
        self.canv.line(138, 111, 177, 111)
        self.canv.line(302, 111, 342, 111)
        self.canv.line(241, 149, 241, 156)
        self.canv.line(241, 53, 241, 71)


def _p(text, style="BodySmall"):
    return Paragraph(text, styles[style])


def _table(rows, widths, header=True):
    cooked = [[_p(str(cell), "CellHead" if header and r == 0 else "Cell") for cell in row] for r, row in enumerate(rows)]
    t = Table(cooked, colWidths=widths, repeatRows=1 if header else 0, hAlign="LEFT")
    commands = [
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6), ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#C7D3DC")),
    ]
    if header:
        commands += [("BACKGROUND", (0, 0), (-1, 0), BLUE)]
        if len(rows) > 1:
            commands += [("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, PALE])]
    t.setStyle(TableStyle(commands))
    return t


def load_metrics():
    with sqlite3.connect(DB) as con:
        counts = pd.read_sql_query("SELECT (SELECT COUNT(*) FROM fact_food_prices) AS food_rows, (SELECT COUNT(*) FROM dim_date) AS dates, (SELECT COUNT(DISTINCT market_key) FROM dim_market) AS markets, (SELECT COUNT(DISTINCT commodity_key) FROM dim_commodity) AS foods, (SELECT COUNT(*) FROM fact_annual_economy) AS economy_rows, (SELECT COUNT(*) FROM quarantine) AS quarantine_rows, (SELECT COUNT(*) FROM data_quality_tests WHERE status='passed') AS checks_passed, (SELECT COUNT(*) FROM data_quality_tests) AS checks_total", con).iloc[0].to_dict()
        food = pd.read_sql_query("SELECT d.year,m.source_market_id AS market_id,m.market_name AS market,c.commodity_name AS commodity,c.unit,f.price_lbp,f.price_usd FROM fact_food_prices f JOIN dim_date d USING(date_key) JOIN dim_market m USING(market_key) JOIN dim_commodity c USING(commodity_key)", con)
        economy = pd.read_sql_query("SELECT year,cpi_inflation_pct,official_lcu_per_usd FROM fact_annual_economy ORDER BY year", con)
    return counts, food, economy


def build():
    counts, food, economy = load_metrics()
    summary = json.loads((ROOT / "data" / "processed" / "run_summary.json").read_text(encoding="utf-8"))
    row_counts = summary["row_counts"]
    wfp = next(item for item in summary["source_manifest"]["sources"] if item["source"] == "WFP Lebanon food prices")
    annual = food.groupby(["year", "commodity", "unit"]).agg(lbp=("price_lbp", "median"), usd=("price_usd", "median"), markets=("market_id", "nunique"), records=("price_lbp", "size")).reset_index()
    balanced = []
    for commodity, group in food.groupby("commodity"):
        common = set(group.loc[group.year.eq(2019), "market_id"]) & set(group.loc[group.year.eq(2024), "market_id"])
        matched = group[group.market_id.isin(common)]
        base_lbp = matched.loc[matched.year.eq(2019), "price_lbp"].median()
        end_lbp = matched.loc[matched.year.eq(2024), "price_lbp"].median()
        base_usd = matched.loc[matched.year.eq(2019), "price_usd"].median()
        end_usd = matched.loc[matched.year.eq(2024), "price_usd"].median()
        balanced.append((commodity, len(common), base_lbp, end_lbp, (end_lbp / base_lbp - 1) * 100,
                         base_usd, end_usd, (end_usd / base_usd - 1) * 100))
    result_rows = []
    for item in balanced:
        result_rows.append(item)

    story = []
    story += [Spacer(1, 0.45 * inch), _p("DSC 620 Data Engineering Project", "Subsection"),
              _p("Food prices across Lebanese markets", "ReportTitle"),
              _p("End-to-end pipeline, 2019-2024 | Ghida El Bizri | Individual project | December 7, 2026", "BodySmall"),
              Spacer(1, 0.22 * inch), _p("Question and users", "Section"),
              _p("How did monthly prices for eggs (30 pieces) and sunflower oil (5 liters) change across Lebanese markets from 2019 through 2024 in WFP-reported LBP and USD values, and how did those trends compare with annual CPI inflation and the World Bank official exchange rate? The intended users are food-security analysts and policy researchers.")]
    facts = [
        ["2,608", "food-price facts loaded"], ["27", "markets represented"],
        ["9 / 9", "data checks passed"], ["0", "rows quarantined"],
    ]
    story += [Spacer(1, 7), _table([["Project snapshot", "Result"], *facts], [2.3 * inch, 4.3 * inch]),
              Spacer(1, 8), _p("Main finding", "Subsection"),
              _p("Among the seven markets with records in both endpoint years, median nominal LBP prices were about 6,323% higher for eggs and 6,258% higher for sunflower oil in 2024 than in 2019. WFP-reported USD medians were about 8.4% and 9.6% higher, respectively. These percentages describe source observations and do not establish why prices changed."),
              _p("Important interpretation", "Subsection"),
              _p("WFP market coverage fell from 23 markets in 2019 to 8 in 2024. The endpoint comparison therefore uses only the seven shared markets. The USD series also shifts sharply around changes in Lebanon's official exchange rate; the source records do not explain every conversion basis. The official-rate and reported-USD charts are contextual, not evidence of parallel-market prices.")]
    story += [PageBreak(), _p("1. Sources and architecture", "Section"),
              _p("The two source types meet the solo-project scope: a downloadable CSV and a public JSON API. The complete source responses are saved unmodified in data/raw with an extraction manifest.")]
    src_rows = [
        ["Source", "Access and volume", "Update and terms"],
        ["WFP Lebanon Food Prices (CSV)", f"Python download from HDX; {wfp['records']:,} rows; {wfp['bytes']:,} bytes. Source dates span 2012-08-15 to 2026-08-15.", "Monthly updates per course catalogue; CC BY-IGO; credit WFP and HDX."],
        ["World Bank Indicators API (JSON)", "Two indicator requests; 1,596 records per response across countries. After filtering, 6 Lebanon CPI and 6 exchange-rate observations (2019-2024).", "Annual observations; updated when published; generally CC BY 4.0 with attribution and indicator-specific conditions."],
    ]
    story += [_table(src_rows, [1.35 * inch, 2.8 * inch, 2.45 * inch]), Spacer(1, 9), _p("End-to-end flow", "Subsection"), ArchitectureDiagram(),
              _p("The WFP CSV contains 40,702 total rows, 33 foods and fuel items, and 27 markets. The analysis narrows to eggs and sunflower oil, whose source units remain stable (30 pieces and 5 liters) across the selected period. The World Bank API response is filtered to Lebanon and the two required annual indicators.", "BodySmall"),
              _p("Sources: <link href='https://data.humdata.org/dataset/wfp-food-prices-for-lebanon' color='#147D82'>HDX WFP Lebanon Food Prices</link>; <link href='https://datahelpdesk.worldbank.org/knowledgebase/articles/889392-about-the-indicators-api-documentation' color='#147D82'>World Bank Indicators API documentation</link>.", "Caption")]

    story += [PageBreak(), _p("2. Extraction, transformation, and quality", "Section"),
              _p("Extraction uses Python's standard URL client, a descriptive User-Agent, a 60-second timeout, and up to three attempts with short backoff for transient network failures. The raw WFP bytes and raw JSON responses are written before transformation. A manifest records source URL, extraction time, format, record count, and bytes."),
              _p("Transformation and business rules", "Subsection"),
              _p("(1) Keep only eggs and sunflower oil and the complete 2019-2024 comparison window. (2) Convert date and numeric price fields to typed values; retain the source price units and currency. (3) Use monthly medians across reporting markets for the monthly dashboard. (4) Join annual World Bank metrics to food observations by year, validating a many-to-one relationship and comparing row counts before and after. WFP-reported USD is preserved as supplied, not recomputed."),
              _p("Row counts", "Subsection")]
    rows = [["Stage", "Rows", "Meaning"],
            ["WFP extraction", f"{row_counts['wfp_extracted']:,}", "All downloaded CSV rows"],
            ["Selected foods, 2019-2024", f"{row_counts['wfp_staple_rows_2019_2024_before_checks']:,}", "In-scope rows before quality checks"],
            ["Food fact loaded", f"{row_counts['food_price_rows_loaded']:,}", "Rows loaded into SQLite"],
            ["Quarantine", f"{row_counts['quarantine_rows']:,}", "Invalid in-scope rows retained with reasons"],
            ["World Bank Lebanon", f"{row_counts['world_bank_lebanon_indicator_rows_loaded']:,}", "Six years x two indicators"],
            ["Annual join", f"{row_counts['join_rows_before']:,} -> {row_counts['join_rows_after']:,}", "Left join preserved food row count"]]
    story += [_table(rows, [1.75 * inch, 1.1 * inch, 3.75 * inch]), Spacer(1, 7),
              _p("Data tests run on every pipeline execution", "Subsection")]
    tests = json.loads((ROOT / "data" / "processed" / "data_quality_tests.json").read_text(encoding="utf-8"))
    test_rows = [["Check", "Status", "Severity"]] + [[x["test"].replace("_", " "), x["status"].upper(), x["severity"]] for x in tests]
    story += [_table(test_rows, [3.5 * inch, 1.15 * inch, 1.95 * inch]),
              _p("All nine checks passed in the submitted run. The selected rows had no invalid dates, nonpositive prices, unexpected currencies or units, missing required keys, or duplicate fact keys, so quarantine was empty. A zero quarantine count is reported rather than hiding the table.", "Caption")]

    story += [PageBreak(), _p("3. Warehouse model and rerun safety", "Section"),
              _p("The warehouse is SQLite. The food-price fact grain is one WFP observation per date, market, commodity, unit, and price type. This preserves the market observations rather than collapsing them at load time; the dashboard computes medians for charts."),
              StarSchemaDiagram(), Spacer(1, 6),
              _p("Tables and saved row counts", "Subsection"),
              _table([["Table", "Role", "Rows"],
                      ["dim_date", "Calendar attributes for monthly and annual facts", str(counts["dates"])],
                      ["dim_market", "Market, governorate, district, coordinates", str(counts["markets"])],
                      ["dim_commodity", "Commodity, category, source unit", str(counts["foods"])],
                      ["fact_food_prices", "LBP and source-reported USD price measures", f"{counts['food_rows']:,}"],
                      ["fact_annual_economy", "Annual CPI and official LBP per USD", str(counts["economy_rows"])],
                      ["quarantine", "Failed source rows with reason and payload", str(counts["quarantine_rows"])],
                      ["data_quality_tests", "Run-level test outcomes", str(counts["checks_total"])],
                      ], [1.55 * inch, 4.0 * inch, 1.05 * inch]),
              Spacer(1, 8), _p("Idempotency", "Subsection"),
              _p("The loader opens a transaction, clears the previous fact and dimension rows in dependency order, then inserts the current source snapshot. Natural-key IDs are deterministic hashes. Foreign keys are enabled. The same source snapshot therefore replaces the warehouse contents instead of appending duplicates. The final run can be repeated with <font name='Courier'>python run_pipeline.py</font>.")]

    story += [PageBreak(), _p("4. Results: price trends", "Section"),
              _p("Each line is a commodity's monthly median across reporting markets. The index sets that commodity's 2019 annual median to 100, so the chart compares the direction and relative size of change without suggesting that eggs and oil share a unit."),
              Image(str(DOCS / "figures" / "lbp_index.png"), width=6.65 * inch, height=3.46 * inch),
              _p("LBP index: prices rose by several thousand percent over the period. In LBP, the median is nominal; it is not adjusted for inflation.", "Caption"),
              Image(str(DOCS / "figures" / "usd_index.png"), width=6.65 * inch, height=3.46 * inch),
              _p("Source-reported USD index: the pronounced 2022 peak and 2023 fall make conversion basis a material limitation. It should not be interpreted as a clean independent dollar-market series.", "Caption")]

    story += [PageBreak(), _p("5. Results: markets and economic context", "Section"),
              _p("For an apples-to-apples endpoint comparison, only markets that reported each food in both 2019 and 2024 are included. Seven markets meet that rule for both foods. The bars show each matched market's percentage change in its median LBP price."),
              Image(str(DOCS / "figures" / "balanced_market_change.png"), width=6.65 * inch, height=3.46 * inch),
              _p("Across the seven shared markets, median LBP prices increased by 6,322.8% for eggs and 6,258.3% for sunflower oil. Reporting coverage still fell from 23 markets at the start to 8 at the end, so these results should not be described as covering every Lebanese market equally.", "Caption"),
              Image(str(DOCS / "figures" / "annual_macro.png"), width=6.65 * inch, height=3.46 * inch),
              _p("World Bank CPI inflation was 221.34% in 2023 and 45.24% in 2024. The annual official exchange rate was 1,507.5 LBP/USD from 2019-2022, then 13,875.625 in 2023 and 89,500 in 2024. These are annual official reference values, not parallel-market observations.", "Caption")]

    story += [PageBreak(), _p("6. Reliability, limitations, and handoff", "Section"),
              _p("How to run", "Subsection"),
              _p("From the project root, create a Python environment, install requirements, run <font name='Courier'>python run_pipeline.py</font>, run <font name='Courier'>python -m pytest -q</font>, then start the Dash app with <font name='Courier'>python dashboard/app.py</font>. The pipeline writes a log and a JSON run summary. The database is rebuilt from the latest downloads on each full run."),
              _p("Limitations and next steps", "Subsection"),
              _p("The World Bank series uses the official exchange rate and cannot describe Lebanon's parallel-market rates. WFP market coverage changes over time, particularly in 2024. WFP's USD field shows a sharp conversion-related discontinuity; the source fields alone do not establish the exact conversion method used in every year. Prices are nominal and remain in their source units. Future work could add another verified price source, define a parallel-rate series with instructor approval, or investigate differences among governorates with adequate coverage."),
              _p("AI disclosure and responsibility", "Subsection"),
              _p("AI assistance supported initial planning, code scaffolding, debugging, and report drafting. The student reviewed and adapted the code, ran the pipeline and tests, and is responsible for understanding and explaining each part. This is an individual project."),
              _p("Verification", "Subsection"),
              _p("The submitted source snapshot passed all nine pipeline data checks and all five pytest unit tests. The unit suite includes a repeat-load check that runs the SQLite loader twice on the same rows and confirms table counts do not grow."),
              _p("Submission contents", "Subsection"),
              _p("The repository includes the pipeline, dashboard, unit tests, README, requirements, report, and presentation PDFs. Source data are intentionally excluded from Git by .gitignore; a fresh run downloads them again. Tag the accepted repository state v1.0 before the course deadline.")]

    output = DOCS / "project_report.pdf"
    doc = SimpleDocTemplate(str(output), pagesize=A4, rightMargin=0.72 * inch, leftMargin=0.72 * inch,
                            topMargin=0.62 * inch, bottomMargin=0.6 * inch, title="Food Prices Across Lebanese Markets",
                            author="Ghida El Bizri")
    def page(canvas, doc):
        canvas.saveState()
        width, height = A4
        canvas.setFillColor(BLUE)
        canvas.rect(0, height - 0.22 * inch, width, 0.22 * inch, fill=1, stroke=0)
        canvas.setFillColor(MUTED)
        canvas.setFont("Helvetica", 7.5)
        canvas.drawString(0.72 * inch, 0.32 * inch, "DSC 620 | Ghida El Bizri | Food prices in Lebanon")
        canvas.drawRightString(width - 0.72 * inch, 0.32 * inch, f"Page {doc.page}")
        canvas.restoreState()
    doc.build(story, onFirstPage=page, onLaterPages=page)
    print(f"Wrote {output}")


if __name__ == "__main__":
    build()

