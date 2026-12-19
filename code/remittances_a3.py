"""ECO346 Assignment 3 (Section B) - remittances maps. Python. Reg no FA24-BED-066 -> k = 66.
Every file is read straight from the course repository URL (no local copies).
Run:  python code/remittances_a3.py   (writes figures/*.svg and results.json)"""
import json, io, urllib.request
import numpy as np, pandas as pd, geopandas as gpd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import BoundaryNorm, ListedColormap
from matplotlib.patches import Patch

plt.rcParams["svg.fonttype"] = "none"
BASE = "https://raw.githubusercontent.com/rafi-amiruddin/DVTE/main/data/"
RAW  = BASE + "external/wb_remittances_raw/"
F_REM  = RAW + "API_BX.TRF.PWKR.DT.GD.ZS_DS2_en_csv_v2_11345.csv"
F_META = RAW + "Metadata_Country_API_BX.TRF.PWKR.DT.GD.ZS_DS2_en_csv_v2_11345.csv"
F_MAP  = BASE + "geo/world_ne110.gpkg"
F_CTRY = BASE + "countries.csv"
F_WDI  = BASE + "wdi_multi.csv"
R = {}                                   # every reported number goes in here
SRC = "World Bank WDI, BX.TRF.PWKR.DT.GD.ZS"

# ---------- focus country ----------
N = 66
k = ((N - 1) % 217) + 1
ctry = pd.read_csv(F_CTRY)
focus = ctry.iloc[k - 1]
R["k"] = k; R["focus_iso3"] = focus.iso3; R["focus_name"] = focus.country

# ---------- Q1.1 raw file -> long, drop aggregates ----------
raw  = pd.read_csv(F_REM, skiprows=4, encoding="utf-8-sig")        # 4 lines of notes above header
meta = pd.read_csv(F_META, encoding="utf-8-sig")
raw = raw.loc[:, ~raw.columns.str.startswith("Unnamed")]
meta = meta.loc[:, ~meta.columns.str.startswith("Unnamed")]
yrs = [c for c in raw.columns if c.isdigit()]
long = raw.melt(id_vars=["Country Name", "Country Code"], value_vars=yrs,
                var_name="year", value_name="remit").assign(year=lambda d: d.year.astype(int))
j = long.merge(meta[["Country Code", "Region"]], on="Country Code", how="left", indicator=True)
R["raw_rows_codes"] = int(raw["Country Code"].nunique())
R["meta_rows"] = len(meta)
R["codes_not_in_meta"] = sorted(j.loc[j._merge == "left_only", "Country Code"].unique().tolist())
econ = j[j.Region.notna()].drop(columns="_merge")                  # aggregates have no Region
R["economies"] = int(econ["Country Code"].nunique())
R["economies_with_2023"] = int(econ[(econ.year == 2023) & econ.remit.notna()]["Country Code"].nunique())
v23 = econ[econ.year == 2023].set_index("Country Code").remit.dropna()
v13 = econ[econ.year == 2013].set_index("Country Code").remit.dropna()

# ---------- Q1.2 three-key join ----------
with urllib.request.urlopen(F_MAP) as r: buf = r.read()
world = gpd.read_file(io.BytesIO(buf))
R["map_units"] = len(world)
def hits(key, vals): return int(world[key].isin(vals.index).sum())
for key in ["ISO_A3", "ISO_A3_EH", "ADM0_A3"]:
    R["join_" + key] = hits(key, v23)

