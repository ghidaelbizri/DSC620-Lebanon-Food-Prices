from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
LOG_DIR = PROJECT_ROOT / "logs"
DB_PATH = DATA_DIR / "warehouse.sqlite"

START_YEAR = 2019
END_YEAR = 2024
COUNTRY_NAME = "Lebanon"

WFP_URL = (
    "https://data.humdata.org/dataset/db0b4fb1-ce11-458e-94e0-3342365a117a/"
    "resource/772bc34e-1327-4ada-b2eb-e72020a546f2/download/wfp_food_prices_lbn.csv"
)
WORLD_BANK_BASE = "https://api.worldbank.org/v2/country/all/indicator/{indicator}"
WORLD_BANK_INDICATORS = {
    "FP.CPI.TOTL.ZG": "cpi_inflation_pct",
    "PA.NUS.FCRF": "official_lcu_per_usd",
}

# Units are retained as supplied; prices are only compared within each commodity.
COMMODITIES = {
    "Eggs": "30 pcs",
    "Oil (sunflower)": "5 L",
}

