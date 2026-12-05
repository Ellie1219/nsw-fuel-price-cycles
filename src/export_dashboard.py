"""Extracts for the multi-page Tableau dashboard (tableau/dashboard/)."""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
sys.path.insert(0, "src")
import analysis as A  # noqa: E402

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "tableau/dashboard")
OUT.mkdir(parents=True, exist_ok=True)
FUELS = {"DL": "Diesel", "U91": "Petrol U91"}
REGIONS = ["Greater Sydney", "Regional NSW", "Newcastle"]  # Wollongong has too few diesel brands
FLEET_LITRES = 500_000  # illustrative fleet: 180 diesel vans

p = A.load_panel()
p = p[p.fuel.isin(FUELS)]

# 1. Daily average price by region and fuel
d = p.groupby(["date", "region", "fuel"]).agg(avg_price=("price", "mean"), stations=("station_id", "nunique")).reset_index()
d["fuel"] = d.fuel.map(FUELS)
d.assign(avg_price=d.avg_price.round(2)).to_csv(OUT / "daily_prices.csv", index=False)

# 2. Monthly regional premium (Regional NSW minus Sydney) and market direction
m = d.assign(month=d.date.dt.to_period("M").dt.to_timestamp()).groupby(["month", "fuel", "region"]).avg_price.mean().unstack()
m = m[["Greater Sydney", "Regional NSW"]].reset_index()
m["regional_premium"] = m["Regional NSW"] - m["Greater Sydney"]
m["syd_change"] = m.groupby("fuel")["Greater Sydney"].diff()
m["market"] = m.syd_change.map(lambda x: "Prices falling" if x < 0 else "Prices rising")
m = m.dropna(subset=["syd_change"])
m.rename(columns={"Greater Sydney": "sydney_price", "Regional NSW": "regional_price"}).round(2).to_csv(OUT / "monthly_regional.csv", index=False)

# 3. Brand premium and top stations, by fuel and region
brands, stations = [], []
for f, fl in FUELS.items():
    for r in REGIONS:
        q = A.within_postcode(p, fuel=f, region=r)
        if q.empty:
            continue
        b = A.brand_premium(q, min_stations=5 if r == "Newcastle" else 10).assign(fuel=fl, region=r)
        brands.append(b)
        st = (q.groupby(["station_id", "brand", "suburb"])
                .agg(premium=("rel_pc", "mean"), days=("price", "size"),
                     pct_days_cheaper=("rel_pc", lambda x: (x < 0).mean() * 100)).reset_index())
        st = st[st.days >= 180].sort_values("premium").head(10).copy()
        name = st.station_id.str.split(" | ", regex=False).str[0].str.title().str.replace(" Petroleum", "")
        st["station"] = [n if s.lower() in n.lower() else f"{n} · {s.title()}" for n, s in zip(name, st.suburb)]
        st["cents_below"] = -st.premium
        st["rank"] = range(1, len(st) + 1)
        stations.append(st.assign(fuel=fl, region=r))
grp = []
for f, fl in FUELS.items():
    for r in REGIONS:
        q = A.within_postcode(p, fuel=f, region=r)
        g = q.groupby("brand_group").rel_pc.mean()
        grp.append({"fuel": fl, "region": r, "gap": g["Major / convenience chain"] - g["Independent / discount"]})
pd.DataFrame(grp).round(2).to_csv(OUT / "brand_gap_by_region.csv", index=False)
pd.concat(brands)[["fuel", "region", "brand", "brand_group", "premium", "stations", "station_days"]].round(2).to_csv(OUT / "brand_premium.csv", index=False)
pd.concat(stations).assign(series="Top 10")[["fuel", "region", "rank", "station", "brand", "cents_below", "pct_days_cheaper", "days", "series"]].round(1).to_csv(OUT / "top_stations.csv", index=False)

# 4. Weekday effect and timing rule (Greater Sydney)
wk, rules = [], []
for f, fl in FUELS.items():
    s = A.market_series(p, f)
    w = A.weekday_effect(s).rename("cents_vs_week").reset_index().rename(columns={"index": "weekday", "date": "weekday"})
    w["day_order"] = range(1, 8)
    wk.append(w.assign(fuel=fl, series="Weekday"))
    bt = A.timing_rule_backtest(s)
    rules += [{"fuel": fl, "rule": "Fill every 7 days", "order": 1, "avg_paid": bt["fixed"]},
              {"fuel": fl, "rule": "Fill when near 3-week low", "order": 2, "avg_paid": bt["low-price"]}]
