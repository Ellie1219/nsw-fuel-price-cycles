"""Turn price-change events into a daily station x fuel price panel.

FuelCheck only records a row when a station changes its price, so the price
on any day is the last change before the end of that day. Prices older than
MAX_STALE_DAYS are treated as missing (the station may have stopped reporting).

Writes data/processed/daily_prices.parquet and data/processed/stations.csv.
"""
from pathlib import Path

import numpy as np
import pandas as pd

SRC = Path("data/processed/price_changes.parquet")
OUT = Path("data/processed/daily_prices.parquet")
STATIONS = Path("data/processed/stations.csv")
FUELS = ["E10", "U91", "P95", "P98", "DL", "PDL"]
MAX_STALE_DAYS = 21
WARMUP_DAYS = 14   # stations that have not changed price yet in the first two weeks have no known price
KEEP_MONTHS = 12   # the dashboard always shows the latest 12 months

MAJORS = {"7-Eleven", "BP", "Ampol", "Ampol Foodary", "EG Ampol", "Shell",
          "Reddy Express", "Coles Express", "Caltex", "Mobil", "Ampol Breeze"}


def region(postcode: str) -> str:
    """Approximate region from postcode (Greater Sydney / Newcastle / Wollongong / regional)."""
    try:
        p = int(postcode)
    except (TypeError, ValueError):
        return "Regional NSW"
    if 2000 <= p <= 2249 or 2555 <= p <= 2574 or 2740 <= p <= 2786:
        return "Greater Sydney"
    if 2280 <= p <= 2308 or 2320 <= p <= 2323:
        return "Newcastle"
    if 2500 <= p <= 2530:
        return "Wollongong"
    return "Regional NSW"


def brand_group(brand: str) -> str:
    return "Major / convenience chain" if brand in MAJORS else "Independent / discount"


def build():
    ev = pd.read_parquet(SRC)
    ev = ev[ev.fuel.isin(FUELS)].copy()
    ev["date"] = ev.timestamp.dt.normalize()

    st = (ev.sort_values("timestamp")
            .groupby("station_id")
            .agg(station=("station", "last"), suburb=("suburb", "last"),
                 postcode=("postcode", "last"), brand=("brand", "last"))
            .reset_index())
    st["region"] = st.postcode.map(region)
    st["brand_group"] = st.brand.map(brand_group)
    STATIONS.parent.mkdir(parents=True, exist_ok=True)
    st.to_csv(STATIONS, index=False)

    # last price of each day, then forward-fill across the calendar
    last = (ev.sort_values("timestamp")
              .groupby(["station_id", "fuel", "date"]).price.last())
    days = pd.date_range(ev.date.min(), ev.date.max(), freq="D")
    out = []
    for (sid, fuel), s in last.groupby(level=[0, 1]):
        s = s.droplevel([0, 1]).reindex(days)
        changed = s.notna()
        filled = s.ffill(limit=MAX_STALE_DAYS)
        frame = pd.DataFrame({"date": days, "price": filled.values,
                              "changed_today": changed.values})
        frame["station_id"], frame["fuel"] = sid, fuel
        out.append(frame.dropna(subset=["price"]))
    panel = pd.concat(out, ignore_index=True)
    warmup_end = ev.date.min() + pd.Timedelta(days=WARMUP_DAYS)
    window_start = ev.date.max().to_period("M").to_timestamp() - pd.DateOffset(months=KEEP_MONTHS - 1)
    panel = panel[panel.date >= max(warmup_end, window_start)]
    panel = panel.merge(st[["station_id", "brand", "brand_group", "region",
                            "postcode", "suburb"]], on="station_id")
    panel.to_parquet(OUT, index=False)
    print(f"{len(panel):,} station-fuel-days, {panel.station_id.nunique():,} stations")
    print(st.region.value_counts())


if __name__ == "__main__":
    build()
