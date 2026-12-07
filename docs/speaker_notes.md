# 10-minute presentation notes

## Slide 1 — 20 seconds

Introduce the project as an individual data-engineering pipeline about WFP food-price observations and World Bank economic indicators in Lebanon.

## Slide 2 — 1 minute 20 seconds

Read the question in your own words. Explain the two chosen foods and why the period ends in 2024: it is the latest common full year in this analysis. The audience is food-security analysts and policy researchers.

## Slide 3 — 1 minute

Explain that WFP is a downloadable CSV and the World Bank is an API returning JSON. Both are public and require no key. We keep the full response and select Lebanon and the two annual measures from the World Bank records.

## Slide 4 — 1 minute 40 seconds

Walk left to right through the pipeline. “Raw” means the downloaded files are saved unchanged. “Staging” means we convert columns to consistent types and keep the selected foods and years. We join the economic measures by year and check the row count so a join does not multiply price rows.

## Slide 5 — 1 minute 10 seconds

Explain the fact grain: one price observation for one date, market, food, unit, and price type. Dimensions add calendar, market, and food details. There are nine data checks, five unit tests, and a quarantine table; this run found no invalid in-scope rows. The loader replaces tables on each run so repeat runs do not duplicate data.

## Slide 6 — 1 minute 40 seconds

Explain that each food is indexed to its own 2019 median so differently sized units can be compared as trends. LBP is nominal, meaning it is not adjusted for inflation. The WFP-reported USD series changes sharply around 2022-2023, so we do not treat it as a clean independent dollar quote.

## Slide 7 — 1 minute 30 seconds

Explain the seven-market comparison: it uses only markets with both a 2019 and 2024 observation. The median LBP price rose about 6,323% for eggs and 6,258% for sunflower oil. In 2024, World Bank CPI inflation was 45.24% and the official rate was 89,500 LBP per USD. These comparisons show what happened in these sources; they do not prove causes.

## Slide 8 — 1 minute 20 seconds

Name the two main limitations: coverage fell from 23 to 8 WFP markets, and the reported USD value has a conversion discontinuity. Then demonstrate `python run_pipeline.py`, open the dashboard, change a filter, and show the three answers. Mention the AI-use disclosure and invite questions.

## Questions to prepare for

- Why use the median? It is less affected by one unusually high market observation than the mean.
- Why end in 2024? It is the latest complete year in the selected shared analysis window.
- Why not compare all 27 markets? Not all markets have records at both endpoints; using the shared seven avoids comparing different market groups.
- Does the official exchange rate equal the rate people used in the market? No. It is an official annual reference series; it does not capture all parallel rates.
- What does the dashboard filter do? It recomputes the trend and market charts for selected foods and years.
