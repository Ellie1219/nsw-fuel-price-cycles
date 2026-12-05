"""Build the README charts in images/ from the daily panel."""
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import numpy as np
import pandas as pd

sys.path.insert(0, "src")
import analysis as A  # noqa: E402

BLUE, GREY, TEXT, TEXT2 = "#257de0", "#b0b0b0", "#191919", "#666666"
DARK = "#0e3d7e"
plt.rcParams.update({"font.size": 10, "axes.edgecolor": GREY, "axes.labelcolor": TEXT2,
                     "xtick.color": TEXT2, "ytick.color": TEXT2, "axes.spines.top": False,
                     "axes.spines.right": False, "figure.dpi": 150})
OUT = Path("images")
OUT.mkdir(exist_ok=True)


def title(ax, t, sub=None):
    ax.set_title(t, loc="left", fontsize=12, color=TEXT, fontweight="bold", pad=22 if sub else 8)
    if sub:
        ax.text(0, 1.02, sub, transform=ax.transAxes, color=TEXT2, fontsize=9)


def lever_values(p, fuel):
    q = A.within_postcode(p, fuel=fuel)
    s = A.market_series(p, fuel)
    bt = A.timing_rule_backtest(s)
    grp = q.groupby("brand_group").rel_pc.mean()
    wd = A.weekday_effect(s)
    return [grp["Major / convenience chain"] - grp["Independent / discount"],
            -A.last_month_cheapest(q).next_month,
            A.hindsight_best_day(s),
            wd.max() - wd.min(),
            bt["fixed"] - bt["low-price"]]


def levers(p, q):
    labels = ["Discount brand instead of a major,\nsame postcode",
              "Preferred station = last month's\ncheapest in the postcode",
              "Cheapest day of the week\n(perfect hindsight)",
              "Cheapest weekday on average",
              "'Buy near the 3-week low'\ntiming rule vs every 7 days"]
    df = pd.DataFrame({"lever": labels, "Petrol (U91)": lever_values(p, "U91"),
                       "Diesel": lever_values(p, "DL")})
    fig, ax = plt.subplots(figsize=(8.5, 4.6))
    y = np.arange(len(df))[::-1]
    h = 0.36
    for k, (col, c) in enumerate([("Petrol (U91)", BLUE), ("Diesel", DARK)]):
        ax.barh(y + (h / 2 if k == 0 else -h / 2), df[col], height=h, color=c, label=col)
        for yy, v in zip(y + (h / 2 if k == 0 else -h / 2), df[col]):
            ax.text(v + (0.12 if v >= 0 else -0.12), yy, f"{v:+.1f}c", va="center",
                    ha="left" if v >= 0 else "right", color=TEXT, fontsize=8.5)
    ax.axhspan(2.5, 4.6, color="#f2f7fd", lw=0, zorder=0)
    ax.text(7.4, 4.45, "station choice", ha="right", color=DARK, fontsize=8.5)
    ax.text(7.4, 2.3, "timing", ha="right", color=TEXT2, fontsize=8.5)
    ax.set_yticks(y); ax.set_yticklabels(df.lever)
    ax.axvline(0, color=TEXT2, lw=0.8)
    ax.set_xlabel("Cents per litre saved (Greater Sydney, Dec 2025 - Nov 2026)")
    ax.set_xlim(-2.5, 7.5)
    ax.legend(frameon=False, loc="lower right")
    title(ax, "Where the fleet fills saves more than when it fills",
          "Same pattern for petrol and diesel")
    fig.tight_layout()
    fig.savefig(OUT / "savings_by_lever.png")
    return df


