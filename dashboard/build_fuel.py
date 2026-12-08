"""Build the Tableau Public workbook (fleet_fuel_dashboard.twb) and its .hyper extracts.

Usage: python dashboard/build_fuel.py <data_dir> [<data_dir as Tableau sees it>]
<data_dir> holds the CSVs and kpis.json from src/dashboard_data.py. The workbook and
extracts are written to the same folder; open the .twb in Tableau Public.
Headline numbers and date labels come from kpis.json, so a monthly rebuild updates them.
"""
import json
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import twb  # noqa: E402
from twb import DS, Sheet, Param, RangeParam, workbook_multi, dim, agg, day, month  # noqa: E402

OUT_DIR = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "tableau/dashboard")
D = sys.argv[2] if len(sys.argv) > 2 else OUT_DIR   # folder path as Tableau will see it (defaults to OUT_DIR)
K = json.load(open(os.path.join(OUT_DIR, "kpis.json")))


def c(v, plus=False):
    """Cents per litre with a proper minus sign, e.g. -2.3 -> '−2.3'."""
    t = f"{abs(v):.1f}"
    return ("−" + t) if v < 0 else (("+" + t) if plus else t)
# Fleet-fuel theme: asphalt header, fuel-amber accent line, teal for the focus series, warm grey for comparisons.
TEAL, GREY, LIGHT, MID, AMBER = "#008F86", "#B5B3AB", "#8FD3CC", "#7A786F", "#D99A00"
BLUE = TEAL        # focus colour (name kept so chart code below reads the same)
NAVY = "#005F59"   # headline numbers
twb.THEME.update(header_bg="#1F2A33", header_title="#ffffff", header_sub="#F6D27A", accent="#F2A900",
                 number=NAVY, page_bg="#F2F1EC", card_border="#E2E0DA")
F1, F0 = "n#,##0.0", "n#,##0"
PR = Param("region", "Parameter 2", "Region", ["Greater Sydney", "Regional NSW", "Newcastle"], "Greater Sydney")
PL = RangeParam("litres", "Parameter 3", "Fleet diesel (litres a year)", 500000, 100000, 2000000, 50000, "n#,##0")
PM = RangeParam("major", "Parameter 4", "Share bought at major brands today", 1.0, 0, 1, 0.05, "p0%")
PG = RangeParam("regional", "Parameter 5", "Share of litres on regional routes", 0.2, 0, 1, 0.05, "p0%")
PFL = RangeParam("fill", "Parameter 6", "Regional litres that could be bought in Sydney", 0.5, 0, 1, 0.05, "p0%")
S = lambda n, c=None: (n, "string", "dimension", c)
R = lambda n, c=None, f=F1: (n, "real", "measure", c, f)
I = lambda n, c=None: (n, "integer", "measure", c)
DIESEL = (dim("fuel"), ["Diesel"])

pol = DS("pol33", D, "policy_levers_v2.csv", [S("policy", "Policy"), I("order"), R("cpl_metro", "Sydney c/L"), R("cpl_regional", "Regional c/L"),
      I("apply_major"), I("apply_fill"), S("verdict", "Verdict")])
pol.calc("saving_k", "Saving a year ($k)",
         "[Parameters].[Parameter 3] / 100000 * ((1 - [Parameters].[Parameter 5]) * [cpl_metro] + [Parameters].[Parameter 5] * [cpl_regional])"
         " * IIF([apply_major] = 1, [Parameters].[Parameter 4], 1) * IIF([apply_fill] = 1, [Parameters].[Parameter 6], 1)", fmt=F1)
pol.palette(dim("verdict"), {"Saves money": BLUE, "Overlaps with brand saving": LIGHT, "Small": GREY, "Costs money": MID})
mm = DS("mmo40", D, "monthly_monitor.csv", [("month", "date", "dimension", "Month"),
      R("brand_gap", "Majors minus discount brands (c/L)")])
br = DS("brd30", D, "brand_premium.csv", [S("fuel"), S("region"), S("brand", "Brand"), S("brand_group", "Brand group"),
     R("premium", "c/L vs same postcode"), I("stations", "Stations"), I("station_days")])
