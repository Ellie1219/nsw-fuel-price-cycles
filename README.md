# Where should a fleet buy fuel? NSW pump prices, 2026

**Business question:** a Sydney delivery company runs about 180 diesel vans and buys roughly 500,000 litres of fuel a year. Its operations team has to set the fleet's refuelling policy: which brands drivers should use on the fuel card, whether drivers should time fill-ups to the price cycle, and how vehicles on regional routes should refuel. Which of these levers actually lowers the fuel bill, and by how much?

**Data:** every price change reported to NSW FuelCheck over 12 months (Dec 2025 – Nov 2026): 1.38 million price changes from 2,693 stations, turned into a daily price for each station and fuel. Petrol (U91) and diesel are analysed separately.

![Savings by lever](images/savings_by_lever.png)

## Results at a glance

| Lever (Greater Sydney) | Diesel | Petrol (U91) | Value for a 500,000 L diesel fleet |
|---|---|---|---|
| Discount brand instead of a major, **same postcode, same day** | **6.1c/L** | 6.0c/L | **≈ $30,000 a year** |
| Monthly preferred-station list (last month's cheapest in each postcode), tested on the next month | **4.7c/L** | 4.2c/L | **≈ $23,000 a year** |
| Best day of each week, with perfect hindsight | 3.6c/L | 4.0c/L | ceiling only, not achievable |
| A practical "buy near the 3-week low" timing rule | **−1.0c/L** | −1.0c/L | costs money |
| Cheapest weekday on average | 0.3c/L | 0.3c/L | negligible |

Fleet size and volume are illustrative assumptions (180 vans × 25,000 km × 11 L/100 km). Savings are at the pump, before any fuel-card discounts. The two station-choice savings overlap (most of the cheapest stations are discount brands), so they should not be added together.

The dollar values assume all 500,000 L are bought in Sydney at major brands today. Both assumptions matter. Outside Sydney the brand gap is only 1.4c/L, so if 20% of litres are bought on regional routes, the brand saving falls to about $26,000. If half the fleet already uses discount brands, it halves again. The dashboard has sliders for fleet volume, current share at majors, and share of regional litres, so the team can rerun these numbers.

## Dashboard

**[Open the dashboard on Tableau Public](https://public.tableau.com/app/profile/ellie1416/viz/fleet_fuel_dashboard/Overview)**

A four-page Tableau dashboard for regular monitoring:

- **Overview:** Sydney and regional diesel prices, estimated saving a year for each lever (with adjustable assumptions), and one summary card for each of the pages below.
- **Fuel card brands:** brand price against the same postcode, the cheapest stations, and whether the brand ranking holds across the year. Click a brand to filter.
- **Fill timing:** diesel against U91. Shows the price cycle, overnight price rises and timing approaches. Click a fuel to filter.
- **Regional routes:** regional premium by month and by town. Click a month to zoom the price chart.

Extracts are in `tableau/dashboard/`.

### Monthly refresh

The dashboard always covers the latest 12 months, and every headline number and date label is calculated from the data. To update it when NSW publishes a new month:

1. Put the new FuelCheck file (xlsx or csv) in the raw-data folder with the earlier months.
2. Run `python src/refresh_dashboard.py --raw <raw-data folder> --out <dashboard folder>`. This reloads the files, rebuilds the daily panel, recalculates every table and headline number (`src/dashboard_data.py`), and writes the Tableau workbook and extracts (`dashboard/build_fuel.py`), plus a packaged copy with the data inside (`fleet_fuel_dashboard.twbx`).
3. Open `fleet_fuel_dashboard.twbx` in Tableau Public and republish it under the same name.

## What the data shows

**1. Brand choice is the biggest controllable saving.**
Each station was compared only with others in the same postcode on the same day, so location does not distort the result. Independents and discount chains (Metro, Speedway, United, Budget) priced 1–5c below the local average. The large convenience chains (7-Eleven, BP, EG Ampol, Ampol Foodary, Reddy Express, Coles Express) priced 2–6c above it. The gap between the two groups was about 6c/L for both petrol and diesel. It is not constant: for Sydney diesel it almost disappeared during the March price spike (−0.4c), then widened to about 8c from September to November.
*So what:* the fuel card's accepted network decides most of the fleet's controllable fuel cost.

![Brand premium](images/brand_premium.png)

**2. The ranking is stable enough to write into policy.**
Brand order barely changed between the first and second half of the year (rank correlation 0.90 for diesel, 0.92 for petrol). In an out-of-sample test, the station that was cheapest in its postcode one month was still 4.7c/L below the local average the next month for diesel.
*So what:* operations can publish a preferred-station list per depot once a month. Drivers do not need to check prices before every fill.

**3. Asking drivers to time fill-ups does not pay.**
Sydney petrol showed the classic price cycle from December to February (swings of about 28c). Diesel did not. Over the same weeks the Sydney diesel average stayed within a 13c range (petrol: 44c). Across the calm months (those when the diesel average moved less than 10c), only 0.5% of diesel station-days had an overnight rise of 5c or more, against 2.4% for U91. In March every region and every fuel jumped together, and for the rest of the year prices moved mainly with the wider market. Even with perfect hindsight, the best day in a week was at most 4c below that week's average. A realistic rule that fills early when prices are near their 3-week low paid 1.0c/L *more* than filling every 7 days. That held for both fuels and all nine settings tested. No weekday was reliably cheaper.
*So what:* timing rules cost driver time and add complexity without saving money.

![Price path](images/price_path.png)

**4. Price level is the biggest risk, and buying policy cannot control it.**
The monthly average for Sydney diesel went from 175c in February to 283c in April. For a 500,000 L fleet, that is the difference between an annualised fuel bill of about $0.9 million and $1.4 million. The largest station-choice saving ($30,000) is about 6% of that swing.
*So what:* buying policy trims the bill, but cost protection has to come from pricing. That means a fuel levy in customer contracts that moves with a published price index.

**5. Regional routes get price cuts later and smaller.**
The regional NSW premium over Sydney was widest in months when prices fell (diesel: June 12.4c; petrol: November 12.0c). It was smallest when prices jumped (diesel: March–April, 1–3c). From mid-October to the end of November, Sydney petrol fell 49c and regional NSW only 38c, and regional prices took 4–7 days longer to fall halfway.
Where a vehicle fills on the road also matters. Among the 22 regional towns with at least six stations, diesel ranged from 2.3c below the Sydney average (Cessnock) to 13.6c above it (Leeton). Wagga Wagga, Goulburn and Wauchope were also at or below Sydney.
*So what:* in a falling market, vehicles on regional routes should fill before leaving the metro areas, and where a top-up is needed, plan it in the cheaper towns.

![Regional pass-through](images/regional_pass_through.png)

**6. For petrol vehicles, E10 is not the bargain it looks.**
E10 was only 2.2c (1.1%) cheaper than U91 at the same station on the same day. The [NSW Government](https://www.nsw.gov.au/topics/e10-fuel/facts) says E10 raises fuel use by roughly 3%. That makes E10 about 2% more expensive per kilometre for vehicles that can use either.

## Recommendations for the operations team

1. **Set the fuel-card network around discount brands.** Before switching cards, compare any card discount with the 6c/L brand gap.
2. **Publish a monthly preferred-station list for each depot,** built from the previous month's FuelCheck prices. In testing this held about 4.7c/L on diesel, roughly $23,000 a year for this fleet.
3. **Drop fill-up timing instructions.** Let drivers refuel when convenient at a preferred station.
4. **Regional routes: fill in the metro area during falling markets,** and plan any top-ups in the towns that price close to Sydney.
5. **Protect the margin with a fuel levy.** Index customer pricing to a published fuel price, because swings in price level are about 18 times larger than the best buying saving.
6. **Petrol vehicles: specify U91 rather than E10,** unless the fleet's own fuel-economy data shows a smaller consumption penalty.

## Key decisions and trade-offs

- **Same postcode, same day comparison.** A raw brand average mixes brand with location, because highway sites are dearer. Comparing within a postcode removes most of that effect. The cost is that postcodes with fewer than 3 stations are dropped, leaving 700 of 970 Sydney petrol stations.
- **Event log to daily price.** FuelCheck only records changes. A price is carried forward for at most 21 days, so stations that stop reporting drop out instead of being counted at an old price.
- **Testing a rule, not just describing a pattern.** Hindsight numbers flatter timing. The backtest buys the same litres under each rule so the comparison is fair, and the station rule is checked on the *following* month.

## Limitations and next steps

- No wholesale (terminal gate) prices in this dataset, so regional pass-through uses Sydney as the benchmark. Adding AIP terminal gate prices would measure retail margins directly.
- Fuel-card discounts, detours and driver time are not in the data; savings are pump-price only. A real rollout would net these off against the gap.
- Prices are posted pump prices, with every station and day weighted equally. FuelCheck has no sales volumes. The fleet's own fuel-card transactions would give a volume-weighted price and its current brand mix.
- Region boundaries are approximated from postcodes.
- One year, with an unusual March spike. Timing may be worth more in a calmer year with regular cycles.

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
| `notebooks/03_station_choice_and_brands.ipynb` | Within-postcode brand premium, stability, out-of-sample station rule, diesel, E10, fleet value |
| `notebooks/04_regional_pass_through.ipynb` | Regional vs Sydney gap in rising and falling markets |
| `sql/brand_premium.sql`, `sql/regional_gap.sql` | The core comparisons in DuckDB SQL, runnable on the parquet panel |
| `src/` | Loading, daily panel and analysis functions |
| `src/dashboard_data.py` | Every dashboard table and headline number, for the latest 12 months |
| `src/refresh_dashboard.py` | One-command monthly refresh: raw files to finished Tableau workbook |
| `dashboard/` | Builds the Tableau workbook and .hyper extracts from the dashboard tables |
| `tableau/dashboard/` | Latest dashboard tables and headline numbers (`kpis.json`) |
| `scripts/make_charts.py` | Rebuilds the charts in `images/` (matplotlib) |

## Run it

```bash
pip install -r requirements.txt
# put the FuelCheck monthly price-history files in data/raw/
python src/refresh_dashboard.py --raw data/raw --out tableau/dashboard   # load, daily panel, dashboard
python scripts/make_charts.py                                             # README charts
```

Data: [NSW FuelCheck price history](https://data.nsw.gov.au/data/dataset/fuel-check), NSW Government. Raw files are not stored in this repository.

---
*Independent project (2026) using public NSW Government data. The fleet is an illustrative scenario.*
