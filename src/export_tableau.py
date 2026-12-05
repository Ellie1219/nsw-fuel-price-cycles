"""Write the small, Tableau-ready extracts in tableau/ from the daily panel."""
import sys
from pathlib import Path

sys.path.insert(0, "src")
import analysis as A  # noqa: E402

OUT = Path("tableau")
OUT.mkdir(exist_ok=True)

p = A.load_panel()

# 1. Daily average price by region and fuel
daily = (p.groupby(["date", "region", "fuel"])
          .agg(avg_price=("price", "mean"), stations=("station_id", "nunique"))
          .reset_index())
daily["avg_price"] = daily.avg_price.round(2)
daily.to_csv(OUT / "daily_region_prices.csv", index=False)

# 2. One row per station and fuel (petrol U91, diesel DL): price level and premium vs its postcode
import pandas as pd  # noqa: E402
rows = []
for fuel in ["U91", "DL"]:
    q = pd.concat([A.within_postcode(p, fuel=fuel, region=r) for r in p.region.unique()])
    st = (q.groupby(["station_id", "brand", "brand_group", "region", "suburb", "postcode"])
            .agg(avg_price=("price", "mean"), premium_vs_postcode=("rel_pc", "mean"),
                 days=("price", "size"),
                 pct_days_below_postcode_avg=("rel_pc", lambda x: (x < 0).mean() * 100))
            .reset_index())
    st["fuel"] = fuel
    rows.append(st[st.days >= 60])
st = pd.concat(rows)
st["station"] = st.station_id.str.split(" | ", regex=False).str[0].str.title()
st = st.round(2)
st[["fuel", "station", "brand", "brand_group", "suburb", "postcode", "region", "avg_price",
    "premium_vs_postcode", "pct_days_below_postcode_avg", "days"]].to_csv(
    OUT / "station_summary.csv", index=False)

# 3. Brand premium (Greater Sydney), petrol and diesel
bp = pd.concat([A.brand_premium(A.within_postcode(p, fuel=f)).assign(fuel=f) for f in ["U91", "DL"]])
bp.round(2)[["fuel", "brand", "brand_group", "premium", "stations", "station_days"]].to_csv(
    OUT / "brand_premium_sydney.csv", index=False)
for f in sorted(OUT.glob("*.csv")):
    print(f, sum(1 for _ in open(f)) - 1, "rows", f.stat().st_size // 1024, "KB")

# 4. Savings by lever, petrol and diesel (the headline comparison)
LEVERS = ["1 Discount brand vs major (same postcode)", "2 Monthly preferred-station list",
          "3 Best day of week (hindsight)", "4 Cheapest weekday on average", "5 Timing rule vs every 7 days"]
out = []
for fuel, label in [("U91", "Petrol (U91)"), ("DL", "Diesel")]:
    q = A.within_postcode(p, fuel=fuel)
    s = A.market_series(p, fuel)
    g = q.groupby("brand_group").rel_pc.mean()
    wd = A.weekday_effect(s)
    bt = A.timing_rule_backtest(s)
    vals = [g["Major / convenience chain"] - g["Independent / discount"], -A.last_month_cheapest(q).next_month,
            A.hindsight_best_day(s), wd.max() - wd.min(), bt["fixed"] - bt["low-price"]]
    out += [{"lever": l, "fuel": label, "cents_per_litre": round(v, 2),
             "lever_type": "Station choice" if i < 2 else "Timing"} for i, (l, v) in enumerate(zip(LEVERS, vals))]
pd.DataFrame(out).to_csv(OUT / "savings_levers.csv", index=False)
print(pd.DataFrame(out))
