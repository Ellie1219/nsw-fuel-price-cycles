# Where you fill matters more than when: NSW petrol prices, 2026

**Question:** a Sydney driver or small-fleet manager wants to cut fuel costs. Popular advice says to time fill-ups to the petrol price cycle or to a "cheap day". Is that the best lever, or does the choice of station matter more?

**Data:** every price change reported to NSW FuelCheck over 12 months (Dec 2025 – Nov 2026): 1.38 million price changes from 2,693 stations, turned into a daily price for each station and fuel.

![Savings by lever](images/savings_by_lever.png)

## Results at a glance

| Lever (Greater Sydney, U91) | Saving per litre | Per year, 50 L/week driver | Per year, 100,000 L fleet |
|---|---|---|---|
| Discount brand instead of a major, **same postcode, same day** | **6.0c** | $156 | $6,000 |
| Last month's cheapest station in your postcode, measured the next month | **4.2c** | $110 | $4,200 |
| Best day of each week, with perfect hindsight | 4.0c | ceiling only | ceiling only |
| A practical "buy near the 3-week low" timing rule | **−1.0c** (worse than filling every 7 days) | | |
| Cheapest weekday on average | under 0.4c | | |

Annual figures are illustrations at the stated volumes, not forecasts.

## What the data shows

**1. Discount brands undercut their neighbours almost every day.**
Comparing each station only with others in the same postcode on the same day, independents and discount chains (Speedway, Metro, United, Budget) priced 2–5c below the local average and the large convenience chains (7-Eleven, BP, EG Ampol, Ampol Foodary) 2–3c above. Metro, Speedway and independent sites were at or below their local average on 81–84% of days.
*So what:* brand is a reliable signal of local price, even before looking at an app.

![Brand premium](images/brand_premium.png)

**2. The ranking is stable enough to build a buying policy on.**
Brand order barely changed between the first and second half of the year (rank correlation 0.92). In an out-of-sample test, the station that was cheapest in its postcode one month was still 4.2c below the postcode average the following month (1,173 postcode-months).
*So what:* a fleet can set a preferred-station list once a month instead of checking prices before every fill.

**3. In 2026, timing was a weak lever.**
Sydney showed the classic cycle from December to February (swings of about 28c, troughs 11 Jan and 11 Feb). In March every region and every fuel jumped together, and for the rest of the year prices moved mainly with the wider market. Even with perfect hindsight, the best day in a week was only 4.0c below that week's average. A realistic rule that fills early when prices are near their 3-week low paid 1.0c *more* than simply filling every 7 days, and none of the nine window/threshold settings tested did better. No weekday was reliably cheaper.

![Price path](images/price_path.png)

**4. The one timing signal worth using: a restoration by the big chains.**
In the clearest restoration (January), EG Ampol, 7-Eleven and Shell raised prices 2–4 days before the median station, while Budget, independents, Metro and Speedway followed 2–4 days after.
*So what:* when the majors jump, nearby discounters are usually still at the old price for a few days. This is one clear episode, so treat it as a useful pattern rather than a rule.

![January restoration](images/restoration_jan2026.png)

**5. Regional NSW gets price cuts later and smaller.**
The regional premium over Sydney was widest when prices fell (April 10.3c, June 11.8c, November 12.0c) and smallest when they jumped (March −1.2c). From mid-October to the end of November, Sydney fell 49c and regional NSW 38c, and regional prices took 4–7 days longer to fall halfway.
*So what:* during a falling market, fleets with routes through Sydney, Newcastle or Wollongong should fill there rather than in regional towns.

![Regional pass-through](images/regional_pass_through.png)

**6. E10 is not the bargain it looks.**
E10 was only 2.2c (1.1%) cheaper than U91 at the same station on the same day. The [NSW Government](https://www.nsw.gov.au/topics/e10-fuel/facts) says E10 raises fuel use by roughly 3%, so for a car that can use either, E10 costs about 2% more per kilometre.

## Recommendations

**For a driver:** pick the cheapest discount station on your usual route and default to it; switch only when the majors have just restored and the discounter hasn't yet. Don't plan around a "cheap day".

**For a Sydney fleet manager:**
1. Set a monthly preferred-station list per depot postcode from the previous month's prices (about 4c/L saving in the test).
2. Steer fuel cards towards discount brands where the network allows; check the card's own discounts against the 6c/L gap before switching.
3. During falling markets, schedule regional vehicles to fill in the metro areas.

## Key decisions and trade-offs

- **Same postcode, same day comparison.** A raw brand average mixes brand with location (highway sites are dearer). Comparing within postcode removes most of that, at the cost of dropping postcodes with fewer than 3 stations (700 of 970 Sydney stations kept).
- **Event log to daily price.** FuelCheck only records changes. A price is carried forward for at most 21 days, so stations that stop reporting drop out instead of being counted at an old price.
- **Testing a rule, not just describing patterns.** Hindsight numbers flatter timing. The backtest buys the same litres under each rule so the comparison is fair, and the station rule is checked on the *following* month.

## Limitations and next steps

- No wholesale (terminal gate) prices in this dataset, so regional pass-through uses Sydney as the benchmark. Adding AIP terminal gate prices would measure true retail margins.
- Station convenience, queues and fuel-card discounts are not in the data; the savings are pump-price only.
- Region boundaries are approximated from postcodes.
- One year, with an unusual March spike. The timing finding may differ in a calmer year with regular cycles.

## How it's built

```
FuelCheck monthly files (xlsx/csv) ──► src/load_fuelcheck.py ──► price_changes.parquet
                                         src/daily_panel.py ──► daily_prices.parquet (3.1M station-fuel-days)
                                         src/analysis.py    ──► notebooks, charts, SQL, Tableau extracts
```

| Path | What it is |
|---|---|
| `notebooks/01_data_preparation.ipynb` | Combining 12 files, quality checks, event log to daily panel |
| `notebooks/02_price_cycles_and_timing.ipynb` | Cycle detection, weekday test, timing-rule backtest, restoration leaders |
| `notebooks/03_station_choice_and_brands.ipynb` | Within-postcode brand premium, stability, out-of-sample station rule, E10 |
| `notebooks/04_regional_pass_through.ipynb` | Regional vs Sydney gap in rising and falling markets |
| `sql/brand_premium.sql`, `sql/regional_gap.sql` | The core comparisons in DuckDB SQL, runnable on the parquet panel |
| `src/` | Loading, daily panel and analysis functions |
| `tableau/` | Tableau-ready extracts and dashboard spec |
| `scripts/make_charts.py` | Rebuilds the charts in `images/` |

## Run it

```bash
pip install -r requirements.txt
# put the FuelCheck monthly price-history files in data/raw/
python src/load_fuelcheck.py data/raw/*
python src/daily_panel.py
python scripts/make_charts.py
python src/export_tableau.py
```

Data: [NSW FuelCheck price history](https://data.nsw.gov.au/data/dataset/fuel-check), NSW Government. Raw files are not stored in this repository.

---
*Independent project (2026) using public NSW Government data.*
