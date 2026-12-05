# Tableau dashboard: build spec

Four small extracts in this folder feed the dashboard. They are produced by `python src/export_tableau.py`.

| File | Grain | Key fields |
|---|---|---|
| `daily_region_prices.csv` | day × region × fuel | `date`, `region`, `fuel`, `avg_price`, `stations` |
| `station_summary.csv` | station × fuel (U91, diesel), ≥ 60 days in a postcode with ≥ 3 stations | `fuel`, `station`, `brand`, `brand_group`, `suburb`, `postcode`, `region`, `avg_price`, `premium_vs_postcode`, `pct_days_below_postcode_avg` |
| `brand_premium_sydney.csv` | fuel × brand (Greater Sydney, ≥ 10 sites) | `fuel`, `brand`, `brand_group`, `premium`, `stations` |
| `savings_levers.csv` | lever × fuel | `lever`, `fuel`, `cents_per_litre`, `lever_type` |

## Layout (one dashboard, 1200 × 800)

**Top row: three KPI tiles**
1. "Discount vs major, same postcode": 6.0 c/L
2. "Best day of week, perfect hindsight": 4.0 c/L
3. "Regional premium after the Nov fall": 12.0 c/L

**Left, top: price path** (`daily_region_prices`)
- Line chart, `date` on columns, `AVG(avg_price)` on rows, `region` on colour (Greater Sydney blue `#257de0`, Regional NSW grey `#b0b0b0`, hide Newcastle and Wollongong by default).
- Filter: `fuel` (single value, default U91).
- Shaded band 15 Dec – 1 Mar labelled "classic cycle period" (reference band on date).

**Right, top: brand premium** (`brand_premium_sydney`)
- Horizontal bars sorted ascending by `premium`; colour by `brand_group` (independent blue, major grey); zero line.
- Tooltip: brand, premium, number of stations.

**Bottom: station map** (`station_summary`)
- Set `postcode` geographic role to *ZIP Code/Postcode* (Australia). Plot `AVG(premium_vs_postcode)` by postcode, or use symbols per station sized by `days`.
- Diverging colour centred at 0: blue = cheaper than neighbours, orange = dearer, grey midpoint.
- Filters: `region`, `brand_group`, `brand`.
- Tooltip: station, brand, suburb, `premium_vs_postcode`, `pct_days_below_postcode_avg`.

**Dashboard action:** clicking a brand bar filters the map to that brand.

**Caption under the title:** "NSW FuelCheck, 15 Dec 2025 – 30 Nov 2026. Premium = station price minus the average of other stations in the same postcode on the same day."
