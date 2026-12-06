"""Bundled Geographic Flow-to-Bar Map for AEGIS Global Terrorism Dashboard.

Visual architecture modeled on curvilinear bundled-ribbon cartography:
* Natural Earth basemap (cropped below -56 deg latitude), zero external CDN calls.
* Top-3 vertical summary bars atop parallel-lane bundled Bezier flow trunks.
* 3-tier lethality intensity classification based on valid casualty counts per incident.
* Self-contained HTML5 + SVG + Vanilla JS canvas supporting instant Cities/Countries
  and Locations/Incidents/Casualties switching, tier pinning, smart edge-aware tooltips,
  and one-click dashboard filtering.
"""
from __future__ import annotations

import functools
import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import streamlit as st

import core
import theme
from components import shared_atlas_engine

APP_DIR = Path(__file__).resolve().parent.parent
WORLD_JSON = APP_DIR / "assets" / "world_110m_countries.json"

# Museum canvas geometry calibrated cleanly to Overview Bento (~1.94:1) with bottom legend padding
VIEW_W = 1240.0
VIEW_H = 640.0
MAP_LEFT = 84.0
MAP_RIGHT = 1156.0
MAP_BOTTOM = 602.0
BAR_BASE_Y = 128.0
BAR_TOP_MIN_Y = 42.0
BAR_MAX_H = BAR_BASE_Y - BAR_TOP_MIN_Y  # 86px (>= 18px top clearance above callout labels)
BAR_W = 26.0
TRUNK_X = (718.0, 752.0, 786.0)         # Tier 0 (Left), Tier 1 (Mid), Tier 2 (Right) with 8px gaps

# 3-Tier Lethality Classification (Casualties per Incident with valid counts)
TIERS = (
    {
        "idx": 0,
        "key": "contained",
        "name": "Contained",
        "range": "< 2.0",
        "threshold": "< 2.0 cas/inc",
        "desc": "Low-intensity events (< 2.0 reported casualties per incident)",
    },
    {
        "idx": 1,
        "key": "elevated",
        "name": "Elevated",
        "range": "2.0 – 5.9",
        "threshold": "2.0 – 5.9 cas/inc",
        "desc": "Moderate lethality (2.0 to 5.9 reported casualties per incident)",
    },
    {
        "idx": 2,
        "key": "critical",
        "name": "Critical",
        "range": "≥ 6.0",
        "threshold": "≥ 6.0 cas/inc",
        "desc": "High-lethality mass-casualty hotspots (≥ 6.0 reported casualties/inc)",
    },
)

THEMES = {
    "dark": {
        "bg": "#050C18",
        "bg_center": "#0A192F",
        "land": "#102442",
        "land_stroke": "#1E3F6B",
        "text": "#F8FAFC",
        "text2": "#CBD5E1",
        "text3": "#94A3B8",
        "rule": "rgba(56, 189, 248, 0.24)",
        "pill_bg": "rgba(7, 17, 34, 0.90)",
        "pill_border": "rgba(56, 189, 248, 0.24)",
        "pill_active_bg": "#0EA5E9",
        "pill_active_border": "rgba(125, 211, 252, 0.50)",
        "pill_active_text": "#FFFFFF",
        "tiers": ("#38BDF8", "#A78BFA", "#F43F5E"),
        "glows": ("#7DD3FC", "#C4B5FD", "#FB7185"),
        "bar_text": ("#050C18", "#050C18", "#F8FAFC"),
        "tip_bg": "#0B1A30",
        "tip_text": "#F8FAFC",
        "tip_muted": "#94A3B8",
        "tip_border": "#38BDF8",
        "tip_shadow": "0 14px 36px rgba(2, 8, 20, 0.65)",
        "base_opacity": 0.46,
        "halo_stroke": "rgba(5, 12, 24, 0.78)",
        "legend_ring": "rgba(56, 189, 248, 0.85)",
        "legend_dash": "rgba(148, 163, 184, 0.45)",
        "cam_bg": "rgba(10, 22, 42, 0.90)",
        "pulse": "#38BDF8",
    },
    "light": {
        "bg": "#F4F5FB",
        "bg_center": "#FFFFFF",
        "land": "#E2E8F0",
        "land_stroke": "#FFFFFF",
        "text": "#0F172A",
        "text2": "#334155",
        "text3": "#64748B",
        "rule": "rgba(15, 23, 42, 0.16)",
        "pill_bg": "rgba(255, 255, 255, 0.94)",
        "pill_border": "rgba(15, 23, 42, 0.14)",
        "pill_active_bg": "#3290BB",
        "pill_active_border": "#3290BB",
        "pill_active_text": "#FFFFFF",
        "tiers": ("#0284C7", "#7C3AED", "#E11D48"),
        "glows": ("#0EA5E9", "#8B5CF6", "#F43F5E"),
        "bar_text": ("#FFFFFF", "#FFFFFF", "#FFFFFF"),
        "tip_bg": "#0B1A30",
        "tip_text": "#F8FAFC",
        "tip_muted": "#94A3B8",
        "tip_border": "#38BDF8",
        "tip_shadow": "0 12px 30px rgba(15, 23, 42, 0.22)",
        "base_opacity": 0.50,
        "halo_stroke": "rgba(248, 250, 252, 0.90)",
        "legend_ring": "rgba(2, 132, 199, 0.82)",
        "legend_dash": "rgba(71, 85, 105, 0.40)",
        "cam_bg": "rgba(255, 255, 255, 0.92)",
        "pulse": "#3290BB",
    },
}
# Dark mode is re-skinned from the single MATTE token source (theme.py): zero neon, matte obsidian.
THEMES["dark"] = theme.matte_overlay(THEMES["dark"])


# --------------------------------------------------------------------------------------
# Natural Earth Projection & Basemap SVG Path Cache
# --------------------------------------------------------------------------------------
def _project_ne(lon, lat):
    """Natural Earth forward projection (identical coefficients to charts._project)."""
    lam, phi = np.radians(lon), np.radians(lat)
    p2 = phi * phi
    p4 = p2 * p2
    x = lam * (0.8707 - 0.131979 * p2 + p4 * (-0.013791 + p4 * (0.003971 * p2 - 0.001529 * p4)))
    y = phi * (1.007226 + p2 * (0.015085 + p4 * (-0.044475 + 0.028874 * p2 - 0.005916 * p4)))
    return x, y


_NE_X0 = float(_project_ne(np.array([-172.0]), np.array([0.0]))[0][0])
_NE_X1 = float(_project_ne(np.array([180.0]), np.array([0.0]))[0][0])
_NE_Y0 = float(_project_ne(np.array([0.0]), np.array([-56.0]))[1][0])
_NE_SCALE = (MAP_RIGHT - MAP_LEFT) / (_NE_X1 - _NE_X0)


def project_lon_lat(lon: float | np.ndarray, lat: float | np.ndarray) -> tuple[Any, Any]:
    """Project (lon, lat) coordinates into fixed 1280x720 SVG canvas coordinates."""
    lon_c = np.clip(lon, -172.0, 180.0)
    lat_c = np.clip(lat, -56.0, 83.6)
    px, py = _project_ne(lon_c, lat_c)
    sx = MAP_LEFT + (px - _NE_X0) * _NE_SCALE
    sy = MAP_BOTTOM - (py - _NE_Y0) * _NE_SCALE
    return sx, sy


@functools.lru_cache(maxsize=1)
def basemap_svg_paths() -> str:
    """Return all world landmass polygons concatenated into compact SVG path commands."""
    raw = json.loads(WORLD_JSON.read_text(encoding="utf-8"))["countries"]
    parts_out: list[str] = []
    for c in raw:
        if c["name"] == "Fr. S. Antarctic Lands":
            continue
        for ring in c["rings"]:
            arr = np.asarray(ring, dtype=float)
            if len(arr) < 3:
                continue
            # Drop rings completely below -56 deg S
            if np.nanmax(arr[:, 1]) < -56.0:
                continue
            for seg in np.split(arr, np.flatnonzero(np.abs(np.diff(arr[:, 0])) > 180) + 1):
                if len(seg) < 3:
                    continue
                sx, sy = project_lon_lat(seg[:, 0], seg[:, 1])
                coords = "L".join(f"{vx:.1f},{vy:.1f}" for vx, vy in zip(sx, sy, strict=True))
                parts_out.append(f"M{coords}Z")
    return "".join(parts_out)


@functools.lru_cache(maxsize=1)
def _country_primary_bboxes() -> dict[str, tuple[float, float, float, float]]:
    """Dominant landmass SVG bounding box per GTD country (avoids tiny island outliers skewing zoom)."""
    raw = json.loads(WORLD_JSON.read_text(encoding="utf-8"))["countries"]
    boxes: dict[str, tuple[float, float, float, float]] = {}
    for c in raw:
        gtd = str(c.get("gtd") or "").strip()
        if not gtd or gtd == "Fr. S. Antarctic Lands":
            continue
        best_area = -1.0
        best_box: tuple[float, float, float, float] | None = None
        for ring in c["rings"]:
            arr = np.asarray(ring, dtype=float)
            if len(arr) < 3 or np.nanmax(arr[:, 1]) < -56.0:
                continue
            for seg in np.split(arr, np.flatnonzero(np.abs(np.diff(arr[:, 0])) > 180) + 1):
                if len(seg) < 3:
                    continue
                sx, sy = project_lon_lat(seg[:, 0], seg[:, 1])
                x0, x1 = float(np.min(sx)), float(np.max(sx))
                y0, y1 = float(np.min(sy)), float(np.max(sy))
                area = max(x1 - x0, 1.0) * max(y1 - y0, 1.0)
                if area > best_area:
                    best_area = area
                    best_box = (x0, y0, x1, y1)
        if best_box is not None:
            boxes[gtd] = best_box
    return boxes


def _compute_focus_camera(
    nodes: list[dict],
    focus_countries: tuple[str, ...] = (),
    focus_regions: tuple[str, ...] = (),
    search_query: str = "",
    tight_auto: bool = False,
) -> dict | None:
    """Compute optimal framing camera (tx, ty, scale) with ~18% margin for active geographic filters or search."""
    if not nodes:
        return None
    ql = search_query.strip().lower()
    matched: list[dict] = []
    label = ""

    if ql:
        matched = [
            n for n in nodes
            if ql in n["location_label"].lower() or ql in n["country"].lower() or ql in n["region"].lower()
        ]
        label = search_query.strip()
    elif focus_countries:
        cset = set(focus_countries)
        matched = [n for n in nodes if n["country"] in cset]
        label = focus_countries[0] if len(focus_countries) == 1 else f"{len(focus_countries)} countries"
    elif focus_regions:
        rset = set(focus_regions)
        matched = [n for n in nodes if n["region"] in rset]
        label = focus_regions[0] if len(focus_regions) == 1 else f"{len(focus_regions)} regions"
    elif tight_auto:
        xs = [n["x"] for n in nodes]
        ys = [n["y"] for n in nodes]
        distinct_c = {n["country"] for n in nodes}
        if len(distinct_c) <= 6 and (max(xs) - min(xs)) < 260.0 and (max(ys) - min(ys)) < 190.0:
            matched = nodes
            label = next(iter(distinct_c)) if len(distinct_c) == 1 else f"{len(distinct_c)} countries"

    if not matched and not focus_countries:
        return None

    bboxes = _country_primary_bboxes()
    xs_pt = [float(n["x"]) for n in matched]
    ys_pt = [float(n["y"]) for n in matched]

    if len(xs_pt) >= 8:
        min_x, max_x = float(np.percentile(xs_pt, 2)), float(np.percentile(xs_pt, 98))
        min_y, max_y = float(np.percentile(ys_pt, 2)), float(np.percentile(ys_pt, 98))
    elif xs_pt:
        min_x, max_x = min(xs_pt), max(xs_pt)
        min_y, max_y = min(ys_pt), max(ys_pt)
    else:
        min_x = max_x = min_y = max_y = 0.0

    # Blend country primary polygon bounds when focusing 1-2 explicit countries (handles single country dots cleanly)
    if focus_countries and len(focus_countries) <= 3 and not ql:
        c_boxes = [bboxes[c] for c in focus_countries if c in bboxes]
        if c_boxes:
            bx0 = min(b[0] for b in c_boxes)
            by0 = min(b[1] for b in c_boxes)
            bx1 = max(b[2] for b in c_boxes)
            by1 = max(b[3] for b in c_boxes)
            if xs_pt:
                min_x = min(min_x, bx0)
                max_x = max(max_x, bx1)
                min_y = min(min_y, by0)
                max_y = max(max_y, by1)
            else:
                min_x, min_y, max_x, max_y = bx0, by0, bx1, by1

    if max_x <= 0.0 and min_x <= 0.0 and not matched:
        return None

    vw, vh, vcx, vcy = 1200.0, 466.0, 620.0, 382.0
    bw = max(max_x - min_x, 26.0)
    bh = max(max_y - min_y, 22.0)
    scale = min(7.5, max(1.0, min((vw * 0.68) / bw, (vh * 0.68) / bh)))
    if scale <= 1.06:
        return None
    cx = 0.5 * (min_x + max_x)
    cy = 0.5 * (min_y + max_y)
    tx = vcx - cx * scale
    ty = vcy - cy * scale
    tx = min(40.0, max(VIEW_W * (1.0 - scale) - 40.0, tx))
    ty = min(132.0, max(VIEW_H * (1.0 - scale) - 40.0, ty))
    return {
        "tx": round(tx, 2),
        "ty": round(ty, 2),
        "scale": round(scale, 3),
        "label": label,
        "match_ids": [n["id"] for n in matched[:24]],
    }


