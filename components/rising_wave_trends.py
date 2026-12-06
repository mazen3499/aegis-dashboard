"""Trends: 'THE RISING WAVE OF GLOBAL TERRORISM (2000-2017)' temporal intelligence cockpit.

Zero external CDNs: de-duplicated from Incidents by organizing the Rising Wave around
5 Casualty Severity & Suicide Escalation Waves, paired with a zoomable matte world map,
90-degree rounded-elbow parallel ribbon bus, country benchmark barcode strip, and a
dual-lens Temporal Intelligence panel (Escalation Wave + YoY Velocity & 18x12 Monthly
Seasonality Heatmap).
"""
from __future__ import annotations

import functools
import json
from typing import Any

import numpy as np
import pandas as pd
import streamlit as st

import core
import skin_ffff
import theme
from components import shared_atlas_engine
from components.world_in_terror_view import COUNTRY_META, WORLD_JSON

# Preserved export for Analysis (components/tactical_dominance_diversity.py)
ATTACK_LANES: tuple[dict[str, str], ...] = (
    {"name": "Bombing/Explosion", "short": "BOMBING", "color": "#0EA5E9", "light_color": "#0284C7"},
    {"name": "Armed Assault", "short": "ARMED ASSAULT", "color": "#38BDF8", "light_color": "#0EA5E9"},
    {"name": "Hostage Taking (Kidnapping)", "short": "KIDNAPPING", "color": "#6366F1", "light_color": "#4F46E5"},
    {"name": "Assassination", "short": "ASSASSINATION", "color": "#F43F5E", "light_color": "#E11D48"},
    {"name": "Facility/Infrastructure Attack", "short": "FACILITY ATTACK", "color": "#2DD4BF", "light_color": "#0D9488"},
    {"name": "Unarmed Assault", "short": "UNARMED ASSAULT", "color": "#64748B", "light_color": "#475569"},
    {"name": "Hostage Taking (Barricade Incident)", "short": "BARRICADE", "color": "#FB7185", "light_color": "#BE123C"},
    {"name": "Hijacking", "short": "HIJACKING", "color": "#A78BFA", "light_color": "#7C3AED"},
)
LANE_NAMES = tuple(a["name"] for a in ATTACK_LANES)
LANE_INDEX = {name: i for i, name in enumerate(LANE_NAMES)}

# 5 Escalation & Severity Wave Tiers powering the de-duplicated Trends Rising Wave
SEVERITY_LANES: tuple[dict[str, str], ...] = (
    {
        "key": "mass_suicide",
        "name": "Mass-Casualty Suicide (>20)",
        "short": "MASS SUICIDE",
        "sub": ">20 casualties",
        "color": "#BE123C",
        "light_color": "#E11D48",
    },
    {
        "key": "mass_non_suicide",
        "name": "Mass-Casualty Non-Suicide (>20)",
        "short": "MASS NON-SUICIDE",
        "sub": ">20 casualties",
        "color": "#F43F5E",
        "light_color": "#BE123C",
    },
    {
        "key": "medium",
        "name": "Medium Impact (6-20)",
        "short": "MEDIUM IMPACT",
        "sub": "6-20 casualties",
        "color": "#14B8A6",
        "light_color": "#0D9488",
    },
    {
        "key": "low",
        "name": "Low Impact (1-5)",
        "short": "LOW IMPACT",
        "sub": "1-5 casualties",
        "color": "#0EA5E9",
        "light_color": "#0284C7",
    },
    {
        "key": "material",
        "name": "No Casualties / Material",
        "short": "MATERIAL / ZERO",
        "sub": "0 reported cas.",
        "color": "#8B5CF6",
        "light_color": "#7C3AED",
    },
)

MONTH_ABBR = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")

VIEW_W = 1280.0
VIEW_H = 620.0
MAP_X0 = 24.0
MAP_X1 = 568.0
MAP_BOTTOM = 382.0

# ffff Batch 2 skin (dark only): glass gradient + rim for the SVG-drawn Escalation panel, Electric Blue active pills, platinum title.
_RW_DEFS = """<linearGradient id="b2Glass" x1="0" y1="0" x2="0.35" y2="1"><stop offset="0" stop-color="#182C4E" stop-opacity="0.78"/>
<stop offset="0.4" stop-color="#0B182E" stop-opacity="0.86"/><stop offset="1" stop-color="#050C1A" stop-opacity="0.94"/></linearGradient>
<linearGradient id="b2Rim" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#38BDF8" stop-opacity="0.55"/>
<stop offset="0.25" stop-color="#7896C8" stop-opacity="0.24"/><stop offset="0.7" stop-color="#476C9B" stop-opacity="0.26"/>
<stop offset="1" stop-color="#7DD3FC" stop-opacity="0.45"/></linearGradient>"""
_RW_FFFF = """
#tempPanelBox{fill:url(#b2Glass) !important;fill-opacity:1 !important;stroke:url(#b2Rim) !important}
#mapBox{stroke:url(#b2Rim) !important}
#hdrTitle{fill:#F8FAFC !important;font-weight:600 !important;letter-spacing:.05em !important}
#hdrYears{fill:#38BDF8 !important;font-weight:500 !important}
#tempTitle{fill:#FFFFFF !important;font-weight:500 !important;font-size:15px !important}
.mi-svg{overflow:visible;filter:drop-shadow(0 0 3px rgba(56,189,248,0.5))}
.bm-pill,.temp-tabs button,.map-cam,.temp-tabs,.bm-sel{font-weight:400 !important}
.bm-pill{background:rgba(6,12,24,0.80) !important;border-color:rgba(125,160,210,0.30) !important;color:#E2E8F0 !important}
.bm-pill.on,.temp-tabs button.on,.pin-pill{background:""" + skin_ffff.SEG_ON + """ !important;color:#FFFFFF !important;font-weight:500 !important;
  border-color:rgba(125,211,252,0.50) !important;box-shadow:0 0 10px rgba(56,189,248,0.40), inset 0 1px 0 rgba(255,255,255,0.30) !important}
.temp-tabs{background:rgba(6,12,24,0.80) !important;border-color:rgba(125,160,210,0.26) !important;border-radius:999px !important}
.temp-tabs button{border-radius:999px !important;color:#E2E8F0 !important}
.map-cam,.bm-sel{background:rgba(9,20,38,0.92) !important;border-color:rgba(125,160,210,0.30) !important}
"""

_THEMES = {
    "dark": {
        "bg": "#050C18",
        "panel": "rgba(10, 22, 42, 0.88)",
        "panel_border": "rgba(56, 189, 248, 0.22)",
        "land": "#102442",
        "land_stroke": "#1E3F6B",
        "headline": "#38BDF8",
        "text": "#F8FAFC",
        "text2": "#CBD5E1",
        "text3": "#94A3B8",
        "track": "rgba(148, 163, 184, 0.14)",
        "tick": "rgba(226, 232, 240, 0.34)",
        "cyan": "#38BDF8",
        "accent": "#0EA5E9",
        "pill_bg": "rgba(7, 17, 34, 0.92)",
        "pill_border": "rgba(56, 189, 248, 0.28)",
        "tip_bg": "#0B1A30",
        "tip_border": "#38BDF8",
        "tip_text": "#F8FAFC",
        "tip_muted": "#94A3B8",
        "badge_ring": "#061121",
        "heat_stops": ["#0D1829", "#0C2C48", "#0369A1", "#0EA5E9", "#7DD3FC"],
        "on_fg": "#050C18",
        "stage_shadow": "0 8px 26px rgba(2, 8, 20, 0.42), inset 0 1px 0 rgba(56, 189, 248, 0.14)",
    },
    "light": {
        "bg": "#F4F5FB",
        "panel": "#FFFFFF",
        "panel_border": "rgba(15, 23, 42, 0.13)",
        "land": "#E2E8F0",
        "land_stroke": "#FFFFFF",
        "headline": "#0284C7",
        "text": "#0F172A",
        "text2": "#334155",
        "text3": "#64748B",
        "track": "rgba(15, 23, 42, 0.08)",
        "tick": "rgba(15, 23, 42, 0.28)",
        "cyan": "#0284C7",
        "accent": "#0284C7",
        "pill_bg": "rgba(255, 255, 255, 0.95)",
        "pill_border": "rgba(15, 23, 42, 0.18)",
        "tip_bg": "#0B1A30",
        "tip_border": "#38BDF8",
        "tip_text": "#F8FAFC",
        "tip_muted": "#94A3B8",
        "badge_ring": "#FFFFFF",
        "heat_stops": ["#F1F5F9", "#BAE6FD", "#0EA5E9", "#7C3AED", "#E11D48"],
        "on_fg": "#FFFFFF",
        "stage_shadow": "0 2px 12px rgba(15, 23, 42, 0.06)",
    },
}
# Dark mode is re-skinned from the single MATTE token source (theme.py): zero neon, matte obsidian.
_THEMES["dark"] = theme.matte_overlay(_THEMES["dark"])
_THEMES["dark"]["headline"] = "#38BDF8"  # zero-yellow: peak labels / accents in ice-cyan


