"""Monthly refresh: new FuelCheck file in, updated Tableau dashboard out.

1. Put the new monthly FuelCheck file (xlsx or csv) in the raw folder.
2. Run:  python src/refresh_dashboard.py --raw <raw folder> --out <dashboard folder>
3. Open <dashboard folder>/fleet_fuel_dashboard.twb in Tableau Public and republish.

The dashboard always covers the latest 12 months found in the raw folder.
"""
import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--raw", default="data/raw", help="folder with the monthly FuelCheck files")
    ap.add_argument("--out", default="tableau/dashboard", help="folder for the dashboard CSVs, extracts and .twb")
    a = ap.parse_args()
    raw = Path(a.raw).expanduser().resolve()
    out = Path(a.out).expanduser().resolve()
    files = sorted(str(f) for f in raw.iterdir()
                   if f.suffix.lower() in (".xlsx", ".csv") and not f.name.startswith("~$"))
    if not files:
        sys.exit(f"No .xlsx or .csv files in {raw}")
    print(f"{len(files)} FuelCheck files in {raw}")
    py = sys.executable
    steps = [[py, "src/load_fuelcheck.py", *files],
             [py, "src/daily_panel.py"],
             [py, "src/dashboard_data.py", str(out)],
             [py, "dashboard/build_fuel.py", str(out)]]
    for cmd in steps:
        print("\n>>", " ".join(Path(c).name if i == 1 else c for i, c in enumerate(cmd[:2])))
        subprocess.run(cmd, cwd=ROOT, check=True)
    print(f"\nDone. Open {out / 'fleet_fuel_dashboard.twb'} in Tableau Public.")


if __name__ == "__main__":
    main()
