"""Create an 8-slide PDF for the 10-minute DSC 620 project presentation."""
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.utils import simpleSplit
from reportlab.pdfgen import canvas

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
OUT = DOCS / "presentation_slides.pdf"
W, H = 960, 540
NAVY = colors.HexColor("#12304A")
TEAL = colors.HexColor("#147D82")
ORANGE = colors.HexColor("#E76F51")
PALE = colors.HexColor("#EAF2F5")
INK = colors.HexColor("#243B53")
MUTED = colors.HexColor("#52677A")
WHITE = colors.white


def text_block(c, text, x, y, width, size=17, leading=None, color=INK, font="Helvetica", max_lines=None):
    leading = leading or size * 1.35
    lines = simpleSplit(text, font, size, width)
    if max_lines:
        lines = lines[:max_lines]
    c.setFont(font, size)
    c.setFillColor(color)
    for line in lines:
        c.drawString(x, y, line)
        y -= leading
    return y


def base(c, title, slide_no, kicker="DSC 620 DATA ENGINEERING"):
    c.setFillColor(WHITE)
    c.rect(0, 0, W, H, fill=1, stroke=0)
    c.setFillColor(NAVY)
    c.rect(0, H - 10, W, 10, fill=1, stroke=0)
    c.setFillColor(TEAL)
    c.setFont("Helvetica-Bold", 10)
    c.drawString(48, H - 42, kicker)
    c.setFillColor(NAVY)
    c.setFont("Helvetica-Bold", 26)
    c.drawString(48, H - 78, title)
    c.setStrokeColor(colors.HexColor("#D8E2E8"))
    c.line(48, 36, W - 48, 36)
    c.setFillColor(MUTED)
    c.setFont("Helvetica", 9)
    c.drawString(48, 20, "Ghida El Bizri | Food prices in Lebanon | Data: WFP and World Bank")
    c.drawRightString(W - 48, 20, f"{slide_no} / 8")


def rounded(c, x, y, w, h, title, body, fill=PALE, accent=TEAL):
    c.setFillColor(fill)
    c.setStrokeColor(accent)
    c.roundRect(x, y, w, h, 12, fill=1, stroke=1)
    c.setFillColor(NAVY)
    c.setFont("Helvetica-Bold", 15)
    c.drawString(x + 14, y + h - 25, title)
    text_block(c, body, x + 14, y + h - 49, w - 28, 11, 14, INK)


def add_image(c, filename, x, y, w, h):
    c.drawImage(str(DOCS / "figures" / filename), x, y, width=w, height=h, preserveAspectRatio=True, anchor="c", mask="auto")