br.palette(dim("brand_group"), {"Independent / discount": BLUE, "Major / convenience chain": GREY})
b_r = br.param_filter("region", PR)
st = DS("stn30", D, "top_stations.csv", [S("fuel"), S("region"), I("rank"), S("station", "Station"), S("brand", "Brand"),
     R("cents_below", "c/L below postcode average"), R("pct_days_cheaper", "% of days cheaper than postcode", F0), I("days", "Days observed"), S("series")])
st.palette(dim("series"), {"Top 10": BLUE})
s_r = st.param_filter("region", PR)
hv = DS("hlf40", D, "brand_halves.csv", [S("brand", "Brand"), S("half", "Half of year"), R("premium", "c/L vs same postcode"), S("fuel")])
hv.palette(dim("half"), {K["half1"]: AMBER, K["half2"]: TEAL})
cyc = DS("cyc30", D, "cycle_window.csv", [("date", "date", "dimension", "Date"), S("region"), S("fuel", "Fuel"),
      R("avg_price", "Average pump price (c/L)"), I("stations")])
cyc.palette(dim("fuel"), {"Diesel": BLUE, "Petrol U91": GREY})
hk = DS("hik30", D, "hikes_by_month.csv", [("month", "date", "dimension", "Month"), S("fuel", "Fuel"), R("pct_hike", "% of station-days with a 5c+ hike", F1),
     S("month_label", "Month"), I("m_order"), S("calm")])
hk.palette(dim("fuel"), {"Diesel": BLUE, "Petrol U91": GREY})
ts = DS("tst33", D, "timing_strategies_v2.csv", [S("fuel"), S("strategy", "Approach"), I("order"), S("kind", "Type"), R("cents_per_litre", "c/L saved")])
ts.palette(dim("fuel"), {"Diesel": BLUE, "Petrol U91": GREY})
daily = DS("ddl31", D, "daily_diesel.csv", [("date", "date", "dimension", "Date"), S("region", "Region"), S("fuel", "Fuel"),
        R("avg_price", "Average pump price (c/L)"), I("stations"), ("month", "date", "dimension", "Month")])
daily.palette(dim("region"), {"Greater Sydney": BLUE, "Regional NSW": GREY, "Newcastle": LIGHT})
mon = DS("mon31", D, "monthly_regional_v2.csv", [("month", "date", "dimension", "Month"), S("fuel", "Fuel"), R("sydney_price"), R("regional_price"),
      R("regional_premium", "Regional premium over Sydney (c/L)"), R("syd_change"), S("market", "Sydney market")])
tw = DS("twn32", D, "regional_towns.csv", [S("town", "Town"), R("premium", "c/L vs Sydney average, same day"), I("stations", "Stations"), I("days"), S("vs_sydney", "Vs Sydney")])
tw.palette(dim("vs_sydney"), {"Cheaper than Sydney": BLUE, "Dearer than Sydney": GREY})
mon.palette(dim("market"), {"Sydney price fell that month": BLUE, "Sydney price rose that month": GREY})

T = dict(hide_axis_title=True)
NL = "\n"
def kpi_title(big, label, line2=None):
    t = [(big, 20, NAVY, True), (label, 10, "#191919", True)]
    if line2: t.append((line2, 9, "#555555", False))
    return t
sk, cm, cr = agg("sum", "saving_k"), agg("sum", "cpl_metro"), agg("sum", "cpl_regional")
def card(section, big, label):
    return [(section, 10, BLUE, True), (big, 18, NAVY, True), (label, 11, "#333333", True)]
