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

# Monthly monitor (Overview tiles): Sydney diesel price, brand gap, regional premium, fleet bill
sys.path.insert(0, "src")
import analysis as A  # noqa: E402
full = A.load_panel()
q = A.within_postcode(full, fuel="DL", region="Greater Sydney")
q["month"] = q.date.dt.to_period("M").dt.to_timestamp()
gm = q.groupby(["month", "brand_group"]).rel_pc.mean().unstack()
gm = (gm["Major / convenience chain"] - gm["Independent / discount"]).rename("brand_gap")
bill = pd.read_csv(out / "fleet_monthly_bill.csv", parse_dates=["month"]).set_index("month")
regm = monthly[monthly.fuel == "Diesel"].assign(month=lambda x: pd.to_datetime(x.month)).set_index("month").regional_premium
mon = pd.concat([bill.diesel_price.rename("sydney_diesel"), gm, regm, bill.bill_k], axis=1).reset_index().rename(columns={"index": "month"})
mon.round(2).to_csv(out / "monthly_monitor.csv", index=False)
print(mon.round(2))

# Diesel daily prices with a month column (lets a click on a month filter the daily line)
dd = daily[(daily.fuel == "Diesel") & daily.region.isin(["Greater Sydney", "Regional NSW"])].copy()
dd["month"] = dd.date.dt.to_period("M").dt.to_timestamp()
dd.to_csv(out / "daily_diesel.csv", index=False)

# Timing strategies with the hindsight benchmark labelled as a ceiling
ts = pd.read_csv(out / "timing_strategies.csv")
ts["strategy"] = ts.strategy.replace({"Cheapest weekday": "Fill on the cheapest weekday",
                                       "3-week-low rule": "Wait for a 3-week price low",
                                       "Perfect hindsight": "Best day each week (only known afterwards)"})
ts.to_csv(out / "timing_strategies_v2.csv", index=False)

# Scorecard with neutral labels (monitoring view)
pl = pd.read_csv(out / "policy_levers.csv")
pl["policy"] = ["Use discount brands instead of majors", "Use last month's cheapest stations", "Fill up in Sydney before regional trips",
                "Fill on the cheapest weekday", "Wait for a 3-week price low"]
pl["verdict"] = ["Saves money", "Overlaps with brand saving", "Saves money", "Small", "Costs money"]
pl.to_csv(out / "policy_levers_v2.csv", index=False)

# Regional towns: diesel price vs the Sydney average on the same day (towns with 6+ stations)
dl = full[full.fuel == "DL"]
syd_day = dl[dl.region == "Greater Sydney"].groupby("date").price.mean().rename("syd")
reg = dl[dl.region == "Regional NSW"].join(syd_day, on="date")
reg["prem"] = reg.price - reg.syd
towns = reg.groupby("suburb").agg(premium=("prem", "mean"), stations=("station_id", "nunique"), days=("date", "nunique")).reset_index()
towns = towns[(towns.stations >= 6) & (towns.days >= 300)].rename(columns={"suburb": "town"})
towns["vs_sydney"] = towns.premium.map(lambda x: "Cheaper than Sydney" if x <= 0 else "Dearer than Sydney")
towns.round(2).to_csv(out / "regional_towns.csv", index=False)
print(towns.sort_values("premium").round(1).to_string())

# Monthly regional premium with plain-English market labels
mr = pd.read_csv(out / "monthly_regional.csv")
mr["market"] = mr.market.map({"Prices falling": "Sydney price fell that month", "Prices rising": "Sydney price rose that month"})
mr.to_csv(out / "monthly_regional_v2.csv", index=False)
