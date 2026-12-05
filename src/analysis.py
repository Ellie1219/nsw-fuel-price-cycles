"""Reusable analysis functions for the NSW fuel price study.

All functions take the daily panel from src/daily_panel.py
(one row per station x fuel x day) and return small tables.
"""
import numpy as np
import pandas as pd
from scipy.signal import find_peaks

PANEL = "data/processed/daily_prices.parquet"
SYD = "Greater Sydney"


def load_panel(path: str = PANEL) -> pd.DataFrame:
    return pd.read_parquet(path)


def market_series(p, fuel="U91", region=SYD):
    """Average pump price across stations, per day."""
    q = p[(p.fuel == fuel) & (p.region == region)]
    return q.groupby("date").price.mean()


def cycle_turning_points(s, prominence=6.0):
    """Peaks and troughs of the market average (cents) with a minimum prominence."""
    pk, _ = find_peaks(s.values, prominence=prominence)
    tr, _ = find_peaks(-s.values, prominence=prominence)
    out = pd.concat([pd.DataFrame({"date": s.index[pk], "type": "peak", "price": s.values[pk]}),
                     pd.DataFrame({"date": s.index[tr], "type": "trough", "price": s.values[tr]})])
    return out.sort_values("date").reset_index(drop=True)


def weekday_effect(s):
    """Average gap (c/L) between each weekday and its centred 7-day mean."""
    dev = (s - s.rolling(7, center=True).mean()).dropna()
    order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    return dev.groupby(dev.index.day_name()).mean().reindex(order)


def hindsight_best_day(s):
    """Within each calendar week: week average minus the cheapest day (perfect foresight)."""
    wk = s.groupby(s.index.to_period("W"))
    return (wk.mean() - wk.min()).mean()


def timing_rule_backtest(s, window=21, band=2.0, max_gap=7, min_gap=3):
    """Compare two refuelling rules for a driver who uses fuel at a steady rate.

    fixed: fill every `max_gap` days.
    low-price: fill early (after at least `min_gap` days) when today's price is
               within `band` c/L of the trailing `window`-day low, otherwise at `max_gap`.
    Litres bought = days since last fill, so both rules buy the same fuel.
    Averaged over all 7 possible start days. Returns average c/L paid.
    """
    def run(rule, start):
        cost = litres = 0.0
        last = s.index[start]
        for i in range(start + 1, len(s)):
            d, px = s.index[i], s.iloc[i]
            gap = (d - last).days
            low = s.iloc[max(0, i - window):i + 1].min()
            go = gap >= max_gap or (rule == "low-price" and gap >= min_gap and px <= low + band)
            if go:
                cost += px * gap
                litres += gap
                last = d
        return cost / litres
    return pd.Series({r: np.mean([run(r, k) for k in range(max_gap)])
                      for r in ["fixed", "low-price"]})


def within_postcode(p, fuel="U91", region=SYD, min_stations=3):
    """Each station's price relative to the average of its postcode on the same day."""
    q = p[(p.fuel == fuel) & (p.region == region)].copy()
    g = q.groupby(["date", "postcode"]).price
    q["pc_avg"] = g.transform("mean")
    q["pc_n"] = g.transform("size")
    q = q[q.pc_n >= min_stations]
    q["rel_pc"] = q.price - q.pc_avg
    return q


def brand_premium(q, min_stations=10):
    """Average within-postcode premium (c/L) by brand."""
    t = (q.groupby(["brand", "brand_group"])
           .agg(premium=("rel_pc", "mean"), stations=("station_id", "nunique"),
                station_days=("rel_pc", "size"))
           .reset_index())
    return t[t.stations >= min_stations].sort_values("premium").reset_index(drop=True)


def brand_stability(q, split="2026-06-01", min_stations=10):
    """Brand premium in each half of the year and the rank correlation between halves."""
    h = (q.assign(half=np.where(q.date < split, "Dec-May", "Jun-Nov"))
           .groupby(["brand", "half"]).rel_pc.mean().unstack())
    keep = q.groupby("brand").station_id.nunique() >= min_stations
    h = h[keep.reindex(h.index).fillna(False)].dropna()
    return h, h.corr(method="spearman").iloc[0, 1]


def last_month_cheapest(q):
    """Out-of-sample test: pick each postcode's cheapest station in month m,
    measure its premium in month m+1."""
    q = q.assign(month=q.date.dt.to_period("M"))
    st = q.groupby(["month", "postcode", "station_id"]).rel_pc.mean().reset_index()
    best = st.loc[st.groupby(["month", "postcode"]).rel_pc.idxmin()]
    nxt = st.assign(month=st.month - 1).rename(columns={"rel_pc": "next_month"})
    j = best.merge(nxt, on=["month", "postcode", "station_id"])
    return pd.Series({"in_month": best.rel_pc.mean(), "next_month": j.next_month.mean(),
                      "postcode_months": len(j)})


def restoration_timing(p, start, end, fuel="U91", region=SYD, jump=8.0):
    """Day each station first priced `jump` c/L above its low in the window,
    relative to the median station (negative = moved earlier)."""
    w = p[(p.fuel == fuel) & (p.region == region) & p.date.between(start, end)].sort_values("date")
    low = w.groupby("station_id").price.transform("min")
    first = w[w.price >= low + jump].groupby("station_id").date.min()
    st = w.drop_duplicates("station_id").set_index("station_id")[["brand", "brand_group"]]
    st["first_rise"] = first
    st["days_vs_market"] = (st.first_rise - st.first_rise.median()).dt.days
    return st.dropna()


def pass_through(p, start, end, fuel="U91"):
    """Average price by region over a falling-price window, and the size of each fall."""
    r = (p[(p.fuel == fuel) & p.date.between(start, end)]
           .groupby(["date", "region"]).price.mean().unstack())
    fall = r.iloc[0] - r.iloc[-1]
    return r, fall


def grade_spread(p, a="E10", b="U91", region=SYD):
    """Average same-station, same-day price gap b - a (c/L) and the average price of b."""
    q = p[(p.region == region) & p.fuel.isin([a, b])]
    w = q.pivot_table(index=["station_id", "date"], columns="fuel", values="price").dropna()
    return (w[b] - w[a]).mean(), w[b].mean()
