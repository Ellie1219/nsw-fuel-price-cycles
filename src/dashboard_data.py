"""Tables and headline numbers for the Tableau dashboard, for the latest 12 months.

Every date window and headline number is worked out from the data, so the
dashboard can be rebuilt each month when a new FuelCheck file arrives.

Usage: python src/dashboard_data.py <output_dir>
Reads data/processed/daily_prices.parquet (src/daily_panel.py).
Writes the dashboard CSVs and kpis.json to <output_dir>.
"""
import json
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import analysis as A  # noqa: E402

warnings.filterwarnings("ignore", message="obj.round has no effect")
FUELS = {"DL": "Diesel", "U91": "Petrol U91"}
REGIONS = ["Greater Sydney", "Regional NSW", "Newcastle"]   # Wollongong has too few diesel brands
SYD = "Greater Sydney"
CALM_RANGE = 10.0        # a month is "calm" if the Sydney diesel average moved less than this (c/L) within it
HIKE = 5.0               # an overnight rise of at least this many c/L counts as a price jump
MIN_TOWN_STATIONS = 6


def month_label(ts):
    return pd.Timestamp(ts).strftime("%b %Y")


def span_label(a, b):
    a, b = pd.Timestamp(a), pd.Timestamp(b)
    return f"{a:%b} – {b:%b %Y}" if a.year == b.year else f"{a:%b %Y} – {b:%b %Y}"


