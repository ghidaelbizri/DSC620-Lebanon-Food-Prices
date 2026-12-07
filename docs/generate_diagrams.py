"""Create editable, lightweight SVG diagrams for the report and repository."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent
NAVY = "#12304A"
TEAL = "#147D82"
PALE = "#EAF2F5"
ORANGE = "#E76F51"
INK = "#243B53"


def architecture():
    boxes = [
        (24, "Sources", "WFP CSV | World Bank API"),
        (294, "Raw layer", "Original CSV + JSON\nManifest with counts"),
        (564, "Staging and checks", "Typed tables\nQuarantine + yearly join"),
        (834, "SQLite warehouse", "3 dimensions\n2 fact tables"),
        (1104, "Dash dashboard", "Price trends\nMarket + economy charts"),
    ]
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="1340" height="250" viewBox="0 0 1340 250">',
           '<rect width="100%" height="100%" fill="white"/>']
    for x, title, body in boxes:
        fill = "#FFF1E8" if title == "Dash dashboard" else PALE
        stroke = ORANGE if title == "Dash dashboard" else TEAL
        svg.append(f'<rect x="{x}" y="70" width="205" height="100" rx="12" fill="{fill}" stroke="{stroke}" stroke-width="3"/>')
        svg.append(f'<text x="{x+102}" y="108" text-anchor="middle" font-family="Arial" font-size="18" font-weight="bold" fill="{NAVY}">{title}</text>')
        for i, line in enumerate(body.split("\n")):
            svg.append(f'<text x="{x+102}" y="137" dy="{i*19}" text-anchor="middle" font-family="Arial" font-size="13" fill="{INK}">{line}</text>')
    for x in [235, 505, 775, 1045]:
        svg.append(f'<line x1="{x}" y1="120" x2="{x+52}" y2="120" stroke="{INK}" stroke-width="3" marker-end="url(#arrow)"/>')
    svg.append(f'<defs><marker id="arrow" markerWidth="10" markerHeight="10" refX="8" refY="3" orient="auto"><path d="M0,0 L0,6 L9,3 z" fill="{INK}"/></marker></defs>')
    svg.append('</svg>')
    (ROOT / "architecture.svg").write_text("\n".join(svg), encoding="utf-8")


def star_schema():
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="960" height="600" viewBox="0 0 960 600">',
           '<rect width="100%" height="100%" fill="white"/>']
    boxes = [
        (340, 215, 280, 150, "fact_food_prices", ["date_key (FK)", "market_key (FK)", "commodity_key (FK)", "price_lbp | price_usd"] , "#FFF1E8", ORANGE),
        (50, 245, 220, 105, "dim_market", ["market_name", "governorate", "district", "coordinates"], PALE, TEAL),
        (370, 35, 220, 100, "dim_date", ["date", "year", "month"], PALE, TEAL),
        (690, 245, 220, 105, "dim_commodity", ["commodity", "category", "source unit"], PALE, TEAL),
        (370, 440, 220, 105, "fact_annual_economy", ["year", "CPI inflation", "official LBP/USD"], "#FFF1E8", ORANGE),
    ]
    for x,y,w,h,title,lines,fill,stroke in boxes:
        svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="{fill}" stroke="{stroke}" stroke-width="3"/>')
        svg.append(f'<text x="{x+w/2}" y="{y+28}" text-anchor="middle" font-family="Arial" font-size="18" font-weight="bold" fill="{NAVY}">{title}</text>')
        for i,line in enumerate(lines):
            svg.append(f'<text x="{x+w/2}" y="{y+53+i*20}" text-anchor="middle" font-family="Arial" font-size="14" fill="{INK}">{line}</text>')
    for x1,y1,x2,y2 in [(270,297,340,297),(620,297,690,297),(480,135,480,215),(480,365,480,440)]:
        svg.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{INK}" stroke-width="3"/>')
    svg.append('</svg>')
    (ROOT / "star_schema.svg").write_text("\n".join(svg), encoding="utf-8")


if __name__ == "__main__":
    architecture()
    star_schema()
    print("Created architecture.svg and star_schema.svg")