sheets = [
    Sheet("Overview: price", daily, rows=[agg("avg", "avg_price")], cols=[day("date")], mark="Line", color=dim("region"),
          axis_range=(150, 310), title="Diesel pump price (c/L): Sydney (teal) vs regional NSW (grey). Click a month below to zoom", **T),
    Sheet("Overview: brand card", mm, rows=[agg("sum", "brand_gap")], cols=[month("month")], mark="Bar", mark_color=BLUE,
          label=agg("sum", "brand_gap"), hide_axis_title=True,
          title=card("FUEL CARD BRANDS", f"{c(K['brand_gap_latest'])}¢/L", "Extra cost at major brands vs discount brands, Sydney diesel, by month")),
    Sheet("Overview: timing card", ts, rows=[dim("strategy")], cols=[agg("sum", "cents_per_litre")], mark="Bar", color=dim("fuel"),
          label=agg("sum", "cents_per_litre"), filters=[DIESEL], sort=(dim("strategy"), agg("sum", "order"), "ASC"), hide_axis_title=True,
          title=card("FILL TIMING", f"{c(K['timing_rule'])}¢/L", "Diesel: c/L saved by each timing habit vs filling every 7 days")),
    Sheet("Overview: regional card", mon, rows=[agg("sum", "regional_premium")], cols=[month("month")], mark="Bar", color=dim("market"),
          label=agg("sum", "regional_premium"), filters=[DIESEL], hide_axis_title=True,
          title=card("REGIONAL ROUTES", f"{c(K['regional_latest'])}¢/L", "Extra cost of regional diesel vs Sydney, by month. Gap widens when prices fall (teal)")),
    Sheet("Overview: scorecard", pol, rows=[dim("policy")], cols=[sk], mark="Bar", color=dim("verdict"), label=sk,
          tooltip=[cm, cr], sort=(dim("policy"), sk, "DESC"), uses_params=[PL, PM, PG, PFL],
          tooltip_text=[dim("policy"), NL, "Saving: $", sk, "k a year", NL, "Sydney litres: ", cm, " c/L   Regional litres: ", cr, " c/L"],
          title="Estimated saving a year by lever ($k), using the assumptions above", **T),
    # Fuel card brands
    Sheet("Brands: premium", br, rows=[dim("brand")], cols=[agg("sum", "premium")], mark="Bar", color=dim("brand_group"),
          label=agg("sum", "premium"), tooltip=[agg("sum", "stations")], filters=[DIESEL], sort=(dim("brand"), agg("sum", "premium"), "ASC"),
          param_filters=[b_r], tooltip_text=[dim("brand"), NL, agg("sum", "premium"), " c/L vs other stations in the same postcode, same day", NL, agg("sum", "stations"), " stations"],
          title="Diesel: brand price vs the same postcode (c/L). Teal = discount brands", **T),
    Sheet("Brands: top stations", st, rows=[dim("station")], cols=[agg("sum", "cents_below")], mark="Bar", color=dim("series"),
          label=agg("sum", "cents_below"), tooltip=[agg("sum", "pct_days_cheaper"), agg("sum", "days")], filters=[DIESEL],
          sort=(dim("station"), agg("sum", "cents_below"), "DESC"), param_filters=[s_r],
          tooltip_text=[dim("station"), NL, agg("sum", "cents_below"), " c/L below its postcode average", NL, "Cheaper than its postcode on ", agg("sum", "pct_days_cheaper"), "% of days"],
          title="Cheapest stations: c/L below their postcode average", **T),
    Sheet("Brands: stability", hv, rows=[dim("brand")], cols=[agg("sum", "premium")], mark="Circle", color=dim("half"),
          filters=[DIESEL], sort=(dim("brand"), agg("sum", "premium"), "ASC"),
          title=f"Sydney diesel brands, {K['half1']} (amber) vs {K['half2']} (teal): close dots = same ranking in both halves", **T),
    # Fill timing (every chart carries Fuel, so a click on either fuel filters the page)
    Sheet("Timing: calm months", cyc, rows=[agg("avg", "avg_price")], cols=[day("date")], mark="Line", color=dim("fuel"),
          axis_range=(150, 210), title=[(f"Sydney daily price in calm months, {K['calm_run']} (c/L): diesel moved {K['range_diesel']}¢, petrol {K['range_petrol']}¢", 11, "#191919", True),
                 ("Note: calm months are those when the Sydney diesel average moved less than 10¢. In other months, market-wide price moves hit every station at once and would hide any cycle.", 9, "#555555", False)],
          hide_axis_title=True),
    Sheet("Timing: hikes", hk, rows=[dim("month_label"), dim("fuel")], cols=[agg("sum", "pct_hike")], mark="Bar", color=dim("fuel"),
          label=agg("sum", "pct_hike"), filters=[(dim("calm"), ["Calm month"])], sort=(dim("month_label"), agg("sum", "m_order"), "ASC"),
          tooltip_text=[dim("month_label"), " · ", dim("fuel"), NL, agg("sum", "pct_hike"), "% of station-days had a 5¢+ overnight hike"],
          title=f"% of station-days with a 5¢+ overnight price jump, calm months ({K['calm_months']})", **T),
    Sheet("Timing: strategies", ts, rows=[dim("strategy"), dim("fuel")], cols=[agg("sum", "cents_per_litre")], mark="Bar", color=dim("fuel"),
          label=agg("sum", "cents_per_litre"), sort=(dim("strategy"), agg("sum", "order"), "ASC"),
          title="c/L saved by each timing habit vs filling every 7 days", **T),
    # Regional routes
    Sheet("Regional: daily price", daily, rows=[agg("avg", "avg_price")], cols=[day("date")], mark="Line", color=dim("region"),
          axis_range=(150, 310), title="Diesel pump price (c/L): Sydney (teal) vs regional NSW (grey)", **T),
    Sheet("Regional: premium", mon, rows=[agg("sum", "regional_premium")], cols=[month("month")], mark="Bar", color=dim("market"),
          label=agg("sum", "regional_premium"), filters=[DIESEL], tooltip=[agg("sum", "syd_change")],
          tooltip_text=[month("month"), NL, "Regional diesel was ", agg("sum", "regional_premium"), " c/L above Sydney", NL, "Sydney price change that month: ", agg("sum", "syd_change"), " c/L"],
          title="Extra cost of regional diesel vs Sydney (c/L). Teal = Sydney price fell: regional stations cut later, so the gap widens. Click a month", **T),
    Sheet("Regional: towns", tw, rows=[dim("town")], cols=[agg("sum", "premium")], mark="Bar", color=dim("vs_sydney"),
          label=agg("sum", "premium"), tooltip=[agg("sum", "stations")], sort=(dim("town"), agg("sum", "premium"), "ASC"),
          tooltip_text=[dim("town"), NL, "Diesel ", agg("sum", "premium"), " c/L vs the Sydney average on the same day", NL, agg("sum", "stations"), " stations"],
          title="Regional towns (6+ stations): diesel vs Sydney (c/L). Teal = cheaper", **T),
]