# --------------------------------------------------------------------------------------
# Phase 2: Vectorized Data Hygiene & Geospatial Tier Aggregation
# --------------------------------------------------------------------------------------
def _classify_tier(cas_per_inc: float | None) -> int:
    if cas_per_inc is None or not np.isfinite(cas_per_inc) or cas_per_inc < 2.0:
        return 0
    if cas_per_inc < 6.0:
        return 1
    return 2


def _fast_non_unknown_mode(sub_df: pd.DataFrame, group_col: str, target_col: str, fallback: str) -> pd.Series:
    """Most frequent non-Unknown string label per group key; Unknown only if nothing named exists."""
    if sub_df.empty:
        return pd.Series(dtype=str)
    tmp = pd.DataFrame({
        "_k": sub_df[group_col].to_numpy(),
        "_v": sub_df[target_col].astype(str).str.strip(),
    })
    tmp["_is_unk"] = tmp["_v"].str.lower().isin({"", "unknown", "nan", "none"})
    cnt = tmp.groupby(["_k", "_v", "_is_unk"], sort=False, observed=True).size().reset_index(name="_n")
    cnt = cnt.sort_values(["_k", "_is_unk", "_n", "_v"], ascending=[True, True, False, True])
    modes = cnt.drop_duplicates("_k").set_index("_k")["_v"]
    return modes.replace("", fallback)