def build(out: Path):
    out.mkdir(parents=True, exist_ok=True)
    p = A.load_panel()
    p = p[p.fuel.isin(FUELS)].copy()
    p["month"] = p.date.dt.to_period("M").dt.to_timestamp()
    months = sorted(p.month.unique())
    first, last = months[0], months[-1]
    k = {"period": span_label(first, last), "latest_month": month_label(last),
         "stations": int(p.station_id.nunique())}

    # Daily average price by region and fuel
    d = (p.groupby(["date", "region", "fuel"])
          .agg(avg_price=("price", "mean"), stations=("station_id", "nunique")).reset_index())
    d["fuel"] = d.fuel.map(FUELS)
    d["month"] = d.date.dt.to_period("M").dt.to_timestamp()
    d.round(2).to_csv(out / "daily_prices.csv", index=False)
    d[(d.fuel == "Diesel") & d.region.isin([SYD, "Regional NSW"])].round(2).to_csv(out / "daily_diesel.csv", index=False)

    # Monthly regional premium (Regional NSW minus Sydney) and the direction of the Sydney market
    m = d.groupby(["month", "fuel", "region"]).avg_price.mean().unstack()[[SYD, "Regional NSW"]].reset_index()
    m["regional_premium"] = m["Regional NSW"] - m[SYD]
    m["syd_change"] = m.groupby("fuel")[SYD].diff()
    m = m.dropna(subset=["syd_change"])
    m["market"] = np.where(m.syd_change < 0, "Sydney price fell that month", "Sydney price rose that month")
    m = m.rename(columns={SYD: "sydney_price", "Regional NSW": "regional_price"})
    m.round(2).to_csv(out / "monthly_regional_v2.csv", index=False)
    md = m[m.fuel == "Diesel"]
    k["regional_avg"] = round(md.regional_premium.mean(), 1)
    k["regional_latest"] = round(md.regional_premium.iloc[-1], 1)
    k["regional_months"] = span_label(md.month.min(), md.month.max())

    # Brand premium, cheapest stations, brand gap (diesel and petrol, by region)
    brands, stations, gaps = [], [], []
    wp = {}
    for f, fl in FUELS.items():
        for r in REGIONS:
            q = A.within_postcode(p, fuel=f, region=r)
            if q.empty:
                continue
            wp[(f, r)] = q
            brands.append(A.brand_premium(q, min_stations=5 if r == "Newcastle" else 10).assign(fuel=fl, region=r))
            st = (q.groupby(["station_id", "brand", "suburb"])
                    .agg(premium=("rel_pc", "mean"), days=("price", "size"),
                         pct_days_cheaper=("rel_pc", lambda x: (x < 0).mean() * 100)).reset_index())
            st = st[st.days >= 180].sort_values("premium").head(10).copy()
            name = st.station_id.str.split(" | ", regex=False).str[0].str.title().str.replace(" Petroleum", "")
            st["station"] = [n if s.lower() in n.lower() else f"{n} · {s.title()}" for n, s in zip(name, st.suburb)]
            st["cents_below"] = -st.premium
            st["rank"] = range(1, len(st) + 1)
            stations.append(st.assign(fuel=fl, region=r, series="Top 10"))
            g = q.groupby("brand_group").rel_pc.mean()
            gaps.append({"fuel": fl, "region": r, "gap": g["Major / convenience chain"] - g["Independent / discount"]})
    pd.concat(brands)[["fuel", "region", "brand", "brand_group", "premium", "stations", "station_days"]].round(2) \
      .to_csv(out / "brand_premium.csv", index=False)
    pd.concat(stations)[["fuel", "region", "rank", "station", "brand", "cents_below", "pct_days_cheaper", "days", "series"]] \
      .round(1).to_csv(out / "top_stations.csv", index=False)
    gap = pd.DataFrame(gaps).set_index(["fuel", "region"]).gap
    k["brand_gap"] = round(gap["Diesel", SYD], 1)
    k["brand_gap_regional"] = round(gap["Diesel", "Regional NSW"], 2)

    # Brand gap by month (Sydney diesel)
    q = wp[("DL", SYD)].assign(month=lambda x: x.date.dt.to_period("M").dt.to_timestamp())
    gm = q.groupby(["month", "brand_group"]).rel_pc.mean().unstack()
    gm = (gm["Major / convenience chain"] - gm["Independent / discount"]).rename("brand_gap").reset_index()
    gm.round(2).to_csv(out / "monthly_monitor.csv", index=False)
    k["brand_gap_latest"] = round(gm.brand_gap.iloc[-1], 1)

    # Is the brand ranking stable? First half of the window vs second half
    split = pd.Timestamp(months[len(months) // 2])
    h1 = f"{pd.Timestamp(first):%b}–{(split - pd.offsets.MonthBegin(1)):%b}"
    h2 = f"{split:%b}–{pd.Timestamp(last):%b}"
    qs = wp[("DL", SYD)].assign(half=lambda x: np.where(x.date < split, h1, h2))
    hv = qs.groupby(["brand", "half"]).rel_pc.mean().unstack()
    keep = qs.groupby("brand").station_id.nunique() >= 10
    hv = hv[keep.reindex(hv.index).fillna(False)].dropna()
    k["rank_corr"] = round(hv.corr(method="spearman").iloc[0, 1], 2)
    hv.reset_index().melt(id_vars="brand", var_name="half", value_name="premium").assign(fuel="Diesel") \
      .round(2).to_csv(out / "brand_halves.csv", index=False)
    k["half1"], k["half2"] = h1, h2

    # Station rule tested out of sample: last month's cheapest station, next month
    k["cheapest_next"] = round(-A.last_month_cheapest(wp[("DL", SYD)]).next_month, 1)

    # Timing: weekday, 3-week-low rule, hindsight (Sydney market average)
    strat, levers = [], {}
    for f, fl in FUELS.items():
        s = A.market_series(p, f)
        wd = A.weekday_effect(s)
        bt = A.timing_rule_backtest(s)
        vals = {"Fill on the cheapest weekday": (1, "Rule", wd.max() - wd.min()),
                "Wait for a 3-week price low": (2, "Rule", bt["fixed"] - bt["low-price"]),
                "Best day of each week (in hindsight)": (3, "Benchmark", A.hindsight_best_day(s))}
        for name, (o, kind, v) in vals.items():
            strat.append({"fuel": fl, "strategy": name, "order": o, "kind": kind, "cents_per_litre": round(v, 2)})
        levers[f] = {n: v[2] for n, v in vals.items()}
    pd.DataFrame(strat).to_csv(out / "timing_strategies_v2.csv", index=False)
    k["timing_rule"] = round(levers["DL"]["Wait for a 3-week price low"], 1)

    # Calm months: the Sydney diesel average moved less than CALM_RANGE within the month
    s = A.market_series(p, "DL")
    rng = s.groupby(s.index.to_period("M")).agg(lambda x: x.max() - x.min())
    calm = [m_.to_timestamp() for m_, v in rng.items() if v < CALM_RANGE]
    if not calm:                                   # fall back to the quietest month
        calm = [rng.idxmin().to_timestamp()]
    # longest run of consecutive calm months (latest wins a tie) for the daily chart
    runs, cur = [], [calm[0]]
    for a, b in zip(calm, calm[1:]):
        if b == a + pd.offsets.MonthBegin(1):
            cur.append(b)
        else:
            runs.append(cur); cur = [b]
    runs.append(cur)
    run = max(runs, key=lambda r_: (len(r_), r_[-1]))
    run_end = run[-1] + pd.offsets.MonthEnd(0)
    cw = d[(d.region == SYD) & (d.date >= run[0]) & (d.date <= run_end)]
    cw.round(2).to_csv(out / "cycle_window.csv", index=False)
    r_ = cw.groupby("fuel").avg_price.agg(lambda x: x.max() - x.min())
    k["calm_run"] = span_label(run[0], run[-1])
    k["calm_months"] = ", ".join(f"{c:%b}" for c in calm)
    k["range_diesel"], k["range_petrol"] = round(r_["Diesel"]), round(r_["Petrol U91"])

    # Overnight price jumps per station, by month (Sydney, diesel vs petrol)
    syd = p[p.region == SYD].sort_values(["fuel", "station_id", "date"])
    g = syd.groupby(["fuel", "station_id"])
    syd = syd.assign(chg=g.price.diff(), gap=g.date.diff().dt.days)
    syd = syd[syd.gap == 1]
    hk = (syd.assign(hike=syd.chg >= HIKE).groupby(["month", "fuel"]).hike.mean() * 100).reset_index()
    hk["fuel"] = hk.fuel.map(FUELS)
    hk["month_label"] = hk.month.dt.strftime("%b %Y")
    hk["m_order"] = hk.month.rank(method="dense").astype(int)
    hk["calm"] = np.where(hk.month.isin(calm), "Calm month", "Market move")
    hk.rename(columns={"hike": "pct_hike"}).round(2).to_csv(out / "hikes_by_month.csv", index=False)
    hc = hk[hk.month.isin(calm)].groupby("fuel").hike.mean()
    k["hike_diesel"], k["hike_petrol"] = round(hc["Diesel"], 1), round(hc["Petrol U91"], 1)

    # Regional towns: diesel vs the Sydney average on the same day
    dl = p[p.fuel == "DL"]
    syd_day = dl[dl.region == SYD].groupby("date").price.mean().rename("syd")
    reg = dl[dl.region == "Regional NSW"].join(syd_day, on="date")
    reg["prem"] = reg.price - reg.syd
    n_days = reg.date.nunique()
    towns = reg.groupby("suburb").agg(premium=("prem", "mean"), stations=("station_id", "nunique"),
                                      days=("date", "nunique")).reset_index()
    towns = towns[(towns.stations >= MIN_TOWN_STATIONS) & (towns.days >= 0.85 * n_days)].rename(columns={"suburb": "town"})
    towns["vs_sydney"] = np.where(towns.premium <= 0, "Cheaper than Sydney", "Dearer than Sydney")
    towns.round(2).to_csv(out / "regional_towns.csv", index=False)
    k["town_min"], k["town_max"] = round(towns.premium.min(), 1), round(towns.premium.max(), 1)
    k["towns"] = int(len(towns))

    # Savings scorecard (c/L for Sydney and regional litres; the dashboard turns these into $ a year)
    pl = pd.DataFrame([
        ("Use discount brands instead of majors", 1, k["brand_gap"], k["brand_gap_regional"], 1, 0, "Saves money"),
        ("Use last month's cheapest stations", 2, k["cheapest_next"], 0.0, 0, 0, "Overlaps with brand saving"),
        ("Fill up in Sydney before regional trips", 3, 0.0, k["regional_avg"], 0, 1, "Saves money"),
        ("Fill on the cheapest weekday", 4, levers["DL"]["Fill on the cheapest weekday"], 0.0, 0, 0, "Small"),
        ("Wait for a 3-week price low", 5, levers["DL"]["Wait for a 3-week price low"], 0.0, 0, 0, None),
    ], columns=["policy", "order", "cpl_metro", "cpl_regional", "apply_major", "apply_fill", "verdict"])
    pl["verdict"] = pl.verdict.fillna(pd.Series(np.where(pl.cpl_metro < 0, "Costs money", "Small"), index=pl.index))
    pl.round(2).to_csv(out / "policy_levers_v2.csv", index=False)

    (out / "kpis.json").write_text(json.dumps(k, indent=2, default=float))
    print(json.dumps(k, indent=2, default=float))


if __name__ == "__main__":
    build(Path(sys.argv[1] if len(sys.argv) > 1 else "tableau/dashboard"))
