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

# 2. One row per station: U91 price level and premium vs its postcode (all regions)
frames = [A.within_postcode(p, region=r) for r in p.region.unique()]
import pandas as pd  # noqa: E402
q = pd.concat(frames)
st = (q.groupby(["station_id", "brand", "brand_group", "region", "suburb", "postcode"])
        .agg(avg_u91=("price", "mean"), premium_vs_postcode=("rel_pc", "mean"),
             days=("price", "size"),
             pct_days_below_postcode_avg=("rel_pc", lambda x: (x < 0).mean() * 100))
        .reset_index())
st["station"] = st.station_id.str.split(" | ", regex=False).str[0].str.title()
st = st.drop(columns="station_id").round(2)
st = st[st.days >= 60]
st[["station", "brand", "brand_group", "suburb", "postcode", "region", "avg_u91",
    "premium_vs_postcode", "pct_days_below_postcode_avg", "days"]].to_csv(
    OUT / "station_u91_summary.csv", index=False)

# 3. Brand premium (Greater Sydney)
A.brand_premium(A.within_postcode(p)).round(2).to_csv(OUT / "brand_premium_sydney.csv", index=False)
for f in sorted(OUT.glob("*.csv")):
    print(f, sum(1 for _ in open(f)) - 1, "rows", f.stat().st_size // 1024, "KB")