HB = 12500
FB, FH = 12500, 11000
B0 = FB + FH
TH = 40000   # tile row height on Overview
dashboards = [
    dict(name="Overview", header_h=HB, title="Fleet diesel monitor",
         subtitle=f"NSW FuelCheck posted pump prices (not volume-weighted), {K['period']}, refreshed monthly · fleet volume and shares are adjustable assumptions",
         zones=[("param", PL, 0, HB, 25000, 8000), ("param", PM, 25000, HB, 25000, 8000),
                ("param", PG, 50000, HB, 25000, 8000), ("param", PFL, 75000, HB, 25000, 8000),
                ("sheet", "Overview: price", 0, 20500, 58000, 36500),
                ("sheet", "Overview: scorecard", 58000, 20500, 42000, 36500),
                ("sheet", "Overview: brand card", 0, 57000, 34000, 43000),
                ("sheet", "Overview: timing card", 34000, 57000, 32000, 43000),
                ("sheet", "Overview: regional card", 66000, 57000, 34000, 43000)]),
    dict(name="Fuel card brands", header_h=HB, title="Fuel card brands",
         subtitle="Diesel. Each station compared with other stations in the same postcode on the same day. Click a brand to filter",
         zones=[("param", PR, 0, FB, 20000, FH),
                ("chip", f"{c(K['brand_gap'])}¢/L", "Price gap: major vs discount brands, same Sydney postcode", 20000, FB, 40000, FH),
                ("chip", f"{c(K['cheapest_next'])}¢/L", "Saving at last month's cheapest local stations", 60000, FB, 40000, FH),
                ("sheet", "Brands: premium", 0, B0, 36000, 100000 - B0),
                ("sheet", "Brands: top stations", 36000, B0, 64000, 44000),
                ("sheet", "Brands: stability", 36000, B0 + 44000, 64000, 100000 - B0 - 44000)]),
    dict(name="Fill timing", header_h=HB, title="Fill timing",
         subtitle="Greater Sydney. Petrol (U91) is shown for comparison because Sydney petrol is known for a regular price cycle; does diesel have one? Click a fuel to filter",
         zones=[("chip", f"{abs(K['timing_rule']):.1f}¢/L " + ("more" if K["timing_rule"] < 0 else "less"), "Waiting for a 3-week price low vs filling every 7 days", 0, FB, 55000, FH),
                ("chip", f"Diesel {K['hike_diesel']}%   ·   Petrol {K['hike_petrol']}%", "Days a station's price jumped 5¢+ overnight (calm months)", 55000, FB, 45000, FH),
                ("sheet", "Timing: calm months", 0, B0, 100000, 40000),
                ("sheet", "Timing: hikes", 0, B0 + 40000, 45000, 100000 - B0 - 40000),
                ("sheet", "Timing: strategies", 45000, B0 + 40000, 55000, 100000 - B0 - 40000)]),
    dict(name="Regional routes", header_h=HB, title="Regional routes",
         subtitle="Diesel. Regional NSW = stations outside Greater Sydney, Newcastle and Wollongong. Click a month to zoom the price chart",
         zones=[("chip", f"{c(K['regional_avg'], True)}¢/L", "Regional diesel vs Sydney, average price difference", 0, FB, 50000, FH),
                ("chip", f"{c(K['town_min'], True)} to {c(K['town_max'], True)}¢/L", "Range across regional towns vs Sydney", 50000, FB, 50000, FH),
                ("sheet", "Regional: daily price", 0, B0, 58000, 42000),
                ("sheet", "Regional: premium", 0, B0 + 42000, 58000, 100000 - B0 - 42000),
                ("sheet", "Regional: towns", 58000, B0, 42000, 100000 - B0)]),
]
ACTIONS = [dict(caption="Click a brand to filter stations and stability", dashboard="Fuel card brands", source="Brands: premium")]
for src in ["Timing: calm months", "Timing: hikes", "Timing: strategies"]:
    ACTIONS.append(dict(caption=f"Filter fill timing by fuel ({src})", dashboard="Fill timing", source=src))
