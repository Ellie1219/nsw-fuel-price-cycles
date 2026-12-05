"""Combine monthly NSW FuelCheck price-history files into one tidy table.

The monthly exports come as .xlsx or .csv, and some have a few report-title
rows above the header. This script finds the header row, standardises the
columns and writes data/processed/price_changes.parquet.

Usage:  python src/load_fuelcheck.py data/raw/*
"""
import re
import sys
from pathlib import Path

import pandas as pd

COLS = ["ServiceStationName", "Address", "Suburb", "Postcode", "Brand",
        "FuelCode", "PriceUpdatedDate", "Price"]
OUT = Path("data/processed/price_changes.parquet")


def _read_any(path: Path, **kw) -> pd.DataFrame:
    if path.suffix.lower() == ".csv":
        return pd.read_csv(path, **kw)
    return pd.read_excel(path, **kw)


def read_month(path: Path) -> pd.DataFrame:
    """Read one monthly file, skipping any title rows above the header."""
    head = _read_any(path, header=None, nrows=15)
    header_row = head.index[head.iloc[:, 0].astype(str).str.strip()
                            .eq("ServiceStationName")][0]
    df = _read_any(path, skiprows=header_row, dtype={"Postcode": str})
    df.columns = [str(c).strip() for c in df.columns]
    df = df[COLS].copy()
    df["source_file"] = path.name
    return df


def clean(df: pd.DataFrame) -> pd.DataFrame:
    df = df.dropna(subset=["ServiceStationName", "FuelCode", "Price"]).copy()
    df["timestamp"] = pd.to_datetime(df["PriceUpdatedDate"], errors="coerce",
                                     dayfirst=False)
    df = df.dropna(subset=["timestamp"])
    df["price"] = pd.to_numeric(df["Price"], errors="coerce")
    df["postcode"] = df["Postcode"].astype(str).str.extract(r"(\d{4})")[0]
    df["brand"] = df["Brand"].astype(str).str.strip()
    df["fuel"] = df["FuelCode"].astype(str).str.strip().str.upper()
    # One station = name + address (names are sometimes reused across sites)
    df["station"] = df["ServiceStationName"].astype(str).str.strip()
    df["address"] = df["Address"].astype(str).str.strip()
    df["suburb"] = df["Suburb"].astype(str).str.strip().str.title()
    df["station_id"] = (df["station"].str.upper() + " | "
                        + df["address"].str.upper().map(lambda s: re.sub(r"\s+", " ", s)))
    # Keep plausible cents-per-litre prices only
    df = df[df["price"].between(80, 450)]
    out = df[["timestamp", "station_id", "station", "address", "suburb",
              "postcode", "brand", "fuel", "price", "source_file"]]
    return (out.drop_duplicates(["timestamp", "station_id", "fuel", "price"])
               .sort_values(["station_id", "fuel", "timestamp"])
               .reset_index(drop=True))


def main(files):
    frames = [read_month(Path(f)) for f in sorted(files)]
    raw = pd.concat(frames, ignore_index=True)
    df = clean(raw)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(OUT, index=False)
    print(f"raw rows {len(raw):,} -> clean rows {len(df):,}; "
          f"{df.station_id.nunique():,} stations; "
          f"{df.timestamp.min()} to {df.timestamp.max()}")


if __name__ == "__main__":
    main(sys.argv[1:])
