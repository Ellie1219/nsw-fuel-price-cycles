"""Extra tables for the policy dashboard (scorecard, diesel vs U91 cycle check).

Usage: python3 src/export_policy_data.py <output_dir>
Reads data/processed/daily_prices.parquet and the tables written by export_dashboard.py.
"""
import sys
from pathlib import Path
import pandas as pd

out = Path(sys.argv[1])
panel = pd.read_parquet("data/processed/daily_prices.parquet",
                        columns=["date", "price", "station_id", "fuel", "region"])
levers = pd.read_csv(out / "levers_v2.csv")
gap = pd.read_csv(out / "brand_gap_by_region.csv")
monthly = pd.read_csv(out / "monthly_regional.csv")

dsl = levers[levers.fuel == "Diesel"].set_index("lever").cents_per_litre
gap_d = gap[gap.fuel == "Diesel"].set_index("region").gap
reg_prem = monthly[monthly.fuel == "Diesel"].regional_premium.mean()

# Scorecard: c/L for metro and regional litres; the dashboard turns these into $ a year
# with the fleet assumptions (parameters). apply_major: scales with the share bought at majors today.
# apply_fill: scales with the share of regional litres that can be bought in Sydney instead.
rows = [
    ("Fuel card: discount brands first", 1, gap_d["Greater Sydney"], gap_d["Regional NSW"], 1, 0, "Do"),
    ("Monthly preferred-station list", 2, dsl["Monthly preferred-station list"], 0.0, 0, 0, "Do instead (overlaps brand rule)"),
    ("Regional runs: fill in Sydney first", 3, 0.0, reg_prem, 0, 1, "Do"),
    ("Pick the cheapest weekday", 4, dsl["Cheapest weekday on average"], 0.0, 0, 0, "Don't: too small"),
    ("Time fills to the price cycle", 5, dsl["Timing rule vs weekly fill"], 0.0, 0, 0, "Don't: costs money"),
]
pd.DataFrame(rows, columns=["policy", "order", "cpl_metro", "cpl_regional", "apply_major", "apply_fill", "verdict"]) \
  .round(2).to_csv(out / "policy_levers.csv", index=False)

# Station-level price hikes (5c+ in one day), Greater Sydney, diesel vs U91
syd = panel[(panel.region == "Greater Sydney") & panel.fuel.isin(["DL", "U91"])].sort_values(["fuel", "station_id", "date"])
g = syd.groupby(["fuel", "station_id"])
syd = syd.assign(chg=g.price.diff(), gap=g.date.diff().dt.days)
syd = syd[syd.gap == 1]
syd["month"] = syd.date.dt.to_period("M").dt.to_timestamp()
hikes = (syd.assign(hike=syd.chg >= 5).groupby(["month", "fuel"]).hike.mean() * 100).round(2).reset_index()
hikes["fuel"] = hikes.fuel.map({"DL": "Diesel", "U91": "Petrol U91"})
hikes["month_label"] = hikes.month.dt.strftime("%b %Y")
hikes["m_order"] = hikes.month.rank(method="dense").astype(int)
hikes["calm"] = hikes.month.lt("2026-03-01").map({True: "Calm (before March spike)", False: "After"})
hikes.rename(columns={"hike": "pct_hike"}).to_csv(out / "hikes_by_month.csv", index=False)

# Calm months (before the March spike): Sydney daily average, both fuels
daily = pd.read_csv(out / "daily_prices.csv", parse_dates=["date"])
calm = daily[(daily.region == "Greater Sydney") & (daily.date < "2026-03-01")]
calm.to_csv(out / "cycle_window.csv", index=False)
print(pd.read_csv(out / "policy_levers.csv")); print(hikes.pivot(index="month", columns="fuel", values="hike"))
print(calm.groupby("fuel").avg_price.agg(["min", "max", "std"]).round(1))
