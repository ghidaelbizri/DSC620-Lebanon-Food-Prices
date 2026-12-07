# Lebanon food prices and economic indicators

This individual DSC 620 project compares WFP staple-food prices across Lebanese markets with Lebanon's annual inflation and official exchange rate. The pipeline focuses on eggs and sunflower oil from 2019-2024, the common six-year analysis window selected for this submission.

## Question

How did monthly prices for eggs (30 pieces) and sunflower oil (5 liters) change across Lebanese markets from 2019 through 2024 in the WFP-reported LBP and USD values, and how did those trends compare with annual CPI inflation and the World Bank official exchange rate?

The intended users are food-security analysts and policy researchers. WFP's reported USD prices are used as published; they are not recalculated using the World Bank's official exchange rate. The source-reported USD series shifts sharply around the years when Lebanon's official exchange rate changed. The two source files do not document exactly how WFP converted every year's price, so these values are not treated as an independent parallel-market quote. The official-rate comparison is contextual.

## Data sources

| Source | Type and access | Key / changes / terms |
|---|---|---|
| [WFP Lebanon food prices](https://data.humdata.org/dataset/wfp-food-prices-for-lebanon) | CSV file downloaded by Python from the HDX resource URL | No key; updated periodically (the course sheet describes it as monthly); CC BY-IGO, with attribution to WFP and HDX. |
| [World Bank Indicators API](https://datahelpdesk.worldbank.org/knowledgebase/articles/889392-about-the-indicators-api-documentation) | JSON API for CPI inflation (`FP.CPI.TOTL.ZG`) and official exchange rate (`PA.NUS.FCRF`); Python filters Lebanon from the response | No key; annual indicators updated when new observations are published; generally CC BY 4.0 with attribution and any indicator-specific conditions. |

## Run it

Use Python 3.11 or later.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
python run_pipeline.py
python -m pytest -q
python dashboard/app.py
```

The dashboard opens at `http://127.0.0.1:8050`. The single pipeline command downloads source data, writes untouched responses and a manifest under `data/raw/`, stages and joins the data, runs the data checks, writes a quarantine file, and refreshes the SQLite warehouse. Re-running replaces the warehouse contents, so it does not append duplicate rows. The `data/` folder is ignored by Git; a fresh clone retrieves data again when the pipeline runs.

## Repository map

- `src/extract.py`: public source download and raw manifest
- `src/transform.py`: source staging, selected-food scope, annual join and row-count check
- `src/quality.py`: data checks and stop-level enforcement
- `src/load.py`: SQLite star schema and full-replacement load
- `dashboard/app.py`: interactive Dash charts
- `tests/`: unit tests for transformation and loading behavior
- `docs/`: architecture, data model, report and presentation

Diagrams: [pipeline architecture](docs/architecture.svg) and [star schema](docs/star_schema.svg).

## Submission files

- [Project report (PDF, 7 pages)](docs/project_report.pdf)
- [Presentation slides (PDF, 8 slides)](docs/presentation_slides.pdf)
- [10-minute speaker notes](docs/speaker_notes.md)

The food-price fact grain is one WFP observation per date, market, commodity, unit, and price type. The warehouse uses date, market, and commodity dimensions, plus food-price and annual-economic fact tables. The dashboard has an interactive commodity filter, monthly price trends, a balanced-market change comparison, and an annual macro-indicator chart. WFP reporting coverage declines from 23 markets in 2019 to 8 in 2024, so the endpoint comparison uses only the 7 markets present in both years.

AI assistance was used to help plan and draft code and documentation. The student is responsible for checking every output and understanding the code, and will describe any changes made to assistant-generated suggestions in the report.