ACTIONS.append(dict(caption="Click a month to zoom the price chart", dashboard="Regional routes", source="Regional: premium",
                    exclude=["Regional: towns"]))
ACTIONS.append(dict(caption="Click a month to zoom the price chart", dashboard="Overview", source="Overview: brand card",
                    exclude=["Overview: scorecard", "Overview: timing card", "Overview: regional card"]))
ACTIONS.append(dict(caption="Click a month to zoom the price chart", dashboard="Overview", source="Overview: regional card",
                    exclude=["Overview: scorecard", "Overview: timing card", "Overview: brand card"]))
DSS = [pol, mm, br, st, hv, cyc, hk, ts, daily, mon, tw]
xml = workbook_multi(DSS, sheets, dashboards, params=[PR, PL, PM, PG, PFL], size=(1366, 768), actions=ACTIONS)
open(os.path.join(OUT_DIR, "fleet_fuel_dashboard.twb"), "w").write(xml)
for d_ in DSS:
    d_.write_hyper(os.path.join(OUT_DIR, d_.filename), os.path.join(OUT_DIR, d_.caption + ".hyper"))
print("Wrote", os.path.join(OUT_DIR, "fleet_fuel_dashboard.twb"), "and", len(DSS), "extracts")

# Packaged workbook (.twbx) with the data inside, for publishing to Tableau Public.
import zipfile  # noqa: E402
packed = xml.replace(f'dbname="{D}/', 'dbname="Data/Extracts/').replace(f'directory="{D}"', 'directory="Data/fuel"')
with zipfile.ZipFile(os.path.join(OUT_DIR, "fleet_fuel_dashboard.twbx"), "w", zipfile.ZIP_DEFLATED) as z:
    z.writestr("fleet_fuel_dashboard.twb", packed)
    for d_ in DSS:
        z.write(os.path.join(OUT_DIR, d_.caption + ".hyper"), f"Data/Extracts/{d_.caption}.hyper")
        z.write(os.path.join(OUT_DIR, d_.filename), f"Data/fuel/{d_.filename}")
print("Wrote", os.path.join(OUT_DIR, "fleet_fuel_dashboard.twbx"), "(packaged, for publishing)")