def build():
    c = canvas.Canvas(str(OUT), pagesize=(W, H), pageCompression=1)
    c.setTitle("Food Prices Across Lebanese Markets")
    c.setAuthor("Ghida El Bizri")

    # 1 Cover
    c.setFillColor(NAVY)
    c.rect(0, 0, W, H, fill=1, stroke=0)
    c.setFillColor(TEAL)
    c.rect(0, H - 12, W, 12, fill=1, stroke=0)
    c.setFillColor(ORANGE)
    c.roundRect(655, 100, 230, 285, 20, fill=1, stroke=0)
    for i, height in enumerate([80, 130, 178, 220]):
        c.setFillColor(WHITE if i % 2 == 0 else PALE)
        c.roundRect(692 + i * 42, 132, 24, height, 8, fill=1, stroke=0)
    c.setFillColor(TEAL)
    c.setFont("Helvetica-Bold", 12)
    c.drawString(64, 460, "DSC 620 | DATA ENGINEERING PROJECT")
    c.setFillColor(WHITE)
    c.setFont("Helvetica-Bold", 34)
    c.drawString(64, 380, "Food prices across")
    c.drawString(64, 336, "Lebanese markets")
    text_block(c, "A reproducible pipeline for WFP food prices, inflation, and the official exchange rate", 64, 282, 500, 18, 25, PALE)
    c.setFillColor(WHITE)
    c.setFont("Helvetica-Bold", 14)
    c.drawString(64, 145, "Ghida El Bizri")
    c.setFont("Helvetica", 12)
    c.drawString(64, 122, "Individual project | Analysis window 2019-2024 | December 7, 2026")
    c.setFillColor(PALE)
    c.setFont("Helvetica", 10)
    c.drawString(64, 64, "10-minute talk | Followed by 5 minutes of questions")
    c.showPage()

    # 2 Question and scope
    base(c, "The question is about two staple foods", 2)
    rounded(c, 48, 285, 864, 125, "Research question", "How did monthly prices for eggs (30 pieces) and sunflower oil (5 liters) change across Lebanese markets from 2019 through 2024, and how did those trends compare with CPI inflation and the official exchange rate?", WHITE, TEAL)
    rounded(c, 48, 120, 265, 125, "Who needs the answer", "Food-security analysts and policy researchers tracking market prices and macroeconomic conditions.")
    rounded(c, 347, 120, 265, 125, "Why these foods", "Both have observations in 2019 and 2024, consistent source units, and multiple reporting markets.")
    rounded(c, 646, 120, 265, 125, "Project scope", "Two source types, 2019-2024, monthly medians, a SQLite star schema, and an interactive Dash dashboard.")
    c.showPage()

    # 3 Sources
    base(c, "Two public sources make the comparison possible", 3)
    rounded(c, 48, 270, 410, 150, "WFP Lebanon food prices", "CSV from HDX; downloaded by Python. The refreshed source contained 40,702 rows. The selected analysis uses 2,608 observations for eggs and sunflower oil.")
    rounded(c, 502, 270, 410, 150, "World Bank Indicators API", "Two JSON requests: CPI inflation and official exchange rate. Each response contained 1,596 cross-country records; filtering left six annual Lebanon observations per indicator.", WHITE, ORANGE)
    rounded(c, 48, 105, 410, 125, "Access and changes", "No API key is required. WFP updates periodically; the course catalogue describes monthly updates. World Bank indicators are annual.")
    rounded(c, 502, 105, 410, 125, "Terms and attribution", "WFP dataset: CC BY-IGO. World Bank data: generally CC BY 4.0, with attribution and any indicator-specific conditions.", WHITE, ORANGE)
    c.setFillColor(MUTED)
    c.setFont("Helvetica", 9)
    c.drawString(48, 65, "Extraction saved original CSV/JSON responses and a manifest with URL, time, format, and row counts.")
    c.showPage()

    # 4 Pipeline architecture
    base(c, "The pipeline preserves source data and checks the join", 4)
    stages = [
        (48, "Extract", "Download WFP CSV +\nWorld Bank JSON"),
        (230, "Keep raw", "Untouched files +\nmanifest"),
        (412, "Transform", "Typed staging; filter\nfoods and years"),
        (594, "Test + join", "Nine data checks;\njoin on year"),
        (776, "Load + serve", "SQLite star schema;\nDash charts"),
    ]
    for i, (x, title, body) in enumerate(stages):
        rounded(c, x, 320, 148, 100, title, body, PALE if i < 4 else colors.HexColor("#FFF1E8"), TEAL if i < 4 else ORANGE)
        if i < 4:
            c.setStrokeColor(MUTED)
            c.line(x + 148, 370, x + 176, 370)
            c.line(x + 169, 375, x + 176, 370)
            c.line(x + 169, 365, x + 176, 370)
    rounded(c, 48, 125, 400, 125, "Row-count proof", "2,608 selected WFP rows before join; 2,608 afterward. The World Bank join is many-to-one by year, so it adds annual metrics without multiplying food rows.")
    rounded(c, 512, 125, 400, 125, "Current run", "40,702 WFP source rows; 12 Lebanon economic observations; 2,608 food facts loaded; 0 quarantined rows.", WHITE, ORANGE)
    c.showPage()

    # 5 Data model and quality
    base(c, "The warehouse keeps market observations at their source grain", 5)
    # mini schema
    rounded(c, 48, 285, 190, 100, "dim_market", "Market, governorate, district, coordinates")
    rounded(c, 385, 390, 190, 80, "dim_date", "Date, year, month")
    rounded(c, 385, 270, 190, 100, "fact_food_prices", "One date/market/food/unit/price type; LBP + WFP USD")
    rounded(c, 722, 285, 190, 100, "dim_commodity", "Commodity, category, source unit")
    rounded(c, 385, 115, 190, 105, "fact_annual_economy", "Yearly CPI + official LBP/USD")
    for a,b in [((238,335),(385,320)),((575,320),(722,335)),((480,390),(480,370)),((480,220),(480,270))]:
        c.setStrokeColor(MUTED); c.line(a[0],a[1],b[0],b[1])
    c.setFillColor(INK); c.setFont("Helvetica-Bold", 13)
    c.drawString(48, 235, "Quality and code checks")
    c.setFont("Helvetica", 13)
    c.drawString(48, 205, "9 / 9 pipeline checks passed")
    c.drawString(48, 180, "5 / 5 unit tests passed")
    c.drawString(48, 155, "0 invalid rows; quarantine table retained")
    c.drawString(48, 80, "The loader replaces tables in a transaction; a repeat load does not append duplicates.")
    c.showPage()

    # 6 Price trends
    base(c, "Nominal LBP prices rose sharply", 6)
    add_image(c, "lbp_index.png", 44, 118, 432, 300)
    add_image(c, "usd_index.png", 484, 118, 432, 300)
    c.setFillColor(INK)
    c.setFont("Helvetica-Bold", 12)
    c.drawString(54, 92, "Each food is indexed to its own 2019 median = 100.")
    text_block(c, "The WFP-reported USD line has a sharp peak and drop around 2022-2023. The source records do not identify the exact conversion basis for every year, so this is shown as reported rather than treated as an independent dollar quote.", 54, 70, 840, 10, 13, MUTED)
    c.showPage()

    # 7 Balanced markets + macro
    base(c, "The matched-market comparison controls for coverage change", 7)
    add_image(c, "balanced_market_change.png", 44, 205, 432, 245)
    add_image(c, "annual_macro.png", 484, 205, 432, 245)
    rounded(c, 48, 80, 270, 90, "Eggs", "+6,323% median LBP price change\nAcross seven shared markets")
    rounded(c, 345, 80, 270, 90, "Sunflower oil", "+6,258% median LBP price change\nAcross seven shared markets", WHITE, ORANGE)
    rounded(c, 642, 80, 270, 90, "2024 context", "45.24% CPI inflation;\n89,500 official LBP per USD")
    c.showPage()

    # 8 Limitations + live demo
    base(c, "What the data can and cannot tell us", 8)
    rounded(c, 48, 295, 400, 130, "Coverage changed", "WFP reports 23 markets in 2019 and 8 in 2024. Endpoint price changes use only the seven markets observed in both years.")
    rounded(c, 512, 295, 400, 130, "USD conversion is a caveat", "The reported USD series shifts sharply as the official exchange rate changes. The two sources alone do not prove WFP's conversion method for every year.", WHITE, ORANGE)
    c.setFillColor(NAVY)
    c.setFont("Helvetica-Bold", 17)
    c.drawString(48, 245, "Live demonstration")
    text_block(c, "1. Run python run_pipeline.py to download, check, join, and load.\n2. Run python dashboard/app.py and choose foods and years.\n3. Show the monthly trends, market comparison, and annual indicators.", 48, 215, 835, 14, 20, INK)
    c.setFillColor(MUTED)
    c.setFont("Helvetica", 11)
    c.drawString(48, 96, "AI assistance supported planning, coding, and drafting. The student reviewed the output and is responsible for explaining it.")
    c.setFillColor(TEAL)
    c.setFont("Helvetica-Bold", 13)
    c.drawString(48, 64, "Thank you | Questions")
    c.save()
    print(f"Wrote {OUT}")


if __name__ == "__main__":
    build()