# ---------- Q1.3 anti-joins with best key ----------
best = max(["ISO_A3", "ISO_A3_EH", "ADM0_A3"], key=lambda c: R["join_" + c]); R["best_key"] = best
econ_codes = set(econ["Country Code"])
R["antijoin_map_no_value"] = world.loc[~world[best].isin(v23.index), ["ADMIN", best]].values.tolist()
R["antijoin_econ_no_map_unit"] = sorted(c for c in econ_codes if c not in set(world[best]))
R["antijoin_econ_no_map_unit_WITH_2023_value"] = sorted(c for c in v23.index if c not in set(world[best]))
R["ISO_A3_minus99"] = world.loc[world.ISO_A3 == "-99", "ADMIN"].tolist()
world["key"] = world[best]
world.loc[world.ADMIN == "Kosovo", "key"] = "XKX"   # Natural Earth has -99 here (ADM0_A3 = KOS); World Bank code is XKX
R["recoded"] = ["Kosovo", "-99 -> XKX"]
R["final_with_value"] = int(world.key.isin(v23.index).sum())
world["v23"] = world.key.map(v23)
world["v13"] = world.key.map(v13)
world["chg"] = world.v23 - world.v13

# ---------- Q1.4 focus country ----------
f = focus.iso3
R["focus_2023"] = None if f not in v23.index else float(v23[f])
R["focus_in_map"] = bool(f in set(world.key))
R["focus_in_econ"] = f in econ_codes

# ---------- helpers ----------
EE, WM = "EPSG:8857", "EPSG:3857"
w = world[world.CONTINENT != "Antarctica"].copy()
GRAY = "#d0d0d0"

def draw(ax, gdf, col, bins, cmap, norm_title, crs, legend_title):
    cm = plt.get_cmap(cmap, len(bins) - 1)
    cols = [cm(i) for i in range(len(bins) - 1)]
    norm = BoundaryNorm(bins, len(cols))
    p = gdf.to_crs(crs)
    p[p[col].isna()].plot(ax=ax, color=GRAY, edgecolor="white", linewidth=.25)
    q = p[p[col].notna()]
    q.plot(ax=ax, column=col, cmap=ListedColormap(cols), norm=norm, edgecolor="white", linewidth=.25)
    ax.set_axis_off()
    lab = []
    for i in range(len(bins) - 1):
        lo, hi = bins[i], bins[i + 1]
        lab.append(f"< {hi:g}" if np.isinf(lo) else (f"≥ {lo:g}" if np.isinf(hi) else f"{lo:g} to < {hi:g}"))
    h = [Patch(fc=c, ec="none", label=l) for c, l in zip(cols, lab)] + [Patch(fc=GRAY, ec="none", label="No data")]
    ax.legend(handles=h, title=legend_title, loc="lower left", frameon=False, fontsize=8, title_fontsize=8.5)
    return p

BINS = [0, 1, 2, 5, 10, 20, np.inf]
def map_q1(path):
    fig, ax = plt.subplots(figsize=(11, 5.6))
    draw(ax, w, "v23", BINS, "YlGnBu", "", EE, "% of GDP")
    ax.set_title("Personal remittances received (% of GDP), 2023\nSource: " + SRC + " | Projection: Equal Earth (EPSG:8857) | Antarctica omitted", fontsize=10)
    fig.savefig(path, bbox_inches="tight"); plt.close(fig)
map_q1("figures/q1_remittances_2023_equal_earth.svg")

# ---------- Q2 projections ----------
def shares(crs):
    a = w.to_crs(crs).area
    s = a.groupby(w.CONTINENT).sum()
    return (s / s.sum() * 100)
tab = pd.DataFrame({"Web Mercator (EPSG:3857)": shares(WM), "Equal Earth (EPSG:8857)": shares(EE)}).round(1)
tab["Difference (pp)"] = (tab.iloc[:, 0] - tab.iloc[:, 1]).round(1)
tab = tab.sort_values("Equal Earth (EPSG:8857)", ascending=False)
R["area_table"] = tab.reset_index().rename(columns={"CONTINENT": "Continent"}).to_dict("records")
R["area_table_md"] = tab.reset_index().rename(columns={"CONTINENT": "Continent"}).to_markdown(index=False)

fig, axs = plt.subplots(1, 2, figsize=(20, 6.2))
for ax, crs, nm in zip(axs, [WM, EE], ["Web Mercator (EPSG:3857)", "Equal Earth (EPSG:8857)"]):
    draw(ax, w, "v23", BINS, "YlGnBu", "", crs, "% of GDP")
    ax.set_title(nm, fontsize=10)