pd.concat(wk).round(2).to_csv(OUT / "weekday_effect.csv", index=False)
rules = pd.DataFrame(rules)
rules["cents_vs_weekly"] = rules.avg_paid - rules.fuel.map(rules[rules.order == 1].set_index("fuel").avg_paid)
rules.round(2).to_csv(OUT / "timing_rules.csv", index=False)

# 5. Fleet budget: monthly diesel bill at Sydney average price, and $ value of each lever
s = A.market_series(p, "DL")
mb = s.groupby(s.index.to_period("M")).mean().rename("diesel_price").reset_index()
mb["month"] = mb.date.dt.to_timestamp() if "date" in mb else mb.iloc[:, 0].dt.to_timestamp()
mb = mb[["month", "diesel_price"]]
mb["litres"] = FLEET_LITRES / 12
mb["fuel_bill"] = mb.diesel_price / 100 * mb.litres
mb["bill_k"] = (mb.fuel_bill / 1000).round(1)
mb["series"] = "Monthly bill"
mb.round(0).to_csv(OUT / "fleet_monthly_bill.csv", index=False)
lev = pd.read_csv("tableau/savings_levers.csv")
lev = lev[lev.fuel == "Diesel"].copy()
NAMES = {"1": "Discount brands", "2": "Preferred-station list", "3": "Best weekday (hindsight)",
         "4": "Cheapest weekday", "5": "Timing rule"}
lev["order"] = lev.lever.str[0].astype(int)
lev["lever"] = lev.lever.str[0].map(NAMES)
lev["dollars_per_year"] = lev.cents_per_litre / 100 * FLEET_LITRES
lev["dollars_k"] = (lev.dollars_per_year / 1000).round(1)
lev.round(2).to_csv(OUT / "fleet_lever_value.csv", index=False)
for f in sorted(OUT.glob("*.csv")):
    print(f.name, sum(1 for _ in open(f)) - 1)

# 6. Brand premium in each half of the year (Greater Sydney): is the ranking stable?
hs = []
for f, fl in FUELS.items():
    h, rho = A.brand_stability(A.within_postcode(p, fuel=f))
    h = h.reset_index().melt(id_vars="brand", var_name="half", value_name="premium")
    hs.append(h.assign(fuel=fl, rank_corr=round(rho, 2)))
pd.concat(hs).round(2).to_csv(OUT / "brand_halves.csv", index=False)

# 7. Day-to-day change in the Sydney average price
BINS = [-np.inf, -6, -3, -1, 1, 3, 6, np.inf]
LABELS = ["Fell 6¢+", "Fell 3–6¢", "Fell 1–3¢", "Within ±1¢", "Rose 1–3¢", "Rose 3–6¢", "Rose 6¢+"]
ch = []
for f, fl in FUELS.items():
    dchg = A.market_series(p, f).diff().dropna()
    c = pd.cut(dchg, BINS, labels=LABELS).value_counts().reindex(LABELS)
    ch.append(pd.DataFrame({"fuel": fl, "change": LABELS, "bin_order": range(1, 8), "days": c.values,
                            "direction": ["Fell"] * 3 + ["Flat"] + ["Rose"] * 3}))
pd.concat(ch).to_csv(OUT / "daily_change_hist.csv", index=False)

# 8. Timing strategies vs filling every 7 days (c/L saved; negative = cost more)
lv2 = pd.read_csv("tableau/savings_levers.csv")
lv2 = lv2[lv2.lever.str[0].isin(["3", "4", "5"])].copy()
lv2["strategy"] = lv2.lever.str[0].map({"3": "Perfect hindsight", "4": "Cheapest weekday",
                                         "5": "3-week-low rule"})
lv2["order"] = lv2.lever.str[0].map({"3": 3, "4": 1, "5": 2})
lv2["kind"] = lv2.lever.str[0].map({"3": "Benchmark", "4": "Rule", "5": "Rule"})
lv2["fuel"] = lv2.fuel.replace({"Petrol (U91)": "Petrol U91"})
lv2[["fuel", "strategy", "order", "kind", "cents_per_litre"]].to_csv(OUT / "timing_strategies.csv", index=False)
w = pd.concat(hs).pivot_table(index=["fuel", "brand"], columns="half", values="premium").reset_index()
w.columns = ["fuel", "brand", "dec_may", "jun_nov"]
w = w.merge(pd.concat(brands)[["brand", "brand_group"]].drop_duplicates(), on="brand", how="left")
w.round(2).to_csv(OUT / "brand_halves_wide.csv", index=False)