def _project_ne(lon: np.ndarray, lat: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    lam, phi = np.radians(lon), np.radians(lat)
    p2 = phi * phi
    p4 = p2 * p2
    x = lam * (0.8707 - 0.131979 * p2 + p4 * (-0.013791 + p4 * (0.003971 * p2 - 0.001529 * p4)))
    y = phi * (1.007226 + p2 * (0.015085 + p4 * (-0.044475 + 0.028874 * p2 - 0.005916 * p4)))
    return x, y


_NE_X0 = float(_project_ne(np.array([-172.0]), np.array([0.0]))[0][0])
_NE_X1 = float(_project_ne(np.array([180.0]), np.array([0.0]))[0][0])
_NE_Y0 = float(_project_ne(np.array([0.0]), np.array([-56.0]))[1][0])
_NE_SCALE = (MAP_X1 - MAP_X0) / (_NE_X1 - _NE_X0)


def _proj_map(lon: float | np.ndarray, lat: float | np.ndarray) -> tuple[Any, Any]:
    lon_c = np.clip(lon, -172.0, 180.0)
    lat_c = np.clip(lat, -56.0, 83.6)
    px, py = _project_ne(lon_c, lat_c)
    sx = MAP_X0 + (px - _NE_X0) * _NE_SCALE
    sy = MAP_BOTTOM - (py - _NE_Y0) * _NE_SCALE
    return sx, sy


@functools.lru_cache(maxsize=1)
def _basemap_path() -> str:
    raw = json.loads(WORLD_JSON.read_text(encoding="utf-8"))["countries"]
    segs: list[str] = []
    for c in raw:
        if c.get("name") == "Fr. S. Antarctic Lands":
            continue
        for ring in c["rings"]:
            arr = np.asarray(ring, dtype=float)
            if len(arr) < 3 or np.nanmax(arr[:, 1]) < -56.0:
                continue
            for part in np.split(arr, np.flatnonzero(np.abs(np.diff(arr[:, 0])) > 180) + 1):
                if len(part) < 3:
                    continue
                xs, ys = _proj_map(part[:, 0], part[:, 1])
                pts = "L".join(f"{x:.1f},{y:.1f}" for x, y in zip(xs, ys, strict=False))
                segs.append(f"M{pts}Z")
    return "".join(segs)


def _iso3_for(country: str) -> str:
    meta = COUNTRY_META.get(country)
    if meta:
        return meta[0]
    cleaned = "".join(ch for ch in country.upper() if ch.isalpha())
    return (cleaned[:3] or "UNK").ljust(3, "X")


def _classify_severity(fdf: pd.DataFrame) -> tuple[np.ndarray, int]:
    """Assign each row to one of the 5 Severity Wave Tiers (0..4); returns (tier_ids, unreported_cnt)."""
    kv = fdf["nkill_v"].to_numpy(dtype=np.float64)
    wv = fdf["nwound_v"].to_numpy(dtype=np.float64)
    k_ok = np.isfinite(kv)
    w_ok = np.isfinite(wv)
    unreported = int((~k_ok & ~w_ok).sum())
    cas = np.where(k_ok, kv, 0.0) + np.where(w_ok, wv, 0.0)
    suic = fdf["suicide"].to_numpy() == 1

    tiers = np.full(len(fdf), 4, dtype=np.int8)
    tiers[(cas >= 1.0) & (cas <= 5.0)] = 3
    tiers[(cas >= 6.0) & (cas <= 20.0)] = 2
    tiers[(cas > 20.0) & (~suic)] = 1
    tiers[(cas > 20.0) & suic] = 0
    return tiers, unreported


def prepare_rising_wave_payload(
    fdf: pd.DataFrame,
    years_range: tuple[int, int] | None = None,
    focus_countries: tuple[str, ...] = (),
) -> dict[str, Any]:
    """Build compact JSON-safe payload for Trends (5 Severity Waves + YoY + 18x12 Seasonality)."""
    total_all = int(len(fdf))
    if total_all == 0:
        return {"empty": True, "total_all": 0}

    y0 = int(years_range[0]) if years_range else int(fdf["iyear"].min())
    y1 = int(years_range[1]) if years_range else int(fdf["iyear"].max())
    years = list(range(y0, y1 + 1))

    tiers, unreported_cas = _classify_severity(fdf)
    kv = fdf["nkill_v"].to_numpy(dtype=np.float64)
    wv = fdf["nwound_v"].to_numpy(dtype=np.float64)
    k_ok = np.isfinite(kv)
    w_ok = np.isfinite(wv)
    k_zero = np.where(k_ok, kv, 0.0)
    w_zero = np.where(w_ok, wv, 0.0)
    suic_arr = (fdf["suicide"].to_numpy() == 1).astype(np.int8)

    work = pd.DataFrame({
        "tier": tiers,
        "yr": fdf["iyear"].to_numpy(dtype=np.int32),
        "mo": fdf["imonth"].to_numpy(dtype=np.int16),
        "ctry": fdf["country_txt"].astype(str).to_numpy(),
        "k": k_zero,
        "w": w_zero,
        "k_ok": k_ok.astype(np.int8),
        "w_ok": w_ok.astype(np.int8),
        "suic": suic_arr,
        "has_xy": fdf["has_xy"].to_numpy(),
        "lat": fdf["latitude"].to_numpy(dtype=np.float64),
        "lon": fdf["longitude"].to_numpy(dtype=np.float64),
    })

    # 1. 5 Severity Wave lane summaries
    g_tier = work.groupby("tier", observed=True).agg(
        incidents=("k", "size"),
        kills=("k", "sum"),
        wounds=("w", "sum"),
        k_ok=("k_ok", "sum"),
        w_ok=("w_ok", "sum"),
    )
    lanes_out: list[dict[str, Any]] = []
    for i, meta in enumerate(SEVERITY_LANES):
        if i in g_tier.index:
            r = g_tier.loc[i]
            inc = int(r["incidents"])
            kills = int(round(float(r["kills"]))) if int(r["k_ok"]) > 0 else None
            wounds = int(round(float(r["wounds"]))) if int(r["w_ok"]) > 0 else None
        else:
            inc, kills, wounds = 0, None, None
        lanes_out.append({
            "idx": i,
            "key": meta["key"],
            "name": meta["name"],
            "short": meta["short"],
            "sub": meta["sub"],
            "color": meta["color"],
            "light_color": meta["light_color"],
            "incidents": inc,
            "share_pct": round(100.0 * inc / total_all, 1),
            "kills": kills,
            "wounds": wounds,
            "unreported": unreported_cas if i == 4 else 0,
        })

    # 2. Country benchmark matrix across the 5 Severity Wave lanes
    ctry_tot = work.groupby("ctry", observed=True).agg(
        incidents=("k", "size"),
        kills=("k", "sum"),
        k_ok=("k_ok", "sum"),
    ).sort_values("incidents", ascending=False)
    ctry_lane = work.groupby(["ctry", "tier"], observed=True).size().unstack(fill_value=0)
    for i in range(5):
        if i not in ctry_lane.columns:
            ctry_lane[i] = 0
    ctry_lane = ctry_lane[[0, 1, 2, 3, 4]]

    lane_max_country = [max(int(ctry_lane[i].max()), 1) for i in range(5)]
    lane_ranks: dict[int, dict[str, int]] = {}
    lane_nonzero_n: list[int] = []
    for i in range(5):
        nz = ctry_lane[i][ctry_lane[i] > 0].sort_values(ascending=False)
        lane_nonzero_n.append(int(len(nz)))
        lane_ranks[i] = {str(c): r + 1 for r, c in enumerate(nz.index)}

    countries_out: list[dict[str, Any]] = []
    for c_name, row in ctry_tot.iterrows():
        c_str = str(c_name)
        vals = [int(ctry_lane.loc[c_str, i]) if c_str in ctry_lane.index else 0 for i in range(5)]
        ranks = [lane_ranks[i].get(c_str, 0) for i in range(5)]
        countries_out.append({
            "name": c_str,
            "iso3": _iso3_for(c_str),
            "incidents": int(row["incidents"]),
            "kills": int(round(float(row["kills"]))) if int(row["k_ok"]) > 0 else None,
            "lanes": vals,
            "ranks": ranks,
        })

    top_names = [c["name"] for c in countries_out]
    priority = [c for c in ("Iraq", "Pakistan", "Afghanistan", "India", "Nigeria", "Syria", "Somalia", "United States") if c in top_names][:6]
    if len(priority) < 6:
        for c in top_names:
            if c not in priority:
                priority.append(c)
            if len(priority) >= 6:
                break
    default_country = (
        focus_countries[0]
        if (focus_countries and focus_countries[0] in top_names)
        else ("Iraq" if "Iraq" in top_names else (top_names[0] if top_names else ""))
    )

    # 3. Annual Escalation Wave + YoY Velocity + Mass-Casualty & Suicide Share %
    yr_tier = work.groupby(["yr", "tier"], observed=True).size().unstack(fill_value=0).reindex(years, fill_value=0)
    for i in range(5):
        if i not in yr_tier.columns:
            yr_tier[i] = 0
    yr_tier = yr_tier[[0, 1, 2, 3, 4]]

    yr_agg = work.groupby("yr", observed=True).agg(
        kills=("k", "sum"),
        k_ok=("k_ok", "sum"),
        suic=("suic", "sum"),
    ).reindex(years)

    yearly_series = [[int(v) for v in yr_tier[i].tolist()] for i in range(5)]
    year_totals = [int(sum(yearly_series[i][yi] for i in range(5))) for yi in range(len(years))]
    year_kills = [
        int(round(float(yr_agg.loc[y, "kills"]))) if pd.notna(yr_agg.loc[y, "k_ok"]) and yr_agg.loc[y, "k_ok"] > 0 else None
        for y in years
    ]
    year_mass_pct = [
        round(100.0 * (yearly_series[0][yi] + yearly_series[1][yi]) / tot, 2) if tot > 0 else 0.0
        for yi, tot in enumerate(year_totals)
    ]
    year_suic_pct = [
        round(100.0 * int(yr_agg.loc[y, "suic"]) / tot, 2) if (tot > 0 and pd.notna(yr_agg.loc[y, "suic"])) else 0.0
        for y, tot in zip(years, year_totals, strict=False)
    ]
    year_yoy: list[float | None] = []
    for yi, tot in enumerate(year_totals):
        if yi == 0 or year_totals[yi - 1] <= 0:
            year_yoy.append(None)
        else:
            year_yoy.append(round(100.0 * (tot - year_totals[yi - 1]) / year_totals[yi - 1], 1))

    peak_yi = int(np.argmax(year_totals)) if year_totals else 0
    peak_year = years[peak_yi]
    peak_val = year_totals[peak_yi]

    # 4. 18-Year x 12-Month Seasonality Heatmap (excludes imonth==0 cleanly)
    valid_mo = work.loc[work["mo"].between(1, 12)]
    mo_grid = valid_mo.groupby(["yr", "mo"], observed=True).agg(
        n=("k", "size"),
        kills=("k", "sum"),
        k_ok=("k_ok", "sum"),
        mass=("tier", lambda s: int((s <= 1).sum())),
    )
    mo_totals = [0] * 12
    seasonality_cells: list[dict[str, Any]] = []
    valid_mo_total = int(len(valid_mo))
    for yi, y in enumerate(years):
        for m in range(1, 13):
            if (y, m) in mo_grid.index:
                r = mo_grid.loc[(y, m)]
                cnt = int(r["n"])
                k_val = int(round(float(r["kills"]))) if int(r["k_ok"]) > 0 else None
                mass_c = int(r["mass"])
            else:
                cnt, k_val, mass_c = 0, None, 0
            mo_totals[m - 1] += cnt
            seasonality_cells.append({"yi": yi, "y": y, "m": m - 1, "n": cnt, "k": k_val, "mass": mass_c})

    avg_mo_cell = valid_mo_total / max(len(years) * 12, 1)
    mo_shares = [round(100.0 * c / max(valid_mo_total, 1), 1) for c in mo_totals]
    busiest_m = int(np.argmax(mo_totals)) if valid_mo_total > 0 else 0
    quietest_m = int(np.argmin(mo_totals)) if valid_mo_total > 0 else 0

    # 5. Geographic hotspots (120 clusters) & 90-degree subway bus flows across the 5 Severity Waves
    geo = work.loc[work["has_xy"]].copy()
    hotspots_out: list[dict[str, Any]] = []
    flows_out: list[dict[str, Any]] = []
    if not geo.empty:
        geo["glat"] = np.round(geo["lat"] / 2.2) * 2.2
        geo["glon"] = np.round(geo["lon"] / 2.2) * 2.2
        cl = (
            geo.groupby(["glat", "glon"], observed=True)
            .agg(
                incidents=("k", "size"),
                kills=("k", "sum"),
                k_ok=("k_ok", "sum"),
                lat=("lat", "mean"),
                lon=("lon", "mean"),
                country=("ctry", lambda s: s.mode().iloc[0] if not s.empty else ""),
            )
            .reset_index()
            .sort_values("incidents", ascending=False)
            .head(120)
        )
        key_idx = {(float(r.glat), float(r.glon)): i for i, r in enumerate(cl.itertuples())}
        sx_arr, sy_arr = _proj_map(cl["lon"].to_numpy(dtype=float), cl["lat"].to_numpy(dtype=float))

        geo_cl = geo.merge(cl[["glat", "glon"]], on=["glat", "glon"], how="inner")
        cl_lane = geo_cl.groupby(["glat", "glon", "tier"], observed=True).size().unstack(fill_value=0)

        for idx_i, r in enumerate(cl.itertuples()):
            key = (float(r.glat), float(r.glon))
            lc = [int(cl_lane.loc[key, i]) if (key in cl_lane.index and i in cl_lane.columns) else 0 for i in range(5)]
            dom = int(np.argmax(lc)) if any(lc) else 3
            hotspots_out.append({
                "id": idx_i,
                "x": round(float(sx_arr[idx_i]), 1),
                "y": round(float(sy_arr[idx_i]), 1),
                "n": int(r.incidents),
                "kills": int(round(float(r.kills))) if int(r.k_ok) > 0 else None,
                "country": str(r.country),
                "dom": dom,
                "lanes": lc,
            })

        for li in range(5):
            if li not in cl_lane.columns:
                continue
            top_cells = cl_lane[li][cl_lane[li] > 0].sort_values(ascending=False).head(8)
            for key, cnt in top_cells.items():
                hid = key_idx.get((float(key[0]), float(key[1])))
                if hid is not None:
                    h = hotspots_out[hid]
                    flows_out.append({"lane": li, "hid": hid, "x": h["x"], "y": h["y"], "n": int(cnt)})

    start_val = next((v for v in year_totals if v > 0), 0)
    mult_str = f"{peak_val / start_val:.1f}×" if (start_val > 0 and peak_val > start_val) else "1.0×"
    mass_total = lanes_out[0]["incidents"] + lanes_out[1]["incidents"]
    mass_share = round(100.0 * mass_total / total_all, 1)

    ctry_counts = {str(k): int(v) for k, v in work.groupby("ctry", observed=True).size().items() if k}

    return {
        "empty": False,
        "total_all": total_all,
        "country_counts": ctry_counts,
        "unreported_cas": unreported_cas,
        "years": years,
        "lanes": lanes_out,
        "lane_max_country": lane_max_country,
        "lane_nonzero_n": lane_nonzero_n,
        "countries": countries_out,
        "default_country": default_country,
        "quick_countries": priority,
        "yearly": yearly_series,
        "year_totals": year_totals,
        "year_kills": year_kills,
        "year_mass_pct": year_mass_pct,
        "year_suic_pct": year_suic_pct,
        "year_yoy": year_yoy,
        "peak": {"year": peak_year, "val": peak_val, "surge": mult_str},
        "mass_share_pct": mass_share,
        "seasonality": {
            "cells": seasonality_cells,
            "month_totals": mo_totals,
            "month_shares": mo_shares,
            "avg_cell": round(avg_mo_cell, 1),
            "busiest_m": busiest_m,
            "quietest_m": quietest_m,
            "valid_total": valid_mo_total,
        },
        "hotspots": hotspots_out,
        "flows": flows_out,
    }


@st.cache_data(show_spinner=False, max_entries=32)
def cached_rising_wave_payload(sel: core.Selection) -> dict[str, Any]:
    import ui

    return prepare_rising_wave_payload(ui.selected(sel), years_range=sel.years, focus_countries=sel.countries)


def _safe_json(obj: Any) -> str:
    return (
        json.dumps(obj, separators=(",", ":"), allow_nan=False)
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("&", "\\u0026")
    )


def render_rising_wave_html(payload: dict[str, Any], mode: str = "dark", stretch_height: bool = True) -> str:
    """Render de-duplicated 'The Rising Wave of Global Terrorism' with Severity Waves & Seasonality."""
    th = _THEMES.get(mode, _THEMES["dark"])
    atlas_geom = shared_atlas_engine.build_atlas_geometry("trends_rw_556x330", _proj_map, label_lon=-169.0)
    atlas_lvls = shared_atlas_engine.normalize_country_counts(payload.get("country_counts", {}))
    atlas_defs = shared_atlas_engine.render_atlas_defs(
        mode, "rwAtlas", (16.0, 58.0, 556.0, 330.0), atlas_geom["land_d"],
    )
    atlas_layers = shared_atlas_engine.render_atlas_layers(
        mode,
        "rwAtlas",
        (16.0, 58.0, 556.0, 330.0),
        atlas_geom,
        country_lvls=atlas_lvls,
        show_ocean=False,
        show_region_labels=True,
        include_land_id="rwLandPath",
        region_font_size=5.6,
        grat_font_size=5.4,
    )
    safe_payload = _safe_json(payload)
    safe_th = _safe_json(th)
    is_light = mode == "light"
    box_css = "width:100%;height:100%;overflow:hidden;" if stretch_height else "width:100%;aspect-ratio:1280/620;min-height:460px;"
    def svg_icon(name: str, x: float, y: float, size: float) -> str:  # metallic micro-icon placed inside the 1280x620 SVG stage
        return (f'<g transform="translate({x},{y})">' + theme.micro_icon(name, tone="steel", size=int(size)).replace('class="mi"', 'class="mi-svg"') + "</g>")
    ic_wave, ic_trend = svg_icon("wave", 18, 12, 22), svg_icon("trend", 634, 315, 18)
    dark = mode == "dark"
    ffff_css = skin_ffff.batch2_css(".stage", "._none", "._none", "", _RW_FFFF) if dark else ""
    b2_defs = _RW_DEFS if dark else ""

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<style>
  *,*::before,*::after{{box-sizing:border-box}}
  html,body{{{box_css}margin:0;padding:0;background:transparent;color:{th["text"]};
    font-family:'Instrument Sans','Segoe UI Variable','Segoe UI',system-ui,-apple-system,sans-serif;
    user-select:none;-webkit-font-smoothing:antialiased}}
  .stage{{position:relative;width:100%;height:100%;overflow:hidden;background:{th["panel"]};border-radius:10px;border:1px solid {th["panel_border"]};box-shadow:{th["stage_shadow"]};}}
  svg#rwSvg{{width:100%;height:100%;display:block}}
  .land{{fill:{th["land"]};stroke:{th["land_stroke"]};stroke-width:0.6;stroke-linejoin:round}}
  .bus-line{{fill:none;stroke-linecap:round;stroke-linejoin:round;transition:opacity 160ms ease,stroke-width 160ms ease}}
  .leader-line{{fill:none;stroke-dasharray:2.2 3;stroke-width:1.25;transition:opacity 160ms ease}}
  .spot{{cursor:pointer;transition:opacity 160ms ease}}
  .lane-row{{cursor:pointer;transition:opacity 160ms ease}}
  .bm-tick{{cursor:pointer;transition:opacity 120ms ease,stroke-width 120ms ease}}
  .area-layer{{cursor:pointer;transition:opacity 160ms ease}}
  .hm-cell{{cursor:pointer;transition:opacity 120ms ease}}
  .dimmed{{opacity:0.11 !important}}

  /* Country Comparison Controls (docked cleanly at top-right benchmark header) */
  .bm-ctrl{{position:absolute;top:10px;right:14px;z-index:8;display:flex;flex-direction:column;align-items:flex-end;gap:4px}}
  .bm-q{{font-size:clamp(11px,0.92vw,12px);font-weight:600;color:{th["text2"]};display:flex;align-items:center;gap:6px;flex-wrap:wrap;justify-content:flex-end}}
  .bm-sel{{background:{th["panel"]};color:{th["text"]};border:1px solid {th["pill_border"]};border-radius:6px;
    font:inherit;font-size:11px;font-weight:700;padding:2px 6px;outline:none;cursor:pointer}}
  .bm-pills{{display:flex;align-items:center;gap:3px;flex-wrap:wrap;justify-content:flex-end}}
  .bm-pill{{border:1px solid {th["pill_border"]};background:{th["pill_bg"]};color:{th["text3"]};font:inherit;
    font-size:11px;font-weight:700;padding:1.5px 7px;border-radius:999px;cursor:pointer;transition:all 120ms ease}}
  .bm-pill:hover{{color:{th["text"]};border-color:{th["headline"]}}}
  .bm-pill.on{{background:{th["headline"]};color:{th["on_fg"]};border-color:{th["headline"]}}}

  /* Map Camera Toolbar: dynamically anchored to bottom-left inside map viewport box (never collides with header) */
  .map-cam{{position:absolute;z-index:9;display:flex;align-items:center;gap:2px;
    background:{th["pill_bg"]};border:1px solid {th["pill_border"]};border-radius:7px;padding:2px 5px;
    box-shadow:0 1px 2px rgba(0,0,0,0.40)}}
  .map-cam button{{border:0;background:transparent;color:{th["text2"]};font:inherit;font-size:12px;font-weight:700;
    width:22px;height:22px;border-radius:4px;cursor:pointer;display:grid;place-items:center}}
  .map-cam button:hover{{background:{th["headline"]};color:{th["on_fg"]}}}
  .map-cam span{{font-size:11px;font-weight:700;color:{th["text"]};padding:0 4px;font-variant-numeric:tabular-nums}}

  /* Active severity pin pill */
  .pin-pill{{position:absolute;z-index:9;display:none;align-items:center;gap:5px;
    background:{th["headline"]};color:{th["on_fg"]};font-size:11px;font-weight:750;padding:2.5px 9px;border-radius:999px;cursor:pointer}}
  .pin-pill.show{{display:inline-flex}}

  /* Dual-Lens Temporal Tab Switcher */
  .temp-tabs{{position:absolute;z-index:9;display:inline-flex;background:{th["pill_bg"]};
    border:1px solid {th["pill_border"]};border-radius:7px;padding:2px;gap:2px;}}
  .temp-tabs button{{border:0;background:transparent;color:{th["text3"]};font:inherit;font-size:11px;font-weight:750;
    padding:3px 9px;border-radius:5px;cursor:pointer;white-space:nowrap;transition:all 120ms ease}}
  .temp-tabs button:hover{{color:{th["text"]}}}
  .temp-tabs button.on{{background:{th["headline"]};color:{th["on_fg"]}}}

  /* Floating Clamped Tooltip (#0B1A30 + #38BDF8) */
  .tip{{position:fixed;display:none;z-index:40;background:{th["tip_bg"]};color:{th["tip_text"]};
    border:1px solid {th["tip_border"]};border-radius:10px;padding:9px 12px;min-width:220px;max-width:310px;
    box-shadow:0 12px 28px rgba(0,0,0,0.40);pointer-events:none;font-size:12px;line-height:1.38;
    font-variant-numeric:tabular-nums}}
  .tip-t{{font-weight:800;font-size:13px;margin-bottom:5px;padding-bottom:4px;border-bottom:1px solid rgba(148,163,184,0.22)}}
  .tip-g{{display:grid;grid-template-columns:auto 1fr;gap:3px 14px}}
  .tip-k{{color:{th["tip_muted"]}}}
  .tip-v{{font-weight:750;text-align:right;font-variant-numeric:tabular-nums}}
{ffff_css}
</style>
</head>
<body>
<div class="stage" id="stage">
  <div class="pin-pill" id="pinPill" title="Click to clear pinned severity wave">
    <span id="pinTxt"></span><span>&times;</span>
  </div>
  <div class="map-cam" id="mapCam">
    <button type="button" id="rwOut" title="Zoom Out">&minus;</button>
    <span id="rwScale">1.0&times;</span>
    <button type="button" id="rwIn" title="Zoom In">+</button>
    <button type="button" id="rwReset" title="Reset Map View">&#8962;</button>
  </div>
  <div class="bm-ctrl" id="bmCtrl">
    <div class="bm-q">
      <span>How does</span>
      <select class="bm-sel" id="ctrySel" aria-label="Select country to benchmark"></select>
      <span>compare to the rest of the world?</span>
    </div>
    <div class="bm-pills" id="bmPills"></div>
  </div>
  <div class="temp-tabs" id="tempTabs" role="tablist">
    <button type="button" class="on" data-tab="wave">Escalation + YoY</button>
    <button type="button" data-tab="season">Seasonality (18&times;12)</button>
  </div>

  <svg id="rwSvg" viewBox="0 0 1280 620" preserveAspectRatio="xMidYMid meet" role="img" aria-label="The Rising Wave of Global Terrorism">
    <defs>
      <clipPath id="rwMapClip"><rect x="16" y="58" width="556" height="330" rx="6"/></clipPath>
      {atlas_defs}{b2_defs}
    </defs>

    <!-- Header Typography (completely unobstructed) -->
    <g id="rwHeader">
      {ic_wave}
      <text id="hdrTitle" x="46" y="29" fill="{th["headline"]}" font-size="18.5" font-weight="900" letter-spacing="0.04em">THE RISING WAVE OF GLOBAL TERRORISM</text>
      <text id="hdrYears" x="46" y="48" fill="{th["headline"]}" font-size="12" font-weight="800" letter-spacing="0.06em">2000 &ndash; 2017</text>
      <text id="hdrMeta" x="142" y="48" fill="{th["text3"]}" font-size="11" font-weight="600"></text>
    </g>

    <!-- Left Top: High-DPI Realistic Shaded-Relief Zoomable World Atlas -->
    <g id="mapClipWrap" clip-path="url(#rwMapClip)">
      <rect id="mapBox" x="16" y="58" width="556" height="330" rx="8" fill="url(#rwAtlasOcean)" stroke="{th["panel_border"]}" stroke-width="0.9"/>
      <g id="rwWorld">
        {atlas_layers}
        <g id="layerSpots"></g>
      </g>
    </g>

    <!-- Left Bottom -> Spine Collector: 90-degree Rounded-Elbow Parallel Ribbon Bus -->
    <g id="layerBus"></g>

    <!-- Right Top: 5 Severity & Escalation Wave Bars, Circular Icons & Benchmark Tracks -->
    <g id="layerLanes"></g>

    <!-- Right Bottom: Dual-Lens Temporal Panel Frame & Dynamic Chart Layer -->
    <rect id="tempPanelBox" x="622" y="308" width="642" height="298" rx="10" fill="{th["panel"]}" fill-opacity="0.64" stroke="{th["panel_border"]}" stroke-width="1"/>
    {ic_trend}
    <text id="tempTitle" x="658" y="329" fill="{th["text"]}" font-size="13.5" font-weight="800" letter-spacing="0.02em">Escalation Wave &amp; YoY Velocity (2000&ndash;2017)</text>
    <g id="layerTimeline"></g>
  </svg>
  <div class="tip" id="tip"></div>
</div>

<script>
(function() {{
  const P = {safe_payload};
  const TH = {safe_th};
  const IS_LIGHT = {"true" if is_light else "false"};
  const NS = "http://www.w3.org/2000/svg";
  const MONTHS = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"];

  const svg = document.getElementById("rwSvg");
  const gWorld = document.getElementById("rwWorld");
  const gSpots = document.getElementById("layerSpots");
  const gBus = document.getElementById("layerBus");
  const gLanes = document.getElementById("layerLanes");
  const gTime = document.getElementById("layerTimeline");
  const ctrySel = document.getElementById("ctrySel");
  const bmPills = document.getElementById("bmPills");
  const tip = document.getElementById("tip");
  const rwScaleEl = document.getElementById("rwScale");
  const pinPill = document.getElementById("pinPill");
  const pinTxt = document.getElementById("pinTxt");
  const mapCam = document.getElementById("mapCam");
  const tempTabs = document.getElementById("tempTabs");

  if (P.empty) {{
    document.getElementById("stage").innerHTML = '<div style="height:100%;display:grid;place-items:center;color:' + TH.text2 + '"><div style="text-align:center"><h3>No incidents match current filter</h3><p>Widen your filter selection to view Rising Wave temporal dynamics.</p></div></div>';
    return;
  }}

  const y0 = P.years[0], y1 = P.years[P.years.length - 1];
  document.getElementById("hdrYears").textContent = y0 === y1 ? String(y0) : `${{y0}} \u2013 ${{y1}}`;
  document.getElementById("hdrMeta").textContent = `${{P.total_all.toLocaleString("en-US")}} incidents \u00b7 5 Severity Escalation Waves \u00b7 ${{P.mass_share_pct}}% mass-casualty (>20)`;

  let activeCountry = P.default_country;
  let userCountry = false;  // true once the user picks a country: only then is it a live KPI cross-filter
  let hoveredLane = null;
  let pinnedLane = null;
  let activeTab = "wave";
  let cam = {{ tx: 0, ty: 0, sc: 1.0 }};
  let drag = null;

  const LANE_Y = [84, 130, 176, 222, 268];
  const BUS_Y = [566, 534, 502, 470, 438];
  const RAIL_X = [612, 603, 594, 585, 576];
  const BADGE_CX = 849;
  const BAR_RIGHT = 830;
  const BAR_MAX_W = 150;
  const LBL_X = 870;
  const BM_X0 = 1018;
  const BM_X1 = 1260;
  const BM_W = BM_X1 - BM_X0;

  function el(tag, attrs, parent) {{
    const n = document.createElementNS(NS, tag);
    for (const [k, v] of Object.entries(attrs || {{}})) n.setAttribute(k, v);
    if (parent) parent.appendChild(n);
    return n;
  }}
  function esc(s) {{ return String(s ?? "").replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;"); }}
  function fmtInt(v) {{ return v === null || v === undefined ? "not reported" : Math.round(v).toLocaleString("en-US"); }}
  function fmtK(v) {{
    if (v >= 10000) return (v / 1000).toFixed(1) + "K";
    if (v >= 1000) return Math.round(v).toLocaleString("en-US");
    return String(Math.round(v));
  }}
  function laneColor(li) {{ return IS_LIGHT ? P.lanes[li].light_color : P.lanes[li].color; }}

  function positionOverlays() {{
    const stageRect = document.getElementById("stage").getBoundingClientRect();
    const mapRect = document.getElementById("mapBox").getBoundingClientRect();
    const tempRect = document.getElementById("tempPanelBox").getBoundingClientRect();

    const camH = mapCam.offsetHeight || 26;
    mapCam.style.left = Math.round(mapRect.left - stageRect.left + 8) + "px";
    mapCam.style.top = Math.round(mapRect.bottom - stageRect.top - camH - 8) + "px";

    pinPill.style.left = Math.round(mapRect.left - stageRect.left + 8) + "px";
    pinPill.style.top = Math.round(mapRect.top - stageRect.top + 8) + "px";

    const tabW = tempTabs.offsetWidth || 200;
    tempTabs.style.left = Math.round(tempRect.right - stageRect.left - tabW - 8) + "px";
    tempTabs.style.top = Math.round(tempRect.top - stageRect.top + 6) + "px";
  }}

  function severityIconGroup(li, cx, cy) {{
    const g = el("g", {{ transform: `translate(${{cx - 7.5}},${{cy - 7.5}}) scale(0.625)`, stroke: "#ffffff", fill: "none", "stroke-width": "2.2", "stroke-linecap": "round", "stroke-linejoin": "round", "pointer-events": "none" }});
    const dPaths = [
      '<path d="M12 2l2.2 5 5.3-1-2.5 4.8L21 14l-5.2 1.2L17 21l-5-2.6L7 21l1.2-5.8L3 14l4-3.2L4.5 6l5.3 1z"/>',
      '<circle cx="12" cy="12" r="3"/><path d="M7.5 7.5a6.5 6.5 0 0 1 9 0M16.5 16.5a6.5 6.5 0 0 1-9 0M4.5 4.5a10.5 10.5 0 0 1 15 0M19.5 19.5a10.5 10.5 0 0 1-15 0"/>',
      '<circle cx="12" cy="12" r="7"/><circle cx="12" cy="12" r="2.2"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3"/>',
      '<circle cx="12" cy="12" r="4" fill="#ffffff"/><circle cx="12" cy="12" r="8.5"/>',
      '<path d="M12 3l8 3.5v5.5c0 4.8-3.3 8.1-8 9.5-4.7-1.4-8-4.7-8-9.5V6.5L12 3z"/>',
    ];
    g.innerHTML = dPaths[li] || '<circle cx="12" cy="12" r="5"/>';
    return g;
  }}

  function showTip(html, ev) {{
    tip.innerHTML = html;
    tip.style.display = "block";
    const pad = 10, w = tip.offsetWidth || 235, h = tip.offsetHeight || 130;
    let x = ev.clientX + 14, y = ev.clientY - h * 0.45;
    if (x + w + pad > window.innerWidth) x = ev.clientX - w - 14;
    if (y + h + pad > window.innerHeight) y = window.innerHeight - h - pad;
    if (y < pad) y = pad;
    tip.style.left = Math.max(pad, x) + "px";
    tip.style.top = y + "px";
  }}
  function hideTip() {{ tip.style.display = "none"; }}

  function elbowBusPath(hx, hy, yBus, xRail, yLane, barLeft) {{
    const R = 9;
    const goRight1 = xRail >= hx;
    const sgn1 = goRight1 ? 1 : -1;
    const dx1 = Math.abs(xRail - hx);
    const r1 = Math.min(R, dx1 * 0.45, Math.max(4, (yBus - hy) * 0.45));
    const goUp = yLane < yBus;
    const dy2 = Math.abs(yBus - yLane);
    const r2 = Math.min(R, dx1 * 0.45, dy2 * 0.45);
    const r3 = Math.min(R, Math.max(4, dy2 * 0.45), Math.max(4, (barLeft - xRail) * 0.45));

    let d = `M${{hx.toFixed(1)}},${{hy.toFixed(1)}}`;
    d += `L${{hx.toFixed(1)}},${{(yBus - r1).toFixed(1)}}`;
    d += `Q${{hx.toFixed(1)}},${{yBus.toFixed(1)}} ${{(hx + sgn1 * r1).toFixed(1)}},${{yBus.toFixed(1)}}`;
    d += `L${{(xRail - sgn1 * r2).toFixed(1)}},${{yBus.toFixed(1)}}`;
    d += `Q${{xRail.toFixed(1)}},${{yBus.toFixed(1)}} ${{xRail.toFixed(1)}},${{(yBus + (goUp ? -r2 : r2)).toFixed(1)}}`;
    d += `L${{xRail.toFixed(1)}},${{(yLane + (goUp ? r3 : -r3)).toFixed(1)}}`;
    d += `Q${{xRail.toFixed(1)}},${{yLane.toFixed(1)}} ${{(xRail + r3).toFixed(1)}},${{yLane.toFixed(1)}}`;
    return d;
  }}

  function clampMapCam(tx, ty, sc) {{
    const s = Math.max(1.0, Math.min(8.0, sc));
    if (s <= 1.001) return {{ tx: 0, ty: 0, sc: 1.0 }};
    return {{
      tx: Math.max(16 - 556 * s + 120, Math.min(440, tx)),
      ty: Math.max(58 - 330 * s + 90, Math.min(310, ty)),
      sc: s,
    }};
  }}

  const countryMap = new Map(P.countries.map(c => [c.name, c]));
  P.countries.forEach(c => {{
    const o = document.createElement("option");
    o.value = c.name;
    o.textContent = `${{c.name}} (${{fmtInt(c.incidents)}})`;
    ctrySel.appendChild(o);
  }});
  ctrySel.value = activeCountry;

  function renderQuickPills() {{
    bmPills.innerHTML = "";
    P.quick_countries.forEach(cn => {{
      const meta = countryMap.get(cn);
      if (!meta) return;
      const b = document.createElement("button");
      b.type = "button";
      b.className = "bm-pill" + (activeCountry === cn ? " on" : "");
      b.textContent = meta.iso3;
      b.title = cn;
      b.addEventListener("click", () => pickCountry(cn));
      bmPills.appendChild(b);
    }});
  }}

  // Country pick (pill / dropdown / hotspot / benchmark tick) = live KPI cross-filter; picking it again clears it
  function pickCountry(cn, fromDropdown = false) {{
    if (!fromDropdown && userCountry && activeCountry === cn) {{
      userCountry = false;
      activeCountry = P.default_country;
    }} else {{
      activeCountry = cn;
      userCountry = true;
    }}
    ctrySel.value = activeCountry;
    renderQuickPills();
    renderLanesAndBenchmarks();
    applyHighlight();
    xfSync();
  }}

  function xfSync() {{
    if (!window.AEGIS_XF) return;
    const C = [], L = [];
    const tc = s => String(s).toLowerCase().replace(/\\b\\w/g, ch => ch.toUpperCase());
    if (userCountry && activeCountry) {{
      C.push({{ dim: "country", in: [activeCountry] }});
      const m = countryMap.get(activeCountry);
      L.push(m ? m.iso3 : activeCountry);
    }}
    if (pinnedLane !== null) {{
      C.push({{ dim: "sev_tier", in: [pinnedLane] }});
      L.push(tc(P.lanes[pinnedLane].short));
    }}
    window.AEGIS_XF.sync(C, L.join(" · "));
  }}

  ctrySel.addEventListener("change", () => pickCountry(ctrySel.value, true));

  function renderHotspots() {{
    gSpots.innerHTML = "";
    const maxN = Math.max(1, ...P.hotspots.map(h => h.n));
    P.hotspots.forEach(h => {{
      const rCore = 2.2 + 6.2 * Math.sqrt(h.n / maxN);
      const col = laneColor(h.dom);
      const g = el("g", {{ class: "spot", "data-dom": String(h.dom), "data-lanes": h.lanes.map((v, i) => v > 0 ? i : -1).filter(x => x >= 0).join(",") }}, gSpots);
      // Crisp translucent geometric node: matte fill + 1px solid rim + 1.6px solid core (no halo, no blur)
      el("circle", {{ cx: h.x, cy: h.y, r: rCore.toFixed(1), fill: col, "fill-opacity": "0.34", stroke: col, "stroke-width": "1", "stroke-opacity": "0.95" }}, g);
      el("circle", {{ cx: h.x, cy: h.y, r: "1.6", fill: col }}, g);
      g.addEventListener("mousemove", ev => {{
        showTip(
          `<div class="tip-t">${{esc(h.country)}} Hotspot</div><div class="tip-g">` +
          `<span class="tip-k">Incidents</span><span class="tip-v">${{fmtInt(h.n)}}</span>` +
          `<span class="tip-k">Fatalities</span><span class="tip-v">${{fmtInt(h.kills)}}</span>` +
          `<span class="tip-k">Dominant Wave</span><span class="tip-v" style="color:${{laneColor(h.dom)}}">${{esc(P.lanes[h.dom].short)}}</span>` +
          `<span class="tip-k">Mass Suicide (&gt;20)</span><span class="tip-v">${{fmtInt(h.lanes[0])}}</span>` +
          `<span class="tip-k">Mass Non-Suic (&gt;20)</span><span class="tip-v">${{fmtInt(h.lanes[1])}}</span>` +
          `</div>`, ev
        );
      }});
      g.addEventListener("mouseleave", hideTip);
      g.addEventListener("click", () => {{
        if (countryMap.has(h.country)) pickCountry(h.country);
      }});
    }});
  }}

  function renderBus() {{
    gBus.innerHTML = "";
    const maxLane = Math.max(1, ...P.lanes.map(l => l.incidents));
    const maxFlow = Math.max(1, ...P.flows.map(f => f.n));
    P.flows.forEach(fl => {{
      const li = fl.lane;
      const lane = P.lanes[li];
      const barW = Math.max(4, BAR_MAX_W * (lane.incidents / maxLane));
      const barLeft = BAR_RIGHT - barW;
      const col = laneColor(li);
      const sw = (1.0 + 0.6 * Math.sqrt(fl.n / maxFlow)).toFixed(2);
      const sx = fl.x * cam.sc + cam.tx;
      const sy = fl.y * cam.sc + cam.ty;
      const startX = Math.max(20, Math.min(568, sx));
      const startY = Math.max(62, Math.min(386, sy));
      const d = elbowBusPath(startX, startY, BUS_Y[li], RAIL_X[li], LANE_Y[li], barLeft);
      el("path", {{
        class: "bus-line",
        "data-lane": String(li),
        d,
        stroke: col,
        "stroke-width": sw,
        "stroke-opacity": IS_LIGHT ? "0.55" : "0.62",
      }}, gBus);
    }});
  }}

  function renderLanesAndBenchmarks() {{
    gLanes.innerHTML = "";
    const maxLane = Math.max(1, ...P.lanes.map(l => l.incidents));
    const ctry = countryMap.get(activeCountry) || P.countries[0];

    el("text", {{ x: BM_X0, y: 295, fill: TH.text3, "font-size": "11", "font-weight": "700" }}, gLanes).textContent = "MIN";
    el("text", {{ x: BM_X1, y: 295, "text-anchor": "end", fill: TH.text3, "font-size": "11", "font-weight": "700" }}, gLanes).textContent = "MAX (GLOBAL)";

    P.lanes.forEach((ln, li) => {{
      const y = LANE_Y[li];
      const col = laneColor(li);
      const barW = Math.max(5, BAR_MAX_W * (ln.incidents / maxLane));
      const barLeft = BAR_RIGHT - barW;

      const rowG = el("g", {{ class: "lane-row", "data-lane": String(li) }}, gLanes);
      const countText = fmtInt(ln.incidents);
      const estNumW = countText.length * 6.8 + 12;
      const leaderEnd = Math.max(RAIL_X[li] + 10, barLeft - estNumW);
      if (leaderEnd > RAIL_X[li] + 10) {{
        el("line", {{
          class: "leader-line",
          x1: (RAIL_X[li] + 9).toFixed(1), y1: y,
          x2: leaderEnd.toFixed(1), y2: y,
          stroke: col, "stroke-opacity": "0.58",
        }}, rowG);
      }}

      el("rect", {{ x: barLeft.toFixed(1), y: (y - 8).toFixed(1), width: barW.toFixed(1), height: "16", rx: "5", fill: col }}, rowG);
      el("text", {{
        x: (barLeft - 7).toFixed(1), y: (y + 3.8).toFixed(1),
        "text-anchor": "end", fill: TH.text, "font-size": "11", "font-weight": "800",
        "font-variant-numeric": "tabular-nums",
      }}, rowG).textContent = countText;

      el("circle", {{ cx: BADGE_CX, cy: y, r: "13", fill: col, stroke: TH.badge_ring, "stroke-width": "2" }}, rowG);
      rowG.appendChild(severityIconGroup(li, BADGE_CX, y));

      el("text", {{ x: LBL_X, y: (y - 2.0).toFixed(1), fill: col, "font-size": "11.5", "font-weight": "850", "letter-spacing": "0.02em" }}, rowG).textContent = ln.short;
      el("text", {{ x: LBL_X, y: (y + 11.5).toFixed(1), fill: TH.text3, "font-size": "11", "font-weight": "600" }}, rowG).textContent = `${{ln.sub}} \u00b7 ${{ln.share_pct}}%`;

      el("rect", {{ x: BM_X0, y: (y - 9).toFixed(1), width: BM_W, height: "18", rx: "3", fill: TH.track }}, rowG);
      const lMax = P.lane_max_country[li] || 1;
      const useLog = lMax > 40;
      const normX = v => {{
        if (v <= 0) return BM_X0 + 3;
        const frac = useLog ? Math.log1p(v) / Math.log1p(lMax) : v / lMax;
        return BM_X0 + 4 + Math.min(1, frac) * (BM_W - 8);
      }};

      P.countries.forEach(c => {{
        const v = c.lanes[li];
        if (v <= 0 || c.name === ctry.name) return;
        const tx = normX(v);
        const tk = el("line", {{
          class: "bm-tick",
          x1: tx.toFixed(1), y1: (y - 6.5).toFixed(1),
          x2: tx.toFixed(1), y2: (y + 6.5).toFixed(1),
          stroke: TH.tick, "stroke-width": "1.2",
        }}, rowG);
        tk.addEventListener("mousemove", ev => {{
          ev.stopPropagation();
          const rank = c.ranks[li] || "\u2014";
          const totC = P.lane_nonzero_n[li] || 1;
          showTip(
            `<div class="tip-t">${{esc(c.name)}} \u00b7 ${{esc(ln.short)}}</div><div class="tip-g">` +
            `<span class="tip-k">Incidents</span><span class="tip-v">${{fmtInt(v)}}</span>` +
            `<span class="tip-k">Global Rank</span><span class="tip-v">#${{rank}} of ${{totC}}</span>` +
            `<span class="tip-k">Country Total</span><span class="tip-v">${{fmtInt(c.incidents)}}</span>` +
            `</div>`, ev
          );
        }});
        tk.addEventListener("mouseleave", hideTip);
        tk.addEventListener("click", ev => {{
          ev.stopPropagation();
          pickCountry(c.name);
        }});
      }});

      const cVal = ctry ? ctry.lanes[li] : 0;
      const cx = normX(cVal);
      const pill = el("g", {{ style: "cursor:pointer" }}, rowG);
      const pillLbl = fmtK(cVal);
      const pillW = Math.max(26, pillLbl.length * 6.8 + 10);
      const pillX = Math.max(BM_X0 + pillW / 2, Math.min(BM_X1 - pillW / 2, cx));
      el("rect", {{ x: (pillX - pillW / 2).toFixed(1), y: (y - 10).toFixed(1), width: pillW.toFixed(1), height: "20", rx: "10", fill: col, stroke: TH.badge_ring, "stroke-width": "1.6" }}, pill);
      el("text", {{
        x: pillX.toFixed(1), y: (y + 3.8).toFixed(1),
        "text-anchor": "middle", fill: "#ffffff",
        "font-size": "11",
        "font-weight": "850",
        "font-variant-numeric": "tabular-nums",
      }}, pill).textContent = pillLbl;

      pill.addEventListener("mousemove", ev => {{
        ev.stopPropagation();
        const rank = ctry.ranks[li];
        const totC = P.lane_nonzero_n[li] || 1;
        const pct = rank ? Math.round(100 * (1 - (rank - 1) / Math.max(totC, 1))) : 0;
        showTip(
          `<div class="tip-t">${{esc(ctry.name)}} \u00b7 ${{esc(ln.name)}}</div><div class="tip-g">` +
          `<span class="tip-k">Incidents</span><span class="tip-v">${{fmtInt(cVal)}}</span>` +
          `<span class="tip-k">Global Rank</span><span class="tip-v">${{rank ? `#${{rank}} of ${{totC}}` : "None"}}</span>` +
          `<span class="tip-k">Percentile</span><span class="tip-v">${{rank ? `Top ${{Math.max(1, 100 - pct)}}%` : "0%"}}</span>` +
          `</div>`, ev
        );
      }});
      pill.addEventListener("mouseleave", hideTip);

      rowG.addEventListener("mouseenter", () => {{ hoveredLane = li; applyHighlight(); }});
      rowG.addEventListener("mouseleave", () => {{ hoveredLane = null; applyHighlight(); hideTip(); }});
      rowG.addEventListener("mousemove", ev => {{
        if (ev.target && ev.target.classList && ev.target.classList.contains("bm-tick")) return;
        const unrepRow = ln.unreported ? `<span class="tip-k">Incl. Unreported Cas.</span><span class="tip-v">${{fmtInt(ln.unreported)}}</span>` : "";
        showTip(
          `<div class="tip-t" style="color:${{col}}">${{esc(ln.name)}}</div><div class="tip-g">` +
          `<span class="tip-k">Incidents</span><span class="tip-v">${{fmtInt(ln.incidents)}} (${{ln.share_pct}}%)</span>` +
          `<span class="tip-k">Fatalities</span><span class="tip-v">${{fmtInt(ln.kills)}}</span>` +
          `<span class="tip-k">Wounded</span><span class="tip-v">${{fmtInt(ln.wounds)}}</span>` +
          unrepRow +
          `</div>`, ev
        );
      }});
      rowG.addEventListener("click", () => {{
        pinnedLane = pinnedLane === li ? null : li;
        updatePinPill();
        applyHighlight();
      }});
    }});
  }}

  function lerpHex(a, b, t) {{
    const pa = parseInt(a.slice(1), 16), pb = parseInt(b.slice(1), 16);
    const r = Math.round(((pa >> 16) & 255) * (1 - t) + ((pb >> 16) & 255) * t);
    const g = Math.round(((pa >> 8) & 255) * (1 - t) + ((pb >> 8) & 255) * t);
    const bl = Math.round((pa & 255) * (1 - t) + (pb & 255) * t);
    return `rgb(${{r}},${{g}},${{bl}})`;
  }}
  function heatColor(norm) {{
    const stops = TH.heat_stops;
    const x = Math.max(0, Math.min(1, norm)) * (stops.length - 1);
    const i = Math.min(stops.length - 2, Math.floor(x));
    return lerpHex(stops[i], stops[i + 1], x - i);
  }}

  function renderTemporalPanel() {{
    gTime.innerHTML = "";
    const titleEl = document.getElementById("tempTitle");
    if (activeTab === "wave") {{
      titleEl.textContent = `Escalation Wave & YoY Velocity (${{y0}}\u2013${{y1}})`;
      renderEscalationWave();
    }} else {{
      titleEl.textContent = `Monthly Seasonality Matrix (${{y0}}\u2013${{y1}} \u00d7 12 Mos)`;
      renderSeasonalityMatrix();
    }}
  }}

  function renderEscalationWave() {{
    const X0 = 674, X1 = 1202, Y0 = 352, Y1 = 568;
    const W = X1 - X0, H = Y1 - Y0;
    const nY = P.years.length;
    const maxTot = Math.max(1, ...P.year_totals);
    const stepBase = maxTot > 5000 ? 5000 : (maxTot > 1000 ? 500 : 100);
    const niceMax = Math.ceil(maxTot / stepBase) * stepBase;
    const maxMassPct = Math.max(8, Math.ceil((Math.max(...P.year_mass_pct, 1) + 4) / 4) * 4);

    const xOf = yi => nY === 1 ? X0 + W / 2 : X0 + (yi / (nY - 1)) * W;
    const yOf = v => Y1 - (v / niceMax) * H;
    const yPct = p => Y1 - (p / maxMassPct) * H;

    for (let t = 0; t <= 4; t++) {{
      const v = (niceMax * t) / 4;
      const gy = yOf(v);
      el("line", {{ x1: X0, y1: gy.toFixed(1), x2: X1, y2: gy.toFixed(1), stroke: TH.panel_border, "stroke-dasharray": t ? "2 3" : "none" }}, gTime);
      el("text", {{ x: X0 - 7, y: (gy + 3.6).toFixed(1), "text-anchor": "end", fill: TH.text3, "font-size": "11", "font-weight": "650" }}, gTime).textContent = fmtK(v);
      const pv = (maxMassPct * t) / 4;
      el("text", {{ x: X1 + 7, y: (gy + 3.6).toFixed(1), fill: TH.accent, "font-size": "11", "font-weight": "700" }}, gTime).textContent = `${{pv.toFixed(0)}}%`;
    }}
    el("text", {{ x: X1 + 45, y: (Y0 + Y1) / 2, transform: `rotate(90 ${{X1 + 45}} ${{(Y0 + Y1) / 2}})`, "text-anchor": "middle", fill: TH.accent, "font-size": "11", "font-weight": "750", "letter-spacing": "0.03em" }}, gTime).textContent = "MASS-CASUALTY %";

    const stackOrder = [4, 3, 2, 1, 0];
    const cum = Array.from({{ length: nY }}, () => 0);
    stackOrder.forEach(li => {{
      const base = cum.slice();
      const top = cum.map((c, yi) => c + P.yearly[li][yi]);
      for (let yi = 0; yi < nY; yi++) cum[yi] = top[yi];
      if (top.every((v, yi) => v === base[yi])) return;
      const col = laneColor(li);
      let d = `M${{xOf(0).toFixed(1)}},${{yOf(top[0]).toFixed(1)}}`;
      for (let yi = 1; yi < nY; yi++) d += `L${{xOf(yi).toFixed(1)}},${{yOf(top[yi]).toFixed(1)}}`;
      for (let yi = nY - 1; yi >= 0; yi--) d += `L${{xOf(yi).toFixed(1)}},${{yOf(base[yi]).toFixed(1)}}`;
      d += "Z";
      const path = el("path", {{ class: "area-layer", "data-lane": String(li), d, fill: col, "fill-opacity": "0.78", stroke: col, "stroke-width": "0.8" }}, gTime);
      path.addEventListener("mouseenter", () => {{ hoveredLane = li; applyHighlight(); }});
      path.addEventListener("mouseleave", () => {{ hoveredLane = null; applyHighlight(); hideTip(); }});
      path.addEventListener("click", () => {{ pinnedLane = pinnedLane === li ? null : li; updatePinPill(); applyHighlight(); }});
    }});

    if (nY >= 2) {{
      let ld = `M${{xOf(0).toFixed(1)}},${{yPct(P.year_mass_pct[0]).toFixed(1)}}`;
      for (let yi = 1; yi < nY; yi++) ld += `L${{xOf(yi).toFixed(1)}},${{yPct(P.year_mass_pct[yi]).toFixed(1)}}`;
      el("path", {{ d: ld, fill: "none", stroke: IS_LIGHT ? "#991b1b" : "#fecaca", "stroke-width": "2", "stroke-dasharray": "4 2.5" }}, gTime);
      P.year_mass_pct.forEach((pv, yi) => {{
        el("circle", {{ cx: xOf(yi).toFixed(1), cy: yPct(pv).toFixed(1), r: "2.3", fill: TH.accent, stroke: TH.bg, "stroke-width": "0.9" }}, gTime);
      }});
    }}

    const pkYi = P.years.indexOf(P.peak.year);
    if (pkYi >= 0) {{
      const px = xOf(pkYi), py = yOf(P.peak.val);
      el("circle", {{ cx: px.toFixed(1), cy: py.toFixed(1), r: "4", fill: TH.headline, stroke: TH.bg, "stroke-width": "1.5" }}, gTime);
      const lx = Math.min(X1 - 92, Math.max(X0 + 92, px - 14));
      el("text", {{ x: lx.toFixed(1), y: Math.max(Y0 + 12, py - 8).toFixed(1), "text-anchor": "middle", fill: TH.headline, "font-size": "11", "font-weight": "850" }}, gTime).textContent =
        `${{P.peak.year}} Peak \u00b7 ${{fmtInt(P.peak.val)}} (${{P.peak.surge}})`;
    }}

    const cG = el("g", {{ "pointer-events": "none" }}, gTime);
    el("text", {{ x: X0 + 10, y: Y0 + 15, fill: TH.text2, "font-size": "11", "font-weight": "650" }}, cG).textContent =
      `Stacked: 5 Severity Tiers \u00b7 Dashed: Mass-Casualty (>20) Share %`;
    el("text", {{ x: X0 + 10, y: Y0 + 30, fill: TH.text3, "font-size": "11", "font-weight": "600" }}, cG).textContent =
      `Hover chart for annual YoY acceleration & suicide lethality.`;

    const ticks = new Set([0, nY - 1]);
    const step = nY <= 7 ? 1 : (nY <= 12 ? 2 : 3);
    for (let i = 0; i < nY; i += step) {{
      if (nY - 1 - i >= 2) ticks.add(i);
    }}
    [...ticks].sort((a, b) => a - b).forEach(yi => {{
      const tx = xOf(yi);
      const isLast = yi === nY - 1;
      el("line", {{ x1: tx.toFixed(1), y1: Y1, x2: tx.toFixed(1), y2: Y1 + 4, stroke: isLast ? TH.headline : TH.text3 }}, gTime);
      el("text", {{
        x: tx.toFixed(1), y: Y1 + 16,
        "text-anchor": "middle",
        fill: isLast ? TH.headline : TH.text3,
        "font-size": "11",
        "font-weight": isLast ? "850" : "650",
      }}, gTime).textContent = String(P.years[yi]);
    }});

    const xLine = el("line", {{ x1: X0, y1: Y0, x2: X0, y2: Y1, stroke: TH.headline, "stroke-width": "1.2", "stroke-dasharray": "3 2", visibility: "hidden", "pointer-events": "none" }}, gTime);
    const hit = el("rect", {{ x: X0, y: Y0, width: W, height: H, fill: "transparent", style: "cursor:crosshair" }}, gTime);
    hit.addEventListener("mousemove", ev => {{
      const pt = svg.createSVGPoint();
      pt.x = ev.clientX; pt.y = ev.clientY;
      const svgP = pt.matrixTransform(svg.getScreenCTM().inverse());
      const frac = Math.max(0, Math.min(1, (svgP.x - X0) / Math.max(W, 1)));
      const yi = Math.round(frac * (nY - 1));
      const hx = xOf(yi);
      xLine.setAttribute("x1", hx.toFixed(1));
      xLine.setAttribute("x2", hx.toFixed(1));
      xLine.setAttribute("visibility", "visible");
      const yr = P.years[yi];
      const yoy = P.year_yoy[yi];
      const yoyStr = yoy === null ? "baseline" : `${{yoy >= 0 ? "+" : ""}}${{yoy.toFixed(1)}}% YoY`;
      const yoyCol = yoy === null ? TH.tip_muted : (yoy > 0 ? "#F43F5E" : "#2DD4BF");
      let rows = `<span class="tip-k">Total Incidents</span><span class="tip-v">${{fmtInt(P.year_totals[yi])}}</span>` +
                 `<span class="tip-k">YoY Velocity</span><span class="tip-v" style="color:${{yoyCol}}">${{yoyStr}}</span>` +
                 `<span class="tip-k">Fatalities</span><span class="tip-v">${{fmtInt(P.year_kills[yi])}}</span>` +
                 `<span class="tip-k">Mass-Casualty (&gt;20)</span><span class="tip-v">${{P.year_mass_pct[yi].toFixed(1)}}%</span>` +
                 `<span class="tip-k">Suicide Share</span><span class="tip-v">${{P.year_suic_pct[yi].toFixed(1)}}%</span>`;
      P.lanes.forEach((ln, li) => {{
        rows += `<span class="tip-k" style="color:${{laneColor(li)}}">${{esc(ln.short)}}</span><span class="tip-v">${{fmtInt(P.yearly[li][yi])}}</span>`;
      }});
      showTip(`<div class="tip-t">Year ${{yr}} Escalation Profile</div><div class="tip-g">${{rows}}</div>`, ev);
    }});
    hit.addEventListener("mouseleave", () => {{ xLine.setAttribute("visibility", "hidden"); hideTip(); }});
  }}

  function renderSeasonalityMatrix() {{
    const S = P.seasonality;
    const X0 = 674, X1 = 1250, BAR_Y0 = 350, BAR_Y1 = 385, GRID_Y0 = 403, GRID_Y1 = 582;
    const W = X1 - X0, H = GRID_Y1 - GRID_Y0;
    const nY = P.years.length;
    const colW = W / 12;
    const rowH = H / Math.max(nY, 1);

    const maxMo = Math.max(1, ...S.month_totals);
    S.month_totals.forEach((tot, mi) => {{
      const cx = X0 + mi * colW;
      const bh = Math.max(3, ((BAR_Y1 - BAR_Y0 - 14) * tot) / maxMo);
      const isPeak = mi === S.busiest_m;
      el("rect", {{
        x: (cx + 4).toFixed(1), y: (BAR_Y1 - bh).toFixed(1),
        width: (colW - 8).toFixed(1), height: bh.toFixed(1),
        rx: "2.5", fill: isPeak ? TH.headline : TH.cyan, "fill-opacity": isPeak ? "0.95" : "0.62",
      }}, gTime);
      el("text", {{
        x: (cx + colW / 2).toFixed(1), y: (BAR_Y1 - bh - 3).toFixed(1),
        "text-anchor": "middle", fill: isPeak ? TH.headline : TH.text3,
        "font-size": "11", "font-weight": isPeak ? "850" : "650",
      }}, gTime).textContent = `${{S.month_shares[mi]}}%`;
      el("text", {{
        x: (cx + colW / 2).toFixed(1), y: (GRID_Y0 - 5).toFixed(1),
        "text-anchor": "middle", fill: isPeak ? TH.headline : TH.text2,
        "font-size": "11", "font-weight": isPeak ? "850" : "700",
      }}, gTime).textContent = MONTHS[mi];
    }});

    const maxCell = Math.max(1, ...S.cells.map(c => c.n));
    P.years.forEach((yr, yi) => {{
      const ry = GRID_Y0 + yi * rowH;
      const isLast = yi === nY - 1;
      if (nY <= 12 || yi % 2 === 0 || isLast) {{
        el("text", {{
          x: X0 - 6, y: (ry + rowH * 0.5 + 3.6).toFixed(1),
          "text-anchor": "end", fill: isLast ? TH.headline : TH.text3,
          "font-size": "11", "font-weight": isLast ? "850" : "650",
        }}, gTime).textContent = String(yr);
      }}
    }});

    S.cells.forEach(c => {{
      const cx = X0 + c.m * colW;
      const cy = GRID_Y0 + c.yi * rowH;
      const norm = c.n > 0 ? Math.pow(c.n / maxCell, 0.55) : 0;
      const fill = c.n === 0 ? TH.track : heatColor(norm);
      const r = el("rect", {{
        class: "hm-cell",
        x: (cx + 1.2).toFixed(1), y: (cy + 0.8).toFixed(1),
        width: Math.max(3, colW - 2.4).toFixed(1), height: Math.max(2, rowH - 1.6).toFixed(1),
        rx: "2", fill,
      }}, gTime);
      r.addEventListener("mousemove", ev => {{
        const vsAvg = S.avg_cell > 0 ? ((c.n - S.avg_cell) / S.avg_cell) * 100 : 0;
        const vsStr = `${{vsAvg >= 0 ? "+" : ""}}${{vsAvg.toFixed(1)}}% vs. avg`;
        showTip(
          `<div class="tip-t">${{MONTHS[c.m]}} ${{c.y}}</div><div class="tip-g">` +
          `<span class="tip-k">Incidents</span><span class="tip-v">${{fmtInt(c.n)}}</span>` +
          `<span class="tip-k">Fatalities</span><span class="tip-v">${{fmtInt(c.k)}}</span>` +
          `<span class="tip-k">Mass-Casualty (&gt;20)</span><span class="tip-v">${{fmtInt(c.mass)}}</span>` +
          `<span class="tip-k">vs. Monthly Avg (${{S.avg_cell}})</span><span class="tip-v">${{vsStr}}</span>` +
          `</div>`, ev
        );
      }});
      r.addEventListener("mouseleave", hideTip);
    }});

    el("text", {{ x: X0, y: 599, fill: TH.text2, "font-size": "11", "font-weight": "650" }}, gTime).textContent =
      `Busiest month: ${{MONTHS[S.busiest_m]}} (${{S.month_shares[S.busiest_m]}}%) \u00b7 Quietest: ${{MONTHS[S.quietest_m]}} (${{S.month_shares[S.quietest_m]}}%) \u00b7 ${{fmtInt(S.valid_total)}} dated monthly incidents`;
  }}

  function updatePinPill() {{
    if (pinnedLane === null) {{
      pinPill.classList.remove("show");
    }} else {{
      pinTxt.textContent = P.lanes[pinnedLane].short;
      pinPill.style.background = laneColor(pinnedLane);
      pinPill.classList.add("show");
    }}
    xfSync();
  }}
  pinPill.addEventListener("click", () => {{
    pinnedLane = null;
    updatePinPill();
    applyHighlight();
  }});

  function applyHighlight() {{
    const active = hoveredLane !== null ? hoveredLane : pinnedLane;
    document.querySelectorAll(".lane-row").forEach(n => {{
      const li = Number(n.dataset.lane);
      n.classList.toggle("dimmed", active !== null && li !== active);
    }});
    document.querySelectorAll(".bus-line").forEach(n => {{
      const li = Number(n.dataset.lane);
      if (active === null) {{
        n.classList.remove("dimmed");
        n.style.strokeOpacity = IS_LIGHT ? "0.46" : "0.52";
      }} else if (li === active) {{
        n.classList.remove("dimmed");
        n.style.strokeOpacity = "0.94";
      }} else {{
        n.classList.add("dimmed");
      }}
    }});
    document.querySelectorAll(".area-layer").forEach(n => {{
      const li = Number(n.dataset.lane);
      n.classList.toggle("dimmed", active !== null && li !== active);
    }});
    document.querySelectorAll(".spot").forEach(n => {{
      if (active === null) {{
        n.classList.remove("dimmed");
      }} else {{
        const list = (n.dataset.lanes || "").split(",").map(Number);
        n.classList.toggle("dimmed", !list.includes(active));
      }}
    }});
  }}

  function applyCam() {{
    gWorld.setAttribute("transform", `translate(${{cam.tx.toFixed(2)}},${{cam.ty.toFixed(2)}}) scale(${{cam.sc.toFixed(3)}})`);
    const regLbls = gWorld.querySelector(".atlas-reg-lbls");
    if (regLbls) regLbls.style.opacity = cam.sc > 1.8 ? "0" : "1";
    rwScaleEl.textContent = `${{cam.sc.toFixed(1)}}\u00d7`;
    renderBus();
    applyHighlight();
  }}
  function zoomAt(factor, cx, cy) {{
    const nextS = Math.max(1.0, Math.min(8.0, cam.sc * factor));
    const ratio = nextS / cam.sc;
    cam = clampMapCam(cx - (cx - cam.tx) * ratio, cy - (cy - cam.ty) * ratio, nextS);
    applyCam();
  }}
  document.getElementById("rwIn").addEventListener("click", () => zoomAt(1.5, 294, 223));
  document.getElementById("rwOut").addEventListener("click", () => zoomAt(1 / 1.5, 294, 223));
  document.getElementById("rwReset").addEventListener("click", () => {{ cam = {{ tx: 0, ty: 0, sc: 1.0 }}; applyCam(); }});

  const mapWrap = document.getElementById("mapClipWrap");
  mapWrap.addEventListener("wheel", ev => {{
    ev.preventDefault();
    const pt = svg.createSVGPoint();
    pt.x = ev.clientX; pt.y = ev.clientY;
    const sp = pt.matrixTransform(svg.getScreenCTM().inverse());
    zoomAt(ev.deltaY < 0 ? 1.25 : 1 / 1.25, sp.x, sp.y);
  }}, {{ passive: false }});
  mapWrap.addEventListener("mousedown", ev => {{
    if (cam.sc <= 1.01) return;
    drag = {{ x: ev.clientX, y: ev.clientY, tx: cam.tx, ty: cam.ty }};
  }});
  window.addEventListener("mousemove", ev => {{
    if (!drag) return;
    const dx = ev.clientX - drag.x;
    const scaleX = 1280 / (svg.getBoundingClientRect().width || 1280);
    const dy = ev.clientY - drag.y;
    cam = clampMapCam(drag.tx + dx * scaleX, drag.ty + dy * scaleX, cam.sc);
    applyCam();
  }});
  window.addEventListener("mouseup", () => {{ drag = null; }});

  tempTabs.querySelectorAll("button").forEach(btn => {{
    btn.addEventListener("click", () => {{
      tempTabs.querySelectorAll("button").forEach(b => b.classList.remove("on"));
      btn.classList.add("on");
      activeTab = btn.dataset.tab;
      renderTemporalPanel();
      applyHighlight();
    }});
  }});

  renderQuickPills();
  renderHotspots();
  renderLanesAndBenchmarks();
  renderBus();
  renderTemporalPanel();
  requestAnimationFrame(positionOverlays);
  new ResizeObserver(positionOverlays).observe(document.getElementById("stage"));
}})();
</script>
</body>
</html>"""


def render_rising_wave(ctx: Any, stretch_height: bool = True) -> None:
    """Streamlit wrapper rendering the de-duplicated Rising Wave Trends view."""
    import crossfilter

    payload = cached_rising_wave_payload(ctx.sel)
    html_doc = crossfilter.instrument(render_rising_wave_html(payload, mode=ctx.mode, stretch_height=stretch_height))
    st.iframe(
        html_doc,
        width="stretch",
        height="stretch" if stretch_height else "content",
        alt="The Rising Wave of Global Terrorism",
    )