fig.suptitle("Personal remittances received (% of GDP), 2023 | Source: " + SRC + " | Antarctica omitted", fontsize=10.5, y=1.0)
fig.savefig("figures/q2_mercator_vs_equal_earth.svg", bbox_inches="tight"); plt.close(fig)

# ---------- Q3 change 2013 -> 2023 ----------
both = world[world.chg.notna()]
R["chg_n_map"] = len(both)
R["chg_n_countries_data"] = int((v23.index.intersection(v13.index)).size)
R["chg_falls"] = int((both.chg < 0).sum()); R["chg_rises"] = int((both.chg > 0).sum())
up, dn = both.loc[both.chg.idxmax()], both.loc[both.chg.idxmin()]
R["largest_rise"] = [up.ADMIN, round(float(up.v13), 2), round(float(up.v23), 2), round(float(up.chg), 2)]
R["largest_fall"] = [dn.ADMIN, round(float(dn.v13), 2), round(float(dn.v23), 2), round(float(dn.chg), 2)]
R["top5_rise"] = both.nlargest(5, "chg")[["ADMIN", "chg"]].round(2).values.tolist()
R["top5_fall"] = both.nsmallest(5, "chg")[["ADMIN", "chg"]].round(2).values.tolist()
fc = world[world.key == f]
R["focus_chg"] = float(v23[f] - v13[f]) if (f in v23.index and f in v13.index) else None   # from the data, not the map
R["focus_chg_on_map"] = bool(len(fc) and fc.chg.notna().any())
# change among all data countries (not just map)
R["focus_13"] = float(v13[f]) if f in v13.index else None

DB = [-np.inf, -10, -5, -2, -1, 0, 1, 2, 5, 10, np.inf]     # symmetric about zero
fig, ax = plt.subplots(figsize=(11, 5.6))
cm = plt.get_cmap("RdBu_r", len(DB) - 1)
cols = [cm(i) for i in range(len(DB) - 1)]
# RdBu_r puts red at the high end; for remittances a rise is 'more', use blue = rise, red = fall
cols = cols[::-1]
norm = BoundaryNorm(DB, len(cols)); p = w.to_crs(EE)
p[p.chg.isna()].plot(ax=ax, color=GRAY, edgecolor="white", linewidth=.25)
p[p.chg.notna()].plot(ax=ax, column="chg", cmap=ListedColormap(cols), norm=norm, edgecolor="white", linewidth=.25)
ax.set_axis_off()
labs = ["< -10", "-10 to < -5", "-5 to < -2", "-2 to < -1", "-1 to < 0", "0 to < 1", "1 to < 2", "2 to < 5", "5 to < 10", "≥ 10"]
ax.legend(handles=[Patch(fc=c, label=l) for c, l in zip(cols, labs)] + [Patch(fc=GRAY, label="No data (not in both years)")],
          title="Change, percentage points\nof GDP (2023 minus 2013)", loc="lower left", frameon=False, fontsize=8, title_fontsize=8.5)
ax.set_title("Change in personal remittances received (pp of GDP), 2013 to 2023\nSource: " + SRC + " | Projection: Equal Earth (EPSG:8857) | Antarctica omitted", fontsize=10)
fig.savefig("figures/q3_change_2013_2023.svg", bbox_inches="tight"); plt.close(fig)