def _valid_xy_mask(fdf: pd.DataFrame) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Numeric lat/lon arrays + boolean mask excluding NULL, out-of-range, and (0, 0) coordinates."""
    if fdf.empty:
        empty_f = np.array([], dtype="float64")
        empty_b = np.array([], dtype=bool)
        return empty_f, empty_f, empty_b
    lat = pd.to_numeric(fdf["latitude"], errors="coerce").to_numpy(dtype="float64")
    lon = pd.to_numeric(fdf["longitude"], errors="coerce").to_numpy(dtype="float64")
    valid = (
        np.isfinite(lat)
        & np.isfinite(lon)
        & (lat >= -90.0)
        & (lat <= 90.0)
        & (lon >= -180.0)
        & (lon <= 180.0)
        & ~((lat == 0.0) & (lon == 0.0))
    )
    return lat, lon, valid


def _known_city_mask(fdf: pd.DataFrame, valid_xy: np.ndarray) -> np.ndarray:
    if fdf.empty or not valid_xy.any():
        return np.zeros(len(fdf), dtype=bool)
    city_ser = fdf["city"]
    if isinstance(city_ser.dtype, pd.CategoricalDtype):
        unk_codes = {
            i
            for i, cat in enumerate(city_ser.cat.categories)
            if pd.isna(cat) or str(cat).strip().lower() in ("", "unknown", "nan", "none")
        }
        codes = city_ser.cat.codes.to_numpy()
        known = (codes >= 0) & ~np.isin(codes, list(unk_codes))
        return valid_xy & known
    s = city_ser.astype(str).str.strip().str.lower()
    return valid_xy & ~s.isin({"", "unknown", "nan", "none"}).to_numpy()


def _aggregate_granularity(
    fdf: pd.DataFrame,
    lat: np.ndarray,
    lon: np.ndarray,
    valid_xy: np.ndarray,
    granularity: str,
    max_cities: int,
) -> dict:
    """Aggregate filtered GTD incidents into ranked City or Country nodes + metadata + ribbons."""
    total_filtered = int(len(fdf))
    valid_xy_count = int(valid_xy.sum())
    excluded_no_xy = total_filtered - valid_xy_count

    if granularity == "cities":
        mask = _known_city_mask(fdf, valid_xy)
        excluded_unknown_city = valid_xy_count - int(mask.sum())
    else:
        mask = valid_xy
        excluded_unknown_city = 0

    eligible_incidents = int(mask.sum())
    if eligible_incidents == 0:
        return {
            "granularity": granularity,
            "nodes": [],
            "coverage": {
                "total_filtered": total_filtered,
                "valid_xy": valid_xy_count,
                "excluded_no_xy": excluded_no_xy,
                "excluded_unknown_city": excluded_unknown_city,
                "eligible_incidents": 0,
                "total_locations": 0,
                "shown_locations": 0,
                "shown_incidents": 0,
                "shown_share_pct": 0.0,
            },
        }

    cols = ["nkill_v", "nwound_v", "suicide", "city", "country_txt", "region_txt", "attacktype1_txt", "gname"]
    sub = fdf.loc[mask, cols].copy()
    sub["_lat"] = lat[mask]
    sub["_lon"] = lon[mask]
    nk = sub["nkill_v"].to_numpy(dtype="float64")
    nw = sub["nwound_v"].to_numpy(dtype="float64")
    both = np.isfinite(nk) & np.isfinite(nw)
    sub["_cas_both"] = np.where(both, nk + nw, np.nan)
    sub["_fatal_pos"] = np.where(np.isfinite(nk), (nk > 0).astype("float64"), np.nan)
    sub["_sui"] = (pd.to_numeric(sub["suicide"], errors="coerce").fillna(0).to_numpy() == 1).astype("int64")

    if granularity == "cities":
        if isinstance(sub["city"].dtype, pd.CategoricalDtype) and isinstance(sub["country_txt"].dtype, pd.CategoricalDtype):
            c1 = sub["city"].cat.codes.to_numpy(dtype="int64")
            c2 = sub["country_txt"].cat.codes.to_numpy(dtype="int64")
            n_c2 = len(sub["country_txt"].cat.categories) + 1
            sub["_gk"] = c1 * n_c2 + c2
        else:
            sub["_gk"] = sub["city"].astype(str).str.strip() + "\x00" + sub["country_txt"].astype(str).str.strip()
    else:
        sub["_gk"] = sub["country_txt"].astype(str).str.strip()

    agg_df = sub.groupby("_gk", sort=False, observed=True).agg(
        incidents=("_sui", "count"),
        lat=("_lat", "mean"),
        lon=("_lon", "mean"),
        fatal_sum=("nkill_v", "sum"),
        fatal_known=("nkill_v", "count"),
        wound_sum=("nwound_v", "sum"),
        wound_known=("nwound_v", "count"),
        cas_both_sum=("_cas_both", "sum"),
        cas_both_n=("_cas_both", "count"),
        fatal_inc=("_fatal_pos", "sum"),
        suicide_cnt=("_sui", "sum"),
        city=("city", "first"),
        country=("country_txt", "first"),
        region=("region_txt", "first"),
    )

    total_locations = int(len(agg_df))
    # Sort descending by incident volume, tie-broken by valid casualty volume then coordinates
    agg_df["_sort_cas"] = agg_df["fatal_sum"] + agg_df["wound_sum"]
    agg_df = agg_df.sort_values(["incidents", "_sort_cas", "lat"], ascending=[False, False, True])
    if granularity == "cities" and total_locations > max_cities:
        agg_df = agg_df.head(max_cities).copy()
    else:
        agg_df = agg_df.copy()

    # Modes only over rows belonging to plotted entities -> keeps aggregation < 40ms
    rows_top = sub[sub["_gk"].isin(agg_df.index)]
    top_attacks = _fast_non_unknown_mode(rows_top, "_gk", "attacktype1_txt", "Unknown")
    top_groups = _fast_non_unknown_mode(rows_top, "_gk", "gname", "Unattributed")

    # Project coordinates cleanly into 1280x720 SVG frame
    sx_arr, sy_arr = project_lon_lat(agg_df["lon"].to_numpy(dtype="float64"), agg_df["lat"].to_numpy(dtype="float64"))

    raw_nodes: list[dict] = []
    denom_incidents = max(total_filtered, 1)
    for pos, (gk, r) in enumerate(agg_df.iterrows()):
        inc = int(r["incidents"])
        fk = int(r["fatal_known"])
        wk = int(r["wound_known"])
        fat = int(round(float(r["fatal_sum"]))) if fk > 0 else None
        wnd = int(round(float(r["wound_sum"]))) if wk > 0 else None
        if fat is None and wnd is None:
            cas = None
        else:
            cas = (fat or 0) + (wnd or 0)

        # Lethality intensity (never treat missing nkill/nwound as 0)
        cb_n = int(r["cas_both_n"])
        if cb_n > 0:
            cas_per_inc: float | None = float(r["cas_both_sum"]) / cb_n
        elif fk > 0 or wk > 0:
            mean_k = float(r["fatal_sum"]) / fk if fk > 0 else 0.0
            mean_w = float(r["wound_sum"]) / wk if wk > 0 else 0.0
            cas_per_inc = mean_k + mean_w
        else:
            cas_per_inc = None

        fat_rate = (100.0 * float(r["fatal_inc"]) / fk) if fk > 0 else None
        sui_pct = 100.0 * float(r["suicide_cnt"]) / max(inc, 1)
        city_s = str(r["city"]).strip() if granularity == "cities" else ""
        country_s = str(r["country"]).strip()
        loc_label = f"{city_s}, {country_s}" if granularity == "cities" else country_s
        tier_idx = _classify_tier(cas_per_inc)

        raw_nodes.append({
            "id": f"{'ctry' if granularity == 'countries' else 'city'}_{pos}",
            "location_label": loc_label,
            "city": city_s,
            "country": country_s,
            "region": str(r["region"]).strip(),
            "lat": round(float(r["lat"]), 3),
            "lon": round(float(r["lon"]), 3),
            "x": round(float(sx_arr[pos]), 2),
            "y": round(float(sy_arr[pos]), 2),
            "tier_idx": tier_idx,
            "tier_name": TIERS[tier_idx]["name"],
            "incidents": inc,
            "share_of_filtered_pct": round(100.0 * inc / denom_incidents, 2),
            "casualties": cas,
            "fatalities": fat,
            "wounded": wnd,
            "casualties_per_incident": round(cas_per_inc, 2) if cas_per_inc is not None else None,
            "fatality_rate_pct": round(fat_rate, 1) if fat_rate is not None else None,
            "suicide_share_pct": round(sui_pct, 1),
            "top_attack_type": str(top_attacks.get(gk, "Unknown")),
            "top_group": str(top_groups.get(gk, "Unattributed")),
        })

    max_hdist = _assign_bundled_ribbons(raw_nodes)

    shown_incidents = sum(n["incidents"] for n in raw_nodes)
    return {
        "granularity": granularity,
        "max_hdist": round(float(max_hdist), 2),
        "nodes": raw_nodes,
        "coverage": {
            "total_filtered": total_filtered,
            "valid_xy": valid_xy_count,
            "excluded_no_xy": excluded_no_xy,
            "excluded_unknown_city": excluded_unknown_city,
            "eligible_incidents": eligible_incidents,
            "total_locations": total_locations,
            "shown_locations": len(raw_nodes),
            "shown_incidents": shown_incidents,
            "shown_share_pct": round(100.0 * shown_incidents / denom_incidents, 1),
        },
    }


def _assign_bundled_ribbons(nodes: list[dict]) -> float:
    """Assign ordered non-crossing trunk micro-lanes and compute C1 Bezier SVG paths in-place."""
    if not nodes:
        return 1.0
    max_hdist = max((abs(n["x"] - TRUNK_X[n["tier_idx"]]) for n in nodes), default=1.0) or 1.0

    for tier_idx in range(3):
        tx_center = TRUNK_X[tier_idx]
        group = [n for n in nodes if n["tier_idx"] == tier_idx]
        if not group:
            continue

        # Partition strictly by side of trunk center so fibers merge symmetrically from left & right
        left_nodes = sorted([n for n in group if n["x"] < tx_center], key=lambda n: (n["x"], -n["y"]))
        right_nodes = sorted([n for n in group if n["x"] >= tx_center], key=lambda n: (n["x"], n["y"]))

        lane_assign: list[tuple[dict, float, int]] = []
        n_left = len(left_nodes)
        for i, n in enumerate(left_nodes):
            # Outermost west (-10.5px) -> innermost center (-0.5px) filling 26px pillar base
            t = i / max(n_left - 1, 1) if n_left > 1 else 0.5
            lane_offset = -10.5 + t * 10.0
            lane_assign.append((n, lane_offset, i))

        n_right = len(right_nodes)
        for i, n in enumerate(right_nodes):
            # Innermost center (+0.5px) -> outermost east (+10.5px) filling 26px pillar base
            t = i / max(n_right - 1, 1) if n_right > 1 else 0.5
            lane_offset = 0.5 + t * 10.0
            lane_assign.append((n, lane_offset, n_right - 1 - i))

        for n, lane_dx, order_rank in lane_assign:
            x0, y0 = n["x"], n["y"]
            tx = tx_center + lane_dx
            n["tx"] = round(tx, 2)
            n["rk"] = int(order_rank)
            dx = tx - x0
            adx = abs(dx)
            dnorm = min(1.0, adx / max(max_hdist * 0.72, 180.0))

            # Vertical merge point into trunk spine (outer dots join higher, central dots lower)
            y_entry = BAR_BASE_Y + 26.0 + (1.0 - dnorm) * 58.0
            y_entry = min(y_entry, y0 - 20.0)
            y_entry = max(BAR_BASE_Y + 18.0, y_entry)

            if adx < 24.0:
                # Direct corridor straight beneath trunk: silky vertical S-curve
                dy = max(20.0, y0 - y_entry)
                c1y = y0 - 0.45 * dy
                c2y = y_entry + 0.45 * dy
                n["path"] = (
                    f"M{x0:.1f},{y0:.1f}"
                    f"C{x0:.1f},{c1y:.1f} {tx:.1f},{c2y:.1f} {tx:.1f},{y_entry:.1f}"
                    f"L{tx:.1f},{BAR_BASE_Y:.1f}"
                )
                continue

            # Elevated sweeping corridor height + gentle micro-jitter preventing dense overlaps
            rank_jit = (order_rank % 7) * 1.4 - 4.2
            corr_base = BAR_BASE_Y + 38.0 + (1.0 - dnorm) * 64.0 + rank_jit
            lift = min(74.0, max(24.0, (y0 - y_entry) * 0.34))
            y_knee = min(y0 - lift, max(corr_base, y_entry + (y0 - y_entry) * 0.42))
            y_knee = max(y_entry + 14.0, y_knee)

            # Midpoint waypoint (xm, ym) connecting vertical shoulder to curved trunk funnel
            xm = x0 + dx * 0.48
            ym = y_knee * 0.62 + (y_entry + 28.0) * 0.38
            ym = max(y_entry + 12.0, min(y0 - 14.0, ym))

            hx = dx * 0.24
            hy = (y_entry - y_knee) * 0.14

            p1x, p1y = x0, max(ym + 4.0, y0 - max(26.0, (y0 - ym) * 0.62))
            p2x, p2y = xm - hx, ym - hy
            p3x, p3y = xm + hx, ym + hy
            p4x, p4y = tx, min(ym - 4.0, y_entry + max(26.0, (ym - y_entry) * 0.65))

            n["path"] = (
                f"M{x0:.1f},{y0:.1f}"
                f"C{p1x:.1f},{p1y:.1f} {p2x:.1f},{p2y:.1f} {xm:.1f},{ym:.1f}"
                f"C{p3x:.1f},{p3y:.1f} {p4x:.1f},{p4y:.1f} {tx:.1f},{y_entry:.1f}"
                f"L{tx:.1f},{BAR_BASE_Y:.1f}"
            )
    return float(max_hdist)


def prepare_bundle_payload(
    fdf: pd.DataFrame,
    max_cities: int = 140,
    focus_countries: tuple[str, ...] = (),
    focus_regions: tuple[str, ...] = (),
    search_query: str = "",
    tight_auto: bool = False,
) -> dict:
    """Build complete pre-aggregated map payload (both Cities and Countries) + camera auto-focus target."""
    lat, lon, valid_xy = _valid_xy_mask(fdf)
    cities = _aggregate_granularity(fdf, lat, lon, valid_xy, "cities", max_cities)
    countries = _aggregate_granularity(fdf, lat, lon, valid_xy, "countries", max_cities)
    cities["focus"] = _compute_focus_camera(
        cities["nodes"], focus_countries=focus_countries, focus_regions=focus_regions,
        search_query=search_query, tight_auto=tight_auto,
    )
    countries["focus"] = _compute_focus_camera(
        countries["nodes"], focus_countries=focus_countries, focus_regions=focus_regions,
        search_query=search_query, tight_auto=tight_auto,
    )
    return {
        "cities": cities,
        "countries": countries,
    }


@st.cache_data(show_spinner=False, max_entries=64)
def cached_bundle_payload(sel: core.Selection, max_cities: int = 140, search_query: str = "") -> dict:
    """Cached map payload keyed strictly on the Selection dataclass + search intent."""
    import ui

    tight_auto = bool(sel.groups or sel.attacks or sel.targets)
    return prepare_bundle_payload(
        ui.selected(sel),
        max_cities=max_cities,
        focus_countries=sel.countries,
        focus_regions=sel.regions,
        search_query=search_query,
        tight_auto=tight_auto,
    )


# --------------------------------------------------------------------------------------
# Phase 3: Self-Contained Museum-Grade SVG + JS HTML Renderer (Zero CDN Dependencies)
# --------------------------------------------------------------------------------------
def _safe_json_for_script(obj: Any) -> str:
    return (
        json.dumps(obj, separators=(",", ":"))
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("&", "\\u0026")
    )


def render_map_html(
    payload: dict,
    mode: str = "dark",
    default_granularity: str = "cities",
    default_metric: str = "locations",
    filter_caption: str = "",
    stretch_height: bool = False,
) -> str:
    """Render the interactive Bundled Geographic Flow-to-Bar Map as self-contained HTML5 + SVG + JS."""
    th = THEMES.get(mode, THEMES["dark"])
    atlas_geom = shared_atlas_engine.build_atlas_geometry("geo_bundle_1240x640", project_lon_lat)
    ctry_counts = {
        str(n.get("country") or ""): int(n.get("incidents") or 0)
        for n in payload.get("countries", {}).get("nodes", [])
        if n.get("country")
    }
    atlas_defs = shared_atlas_engine.render_atlas_defs(
        mode, "gbm", (0.0, 0.0, VIEW_W, VIEW_H), atlas_geom["land_d"],
    )
    atlas_layers = shared_atlas_engine.render_atlas_layers(
        mode,
        "gbm",
        (0.0, 130.0, VIEW_W, VIEW_H - 130.0),
        atlas_geom,
        country_lvls=shared_atlas_engine.normalize_country_counts(ctry_counts),
        show_ocean=False,
        show_region_labels=True,
        include_land_id="landPath",
    )
    safe_payload = _safe_json_for_script(payload)
    safe_tiers = _safe_json_for_script(TIERS)
    safe_theme = _safe_json_for_script(th)
    pill_active_text = th.get("pill_active_text", th["text"])
    body_box_css = "width:100%;height:100%;" if stretch_height else ""
    stage_box_css = "height:100%;min-height:0;" if stretch_height else "aspect-ratio:1240/640;min-height:230px;"
    caption_safe = (
        filter_caption.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        if filter_caption
        else "All recorded periods and regions"
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<style>
  *,*::before,*::after{{box-sizing:border-box}}
  html,body{{{body_box_css}margin:0;padding:0;overflow:hidden;background:{th["bg"]};color:{th["text"]};
    font-family:'Instrument Sans','Segoe UI Variable','Segoe UI',system-ui,-apple-system,sans-serif;
    user-select:none;-webkit-font-smoothing:antialiased}}
  .stage{{position:relative;width:100%;{stage_box_css}overflow:hidden;
    background:{th["bg"]};
    border-radius:10px}}
  svg#bundleMap{{width:100%;height:100%;display:block}}
  .land{{fill:{th["land"]};stroke:{th["land_stroke"]};stroke-width:0.55;stroke-linejoin:round;pointer-events:none}}
  .ribbon{{fill:none;stroke-linecap:round;transition:opacity 160ms ease, stroke-width 160ms ease;cursor:pointer}}
  .ribbon-hit{{fill:none;stroke:transparent;stroke-width:8px;stroke-linecap:round;cursor:pointer}}
  .dot{{transition:opacity 160ms ease, r 180ms ease, stroke-width 160ms ease;cursor:pointer}}
  .trunk-core{{fill:none;stroke-width:1.5;stroke-linecap:round;opacity:0.45;pointer-events:none}}
  .bar-rect{{transition:opacity 180ms ease, y 280ms cubic-bezier(.2,.8,.2,1), height 280ms cubic-bezier(.2,.8,.2,1);cursor:pointer}}
  .bar-val{{font-size:13px;font-weight:800;letter-spacing:0.01em;pointer-events:none;font-variant-numeric:tabular-nums}}
  .bar-in-pct{{font-size:10px;font-weight:800;pointer-events:none;text-anchor:middle;font-variant-numeric:tabular-nums}}
  .dimmed{{opacity:0.09 !important}}
  .active-path{{opacity:1 !important;stroke-width:2.7px !important}}
  .active-dot{{opacity:1 !important;stroke:{th["text"]} !important;stroke-width:1.8px !important}}

  /* HUD Overlays calibrated for large-screen legibility & clean center bar clearance */
  .hud-tl{{position:absolute;top:12px;left:16px;max-width:52%;pointer-events:none;z-index:4}}
  .hud-eyebrow{{font-size:10.5px;font-weight:700;letter-spacing:0.13em;text-transform:uppercase;color:{th["text3"]};margin-bottom:3px}}
  .hud-title{{font-size:clamp(15px,1.9vw,24px);font-weight:800;letter-spacing:0.02em;line-height:1.06;color:{th["text"]};
    text-transform:uppercase;margin:0 0 7px 0}}
  .tier-strip{{display:grid;grid-template-columns:repeat(3, minmax(0, auto));gap:12px;align-items:start;pointer-events:auto;margin-bottom:6px;width:fit-content;max-width:100%}}
  .tier-chip{{cursor:pointer;min-width:0;transition:opacity 150ms ease, transform 150ms ease}}
  .tier-chip:hover{{transform:translateY(-1px)}}
  .tier-chip.dimmed-chip{{opacity:0.35}}
  .tier-bar{{height:5px;border-radius:2.5px;margin-bottom:4px;box-shadow:none}}
  .tier-label{{display:flex;flex-direction:column;align-items:flex-start;gap:1.5px;white-space:nowrap;
    font-size:clamp(11px,0.88vw,12px);font-weight:700;line-height:1.22}}
  .tier-name{{white-space:nowrap;font-weight:750}}
  .tier-cnt{{font-size:clamp(11px,0.86vw,12px);font-weight:800;opacity:0.96;white-space:nowrap;font-variant-numeric:tabular-nums}}
  .hud-desc{{font-size:clamp(10.5px,0.88vw,11.5px);line-height:1.34;color:{th["text2"]};max-width:540px}}

  .hud-tr{{position:absolute;top:12px;right:14px;width:fit-content;min-width:215px;max-width:33%;padding-left:12px;
    border-left:1px dashed {th["rule"]};z-index:4}}
  .hud-tr-h{{font-size:11px;font-weight:800;letter-spacing:0.08em;text-transform:uppercase;color:{th["text"]};margin-bottom:2px}}
  .hud-tr-p{{font-size:clamp(10.5px,0.82vw,11px);line-height:1.32;color:{th["text2"]};margin-bottom:6px}}
  .ctrl-row{{display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin-bottom:5px}}
  .seg{{display:inline-flex;background:{th["pill_bg"]};border:1px solid {th["pill_border"]};border-radius:7px;padding:2px;gap:2px}}
  .seg button{{border:0;background:transparent;color:{th["text2"]};font:inherit;font-size:clamp(10.5px,0.82vw,11.5px);font-weight:700;
    padding:3px 9px;border-radius:5px;cursor:pointer;transition:background 130ms ease, color 130ms ease;white-space:nowrap}}
  .seg button:hover{{color:{th["text"]}}}
  .seg button.on{{background:{th["pill_active_bg"]};color:{pill_active_text};border:1px solid {th["pill_active_border"]};margin:-1px}}
  .pin-badge{{display:none;align-items:center;gap:6px;margin-top:4px;font-size:11px;font-weight:700;
    padding:3px 9px;border-radius:999px;background:{th["pill_active_bg"]};color:{pill_active_text};
    border:1px solid {th["pill_border"]};cursor:pointer;width:fit-content}}
  .pin-badge.show{{display:inline-flex}}

  /* Concentric Size Legend overlay title bottom-left + footnote */
  .cov-note{{position:absolute;bottom:6px;right:14px;font-size:11px;color:{th["text3"]};text-align:right;pointer-events:none;
    font-variant-numeric:tabular-nums;max-width:58%}}

  /* Floating Smart Tabular Tooltip */
  .tooltip{{position:fixed;display:none;z-index:20;background:{th["tip_bg"]};color:{th["tip_text"]};
    border:1px solid {th["tip_border"]};border-radius:8px;box-shadow:{th["tip_shadow"]};
    padding:10px 13px;min-width:258px;max-width:330px;pointer-events:none;font-size:12px;line-height:1.38;
    font-variant-numeric:tabular-nums}}
  .tooltip.pinned{{pointer-events:auto}}
  .tt-head{{display:flex;align-items:center;justify-content:space-between;gap:8px;padding-bottom:6px;
    margin-bottom:6px;border-bottom:1px solid rgba(15,23,42,0.10)}}
  .tt-title{{font-weight:800;font-size:13px;color:#0f172a;line-height:1.2}}
  .tt-badge{{font-size:10.5px;font-weight:800;letter-spacing:0.04em;text-transform:uppercase;
    padding:2px 8px;border-radius:999px;white-space:nowrap}}
  .tt-grid{{display:grid;grid-template-columns:auto 1fr;gap:3px 14px;align-items:baseline}}
  .tt-k{{color:{th["tip_muted"]};font-weight:550;white-space:nowrap}}
  .tt-v{{color:{th["tip_text"]};font-weight:700;text-align:right;font-variant-numeric:tabular-nums;
    overflow:hidden;text-overflow:ellipsis}}
  .tt-act{{margin-top:8px;padding-top:6px;border-top:1px solid rgba(15,23,42,0.10);display:flex;justify-content:space-between;align-items:center;gap:8px}}
  .tt-btn{{border:0;background:#0f172a;color:#ffffff;font:inherit;font-size:11px;font-weight:700;padding:4px 10px;
    border-radius:5px;cursor:pointer}}
  .tt-btn:hover{{filter:brightness(1.18)}}
  .tt-hint{{font-size:10.5px;color:{th["tip_muted"]}}}

  /* Glassmorphic Interactive Camera Controls & Radar Pulse Ring */
  .dot{{transition:opacity 160ms ease,stroke-width 160ms ease}}
  .stage{{cursor:grab}}
  .stage.dragging{{cursor:grabbing}}
  .stage.dragging .ribbon,.stage.dragging .dot{{transition:none !important}}
  .cam-bar{{position:absolute;bottom:26px;right:14px;z-index:6;display:flex;align-items:center;gap:5px;
    padding:4px 8px;border-radius:9px;background:{th["cam_bg"]};border:1px solid {th["pill_border"]};
    box-shadow:0 1px 2px rgba(0,0,0,0.40)}}
  .cam-jump-wrap{{position:relative;display:flex;align-items:center}}
  .cam-jump{{width:146px;border:1px solid {th["pill_border"]};background:transparent;color:{th["text"]};
    font:inherit;font-size:11.5px;font-weight:600;padding:4px 8px;border-radius:6px;outline:none;transition:border-color 120ms ease,width 150ms ease}}
  .cam-jump::placeholder{{color:{th["text3"]}}}
  .cam-jump:focus{{border-color:{th["text2"]};width:172px}}
  .cam-dd{{position:absolute;bottom:calc(100% + 5px);left:0;min-width:210px;max-height:176px;overflow-y:auto;
    background:{th["pill_bg"]};border:1px solid {th["pill_border"]};border-radius:7px;padding:3px;
    box-shadow:0 12px 28px rgba(0,0,0,0.40);display:none;z-index:15}}
  .cam-dd.open{{display:block}}
  .cam-dd button{{display:flex;width:100%;justify-content:space-between;align-items:center;gap:8px;border:0;
    background:transparent;color:{th["text"]};font:inherit;font-size:11.5px;padding:5px 8px;border-radius:4px;
    cursor:pointer;text-align:left}}
  .cam-dd button:hover{{background:{th["pill_active_bg"]};color:{pill_active_text}}}
  .cam-dd-sub{{font-size:11px;color:{th["text3"]};flex:none;font-variant-numeric:tabular-nums}}
  .cam-btn{{border:0;background:transparent;color:{th["text2"]};font:inherit;font-size:13.5px;font-weight:750;
    width:24px;height:24px;border-radius:5px;display:grid;place-items:center;cursor:pointer;line-height:1;
    transition:background 120ms ease,color 120ms ease}}
  .cam-btn:hover{{background:{th["pill_active_bg"]};color:{pill_active_text}}}
  .cam-scale{{font-size:11.5px;font-weight:800;color:{th["text"]};font-variant-numeric:tabular-nums;
    padding:0 4px;min-width:34px;text-align:center}}
  .zoom-pill{{display:none;align-items:center;gap:5px;margin-top:4px;font-size:11px;font-weight:700;
    padding:3px 9px;border-radius:999px;background:{th["pill_bg"]};color:{th["text"]};
    border:1px solid {th["pill_border"]};cursor:pointer;width:fit-content}}
  .zoom-pill.show{{display:inline-flex}}
  .zoom-pill:hover{{border-color:{th["pulse"]}}}
  @keyframes pulseRing{{
    0%{{r:6;opacity:0.95;stroke-width:2.4}}
    100%{{r:26;opacity:0;stroke-width:0.6}}
  }}
  .pulse-ring{{fill:none;stroke:{th["pulse"]};animation:pulseRing 1.5s cubic-bezier(.16,.84,.44,1) infinite}}

  @media (max-width: 820px), (max-height: 410px){{
    .hud-tr-p{{display:none}}
    .cam-jump{{width:108px}}
  }}
  @media (max-width: 720px), (max-height: 355px){{
    .hud-tl{{max-width:54%;left:12px;top:8px}}
    .hud-tr{{right:10px;top:8px;width:40%;padding-left:8px}}
    .hud-desc,.hud-tr-p{{display:none}}
    .tier-chip{{min-width:74px}}
    .cam-bar{{bottom:20px;right:10px;padding:2px 5px}}
  }}
  @media (max-width: 520px){{
    .cam-jump-wrap{{display:none}}
  }}
</style>
</head>
<body>
<div class="stage" id="stage">
  <div class="hud-tl">
    <div class="hud-eyebrow">Curvilinear Lethality Atlas · {caption_safe}</div>
    <h2 class="hud-title">The Geography of Impact</h2>
    <div class="tier-strip" id="tierStrip"></div>
    <div class="hud-desc" id="hudDesc"></div>
  </div>

  <div class="hud-tr">
    <div class="hud-tr-h">The Lethal Divide</div>
    <div class="hud-tr-p" id="hudRightNote">Toggle granularity and bar totals, or hover any city and ribbon to trace its intensity tier.</div>
    <div class="ctrl-row">
      <div class="seg" id="segGran">
        <button type="button" data-gran="cities">Hotspot Cities</button>
        <button type="button" data-gran="countries">Countries</button>
      </div>
    </div>
    <div class="ctrl-row">
      <div class="seg" id="segMet">
        <button type="button" data-met="locations">Locations</button>
        <button type="button" data-met="incidents">Incidents</button>
        <button type="button" data-met="casualties">Casualties</button>
      </div>
    </div>
    <div class="pin-badge" id="pinBadge" title="Click to clear tier isolation">
      <span id="pinLabel"></span><span>&times;</span>
    </div>
    <div class="zoom-pill" id="zoomPill" title="Click to reset zoom (1.0x)">
      <span id="zoomLabel">Reset Zoom</span><span>&times;</span>
    </div>
  </div>

  <div class="cam-bar" id="camBar">
    <div class="cam-jump-wrap">
      <input type="text" class="cam-jump" id="camJump" placeholder="Jump city / country..." autocomplete="off" aria-label="Jump to city or country"/>
      <div class="cam-dd" id="camDd"></div>
    </div>
    <button type="button" class="cam-btn" id="camOut" title="Zoom Out">&minus;</button>
    <span class="cam-scale" id="camScale">1.0&times;</span>
    <button type="button" class="cam-btn" id="camIn" title="Zoom In">+</button>
    <button type="button" class="cam-btn" id="camReset" title="Reset Global View">&#8962;</button>
  </div>

  <svg id="bundleMap" viewBox="0 0 1240 640" preserveAspectRatio="xMidYMid meet" role="img" aria-label="Bundled geographic flow map">
    <defs>
      <clipPath id="worldClip"><rect x="0" y="130" width="1240" height="510"/></clipPath>
      {atlas_defs}
    </defs>

    <!-- 1. Realistic multi-layer world atlas (bathymetric ocean fixed in viewport; landmasses zoomed) -->
    <g id="layerWorldWrap" clip-path="url(#worldClip)">
      <rect x="0" y="130" width="1240" height="510" fill="url(#gbmOcean)"/>
      <g id="layerWorld">
        <g id="layerMap">{atlas_layers}</g>
      </g>
    </g>

    <!-- 2. Crisp trunk spines behind converging bundles -->
    <g id="layerTrunks"></g>

    <!-- 3. Radar pulse rings for focused / searched locations -->
    <g id="layerPulse" pointer-events="none"></g>

    <!-- 4. Curvilinear bundled flow ribbons + wider transparent hit layer -->
    <g id="layerRibbons"></g>

    <!-- 5. Proportional node dots -->
    <g id="layerDots"></g>

    <!-- 6. Top 3 vertical summary bars (fixed in screen space) -->
    <g id="layerBars"></g>

    <!-- 7. Bottom-left concentric nested size legend (fixed in screen space) -->
    <g id="layerLegend"></g>

    <!-- 8. Floating map callout label for hovered node -->
    <g id="layerCallout" pointer-events="none"></g>
  </svg>

  <div class="cov-note" id="covNote"></div>
  <div class="tooltip" id="tooltip"></div>
</div>

<script>
(function() {{
  const DATA = {safe_payload};
  const TIERS = {safe_tiers};
  const THEME = {safe_theme};
  const TRUNK_X = [718, 752, 786];
  const BAR_BASE_Y = 128;
  const BAR_MAX_H = 86;
  const BAR_W = 26;
  const MIN_R = 2.6;
  const MAX_R = 15.0;

  let gran = DATA[{_safe_json_for_script(default_granularity)}]?.nodes?.length ? {_safe_json_for_script(default_granularity)} : "countries";
  let metric = {_safe_json_for_script(default_metric)};
  let pinnedTier = null;
  let pinnedNodeId = null;

  const svg = document.getElementById("bundleMap");
  const gTrunks = document.getElementById("layerTrunks");
  const gRibbons = document.getElementById("layerRibbons");
  const gDots = document.getElementById("layerDots");
  const gBars = document.getElementById("layerBars");
  const gLegend = document.getElementById("layerLegend");
  const gCallout = document.getElementById("layerCallout");
  const tip = document.getElementById("tooltip");
  const tierStrip = document.getElementById("tierStrip");
  const hudDesc = document.getElementById("hudDesc");
  const covNote = document.getElementById("covNote");
  const pinBadge = document.getElementById("pinBadge");
  const pinLabel = document.getElementById("pinLabel");

  const SVG_NS = "http://www.w3.org/2000/svg";
  function el(tag, attrs, parent) {{
    const node = document.createElementNS(SVG_NS, tag);
    for (const [k, v] of Object.entries(attrs || {{}})) node.setAttribute(k, v);
    if (parent) parent.appendChild(node);
    return node;
  }}

  function escHtml(s) {{
    return String(s ?? "").replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;");
  }}

  function fmtInt(v) {{
    return v === null || v === undefined ? "not reported" : Math.round(v).toLocaleString("en-US");
  }}

  function fmtBar(v) {{
    if (v === null || v === undefined) return "0";
    if (v >= 1_000_000) return (v / 1_000_000).toFixed(1).replace(/\\.0$/, "") + "M";
    if (v >= 100_000) return Math.round(v / 1_000) + "K";
    if (v >= 1_000) return (v / 1_000).toFixed(1).replace(/\\.0$/, "") + "K";
    return String(Math.round(v));
  }}

  function fmtCompact(v) {{
    if (v === null || v === undefined) return "0";
    if (v >= 1_000_000) return (v / 1_000_000).toFixed(1).replace(/\\.0$/, "") + "M";
    if (v >= 10_000) return (v / 1_000).toFixed(1).replace(/\\.0$/, "") + "K";
    if (v >= 1_000) return Math.round(v).toLocaleString("en-US");
    return String(Math.round(v));
  }}

  function nodeMetricVal(n) {{
    if (metric === "locations") return n.incidents; // dot scale tracks incident volume when bars count locations
    if (metric === "incidents") return n.incidents;
    return n.casualties !== null && n.casualties !== undefined ? n.casualties : 0;
  }}

  function dotRadius(val, vmax) {{
    if (!vmax || vmax <= 0 || !val || val <= 0) return MIN_R;
    return MIN_R + (MAX_R - MIN_R) * Math.sqrt(val / vmax);
  }}

  function triggerParentCountryFilter(countryName) {{
    try {{
      const d = window.parent?.document;
      const inp = d?.querySelector(".st-key-q input");
      if (!inp || !countryName) return;
      const setter = Object.getOwnPropertyDescriptor(window.parent.HTMLInputElement.prototype, "value").set;
      setter.call(inp, countryName);
      inp.dispatchEvent(new Event("input", {{ bubbles: true }}));
      inp.dispatchEvent(new Event("change", {{ bubbles: true }}));
    }} catch (_e) {{}}
  }}

  function renderTierLegend(nodes, barTotals) {{
    tierStrip.innerHTML = "";
    const totalBars = barTotals.reduce((a, b) => a + b, 0) || 1;
    TIERS.forEach((t, i) => {{
      const color = THEME.tiers[i];
      const chip = document.createElement("div");
      chip.className = "tier-chip" + (pinnedTier !== null && pinnedTier !== i ? " dimmed-chip" : "");
      const pct = ((100 * barTotals[i]) / totalBars).toFixed(0);
      chip.innerHTML = `
        <div class="tier-bar" style="background:${{color}}"></div>
        <div class="tier-label" style="color:${{color}}">
          <span class="tier-name">${{escHtml(t.name)}} (${{escHtml(t.range)}})</span>
          <span class="tier-cnt">${{fmtCompact(barTotals[i])}} &middot; ${{pct}}%</span>
        </div>`;
      chip.title = t.desc + " — click to isolate";
      chip.addEventListener("mouseenter", () => {{ if (pinnedTier === null) highlightTier(i); }});
      chip.addEventListener("mouseleave", () => {{ if (pinnedTier === null && pinnedNodeId === null) clearHighlight(); }});
      chip.addEventListener("click", (ev) => {{
        ev.stopPropagation();
        pinnedNodeId = null;
        tip.style.display = "none";
        pinnedTier = pinnedTier === i ? null : i;
        applyPinState();
      }});
      tierStrip.appendChild(chip);
    }});
  }}

  function legendRadius(val, vmax) {{
    const L_MIN = 7.5, L_MAX = 31.0;
    if (!vmax || vmax <= 0 || !val || val <= 0) return L_MIN;
    return L_MIN + (L_MAX - L_MIN) * Math.sqrt(val / vmax);
  }}

  function renderSizeLegend(nodes, vmax) {{
    gLegend.innerHTML = "";
    if (!nodes.length) return;

    const vals = nodes.map(nodeMetricVal).filter(v => v >= 0);
    const minVal = vals.length ? Math.min(...vals) : 0;
    const isCas = metric === "casualties";
    const scaleLabel = isCas ? "Casualties" : "Incidents";
    const unitLabel = gran === "cities" ? "City" : "Country";

    // Sharp frosted dark/light container with >=14px bottom & left clearance inside 1240x640
    el("rect", {{
      x: 16, y: 468, width: 204, height: 146, rx: 10,
      fill: THEME.pill_bg, stroke: THEME.pill_border, "stroke-width": "1",
    }}, gLegend);

    const lx = 66;
    const baseBottom = 564;

    const h1 = el("text", {{ x: 28, y: 488, fill: THEME.text, "font-size": "11.5", "font-weight": "800" }}, gLegend);
    h1.textContent = "Size";
    const h2 = el("text", {{ x: 118, y: 488, fill: THEME.text, "font-size": "11.5", "font-weight": "800" }}, gLegend);
    h2.textContent = scaleLabel;

    if (vmax <= 0 || vals.length === 1 || Math.abs(vmax - minVal) < 1e-6) {{
      const rOnly = 22.0;
      el("circle", {{
        cx: lx, cy: baseBottom - rOnly, r: rOnly.toFixed(1),
        fill: "none", stroke: THEME.legend_ring, "stroke-width": "1.7",
      }}, gLegend);
      const yTop = baseBottom - 2 * rOnly;
      h1.setAttribute("y", (yTop - 13).toFixed(1));
      h2.setAttribute("y", (yTop - 13).toFixed(1));
      el("line", {{
        x1: lx, y1: yTop, x2: 112, y2: yTop,
        stroke: THEME.legend_dash, "stroke-width": "1.1", "stroke-dasharray": "3,2.5",
      }}, gLegend);
      const tVal = el("text", {{
        x: 118, y: yTop + 4, fill: THEME.text, "font-size": "11.5", "font-weight": "750",
        "font-variant-numeric": "tabular-nums",
      }}, gLegend);
      tVal.textContent = vmax >= 100_000 ? fmtCompact(vmax) : fmtInt(vmax);
      return;
    }}

    const levels = [vmax, vmax * 0.48, vmax * 0.14];
    const radii = levels.map(v => legendRadius(v, vmax));
    const minYTop = baseBottom - 2 * radii[0];

    h1.setAttribute("y", (minYTop - 14).toFixed(1));
    h2.setAttribute("y", (minYTop - 14).toFixed(1));

    levels.forEach((lv, idx) => {{
      const r = radii[idx];
      const cy = baseBottom - r;
      const yTop = baseBottom - 2 * r;
      el("circle", {{
        cx: lx, cy: cy.toFixed(1), r: r.toFixed(1),
        fill: "none", stroke: THEME.legend_ring, "stroke-width": idx === 0 ? "1.7" : "1.2",
      }}, gLegend);
      el("line", {{
        x1: lx, y1: yTop.toFixed(1), x2: 112, y2: yTop.toFixed(1),
        stroke: THEME.legend_dash, "stroke-width": "1.1", "stroke-dasharray": "3,2.5",
      }}, gLegend);
      const lbl = el("text", {{
        x: 118, y: (yTop + 4).toFixed(1), fill: THEME.text, "font-size": "11.5", "font-weight": "750",
        "font-variant-numeric": "tabular-nums",
      }}, gLegend);
      lbl.textContent = lv >= 100_000 ? fmtCompact(lv) : fmtInt(lv);
    }});

    // Small single-dot minimum reference row cleanly underneath (preserves cy: 588 invariant)
    const unitHead = el("text", {{ x: 28, y: 592, fill: THEME.text2, "font-size": "11", "font-weight": "750" }}, gLegend);
    unitHead.textContent = unitLabel;
    el("circle", {{
      cx: lx, cy: 588, r: "4.0",
      fill: "none", stroke: THEME.legend_ring, "stroke-width": "1.4",
    }}, gLegend);
    el("line", {{
      x1: lx + 6, y1: 588, x2: 112, y2: 588,
      stroke: THEME.legend_dash, "stroke-width": "1.1", "stroke-dasharray": "3,2.5",
    }}, gLegend);
    const minLbl = el("text", {{
      x: 118, y: 592, fill: THEME.text, "font-size": "11.5", "font-weight": "750",
      "font-variant-numeric": "tabular-nums",
    }}, gLegend);
    minLbl.textContent = minVal === 0 && isCas ? "0*" : (minVal >= 100_000 ? fmtCompact(minVal) : fmtInt(minVal));
  }}

  function showCallout(n, preferLeft) {{
    gCallout.innerHTML = "";
    if (!n) return;
    const color = THEME.tiers[n.tier_idx];
    const s = worldToScreen(n.x, n.y);
    const alignLeft = preferLeft !== undefined ? preferLeft : s.sx > 1050;
    const dx = alignLeft ? -11 : 11;
    const tx = el("text", {{
      x: s.sx + dx, y: s.sy + 4,
      fill: color, "font-size": "12", "font-weight": "700",
      "text-anchor": alignLeft ? "end" : "start",
      stroke: THEME.bg, "stroke-width": "3.4", "paint-order": "stroke",
    }}, gCallout);
    tx.textContent = n.location_label;
  }}

  function positionTooltip(clientX, clientY) {{
    const pad = 12;
    tip.style.display = "block";
    const w = tip.offsetWidth || 260;
    const h = tip.offsetHeight || 190;
    const vw = window.innerWidth;
    const vh = window.innerHeight;
    let left = clientX + 18;
    let placedLeft = false;
    if (left + w + pad > vw) {{
      left = clientX - w - 18;
      placedLeft = true;
    }}
    let top = clientY - h * 0.45;
    if (left < pad) left = pad;
    if (top + h + pad > vh) top = vh - h - pad;
    if (top < pad) top = pad;
    tip.style.left = left + "px";
    tip.style.top = top + "px";
    return placedLeft;
  }}

  function showTooltip(n, clientX, clientY, isPinned) {{
    const t = TIERS[n.tier_idx];
    const badgeBg = THEME.tiers[n.tier_idx];
    const badgeInk = THEME.bar_text[n.tier_idx];
    const casRate = n.casualties_per_incident !== null ? n.casualties_per_incident.toFixed(2) : "n/a";
    const casTotalStr = n.casualties === null ? "not reported"
      : `${{fmtInt(n.casualties)}} (${{fmtInt(n.fatalities)}} killed &middot; ${{fmtInt(n.wounded)}} wounded)`;
    const latStr = n.fatality_rate_pct !== null ? `${{n.fatality_rate_pct.toFixed(1)}}%` : "n/a";

    tip.className = isPinned ? "tooltip pinned" : "tooltip";
    tip.innerHTML = `
      <div class="tt-head" style="border-left:3px solid ${{badgeBg}};padding-left:8px;margin-left:-3px">
        <div class="tt-title">${{escHtml(n.location_label)}}</div>
        <span class="tt-badge" style="background:${{badgeBg}};color:${{badgeInk}}">${{escHtml(t.name)}}</span>
      </div>
      <div class="tt-grid">
        <span class="tt-k">Lethality Tier:</span>
        <span class="tt-v">${{escHtml(t.name)}} (${{escHtml(t.range)}})</span>
        <span class="tt-k">Incidents:</span>
        <span class="tt-v">${{fmtInt(n.incidents)}} (${{n.share_of_filtered_pct.toFixed(1)}}%)</span>
        <span class="tt-k">Total Casualties:</span>
        <span class="tt-v">${{casTotalStr}}</span>
        <span class="tt-k">Casualties / Inc:</span>
        <span class="tt-v">${{casRate}}</span>
        <span class="tt-k">Lethal / Suicide:</span>
        <span class="tt-v">${{latStr}} fatal &middot; ${{n.suicide_share_pct.toFixed(1)}}% suicide</span>
        <span class="tt-k">Top Attack Method:</span>
        <span class="tt-v">${{escHtml(n.top_attack_type)}}</span>
        <span class="tt-k">Primary Group:</span>
        <span class="tt-v">${{escHtml(n.top_group)}}</span>
      </div>
      <div class="tt-act">
        <span class="tt-hint">${{isPinned ? "Pinned view" : "Double-click to filter"}}</span>
        ${{n.country ? `<button type="button" class="tt-btn" id="ttFilterBtn">Filter: ${{escHtml(n.country)}}</button>` : ""}}
      </div>`;
    const placedLeft = positionTooltip(clientX, clientY);
    showCallout(n, !placedLeft);
    const btn = document.getElementById("ttFilterBtn");
    if (btn) {{
      btn.addEventListener("click", (ev) => {{
        ev.stopPropagation();
        triggerParentCountryFilter(n.country);
      }});
    }}
  }}

  function highlightNode(nodeId) {{
    document.querySelectorAll(".ribbon, .dot").forEach(el => {{
      el.classList.remove("active-path", "active-dot");
      if (el.dataset.id === nodeId) {{
        el.classList.remove("dimmed");
        el.classList.add(el.classList.contains("ribbon") ? "active-path" : "active-dot");
      }} else {{
        el.classList.add("dimmed");
      }}
    }});
    const rib = gRibbons.querySelector(`.ribbon[data-id="${{nodeId}}"]`);
    if (rib && rib.parentNode) rib.parentNode.appendChild(rib);
    const dot = gDots.querySelector(`.dot[data-id="${{nodeId}}"]`);
    if (dot && dot.parentNode) dot.parentNode.appendChild(dot);
  }}

  function highlightTier(tierIdx) {{
    document.querySelectorAll(".ribbon, .dot").forEach(el => {{
      el.classList.remove("active-path", "active-dot");
      if (Number(el.dataset.tier) === tierIdx) {{
        el.classList.remove("dimmed");
        if (el.classList.contains("ribbon")) el.style.opacity = "0.78";
      }} else {{
        el.classList.add("dimmed");
        if (el.classList.contains("ribbon")) el.style.opacity = "";
      }}
    }});
    document.querySelectorAll(".bar-rect").forEach(b => {{
      b.style.opacity = Number(b.dataset.tier) === tierIdx ? "1" : "0.28";
    }});
  }}

  function clearHighlight() {{
    document.querySelectorAll(".ribbon, .dot").forEach(el => {{
      el.classList.remove("dimmed", "active-path", "active-dot");
      if (el.classList.contains("ribbon")) el.style.opacity = "";
    }});
    document.querySelectorAll(".bar-rect").forEach(b => {{ b.style.opacity = "1"; }});
    gCallout.innerHTML = "";
  }}

  function applyPinState() {{
    if (pinnedTier !== null) {{
      highlightTier(pinnedTier);
      pinBadge.classList.add("show");
      pinLabel.textContent = "Pinned: " + TIERS[pinnedTier].name;
    }} else {{
      clearHighlight();
      pinBadge.classList.remove("show");
    }}
    document.querySelectorAll(".tier-chip").forEach((c, idx) => {{
      c.classList.toggle("dimmed-chip", pinnedTier !== null && pinnedTier !== idx);
    }});
  }}

  const gWorld = document.getElementById("layerWorld");
  const landPath = document.getElementById("landPath");
  const gPulse = document.getElementById("layerPulse");
  const stage = document.getElementById("stage");
  const zoomPill = document.getElementById("zoomPill");
  const zoomLabel = document.getElementById("zoomLabel");
  const camScaleEl = document.getElementById("camScale");
  const camJump = document.getElementById("camJump");
  const camDd = document.getElementById("camDd");

  let cam = {{ tx: 0, ty: 0, scale: 1.0 }};
  let animRaf = null;
  let camRaf = null;
  let didDrag = false;
  let activeMatchIds = new Set();
  let focusBanner = "";
  let initialFocusApplied = false;
  let liveItems = [];

  function clampCam(tx, ty, scale) {{
    const s = Math.max(1.0, Math.min(12.0, scale));
    if (s <= 1.001) return {{ tx: 0, ty: 0, scale: 1.0 }};
    const minTx = 1240 * (1 - s) - 60;
    const maxTx = 60;
    const minTy = 640 * (1 - s) - 60;
    const maxTy = 132;
    return {{
      tx: Math.max(minTx, Math.min(maxTx, tx)),
      ty: Math.max(minTy, Math.min(maxTy, ty)),
      scale: s,
    }};
  }}

  function clientToSvg(clientX, clientY) {{
    const r = svg.getBoundingClientRect();
    const s = Math.min(r.width / 1240, r.height / 640) || 1;
    const ox = r.left + (r.width - 1240 * s) / 2;
    const oy = r.top + (r.height - 640 * s) / 2;
    return {{ x: (clientX - ox) / s, y: (clientY - oy) / s }};
  }}

  function worldToScreen(wx, wy) {{
    return {{ sx: wx * cam.scale + cam.tx, sy: wy * cam.scale + cam.ty }};
  }}

  function computeRibbonPath(x0, y0, tx, maxHdist, rank) {{
    const dx = tx - x0;
    const adx = Math.abs(dx);
    const dnorm = Math.min(1.0, adx / Math.max(maxHdist * 0.72, 180.0));
    let yEntry = BAR_BASE_Y + 26.0 + (1.0 - dnorm) * 58.0;
    yEntry = Math.min(yEntry, y0 - 20.0);
    yEntry = Math.max(BAR_BASE_Y + 18.0, yEntry);

    if (adx < 24.0) {{
      const dy = Math.max(20.0, y0 - yEntry);
      const c1y = y0 - 0.45 * dy;
      const c2y = yEntry + 0.45 * dy;
      return `M${{x0.toFixed(1)}},${{y0.toFixed(1)}}C${{x0.toFixed(1)}},${{c1y.toFixed(1)}} ${{tx.toFixed(1)}},${{c2y.toFixed(1)}} ${{tx.toFixed(1)}},${{yEntry.toFixed(1)}}L${{tx.toFixed(1)}},${{BAR_BASE_Y.toFixed(1)}}`;
    }}

    const rankJit = (rank % 7) * 1.4 - 4.2;
    const corrBase = BAR_BASE_Y + 38.0 + (1.0 - dnorm) * 64.0 + rankJit;
    const lift = Math.min(74.0, Math.max(24.0, (y0 - yEntry) * 0.34));
    let yKnee = Math.min(y0 - lift, Math.max(corrBase, yEntry + (y0 - yEntry) * 0.42));
    yKnee = Math.max(yEntry + 14.0, yKnee);

    const xm = x0 + dx * 0.48;
    let ym = yKnee * 0.62 + (yEntry + 28.0) * 0.38;
    ym = Math.max(yEntry + 12.0, Math.min(y0 - 14.0, ym));

    const hx = dx * 0.24;
    const hy = (yEntry - yKnee) * 0.14;
    const p1x = x0;
    const p1y = Math.max(ym + 4.0, y0 - Math.max(26.0, (y0 - ym) * 0.62));
    const p2x = xm - hx;
    const p2y = ym - hy;
    const p3x = xm + hx;
    const p3y = ym + hy;
    const p4x = tx;
    const p4y = Math.min(ym - 4.0, yEntry + Math.max(26.0, (ym - yEntry) * 0.65));
    return `M${{x0.toFixed(1)}},${{y0.toFixed(1)}}C${{p1x.toFixed(1)}},${{p1y.toFixed(1)}} ${{p2x.toFixed(1)}},${{p2y.toFixed(1)}} ${{xm.toFixed(1)}},${{ym.toFixed(1)}}C${{p3x.toFixed(1)}},${{p3y.toFixed(1)}} ${{p4x.toFixed(1)}},${{p4y.toFixed(1)}} ${{tx.toFixed(1)}},${{yEntry.toFixed(1)}}L${{tx.toFixed(1)}},${{BAR_BASE_Y.toFixed(1)}}`;
  }}

  function syncZoomHud() {{
    camScaleEl.textContent = cam.scale.toFixed(1) + "\u00d7";
    if (cam.scale > 1.05 || focusBanner) {{
      zoomPill.classList.add("show");
      zoomLabel.textContent = focusBanner ? `${{focusBanner}} \u00b7 Reset` : `Zoom ${{cam.scale.toFixed(1)}}\u00d7 \u00b7 Reset`;
    }} else {{
      zoomPill.classList.remove("show");
    }}
  }}

  function renderCameraFrame() {{
    gWorld.setAttribute("transform", `translate(${{cam.tx.toFixed(2)}},${{cam.ty.toFixed(2)}}) scale(${{cam.scale.toFixed(4)}})`);
    landPath.style.strokeWidth = (0.55 / Math.pow(cam.scale, 0.72)).toFixed(3);
    const regLbls = gWorld.querySelector(".atlas-reg-lbls");
    if (regLbls) regLbls.style.opacity = cam.scale > 1.8 ? "0" : "1";
    const layer = DATA[gran] || {{}};
    const maxHdist = layer.max_hdist || 200;
    const rScale = Math.pow(cam.scale, 0.22);

    gPulse.innerHTML = "";
    for (let idx = 0; idx < liveItems.length; idx++) {{
      const it = liveItems[idx];
      const n = it.n;
      const sx = n.x * cam.scale + cam.tx;
      const sy = n.y * cam.scale + cam.ty;
      const rDisp = Math.max(1.8, it.baseR / rScale);

      it.dot.setAttribute("cx", sx.toFixed(2));
      it.dot.setAttribute("cy", sy.toFixed(2));
      it.dot.setAttribute("r", rDisp.toFixed(2));

      const outBounds = sx < -40 || sx > 1280 || sy < 134 || sy > 685;
      if (outBounds) {{
        it.dot.style.display = sy < 134 ? "none" : "";
        it.path.style.display = "none";
        it.hit.style.display = "none";
      }} else {{
        it.dot.style.display = "";
        it.path.style.display = "";
        it.hit.style.display = "";
        const dStr = cam.scale === 1 && cam.tx === 0 && cam.ty === 0
          ? n.path
          : computeRibbonPath(sx, sy, n.tx, maxHdist, n.rk);
        it.path.setAttribute("d", dStr);
        it.hit.setAttribute("d", dStr);
      }}

      if (activeMatchIds.has(n.id) && !outBounds) {{
        el("circle", {{
          cx: sx.toFixed(2), cy: sy.toFixed(2), r: (rDisp + 5).toFixed(1), class: "pulse-ring",
        }}, gPulse);
      }}
    }}
    syncZoomHud();
  }}

  function scheduleCameraFrame() {{
    if (camRaf) return;
    camRaf = requestAnimationFrame(() => {{
      camRaf = null;
      renderCameraFrame();
    }});
  }}

  function animateCamera(targetTx, targetTy, targetScale, durationMs = 450) {{
    if (animRaf) cancelAnimationFrame(animRaf);
    const dst = clampCam(targetTx, targetTy, targetScale);
    const s0 = {{ ...cam }};
    const t0 = performance.now();
    function step(now) {{
      const p = Math.min(1, (now - t0) / Math.max(durationMs, 1));
      const e = 1 - Math.pow(1 - p, 3);
      cam = {{
        tx: s0.tx + (dst.tx - s0.tx) * e,
        ty: s0.ty + (dst.ty - s0.ty) * e,
        scale: s0.scale + (dst.scale - s0.scale) * e,
      }};
      renderCameraFrame();
      if (p < 1) animRaf = requestAnimationFrame(step);
      else animRaf = null;
    }}
    animRaf = requestAnimationFrame(step);
  }}

  function zoomAtSvgPoint(svgX, svgY, factor, animateMs = 0) {{
    const newScale = Math.max(1.0, Math.min(12.0, cam.scale * factor));
    const wx = (svgX - cam.tx) / cam.scale;
    const wy = (svgY - cam.ty) / cam.scale;
    const next = clampCam(svgX - wx * newScale, svgY - wy * newScale, newScale);
    if (animateMs > 0) {{
      animateCamera(next.tx, next.ty, next.scale, animateMs);
    }} else {{
      if (animRaf) {{ cancelAnimationFrame(animRaf); animRaf = null; }}
      cam = next;
      scheduleCameraFrame();
    }}
  }}

  function resetCamera(animateMs = 360) {{
    activeMatchIds = new Set();
    focusBanner = "";
    animateCamera(0, 0, 1.0, animateMs);
  }}

  function focusNodeList(matched, label) {{
    if (!matched || !matched.length) return;
    activeMatchIds = new Set(matched.map(m => m.id));
    focusBanner = label;
    const xs = matched.map(m => m.x);
    const ys = matched.map(m => m.y);
    const minX = Math.min(...xs), maxX = Math.max(...xs);
    const minY = Math.min(...ys), maxY = Math.max(...ys);
    const bw = Math.max(maxX - minX, 26.0);
    const bh = Math.max(maxY - minY, 22.0);
    const targetScale = matched.length === 1 ? 5.8 : Math.min(7.5, Math.max(1.0, Math.min((1200 * 0.68) / bw, (466 * 0.68) / bh)));
    const cx = 0.5 * (minX + maxX);
    const cy = 0.5 * (minY + maxY);
    animateCamera(620 - cx * targetScale, 382 - cy * targetScale, targetScale, 450);
  }}

  function render() {{
    const layer = DATA[gran];
    const nodes = layer.nodes || [];
    const cov = layer.coverage || {{}};

    gTrunks.innerHTML = "";
    gRibbons.innerHTML = "";
    gDots.innerHTML = "";
    gBars.innerHTML = "";
    gCallout.innerHTML = "";
    gPulse.innerHTML = "";
    liveItems = [];

    // Compute tier bar totals for selected bar metric
    const barTotals = [0, 0, 0];
    nodes.forEach(n => {{
      if (metric === "locations") barTotals[n.tier_idx] += 1;
      else if (metric === "incidents") barTotals[n.tier_idx] += n.incidents;
      else barTotals[n.tier_idx] += (n.casualties || 0);
    }});

    renderTierLegend(nodes, barTotals);

    const granTitle = gran === "cities" ? `top ${{cov.shown_locations}} of ${{fmtInt(cov.total_locations)}} geocoded cities` : `all ${{cov.shown_locations}} affected countries`;
    const exclParts = [];
    if (cov.excluded_no_xy > 0) exclParts.push(`${{fmtInt(cov.excluded_no_xy)}} missing coords`);
    if (gran === "cities" && cov.excluded_unknown_city > 0) exclParts.push(`${{fmtInt(cov.excluded_unknown_city)}} Unknown cities`);
    const exclStr = exclParts.length ? ` Excludes ${{exclParts.join(" and ")}}.` : "";
    hudDesc.textContent = `Showing ${{granTitle}} (${{cov.shown_share_pct ?? 0}}% of ${{fmtInt(cov.total_filtered)}} incidents). Each curved ribbon flows into its lethality tier column.${{exclStr}}`;
    covNote.textContent = `Circle area \u221d ${{metric === "casualties" ? "reported casualties" : "incident volume"}} \u00b7 Scroll to zoom \u00b7 Drag to pan`;

    // Sync control buttons
    document.querySelectorAll("#segGran button").forEach(b => b.classList.toggle("on", b.dataset.gran === gran));
    document.querySelectorAll("#segMet button").forEach(b => b.classList.toggle("on", b.dataset.met === metric));

    // Crisp trunk spines + tapered base collars feeding full 26px bar bases
    TIERS.forEach((t, i) => {{
      if (!barTotals[i]) return;
      const cx = TRUNK_X[i];
      el("line", {{
        x1: cx, y1: 215, x2: cx, y2: BAR_BASE_Y,
        stroke: THEME.tiers[i], class: "trunk-core",
      }}, gTrunks);
      el("path", {{
        d: `M${{(cx - 10.8).toFixed(1)}},${{BAR_BASE_Y}} L${{(cx + 10.8).toFixed(1)}},${{BAR_BASE_Y}} L${{(cx + 5.2).toFixed(1)}},${{BAR_BASE_Y + 26}} L${{(cx - 5.2).toFixed(1)}},${{BAR_BASE_Y + 26}} Z`,
        fill: THEME.tiers[i], "fill-opacity": "0.14", "pointer-events": "none",
      }}, gTrunks);
    }});

    const vals = nodes.map(nodeMetricVal);
    const vmax = vals.length ? Math.max(...vals) : 0;
    const dotById = new Map();
    const ribById = new Map();

    // Render ribbons + invisible wide hit paths (volume-tapered stroke width)
    nodes.forEach(n => {{
      const color = THEME.tiers[n.tier_idx];
      const frac = vmax > 0 ? Math.sqrt((nodeMetricVal(n) || 0) / vmax) : 0;
      const sw = (nodes.length <= 25 ? 1.2 + 1.5 * frac : 0.85 + 1.75 * frac).toFixed(2);
      const path = el("path", {{
        d: n.path, stroke: color, "stroke-width": sw, opacity: THEME.base_opacity,
        class: "ribbon", "data-id": n.id, "data-tier": n.tier_idx,
      }}, gRibbons);
      const hit = el("path", {{
        d: n.path, class: "ribbon-hit", "data-id": n.id, "data-tier": n.tier_idx,
      }}, gRibbons);
      ribById.set(n.id, {{ path, hit }});

      const onEnter = (ev) => {{
        if (didDrag || (pinnedNodeId && pinnedNodeId !== n.id)) return;
        highlightNode(n.id);
        showTooltip(n, ev.clientX, ev.clientY, false);
      }};
      const onMove = (ev) => {{
        if (didDrag || pinnedNodeId) return;
        const placedLeft = positionTooltip(ev.clientX, ev.clientY);
        showCallout(n, !placedLeft);
      }};
      const onLeave = () => {{
        if (pinnedNodeId) return;
        tip.style.display = "none";
        if (pinnedTier !== null) applyPinState();
        else clearHighlight();
      }};
      const onClick = (ev) => {{
        if (didDrag) return;
        ev.stopPropagation();
        if (pinnedNodeId === n.id) {{
          pinnedNodeId = null;
          tip.style.display = "none";
          if (pinnedTier !== null) applyPinState(); else clearHighlight();
        }} else {{
          pinnedNodeId = n.id;
          highlightNode(n.id);
          showTooltip(n, ev.clientX, ev.clientY, true);
        }}
      }};
      const onDbl = (ev) => {{
        ev.stopPropagation();
        if (n.country) triggerParentCountryFilter(n.country);
      }};

      [path, hit].forEach(target => {{
        target.addEventListener("mouseenter", onEnter);
        target.addEventListener("mousemove", onMove);
        target.addEventListener("mouseleave", onLeave);
        target.addEventListener("click", onClick);
        target.addEventListener("dblclick", onDbl);
      }});
    }});

    // Render proportional dots (sorted smallest last so dense big hubs don't swallow tiny hotspots)
    const sortedDots = [...nodes].sort((a, b) => nodeMetricVal(b) - nodeMetricVal(a));
    sortedDots.forEach(n => {{
      const val = nodeMetricVal(n);
      const r = dotRadius(val, vmax);
      const color = THEME.tiers[n.tier_idx];
      const dot = el("circle", {{
        cx: n.x, cy: n.y, r: r.toFixed(2),
        fill: color, "fill-opacity": "0.86", stroke: THEME.halo_stroke, "stroke-width": "1.1",
        class: "dot", "data-id": n.id, "data-tier": n.tier_idx,
      }}, gDots);
      dotById.set(n.id, {{ dot, baseR: r }});

      dot.addEventListener("mouseenter", (ev) => {{
        if (didDrag || (pinnedNodeId && pinnedNodeId !== n.id)) return;
        highlightNode(n.id);
        showTooltip(n, ev.clientX, ev.clientY, false);
      }});
      dot.addEventListener("mousemove", (ev) => {{
        if (didDrag || pinnedNodeId) return;
        const placedLeft = positionTooltip(ev.clientX, ev.clientY);
        showCallout(n, !placedLeft);
      }});
      dot.addEventListener("mouseleave", () => {{
        if (pinnedNodeId) return;
        tip.style.display = "none";
        if (pinnedTier !== null) applyPinState(); else clearHighlight();
      }});
      dot.addEventListener("click", (ev) => {{
        if (didDrag) return;
        ev.stopPropagation();
        if (pinnedNodeId === n.id) {{
          pinnedNodeId = null;
          tip.style.display = "none";
          if (pinnedTier !== null) applyPinState(); else clearHighlight();
        }} else {{
          pinnedNodeId = n.id;
          highlightNode(n.id);
          showTooltip(n, ev.clientX, ev.clientY, true);
        }}
      }});
      dot.addEventListener("dblclick", (ev) => {{
        ev.stopPropagation();
        if (n.country) triggerParentCountryFilter(n.country);
      }});
    }});

    nodes.forEach(n => {{
      const rb = ribById.get(n.id);
      const dt = dotById.get(n.id);
      if (rb && dt) liveItems.push({{ n, path: rb.path, hit: rb.hit, dot: dt.dot, baseR: dt.baseR }});
    }});

    renderCameraFrame();

    if (!initialFocusApplied && layer.focus && layer.focus.scale > 1.05) {{
      initialFocusApplied = true;
      activeMatchIds = new Set(layer.focus.match_ids || []);
      focusBanner = layer.focus.label || "";
      animateCamera(layer.focus.tx, layer.focus.ty, layer.focus.scale, 450);
    }}

    // Top 3 vertical summary bars directly atop trunks (26px wide, rounded top caps, bold horizontal callout pills)
    const barMax = Math.max(...barTotals, 1);
    const barSum = barTotals.reduce((a, b) => a + b, 0) || 1;
    el("line", {{
      x1: TRUNK_X[0] - BAR_W * 0.65, y1: BAR_BASE_Y, x2: TRUNK_X[2] + BAR_W * 0.65, y2: BAR_BASE_Y,
      stroke: THEME.rule, "stroke-width": "1.2",
    }}, gBars);

    const pills = TIERS.map((t, i) => {{
      const v = barTotals[i];
      const h = v > 0 ? Math.max(8, BAR_MAX_H * (v / barMax)) : 3;
      const bx = TRUNK_X[i] - BAR_W / 2;
      const by = BAR_BASE_Y - h;
      const color = THEME.tiers[i];
      const rTop = Math.min(5.5, h * 0.45, BAR_W * 0.45);
      const dBar = `M${{bx.toFixed(1)}},${{BAR_BASE_Y}} L${{bx.toFixed(1)}},${{(by + rTop).toFixed(1)}} Q${{bx.toFixed(1)}},${{by.toFixed(1)}} ${{(bx + rTop).toFixed(1)}},${{by.toFixed(1)}} L${{(bx + BAR_W - rTop).toFixed(1)}},${{by.toFixed(1)}} Q${{(bx + BAR_W).toFixed(1)}},${{by.toFixed(1)}} ${{(bx + BAR_W).toFixed(1)}},${{(by + rTop).toFixed(1)}} L${{(bx + BAR_W).toFixed(1)}},${{BAR_BASE_Y}} Z`;
      const rect = el("path", {{
        d: dBar, fill: color, class: "bar-rect", "data-tier": i,
      }}, gBars);

      if (v > 0 && h >= 42) {{
        const pctTxt = Math.round((100 * v) / barSum) + "%";
        el("text", {{
          x: TRUNK_X[i], y: (by + h * 0.55 + 3.5).toFixed(1),
          fill: THEME.bar_text[i], class: "bar-in-pct",
          "font-size": pctTxt.length >= 4 ? "9.5" : "10.5",
        }}, gBars).textContent = pctTxt;
      }}

      rect.addEventListener("mouseenter", () => {{
        if (pinnedTier === null && pinnedNodeId === null) highlightTier(i);
      }});
      rect.addEventListener("mouseleave", () => {{
        if (pinnedTier === null && pinnedNodeId === null) clearHighlight();
      }});
      rect.addEventListener("click", (ev) => {{
        ev.stopPropagation();
        pinnedNodeId = null;
        tip.style.display = "none";
        pinnedTier = pinnedTier === i ? null : i;
        applyPinState();
      }});

      const labelTxt = fmtBar(v);
      const pw = Math.max(26, labelTxt.length * 7.8 + 10);
      const ph = 19;
      return {{ i, v, h, by, color, labelTxt, pw, ph, cx: TRUNK_X[i], py: by - ph - 4 }};
    }});

    // Resolve horizontal pill collisions while keeping >=18px top clearance above tallest bar label
    if (Math.abs(pills[0].cx - pills[1].cx) < (pills[0].pw + pills[1].pw) / 2 + 4 &&
        Math.abs(pills[0].py - pills[1].py) < pills[0].ph + 3) {{
      pills[0].cx = pills[1].cx - (pills[1].pw + pills[0].pw) / 2 - 4;
    }}
    if (Math.abs(pills[2].cx - pills[1].cx) < (pills[2].pw + pills[1].pw) / 2 + 4 &&
        Math.abs(pills[2].py - pills[1].py) < pills[2].ph + 3) {{
      pills[2].cx = pills[1].cx + (pills[1].pw + pills[2].pw) / 2 + 4;
    }}

    pills.forEach(p => {{
      if (Math.abs(p.cx - TRUNK_X[p.i]) > 1) {{
        el("line", {{
          x1: TRUNK_X[p.i], y1: p.by.toFixed(1), x2: p.cx.toFixed(1), y2: (p.py + p.ph).toFixed(1),
          stroke: p.color, "stroke-width": "1.2", "stroke-opacity": "0.65", "pointer-events": "none",
        }}, gBars);
      }}
      el("rect", {{
        x: (p.cx - p.pw / 2).toFixed(1), y: p.py.toFixed(1), width: p.pw.toFixed(1), height: p.ph,
        rx: "4.5", fill: THEME.bg, "fill-opacity": "0.92",
        stroke: p.color, "stroke-width": "1.15", "stroke-opacity": "0.58", "pointer-events": "none",
      }}, gBars);
      el("text", {{
        x: p.cx.toFixed(1), y: (p.py + p.ph * 0.72).toFixed(1),
        fill: p.color, class: "bar-val", "text-anchor": "middle",
      }}, gBars).textContent = p.labelTxt;
    }});

    if (!nodes.length) {{
      const emp = el("text", {{
        x: 640, y: 420, fill: THEME.text2, "font-size": "15", "font-weight": "600", "text-anchor": "middle",
      }}, gCallout);
      emp.textContent = "No geocoded incidents match this granularity in the current filter.";
    }}

    renderSizeLegend(nodes, vmax);
    if (pinnedTier !== null) applyPinState();
  }}

  // Interactive Camera Events: Wheel Zoom, Pointer Drag Pan, Double-Click Zoom, Toolbar, Quick Jump
  stage.addEventListener("wheel", (ev) => {{
    ev.preventDefault();
    ev.stopPropagation();
    const p = clientToSvg(ev.clientX, ev.clientY);
    const factor = ev.deltaY < 0 ? 1.22 : 1 / 1.22;
    zoomAtSvgPoint(p.x, p.y, factor, 0);
  }}, {{ passive: false }});

  let dragStart = null;
  stage.addEventListener("pointerdown", (ev) => {{
    if (ev.button !== 0) return;
    if (ev.target.closest(".hud-tl, .hud-tr, .cam-bar, .tooltip")) return;
    didDrag = false;
    dragStart = {{ cx: ev.clientX, cy: ev.clientY, tx: cam.tx, ty: cam.ty }};
  }});
  window.addEventListener("pointermove", (ev) => {{
    if (!dragStart) return;
    const dxPx = ev.clientX - dragStart.cx;
    const dyPx = ev.clientY - dragStart.cy;
    if (!didDrag && Math.hypot(dxPx, dyPx) < 4) return;
    didDrag = true;
    stage.classList.add("dragging");
    const r = svg.getBoundingClientRect();
    const s = Math.min(r.width / 1240, r.height / 640) || 1;
    if (animRaf) {{ cancelAnimationFrame(animRaf); animRaf = null; }}
    cam = clampCam(dragStart.tx + dxPx / s, dragStart.ty + dyPx / s, cam.scale);
    scheduleCameraFrame();
  }});
  window.addEventListener("pointerup", () => {{
    if (dragStart) {{
      dragStart = null;
      stage.classList.remove("dragging");
      setTimeout(() => {{ didDrag = false; }}, 30);
    }}
  }});

  svg.addEventListener("dblclick", (ev) => {{
    if (ev.target.closest(".dot, .ribbon, .ribbon-hit, .bar-rect")) return;
    const p = clientToSvg(ev.clientX, ev.clientY);
    zoomAtSvgPoint(p.x, p.y, 2.2, 320);
  }});

  document.getElementById("camIn").addEventListener("click", (ev) => {{
    ev.stopPropagation();
    zoomAtSvgPoint(620, 382, 1.5, 220);
  }});
  document.getElementById("camOut").addEventListener("click", (ev) => {{
    ev.stopPropagation();
    zoomAtSvgPoint(620, 382, 1 / 1.5, 220);
  }});
  document.getElementById("camReset").addEventListener("click", (ev) => {{
    ev.stopPropagation();
    camJump.value = "";
    camDd.classList.remove("open");
    resetCamera(360);
  }});
  zoomPill.addEventListener("click", (ev) => {{
    ev.stopPropagation();
    camJump.value = "";
    resetCamera(360);
  }});

  function updateJumpSuggestions() {{
    const q = camJump.value.trim().toLowerCase();
    const nodes = (DATA[gran] && DATA[gran].nodes) || [];
    if (!q) {{ camDd.classList.remove("open"); camDd.innerHTML = ""; return; }}
    const hits = nodes.filter(n => n.location_label.toLowerCase().includes(q) || n.country.toLowerCase().includes(q)).slice(0, 8);
    if (!hits.length) {{ camDd.classList.remove("open"); camDd.innerHTML = ""; return; }}
    camDd.innerHTML = "";
    hits.forEach(n => {{
      const b = document.createElement("button");
      b.type = "button";
      b.innerHTML = `<span>${{escHtml(n.location_label)}}</span><span class="cam-dd-sub">${{fmtInt(n.incidents)}}</span>`;
      b.addEventListener("click", (ev) => {{
        ev.stopPropagation();
        camJump.value = n.location_label;
        camDd.classList.remove("open");
        focusNodeList([n], n.location_label);
      }});
      camDd.appendChild(b);
    }});
    camDd.classList.add("open");
  }}
  camJump.addEventListener("input", updateJumpSuggestions);
  camJump.addEventListener("keydown", (ev) => {{
    if (ev.key === "Enter") {{
      ev.preventDefault();
      const q = camJump.value.trim().toLowerCase();
      if (!q) {{ resetCamera(320); return; }}
      const nodes = (DATA[gran] && DATA[gran].nodes) || [];
      const exactC = nodes.filter(n => n.country.toLowerCase() === q);
      const exactL = nodes.filter(n => n.location_label.toLowerCase().startsWith(q) || n.city.toLowerCase() === q);
      const hits = exactC.length ? exactC : (exactL.length ? exactL : nodes.filter(n => n.location_label.toLowerCase().includes(q)));
      if (hits.length) {{
        camDd.classList.remove("open");
        focusNodeList(hits, exactC.length ? hits[0].country : hits[0].location_label);
      }}
    }} else if (ev.key === "Escape") {{
      camDd.classList.remove("open");
      camJump.blur();
    }}
  }});
  camJump.addEventListener("blur", () => setTimeout(() => camDd.classList.remove("open"), 180));

  document.querySelectorAll("#segGran button").forEach(btn => {{
    btn.addEventListener("click", (ev) => {{
      ev.stopPropagation();
      pinnedNodeId = null;
      tip.style.display = "none";
      gran = btn.dataset.gran;
      initialFocusApplied = false;
      render();
    }});
  }});

  document.querySelectorAll("#segMet button").forEach(btn => {{
    btn.addEventListener("click", (ev) => {{
      ev.stopPropagation();
      pinnedNodeId = null;
      tip.style.display = "none";
      metric = btn.dataset.met;
      render();
    }});
  }});

  pinBadge.addEventListener("click", (ev) => {{
    ev.stopPropagation();
    pinnedTier = null;
    applyPinState();
  }});

  stage.addEventListener("click", (ev) => {{
    if (didDrag || ev.target.closest(".cam-bar")) return;
    let changed = false;
    if (pinnedNodeId !== null) {{ pinnedNodeId = null; tip.style.display = "none"; changed = true; }}
    if (pinnedTier !== null) {{ pinnedTier = null; changed = true; }}
    if (changed) applyPinState();
  }});

  document.addEventListener("keydown", (ev) => {{
    if (document.activeElement === camJump) return;
    if (ev.key === "Escape") {{
      pinnedNodeId = null;
      pinnedTier = null;
      tip.style.display = "none";
      applyPinState();
      if (cam.scale > 1.05 || activeMatchIds.size) resetCamera(320);
    }} else if (ev.key === "+" || ev.key === "=") {{
      zoomAtSvgPoint(620, 382, 1.4, 200);
    }} else if (ev.key === "-") {{
      zoomAtSvgPoint(620, 382, 1 / 1.4, 200);
    }} else if (ev.key === "0") {{
      resetCamera(320);
    }}
  }});

  render();
}})();
</script>
</body>
</html>"""