def price_path(p):
    syd = A.market_series(p)
    reg = A.market_series(p, region="Regional NSW")
    fig, ax = plt.subplots(figsize=(9, 3.8))
    ax.plot(syd.index, syd, color=BLUE, lw=2, label="Greater Sydney")
    ax.plot(reg.index, reg, color=GREY, lw=2, label="Regional NSW")
    ax.axvspan(pd.Timestamp("2025-12-15"), pd.Timestamp("2026-03-01"), color="#cce3fd", alpha=0.5, lw=0)
    ax.text(pd.Timestamp("2025-12-18"), 248, "Classic Sydney\nprice cycles", color=DARK, fontsize=9)
    ax.annotate("March 2026 spike (all regions, all fuels)", xy=(pd.Timestamp("2026-03-29"), 257),
                xytext=(pd.Timestamp("2026-05-01"), 250), color=TEXT2, fontsize=9,
                arrowprops=dict(arrowstyle="-", color=TEXT2, lw=0.8))
    ax.set_ylabel("U91, cents per litre")
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b\n%Y"))
    ax.legend(frameon=False, loc="lower right")
    ax.grid(axis="y", color="#eeeeee")
    title(ax, "Sydney cycled until March; after that, market-wide swings took over",
          "Average pump price across stations, per day")
    fig.tight_layout()
    fig.savefig(OUT / "price_path.png")


def brands(q):
    b = A.brand_premium(q)
    fig, ax = plt.subplots(figsize=(8, 4.6))
    col = [BLUE if g.startswith("Independent") else GREY for g in b.brand_group]
    ax.barh(b.brand[::-1], b.premium[::-1], color=col[::-1], height=0.65)
    for y, (v, n) in enumerate(zip(b.premium[::-1], b.stations[::-1])):
        ax.text(v + (0.1 if v >= 0 else -0.1), y, f"{v:+.1f}c  ({n} sites)", va="center",
                ha="left" if v >= 0 else "right", fontsize=8.5, color=TEXT)
    ax.axvline(0, color=TEXT2, lw=0.8)
    ax.set_xlim(-8, 6.5)
    ax.set_xlabel("Average price vs other stations in the same postcode on the same day (c/L)")
    title(ax, "Discount brands undercut their neighbours almost every day",
          "Greater Sydney, U91. Blue = independent / discount, grey = major / convenience chain")
    fig.tight_layout()
    fig.savefig(OUT / "brand_premium.png")
    return b


def restoration(p):
    st = A.restoration_timing(p, "2026-01-08", "2026-01-28")
    days = pd.date_range("2026-01-10", "2026-01-28")
    fig, ax = plt.subplots(figsize=(8, 3.6))
    for g, c in [("Major / convenience chain", GREY), ("Independent / discount", BLUE)]:
        f = st[st.brand_group == g].first_rise
        share = [(f <= d).mean() * 100 for d in days]
        ax.plot(days, share, color=c, lw=2.2, label=g)
    ax.set_ylabel("% of stations that\nhave raised prices")
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))
    ax.legend(frameon=False, loc="lower right")
    ax.grid(axis="y", color="#eeeeee")
    title(ax, "In the January restoration, majors moved first; discounters followed days later",
          "Station counted once its U91 price is 8c+ above its own January low")
    fig.tight_layout()
    fig.savefig(OUT / "restoration_jan2026.png")
    return st.groupby("brand_group").days_vs_market.median()


def passthrough(p):
    r, fall = A.pass_through(p, "2026-10-13", "2026-11-30")
    fig, ax = plt.subplots(figsize=(8, 3.6))
    for reg, c in [("Greater Sydney", BLUE), ("Regional NSW", GREY)]:
        ax.plot(r.index, r[reg] - r[reg].iloc[0], color=c, lw=2.2,
                label=f"{reg}: {-fall[reg]:.0f}c")
    ax.set_ylabel("Change since 13 Oct (c/L)")
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))
    ax.legend(frameon=False, loc="lower left")
    ax.grid(axis="y", color="#eeeeee")
    title(ax, "When prices fall, regional stations pass on less, more slowly",
          "U91, 13 Oct - 30 Nov 2026")
    fig.tight_layout()
    fig.savefig(OUT / "regional_pass_through.png")
    return fall


if __name__ == "__main__":
    p = A.load_panel()
    q = A.within_postcode(p)
    print(levers(p, q))
    price_path(p)
    print(brands(q))
    print(restoration(p))
    print(passthrough(p))