# ---------- Bonus: Dorling cartogram (own implementation of cartogram_dorling) ----------
wdi = pd.read_csv(F_WDI)
pop = wdi[wdi.year == 2023].set_index("iso3")["pop"]
d = w.to_crs(EE).copy(); d["popn"] = d.key.map(pop)
d = d[d.popn.notna()].copy()
d["pt"] = d.geometry.representative_point(); xy = np.c_[d.pt.x, d.pt.y].astype(float)
rad = np.sqrt(d["popn"].values); rad = rad / rad.max() * 1_150_000     # China/India ~ biggest circle
pos = xy.copy(); orig = xy.copy()
for it in range(600):
    moved = 0
    for i in range(len(pos)):
        dx = pos[i, 0] - pos[:, 0]; dy = pos[i, 1] - pos[:, 1]
        dist = np.hypot(dx, dy); need = rad[i] + rad + 8000
        ov = (dist < need) & (np.arange(len(pos)) != i)
        if ov.any():
            for jx in np.where(ov)[0]:
                push = (need[jx] - dist[jx]) / 2 * 0.5
                ux, uy = (dx[jx] / dist[jx], dy[jx] / dist[jx]) if dist[jx] > 0 else (1, 0)
                pos[i] += push * np.array([ux, uy]) * (rad[jx] / (rad[i] + rad[jx])) * 2
                pos[jx] -= push * np.array([ux, uy]) * (rad[i] / (rad[i] + rad[jx])) * 2
                moved += 1
    pos += (orig - pos) * 0.01                                         # gentle pull back to true location
    if moved == 0 and it > 50: break
fig, ax = plt.subplots(figsize=(11, 6))
cm = plt.get_cmap("YlGnBu", len(BINS) - 1); cl = [cm(i) for i in range(len(BINS) - 1)]
base = w.to_crs(EE); base.plot(ax=ax, color="#f2f2f2", edgecolor="white", linewidth=.2)
for (x, y), r_, v, iso in zip(pos, rad, d.v23.values, d.key.values):
    c = GRAY if np.isnan(v) else cl[int(np.searchsorted(BINS, v, side="right") - 1)]
    ax.add_patch(plt.Circle((x, y), r_, fc=c, ec="white", lw=.4))
for iso in ["IND", "CHN", "USA", "NGA", "PAK", "EGY", "MEX", "PHL", "BGD", "DEU", "TJK", "TON"]:
    if iso in set(d.key):
        ii = list(d.key).index(iso); ax.text(*pos[ii], iso, fontsize=5.5, ha="center", va="center")
ax.set_aspect("equal"); ax.set_axis_off(); ax.autoscale_view()
labs2 = [f"< {BINS[i+1]:g}" if i == 0 else (f"≥ {BINS[i]:g}" if i == len(BINS) - 2 else f"{BINS[i]:g} to < {BINS[i+1]:g}") for i in range(len(BINS) - 1)]
ax.legend(handles=[Patch(fc=c, label=l) for c, l in zip(cl, labs2)] + [Patch(fc=GRAY, label="No data")],
          title="Remittances, % of GDP", loc="lower left", frameon=False, fontsize=8, title_fontsize=8.5)
ax.set_title("Dorling cartogram: circle area = population 2023, colour = remittances (% of GDP), 2023\nSource: " + SRC + " and WDI population (wdi_multi.csv) | Projection: Equal Earth (EPSG:8857)", fontsize=10)
fig.savefig("figures/bonus_dorling_cartogram.svg", bbox_inches="tight"); plt.close(fig)
R["dorling_n"] = len(d)
R["dorling_big_remit_pop"] = d.assign(v=d.v23).nlargest(8, "popn")[["ADMIN", "popn", "v23"]].round(2).values.tolist()

tot = d.popn.sum()
R["pop_share_remit_ge5"] = round(float(d.loc[d.v23 >= 5, "popn"].sum() / tot * 100), 1)
R["pop_share_remit_lt1"] = round(float(d.loc[d.v23 < 1, "popn"].sum() / tot * 100), 1)
R["pop_share_remit_nodata"] = round(float(d.loc[d.v23.isna(), "popn"].sum() / tot * 100), 1)
R["area_share_remit_ge5"] = round(float(w.to_crs(EE).assign(a=lambda x: x.area).query("v23>=5").a.sum() / w.to_crs(EE).area.sum() * 100), 1)
json.dump(R, open("results.json", "w"), indent=1, default=str)
print(json.dumps({k_: v for k_, v in R.items() if k_ != "area_table_md"}, indent=1, default=str)); print(R["area_table_md"])