def render_geo_bundle_map(
    ctx_or_sel: Any,
    mode: str = "dark",
    default_granularity: str = "cities",
    default_metric: str = "locations",
    filter_caption: str = "",
    stretch_height: bool = False,
    search_query: str = "",
) -> None:
    """Streamlit wrapper that computes/fetches cached bundle data and renders the interactive SVG map."""
    import theme

    sel = getattr(ctx_or_sel, "sel", ctx_or_sel)
    payload = cached_bundle_payload(sel, search_query=search_query)
    has_any = bool(payload["cities"]["nodes"] or payload["countries"]["nodes"])
    if not has_any:
        st.html(theme.empty_html(
            "All incidents in the current filter lack valid geographic coordinates or named locations.",
            "No mappable coordinates in selection",
        ))
        return

    # If Cities has 0 named cities (e.g., filtered slice only has Unknown city) fallback seamlessly to Countries
    eff_gran = default_granularity
    if eff_gran == "cities" and not payload["cities"]["nodes"] and payload["countries"]["nodes"]:
        eff_gran = "countries"

    html_doc = render_map_html(
        payload,
        mode=mode,
        default_granularity=eff_gran,
        default_metric=default_metric,
        filter_caption=filter_caption,
        stretch_height=stretch_height,
    )
    st.iframe(
        html_doc,
        width="stretch",
        height="stretch" if stretch_height else "content",
        alt="Bundled Geographic Flow-to-Bar Map",
    )
