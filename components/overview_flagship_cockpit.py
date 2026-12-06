"""Overview Flagship Executive Command Cockpit (`views/overview.py`).

True multi-dimensional <5ms sparse-cube cross-filtering across all 4 executive zones:
1. Realistic Shaded-Relief Bundled-Ribbon World Atlas (shared_atlas_engine + animated telemetry + auto-zoom)
2. Incidents Over Time (2000-2017) with Incidents/Fatalities toggle, ghost baseline, 2012 shift, explicit 2017
3. Morphing Attack Types Donut (Tableau-aligned AEGIS categorical palette)
4. Dynamically Re-Ranked Top Terrorist Groups (AEGIS Electric Blue bars + semantic Kill/Inc lethality badges)

Zero external CDNs. Zero mid-word text truncation. Unknown counts are never turned into zero.
"""
from __future__ import annotations

import html as html_lib
import json
from typing import Any

import numpy as np
import pandas as pd
import streamlit as st

import core
import skin_ffff
import theme
from components import geo_bundle_map as gbm
from components import shared_atlas_engine
from components.tactical_command_matrix import format_group_name, format_tactic_target

_THEMES: dict[str, dict[str, str]] = {
    "dark": {
        "bg": "#050C18",
        "panel": "rgba(10, 22, 42, 0.86)",
        "panel_solid": "#0A162A",
        "card": "#0B1930",
        "raised": "#0F213D",
        "raised2": "#162D50",
        "line": "rgba(56, 189, 248, 0.20)",
        "line2": "rgba(56, 189, 248, 0.34)",
        "gold_line": "rgba(87, 166, 203, 0.48)",
        "text": "#F8FAFC",
        "text2": "#CBD5E1",
        "text3": "#94A3B8",
        "red": "#F43F5E",
        "red_hi": "#FB7185",
        "red_tint": "rgba(244, 63, 94, 0.16)",
        "gold": "#57A6CB",
        "gold_deep": "#488BAA",
        "gold_tint": "rgba(87, 166, 203, 0.18)",
        "amber": "#57A6CB",
        "blue": "#0EA5E9",
        "cyan": "#38BDF8",
        "cyan_tint": "rgba(14, 165, 233, 0.16)",
        "teal": "#2DD4BF",
        "teal_tint": "rgba(45, 212, 191, 0.16)",
        "violet": "#A78BFA",
        "indigo": "#0EA5E9",
        "tip_bg": "#0B1A30",
        "tip_border": "#38BDF8",
        "tip_text": "#F8FAFC",
        "tip_muted": "#94A3B8",
        "legend_bg": "rgba(7, 17, 34, 0.88)",
        "legend_border": "rgba(56, 189, 248, 0.28)",
        "legend_ring": "rgba(56, 189, 248, 0.86)",
        "legend_dash": "rgba(148, 163, 184, 0.45)",
        "halo_stroke": "rgba(5, 12, 24, 0.82)",
        "tier0": "#38BDF8",
        "tier1": "#A78BFA",
        "tier2": "#F43F5E",
        "bar_txt0": "#050C18",
        "bar_txt1": "#050C18",
        "bar_txt2": "#F8FAFC",
        "pulse": "#57A6CB",
        "seg_bg": "rgba(6, 16, 32, 0.90)",
        "seg_on_bg": "linear-gradient(135deg, #57A6CB, #488BAA)",
        "seg_on_fg": "#050C18",
        "seg_blue_bg": "linear-gradient(135deg, #0EA5E9, #38BDF8)",
        "seg_blue_fg": "#050C18",
        "panel_shadow": "0 8px 26px rgba(2, 8, 20, 0.42), inset 0 1px 0 rgba(87, 166, 203, 0.16)",
    },
    "light": {
        "bg": "#F4F5FB",
        "panel": "#FFFFFF",
        "panel_solid": "#FFFFFF",
        "card": "#F8FAFC",
        "raised": "#F1F5FA",
        "raised2": "#E2E8F0",
        "line": "rgba(15, 23, 42, 0.12)",
        "line2": "rgba(15, 23, 42, 0.22)",
        "gold_line": "rgba(50, 144, 187, 0.44)",
        "text": "#0F172A",
        "text2": "#334155",
        "text3": "#64748B",
        "red": "#E11D48",
        "red_hi": "#F43F5E",
        "red_tint": "#FFE4E6",
        "gold": "#3290BB",
        "gold_deep": "#21769D",
        "gold_tint": "rgba(50, 144, 187, 0.14)",
        "amber": "#3290BB",
        "blue": "#0284C7",
        "cyan": "#0284C7",
        "cyan_tint": "#E0F2FE",
        "teal": "#0D9488",
        "teal_tint": "#CCFBF1",
        "violet": "#7C3AED",
        "indigo": "#0284C7",
        "tip_bg": "#0B1A30",
        "tip_border": "#38BDF8",
        "tip_text": "#F8FAFC",
        "tip_muted": "#94A3B8",
        "legend_bg": "rgba(255, 255, 255, 0.92)",
        "legend_border": "rgba(15, 23, 42, 0.16)",
        "legend_ring": "rgba(2, 132, 199, 0.82)",
        "legend_dash": "rgba(71, 85, 105, 0.42)",
        "halo_stroke": "rgba(255, 255, 255, 0.92)",
        "tier0": "#0284C7",
        "tier1": "#7C3AED",
        "tier2": "#E11D48",
        "bar_txt0": "#FFFFFF",
        "bar_txt1": "#FFFFFF",
        "bar_txt2": "#FFFFFF",
        "pulse": "#3290BB",
        "seg_bg": "#EEF2F7",
        "seg_on_bg": "linear-gradient(135deg, #3290BB, #21769D)",
        "seg_on_fg": "#FFFFFF",
        "seg_blue_bg": "linear-gradient(135deg, #0284C7, #0EA5E9)",
        "seg_blue_fg": "#FFFFFF",
        "panel_shadow": "0 2px 12px rgba(15, 23, 42, 0.06)",
    },
}
# Dark mode is re-skinned from the single MATTE token source (theme.py): zero neon, matte obsidian.
_THEMES["dark"] = theme.matte_overlay(_THEMES["dark"])
# LUXE material layer: smoked-glass legend, brushed-gold elevated tier, metal-rim tooltip.
_THEMES["dark"].update({"legend_bg": "rgba(9, 21, 39, 0.92)", "legend_border": "rgba(81, 164, 203, 0.42)",
                        "tier1": "#A78BFA", "tip_border": "rgba(81, 164, 203, 0.55)", "panel_solid": "#0B172B"})

# ffff.jpeg skin: lit-gold timeline, glow filters and the night-lights layer (dark only)
_THEMES["dark"].update({"fx": "1", "time_inc": "#38BDF8", "violet": "#A78BFA", "violet_tint": "rgba(167, 139, 250, 0.16)"})
_THEMES["light"].update({"fx": "", "time_inc": "#0284C7", "violet": "#7C3AED", "violet_tint": "#EDE9FE"})
LIGHT_BIN = 2.5  # px of the 1240x640 atlas viewBox per city-lights bin

_OV_FFFF = """
  .map-kicker{font-size:clamp(11px,1.02vw,16px) !important;font-weight:500 !important;letter-spacing:.015em !important;color:#7DD3FC !important;gap:8px !important;white-space:nowrap}
  .map-kicker .mi{width:clamp(15px,1.3vw,22px) !important;height:clamp(15px,1.3vw,22px) !important}
  .map-title{font-size:clamp(16px,1.55vw,25px) !important;font-weight:500 !important;letter-spacing:0 !important;color:#F8FAFC !important}
  .tier-k{padding:1px 4px !important}
  .tier-lbl{font-size:clamp(11px,.92vw,15px) !important;font-weight:300 !important;color:#E2E8F0 !important}
  .tier-lbl::before{width:clamp(9px,.8vw,13px);height:clamp(9px,.8vw,13px);box-shadow:0 0 8px var(--tc), inset 0 1px 1px rgba(255,255,255,0.45)}
  .tier-val{font-size:clamp(11.5px,.98vw,16px) !important;font-weight:500 !important}
  .map-legend .ctrl-title{font-size:clamp(10px,.82vw,13.5px) !important;font-weight:400 !important;letter-spacing:.08em !important;color:#7DD3FC !important}
  .map-legend{padding:4px 8px 5px 6px;border-radius:10px;background:radial-gradient(ellipse 90% 90% at 30% 40%, rgba(4,10,20,0.62) 0%, rgba(4,10,20,0) 100%)}
  .map-cam{padding:clamp(3px,.6vh,6px) clamp(8px,.9vw,14px) !important;gap:clamp(5px,.6vw,9px) !important}
  .map-cam input{font-size:clamp(11.5px,.95vw,15px) !important;width:clamp(120px,10.5vw,170px) !important}
  .map-cam .cbtn{font-size:clamp(13px,1.05vw,17px) !important;width:clamp(20px,1.6vw,26px) !important;height:clamp(20px,1.6vw,26px) !important}
  .map-cam .csc{font-size:clamp(11.5px,.95vw,15px) !important}
  .peak-pill{font-size:clamp(10.5px,.88vw,14px) !important;font-weight:500 !important;padding:clamp(2px,.4vh,4px) clamp(8px,.75vw,12px) !important}
  #timeSvg text{font-size:clamp(11px,.98vw,16px);font-weight:300}
  #timeSvg text[font-weight="850"], #timeSvg text[font-weight="750"]{font-weight:500}
  .atk-body{grid-template-columns:clamp(104px,11.8vw,200px) minmax(0,1fr) !important;gap:clamp(10px,1.3vw,22px) !important;
    padding:clamp(2px,.6vh,6px) clamp(12px,1.4vw,24px) clamp(6px,1vh,12px) clamp(10px,1.1vw,18px) !important}
  .atk-ring-wrap{width:clamp(98px,11vw,186px) !important;height:clamp(98px,11vw,186px) !important;max-height:100%}
  .atk-list{gap:clamp(2px,min(.5vw,1vh),9px) !important}
  .atk-row{padding:clamp(1px,.3vh,2.5px) 6px !important;gap:clamp(1.5px,.3vh,2.5px) !important}
  .atk-row-top{font-size:clamp(11.5px,min(1.02vw,2.3vh),16px) !important}
  .atk-name{font-size:clamp(11.5px,min(1.02vw,2.3vh),16.5px) !important;font-weight:300 !important;gap:clamp(7px,.7vw,11px) !important;overflow:visible !important;text-overflow:clip !important}
  .atk-dot{width:clamp(9px,.85vw,14px) !important;height:clamp(9px,.85vw,14px) !important;flex:0 0 clamp(9px,.85vw,14px) !important;box-shadow:0 0 9px rgba(255,255,255,0.30), inset 0 1px 1px rgba(255,255,255,0.5) !important}
  .atk-stat{font-size:clamp(11.5px,min(1vw,2.3vh),16px) !important;font-weight:300 !important;color:#F1F5F9 !important}
  .atk-trk{height:3px !important;background:rgba(255,255,255,0.06) !important;box-shadow:none !important;margin-left:clamp(16px,1.55vw,25px);width:60px}
  .grp-body{padding:clamp(2px,.5vh,4px) clamp(12px,1.35vw,22px) clamp(6px,1vh,12px) !important;justify-content:space-around !important;gap:clamp(1px,.4vh,4px) !important}
  #atkSvg text{font-weight:500}
  .grp-row{gap:clamp(3px,.6vh,7px) !important;padding:clamp(1.5px,.35vh,3.5px) 7px !important}
  .grp-top{font-size:clamp(11.5px,min(1.02vw,2.3vh),16px) !important}
  .grp-name{font-size:clamp(12px,min(1.05vw,2.4vh),17px) !important;font-weight:400 !important}
  .grp-kill{font-size:clamp(11px,min(.95vw,2.2vh),15.5px) !important;color:#D2DAE5 !important;font-weight:300 !important}
  .grp-badge{font-size:clamp(10.5px,min(.9vw,2.1vh),14.5px) !important;font-weight:400 !important;padding:clamp(1px,.25vh,2px) clamp(6px,.55vw,9px) !important;border-radius:7px !important}
  .grp-cnt{font-size:clamp(12px,min(1.05vw,2.4vh),17px) !important;font-weight:500 !important;min-width:clamp(40px,3.2vw,52px) !important}
  .grp-trk{height:clamp(5px,.75vh,7px) !important;background:transparent !important;box-shadow:none !important}
  .grp-bar{box-shadow:0 0 10px rgba(56,150,248,0.45)}
  .grp-row:nth-child(n) .grp-bar{background:linear-gradient(90deg,#0284C7,#38BDF8) !important;box-shadow:0 0 10px rgba(56,189,248,0.45)}
  .legend-fx{pointer-events:none}
"""

_OV_LUXE = f"""
  .map-kicker::before{{display:none !important}}
  .map-kicker{{color:#58AFD7 !important;letter-spacing:.12em !important;gap:7px !important}}
  .ctrl-title{{color:#7DD3FC !important;letter-spacing:.10em !important}}
  .map-cam{{background:linear-gradient(180deg, rgba(14,28,50,0.95), rgba(8,18,34,0.97)) padding-box, {theme.L["rim_soft"]} border-box !important;
    border:1px solid transparent !important;border-radius:999px !important;padding:4px 10px !important;
    box-shadow:0 6px 16px rgba(0,0,0,0.45), inset 0 1px 0 rgba(255,255,255,0.07) !important}}
  .map-cam .cbtn{{border-radius:999px !important}}
  .peak-pill{{background:linear-gradient(180deg, rgba(81,164,203,0.22), rgba(81,164,203,0.06)) !important;border:1px solid rgba(88,175,215,0.62) !important;
    color:#73C1E5 !important;box-shadow:inset 0 1px 0 rgba(255,255,255,0.10) !important}}
  .peak-pill.fat-mode{{background:linear-gradient(180deg, rgba(244,63,94,0.20), rgba(244,63,94,0.06)) !important;border-color:rgba(244,63,94,0.55) !important;color:#FB7185 !important}}
  .atk-trk,.grp-trk{{background:#081325 !important;box-shadow:inset 0 1px 1px rgba(0,0,0,0.55), inset 0 0 0 1px rgba(148,163,184,0.07)}}
  .atk-trk{{height:5px !important;border-radius:3px !important}}
  .atk-fill{{background-image:{theme.L["sheen"]};border-radius:3px !important}}
  .atk-dot{{box-shadow:inset 0 1px 0 rgba(255,255,255,0.35), 0 0 0 1px rgba(0,0,0,0.35)}}
  .atk-name{{font-size:12px}} .atk-stat{{color:#D5DEEA !important}}
  .grp-trk{{height:8px !important;border-radius:4px !important}}
  .grp-bar{{background:{theme.L["sheen"]}, {theme.L["bar_blue"]} !important;border-radius:4px !important}}
  .grp-row:nth-child(-n+2) .grp-bar{{background:{theme.L["sheen"]}, {theme.L["bar_gold"]} !important}}
  .grp-badge{{border:1px solid color-mix(in srgb, currentColor 48%, transparent);box-shadow:inset 0 1px 0 rgba(255,255,255,0.08)}}
  .grp-name{{font-size:12.5px !important}} .grp-cnt{{font-size:12.5px !important;color:#F8FAFC !important}}
  .atk-row:hover,.atk-row.active,.grp-row:hover,.grp-row.active{{background:linear-gradient(90deg, rgba(71,108,155,0.20), rgba(71,108,155,0.04)) !important}}
  .tip{{background:linear-gradient(160deg, rgba(16,32,56,0.98), rgba(7,15,29,0.99)) padding-box, {theme.L["rim_soft"]} border-box !important;border:1px solid transparent !important}}
"""

# Unified Tableau-aligned AEGIS Attack Types palette:
# Bombing (#0EA5E9), Armed Assault (#38BDF8), Kidnapping (#57A6CB), Assassination (#F43F5E), Facility (#2DD4BF), Other/Unk (#64748B)
ATTACK_PALETTE = theme.AEGIS_SEMANTIC["dark"]["attack_palette"]


def _safe_json(obj: Any) -> str:
    return (
        json.dumps(obj, separators=(",", ":"), allow_nan=False)
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("&", "\\u0026")
    )


def _short_attack(label: str) -> str:
    if label == "Other":
        return "Other / Unk"
    return format_tactic_target(label, "Other")[0]


def _city_lights(lat: np.ndarray, lon: np.ndarray, valid: np.ndarray) -> list[int]:
    """Every geolocated incident in the selection, binned on a LIGHT_BIN grid of the atlas viewBox: flat [xi, yi, n, ...]."""
    if not len(valid) or not valid.any():
        return []
    x, y = gbm.project_lon_lat(lon[valid], lat[valid])
    xi = np.clip(np.round(np.asarray(x) / LIGHT_BIN), 0, 1240 / LIGHT_BIN).astype(np.int32)
    yi = np.clip(np.round(np.asarray(y) / LIGHT_BIN), 0, 640 / LIGHT_BIN).astype(np.int32)
    key = xi * 1000 + yi
    uniq, cnt = np.unique(key, return_counts=True)
    out = np.empty(len(uniq) * 3, dtype=np.int64)
    out[0::3], out[1::3], out[2::3] = uniq // 1000, uniq % 1000, cnt
    return out.tolist()


def prepare_overview_payload(
    fdf: pd.DataFrame,
    years_range: tuple[int, int] = (2000, 2017),
    focus_countries: tuple[str, ...] = (),
    focus_regions: tuple[str, ...] = (),
    search_query: str = "",
    filter_caption: str = "",
    max_cities: int = 140,
) -> dict[str, Any]:
    """Build exact sparse 4D cube + projected locations for the Overview flagship cockpit."""
    y0, y1 = int(years_range[0]), int(years_range[1])
    years = list(range(y0, y1 + 1))

    if fdf.empty:
        return {
            "empty": True,
            "scope_caption": filter_caption or f"{y0}–{y1}",
            "years": years,
            "attacks": [],
            "groups": [],
            "cities": [],
            "countries": [],
            "bboxes": {},
            "cube": [],
            "lights": [],
            "initial_camera": None,
            "coverage": {"total": 0, "valid_xy": 0, "shown_cities": 0, "shown_city_share": 0.0},
            "baseline": {"incidents": 0, "fatalities": None, "injuries": None, "named_groups": 0, "n_unknown": 0},
        }

    # Build top-city + top-country geography from geo_bundle_map (preserves exact coordinate hygiene)
    tight_auto = bool(len(focus_countries) or len(focus_regions) or search_query.strip())
    bundle = gbm.prepare_bundle_payload(
        fdf,
        max_cities=max_cities,
        focus_countries=focus_countries,
        focus_regions=focus_regions,
        search_query=search_query,
        tight_auto=tight_auto,
    )
    city_nodes = bundle["cities"]["nodes"]
    ctry_nodes = bundle["countries"]["nodes"]
    ctry_idx_map = {n["country"]: i for i, n in enumerate(ctry_nodes)}

    cities_out = [
        {
            "id": i,
            "lbl": n["location_label"],
            "city": n["city"],
            "ctry": n["country"],
            "ci": ctry_idx_map.get(n["country"], -1),
            "reg": n["region"],
            "x": round(float(n["x"]), 1),
            "y": round(float(n["y"]), 1),
            "base_tier": int(n["tier_idx"]),
        }
        for i, n in enumerate(city_nodes)
    ]
    countries_out = [
        {
            "id": i,
            "lbl": n["country"],
            "ctry": n["country"],
            "reg": n["region"],
            "x": round(float(n["x"]), 1),
            "y": round(float(n["y"]), 1),
            "base_tier": int(n["tier_idx"]),
        }
        for i, n in enumerate(ctry_nodes)
    ]

    # Top 5 named attack types + Other bucket (index 0..4 + 5)
    mix = core.attack_mix(fdf, 5)
    top_att_names = [lab for lab, _, _ in mix if lab != "Other"]
    has_other_att = any(lab == "Other" for lab, _, _ in mix)
    att_map = {name: i for i, name in enumerate(top_att_names)}
    other_att_idx = len(top_att_names)
    attacks_meta = [
        {
            "id": i,
            "raw": name,
            "short": _short_attack(name),
            "col": ATTACK_PALETTE[i % len(ATTACK_PALETTE)],
        }
        for i, name in enumerate(top_att_names)
    ]
    if has_other_att:
        attacks_meta.append({
            "id": other_att_idx,
            "raw": "Other",
            "short": "Other / Unk",
            "col": ATTACK_PALETTE[other_att_idx % len(ATTACK_PALETTE)],
        })

    # Top 12 named groups + Other Named + Unknown (keeps client cube compact while re-ranking top 5 dynamically)
    named_mask = fdf["group_named"].to_numpy(dtype=bool)
    gname_s = fdf["gname"].astype(str)
    top12_groups = gname_s.loc[named_mask].value_counts().head(12).index.tolist()
    grp_map = {gn: i for i, gn in enumerate(top12_groups)}
    other_named_idx = len(top12_groups)
    unk_group_idx = other_named_idx + 1
    groups_meta = [
        {
            "id": i,
            "raw": gn,
            "short": format_group_name(gn, max_len=24),
            "named": True,
        }
        for i, gn in enumerate(top12_groups)
    ]
    groups_meta.append({"id": other_named_idx, "raw": "Other named groups", "short": "Other named groups", "named": True})
    groups_meta.append({"id": unk_group_idx, "raw": "Unknown", "short": "Unknown perpetrator", "named": False})

    # Vectorized index assignment for sparse 4D cube: (y_idx, a_idx, g_idx, loc_key)
    yr_vals = fdf["iyear"].to_numpy(dtype=np.int16)
    y_idx = np.clip(yr_vals - y0, 0, max(len(years) - 1, 0)).astype(np.int16)

    att_vals = fdf["attacktype1_txt"].astype(str)
    a_idx = att_vals.map(att_map).fillna(other_att_idx).astype(np.int8).to_numpy()

    g_mapped = gname_s.map(grp_map).fillna(other_named_idx).astype(np.int16).to_numpy()
    g_idx = np.where(named_mask, g_mapped, np.int16(unk_group_idx))

    n_cities = len(cities_out)
    n_ctries = len(countries_out)
    city_pair_map = {(c["city"], c["ctry"]): c["id"] for c in cities_out}

    ctry_str = fdf["country_txt"].astype(str)
    city_str = fdf["city"].astype(str)
    # Identify valid-xy rows matching city_pair_map
    lat_v, lon_v, valid_xy = gbm._valid_xy_mask(fdf)
    fallback_loc = np.array([ctry_idx_map.get(c, n_ctries) + n_cities for c in ctry_str], dtype=np.int32)
    loc_key = fallback_loc.copy()
    if n_cities > 0:
        valid_city_mask = gbm._known_city_mask(fdf, valid_xy)
        valid_pos = np.flatnonzero(valid_city_mask)
        if len(valid_pos):
            cs = city_str.iloc[valid_pos].to_numpy()
            ks = ctry_str.iloc[valid_pos].to_numpy()
            mapped = [city_pair_map.get((c, k), -1) for c, k in zip(cs, ks, strict=True)]
            for pos, cid in zip(valid_pos, mapped, strict=True):
                if cid >= 0:
                    loc_key[pos] = cid

    lights = _city_lights(lat_v, lon_v, valid_xy)
    nk = fdf["nkill_v"].to_numpy(dtype=np.float64)
    nw = fdf["nwound_v"].to_numpy(dtype=np.float64)
    k_ok = np.isfinite(nk)
    w_ok = np.isfinite(nw)
    cb_ok = k_ok & w_ok

    cube_df = pd.DataFrame({
        "y": y_idx,
        "a": a_idx,
        "g": g_idx,
        "l": loc_key,
        "k": np.where(k_ok, nk, 0.0),
        "kk": k_ok.astype(np.int32),
        "w": np.where(w_ok, nw, 0.0),
        "wk": w_ok.astype(np.int32),
        "cb": np.where(cb_ok, nk + nw, 0.0),
        "ck": cb_ok.astype(np.int32),
    })
    grp = cube_df.groupby(["y", "a", "g", "l"], observed=True, sort=False).agg(
        n=("k", "size"),
        k=("k", "sum"),
        kk=("kk", "sum"),
        w=("w", "sum"),
        wk=("wk", "sum"),
        cb=("cb", "sum"),
        ck=("ck", "sum"),
    )
    cube = [
        [int(y), int(a), int(g), int(loc), int(r.n), int(round(r.k)), int(round(r.w)), int(r.kk), int(r.wk), int(round(r.cb)), int(r.ck)]
        for (y, a, g, loc), r in grp.iterrows()
    ]

    all_boxes = gbm._country_primary_bboxes()
    bboxes = {c["ctry"]: [round(v, 1) for v in all_boxes[c["ctry"]]] for c in countries_out if c["ctry"] in all_boxes}
    kp = core.kpis(fdf)
    n_unk_g = int((~named_mask).sum())

    return {
        "empty": False,
        "scope_caption": filter_caption or (f"{y0}" if y0 == y1 else f"{y0}–{y1}"),
        "years": years,
        "attacks": attacks_meta,
        "groups": groups_meta,
        "cities": cities_out,
        "countries": countries_out,
        "bboxes": bboxes,
        "cube": cube,
        "lights": lights,
        "initial_camera": bundle["cities"].get("focus") or bundle["countries"].get("focus"),
        "coverage": {
            "total": int(len(fdf)),
            "valid_xy": int(bundle["countries"]["coverage"]["valid_xy"]),
            "shown_cities": len(cities_out),
            "shown_city_share": float(bundle["cities"]["coverage"]["shown_share_pct"]),
            "shown_ctry_share": float(bundle["countries"]["coverage"]["shown_share_pct"]),
        },
        "baseline": {
            "incidents": int(kp.incidents),
            "fatalities": int(kp.fatalities) if kp.fatalities is not None else None,
            "injuries": int(kp.injuries) if kp.injuries is not None else None,
            "named_groups": int(kp.groups),
            "n_unknown": n_unk_g,
        },
    }


@st.cache_data(show_spinner=False, max_entries=32)
def cached_overview_payload(
    sel: core.Selection,
    search_query: str = "",
    filter_caption: str = "",
) -> dict[str, Any]:
    """Compute/cache the exact Overview cockpit sparse cube per global Streamlit Selection."""
    import ui

    return prepare_overview_payload(
        ui.selected(sel),
        years_range=sel.years,
        focus_countries=sel.countries,
        focus_regions=sel.regions,
        search_query=search_query,
        filter_caption=filter_caption,
    )


def render_overview_flagship_html(
    payload: dict[str, Any],
    mode: str = "dark",
    stretch_height: bool = True,
) -> str:
    """Render the self-contained 100vh Flagship Overview Executive Command HTML."""
    mode_norm = "light" if str(mode).lower() == "light" else "dark"
    th = _THEMES[mode_norm]
    atlas_geom = shared_atlas_engine.build_atlas_geometry("geo_bundle_1240x640", gbm.project_lon_lat)
    ctry_counts: dict[str, int] = {}
    if not payload.get("empty"):
        n_c_offset = len(payload["cities"])
        ci_totals: dict[int, int] = {}
        for row in payload["cube"]:
            lk = row[3]
            n = row[4]
            if lk < n_c_offset:
                ci = payload["cities"][lk]["ci"]
                if ci >= 0:
                    ci_totals[ci] = ci_totals.get(ci, 0) + n
            elif lk < n_c_offset + len(payload["countries"]):
                ci = lk - n_c_offset
                ci_totals[ci] = ci_totals.get(ci, 0) + n
        ctry_counts = {payload["countries"][ci]["ctry"]: cnt for ci, cnt in ci_totals.items()}

    atlas_mode = "ffff" if mode_norm == "dark" else mode_norm
    atlas_defs = shared_atlas_engine.render_atlas_defs(
        atlas_mode, "ovAtlas", (0.0, 0.0, gbm.VIEW_W, gbm.VIEW_H), atlas_geom["land_d"],
    )
    atlas_layers = shared_atlas_engine.render_atlas_layers(
        atlas_mode,
        "ovAtlas",
        (0.0, 130.0, gbm.VIEW_W, gbm.VIEW_H - 130.0),
        atlas_geom,
        country_lvls=shared_atlas_engine.normalize_country_counts(ctry_counts),
        show_ocean=False,
        show_region_labels=True,
        include_land_id="landPath",
    )

    safe_payload = _safe_json(payload)
    safe_tiers = _safe_json(gbm.TIERS)
    safe_th = _safe_json(th)
    scope_safe = html_lib.escape(str(payload.get("scope_caption", "2000–2017")))
    box_css = "width:100%;height:100%;overflow:hidden;" if stretch_height else "width:100%;min-height:620px;"
    luxe_kit = theme.luxe_frame_css(mode_norm)
    fx = mode_norm == "dark"
    ov_luxe = (_OV_LUXE + skin_ffff.frame_css() + _OV_FFFF) if fx else ""
    tc = [th["tier0"], th["tier1"], th["tier2"]]
    fx_defs = ("" if not fx else
        '<filter id="fxGlow" x="-40%" y="-40%" width="180%" height="180%"><feGaussianBlur in="SourceGraphic" stdDeviation="2.2" result="b"/>'
        '<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
        '<filter id="fxGlowBig" x="-300%" y="-20%" width="700%" height="140%"><feGaussianBlur in="SourceGraphic" stdDeviation="5" result="b"/>'
        '<feMerge><feMergeNode in="b"/><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
        '<radialGradient id="ovVigGrad" cx="50%" cy="56%" r="60%"><stop offset="0.58" stop-color="#fff"/><stop offset="1" stop-color="#000"/></radialGradient>'
        '<mask id="ovVignette" maskUnits="userSpaceOnUse" x="0" y="0" width="1240" height="640">'
        '<rect x="0" y="0" width="1240" height="640" fill="url(#ovVigGrad)"/></mask>'
        + "".join(f'<linearGradient id="beam{i}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{c}" stop-opacity="0"/>'
                  f'<stop offset=".45" stop-color="{c}" stop-opacity=".22"/><stop offset=".64" stop-color="#E0F5FF" stop-opacity=".95"/>'
                  f'<stop offset=".80" stop-color="{c}" stop-opacity=".35"/><stop offset="1" stop-color="{c}" stop-opacity="0"/></linearGradient>'
                  for i, c in enumerate(tc)))
    fx_mask = ' mask="url(#ovVignette)"' if fx else ""
    fx_glow = ' filter="url(#fxGlow)"' if fx else ""
    fx_lights = ('<image id="lightsImg" x="0" y="0" width="1240" height="640" preserveAspectRatio="none" '
                 'pointer-events="none" style="mix-blend-mode:screen"/>') if fx else ""
    fx_platform = ("" if not fx else
        '<g id="layerPlatform" pointer-events="none">'
        '<ellipse cx="620" cy="622" rx="650" ry="52" fill="none" stroke="rgba(120,175,240,.34)" stroke-width="1.3"/>'
        '<ellipse cx="620" cy="626" rx="560" ry="40" fill="none" stroke="rgba(120,175,240,.14)" stroke-width="1"/>'
        '<ellipse cx="620" cy="630" rx="470" ry="29" fill="none" stroke="rgba(107,195,236,.30)" stroke-width="1"/>'
        '<ellipse cx="620" cy="634" rx="380" ry="20" fill="none" stroke="rgba(120,175,240,.10)" stroke-width="1"/></g>')
    ic_globe, ic_trend = theme.micro_icon("globe"), theme.micro_icon("trend")
    ic_donut, ic_groups = theme.micro_icon("donut"), theme.micro_icon("groups")

    return f"""<!DOCTYPE html>
<html lang="en" data-theme="{mode_norm}">
<head>
<meta charset="utf-8"/>
<style>
  *,*::before,*::after{{box-sizing:border-box;margin:0;padding:0}}
  html,body{{{box_css}background:transparent;color:{th["text"]};
    font-family:'Instrument Sans','Segoe UI Variable','Segoe UI',system-ui,-apple-system,sans-serif;
    user-select:none;-webkit-font-smoothing:antialiased}}

  #ovCockpit{{width:100%;height:100%;display:flex;flex-direction:column;gap:0;overflow:hidden;background:transparent}}

  /* Flagship Bento Grid: Left 60.5% (Atlas 62.5% + Timeline 37.5%) | Right 39.5% (Attacks 47% + Groups 53%) */
  .bento{{flex:1 1 0;min-height:0;display:grid;grid-template-columns:minmax(0,60.5fr) minmax(0,39.5fr);gap:11px;overflow:hidden}}
  .col-l{{display:grid;grid-template-rows:minmax(0,62.5fr) minmax(0,37.5fr);gap:11px;min-height:0;overflow:hidden}}
  .col-r{{display:grid;grid-template-rows:minmax(0,47fr) minmax(0,53fr);gap:11px;min-height:0;overflow:hidden}}
  .panel{{background:{th["panel"]};border:1px solid {th["line"]};border-radius:10px;display:flex;flex-direction:column;
    min-height:0;min-width:0;overflow:hidden;position:relative;box-shadow:{th["panel_shadow"]};
    transition:border-color 180ms ease}}
  .panel:hover{{border-color:{th["line2"]}}}
  .phdr{{flex:0 0 auto;display:flex;align-items:center;justify-content:space-between;gap:8px;
    padding:7px 14px 6px;border-bottom:1px solid {th["line"]}}}
  .pttl-w{{display:flex;align-items:baseline;gap:8px;min-width:0;overflow:hidden}}
  .pttl{{font-size:14px;font-weight:800;letter-spacing:.015em;color:{th["text"]};white-space:nowrap;
    display:inline-flex;align-items:center;gap:7px}}
  .pttl::before{{content:"";display:inline-block;width:3px;height:13px;border-radius:2px;background:{th["gold"]};flex:none}}
  .psub{{font-size:11px;color:{th["text3"]};white-space:nowrap;overflow:hidden;text-overflow:clip}}
  /* Panel subtitles adapt to the panel's own width (container queries): long copy, short copy, then stacked under the title */
  .panel{{container-type:inline-size}}
  .psub .s-short{{display:none}}
  @container (max-width: 1099px){{ #timeSub .s-long{{display:none}} #timeSub .s-short{{display:inline}} }}
  @container (max-width: 879px){{ .phdr .pttl-w:has(#timeSub){{flex-direction:column;align-items:flex-start;gap:0}} }}
  @container (max-width: 560px){{ .psub .s-long{{display:none}} .psub .s-short{{display:inline}} }}
  .peak-pill{{font-size:11px;font-weight:750;padding:2.5px 9px;border-radius:999px;background:{th["gold_tint"]};
    border:1px solid {th["gold_line"]};color:{th["gold"]};white-space:nowrap;font-variant-numeric:tabular-nums;
    transition:all 160ms ease}}
  .peak-pill.fat-mode{{background:{th["red_tint"]};border-color:rgba(244,63,94,0.40);color:{th["red_hi"]}}}

  /* Compact active-crossfilter pills (hidden on default view; visible only when interactive filter is active) */
  .xf-bar{{display:none;align-items:center;gap:5px;flex-wrap:wrap;justify-content:flex-end;margin-top:2px}}
  .xf-bar.show{{display:flex}}
  .crumb{{display:inline-flex;align-items:center;gap:4px;padding:2px 8px;border-radius:999px;
    background:{th["gold_tint"]};border:1px solid {th["gold_line"]};color:{th["gold"]};
    font-size:10.5px;font-weight:750;cursor:pointer;white-space:nowrap}}
  .crumb:hover{{filter:brightness(1.12)}}
  .rst-btn{{border:1px solid rgba(244,63,94,0.42);background:{th["red_tint"]};color:{th["red_hi"]};
    font:inherit;font-size:10.5px;font-weight:750;padding:2px 8px;border-radius:999px;cursor:pointer;white-space:nowrap}}
  .rst-btn:hover{{background:rgba(244,63,94,0.28)}}

  /* Realistic World Atlas Stage */
  .map-stage{{flex:1 1 0;min-height:0;position:relative;overflow:hidden;cursor:grab;background:transparent}}
  .map-stage.dragging{{cursor:grabbing}}
  svg#bundleMap{{display:block;width:100%;height:100%}}
  /* In-flow atlas header (kicker row, then title | toggles): it can never overlap the tier legend or the bars */
  .map-head{{flex:0 0 auto;display:grid;grid-template-columns:minmax(0,1fr) auto;grid-template-areas:"k k" "t c";align-items:center;
    column-gap:12px;row-gap:3px;padding:clamp(6px,1.2vh,12px) clamp(10px,1.3vw,20px) clamp(2px,.5vh,6px);position:relative;z-index:8}}
  .map-head .map-kicker{{grid-area:k;min-width:0}}
  .map-head .map-title{{grid-area:t;min-width:0;margin-top:0 !important;white-space:nowrap}}
  .map-head .map-ov-tr{{grid-area:c}}
  .map-legend{{position:absolute;top:clamp(2px,.6vh,8px);left:clamp(10px,1.3vw,20px);z-index:8;display:flex;flex-direction:column;gap:3px;pointer-events:none}}
  .map-kicker{{font-size:10.5px;font-weight:800;letter-spacing:.11em;text-transform:uppercase;color:{th["gold"]};
    display:inline-flex;align-items:center;gap:6px}}
  .map-kicker::before{{content:"";display:inline-block;width:3px;height:11px;border-radius:2px;background:{th["gold"]};flex:none}}
  .map-title{{font-size:clamp(15px,1.45vw,20px);font-weight:850;letter-spacing:-.01em;line-height:1.12;color:{th["text"]};margin-top:3px}}
  .tier-strip{{display:grid;grid-template-columns:auto auto;row-gap:1px;column-gap:0;pointer-events:auto;width:fit-content;max-width:100%}}
  .tier-k{{display:grid;grid-column:1 / span 2;grid-template-columns:subgrid;column-gap:10px;align-items:center}}
  .tier-k .tier-bar{{display:none}}
  .tier-lbl{{display:inline-flex;align-items:center;gap:7px}}
  .tier-lbl::before{{content:"";width:9px;height:9px;border-radius:50%;background:var(--tc);flex:none}}
  .tier-k{{cursor:pointer;padding:3px 6px;border-radius:6px;transition:opacity .14s,background .14s;border:1px solid transparent}}
  .tier-k:hover{{background:rgba(148, 163, 184, 0.08);border-color:rgba(148, 163, 184, 0.17)}}
  .tier-k.dim{{opacity:.30}}
  .tier-bar{{height:4.5px;border-radius:2.5px;margin-bottom:4px}}
  .tier-lbl{{font-size:clamp(11px,0.88vw,12px);font-weight:750;color:{th["text"]};white-space:nowrap;line-height:1.22}}
  .tier-val{{font-size:clamp(11px,0.88vw,12px);font-weight:800;color:{th["text2"]};font-variant-numeric:tabular-nums;white-space:nowrap;line-height:1.22}}

  .map-ov-tr{{display:flex;flex-direction:column;align-items:flex-end;gap:5px}}
  .ctrl-title{{font-size:10.5px;font-weight:800;letter-spacing:.08em;text-transform:uppercase;color:{th["cyan"]};white-space:nowrap}}
  .ctrl-row{{display:flex;align-items:center;gap:6px;flex-wrap:nowrap;justify-content:flex-end}}
  .map-head .seg button{{font-size:clamp(10.5px,1vw,15px) !important;padding:clamp(2px,.45vh,5px) clamp(7px,.75vw,14px) !important}}
  .seg{{display:inline-flex;background:{th["seg_bg"]};border:1px solid {th["line2"]};border-radius:8px;padding:2px;gap:2px;}}
  .seg button{{border:0;background:transparent;color:{th["text2"]};font:inherit;font-size:clamp(10.5px,0.82vw,11.5px);font-weight:700;
    padding:3.5px 9px;border-radius:6px;cursor:pointer;white-space:nowrap;transition:all .14s ease}}
  .seg button:hover:not(.on){{color:{th["text"]};background:rgba(148, 163, 184, 0.08)}}
  .seg button.on{{background:{th["seg_on_bg"]};color:{th["seg_on_fg"]};box-shadow:inset 0 0 0 1px rgba(87,166,203,0.42)}}
  #segBar button.on{{background:{th["seg_blue_bg"]};color:{th["seg_blue_fg"]};box-shadow:inset 0 0 0 1px rgba(14,165,233,0.45)}}

  .map-cam{{position:absolute;bottom:11px;right:13px;z-index:8;display:flex;align-items:center;gap:5px;
    background:{th["seg_bg"]};border:1px solid {th["line2"]};border-radius:9px;padding:4px 8px;}}
  .jump-wrap{{position:relative}}
  .map-cam input{{width:142px;border:0;background:transparent;color:{th["text"]};font:inherit;font-size:11.5px;font-weight:600;
    outline:none;padding:0 5px;border-right:1px solid {th["line"]}}}
  .map-cam input::placeholder{{color:{th["text3"]}}}
  .jump-dd{{position:absolute;bottom:calc(100% + 5px);left:0;min-width:210px;max-height:170px;overflow-y:auto;
    background:{th["panel_solid"]};border:1px solid {th["line2"]};border-radius:8px;padding:3px;display:none;z-index:20;
    box-shadow:0 12px 28px rgba(0,0,0,0.40)}}
  .jump-dd.open{{display:block}}
  .jump-dd button{{display:flex;width:100%;justify-content:space-between;gap:8px;border:0;background:transparent;
    color:{th["text"]};font:inherit;font-size:11.5px;padding:5px 8px;border-radius:5px;cursor:pointer;text-align:left}}
  .jump-dd button:hover{{background:{th["raised2"]}}}
  .map-cam .cbtn{{border:0;background:transparent;color:{th["text2"]};font:inherit;font-size:13px;font-weight:750;
    width:22px;height:22px;border-radius:5px;cursor:pointer;display:grid;place-items:center;transition:all .14s}}
  .map-cam .cbtn:hover{{background:{th["gold_tint"]};color:{th["gold"]}}}
  .map-cam .csc{{font-size:11.5px;font-weight:800;color:{th["text"]};padding:0 3px;font-variant-numeric:tabular-nums;min-width:32px;text-align:center}}

  /* Animated Telemetry & Map Nodes */
  .rib{{fill:none;stroke-linecap:round;transition:opacity 160ms ease,stroke-width 160ms ease;cursor:pointer}}
  .rib-pulse{{fill:none;stroke-linecap:round;stroke-dasharray:6 22;pointer-events:none;animation:flowPulse 1.15s linear infinite}}
  @keyframes flowPulse{{from{{stroke-dashoffset:56}}to{{stroke-dashoffset:0}}}}
  .dot{{cursor:pointer;transition:opacity 160ms ease}}
  .ring{{pointer-events:none;transition:opacity 150ms ease}}
  .bar-rect{{cursor:pointer;transition:opacity 160ms ease}}
  .atlas-ctry{{cursor:pointer;transition:fill-opacity 180ms ease}}
  .dim{{opacity:0.08 !important}}
  @keyframes pulseRing{{0%{{r:5;opacity:.92;stroke-width:2.3}}100%{{r:22;opacity:0;stroke-width:.6}}}}
  .pulse-ring{{fill:none;stroke:{th["pulse"]};animation:pulseRing 1.5s cubic-bezier(.16,.84,.44,1) infinite;pointer-events:none}}

  /* Bottom-Left: Timeline */
  .svg-wrap{{flex:1 1 0;min-height:0;padding:5px 12px 7px;position:relative;overflow:hidden}}
  .svg-wrap svg{{display:block;width:100%;height:100%}}

  /* Top-Right: Morphing Attack Types Donut + List */
  .atk-body{{flex:1 1 0;min-height:0;display:grid;grid-template-columns:152px minmax(0,1fr);align-items:center;
    gap:12px;padding:7px 14px 8px;overflow:hidden}}
  .atk-ring-wrap{{width:142px;height:142px;margin:0 auto;position:relative}}
  .atk-arc{{transition:stroke-dasharray 320ms ease,stroke-dashoffset 320ms ease,opacity 160ms ease;cursor:pointer}}
  .atk-list{{display:flex;flex-direction:column;justify-content:center;gap:5px;min-width:0}}
  .atk-row{{display:flex;flex-direction:column;gap:2.5px;cursor:pointer;padding:2.5px 6px;border-radius:6px;transition:background .12s,opacity .14s}}
  .atk-row:hover,.atk-row.active{{background:{th["raised"]}}}
  .atk-row.dim-row{{opacity:0.30}}
  .atk-row-top{{display:flex;align-items:center;justify-content:space-between;gap:6px;font-size:11.5px}}
  .atk-name{{display:flex;align-items:center;gap:7px;font-weight:700;color:{th["text"]};white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}
  .atk-dot{{width:8px;height:8px;border-radius:50%;flex:0 0 8px}}
  .atk-stat{{font-weight:750;font-variant-numeric:tabular-nums;color:{th["text2"]};font-size:11.5px;white-space:nowrap}}
  .atk-trk{{height:4.5px;border-radius:2.5px;background:{th["raised2"]};overflow:hidden}}
  .atk-fill{{height:100%;border-radius:2.5px;transition:width 260ms ease}}

  /* Bottom-Right: Dynamically Re-Ranked Top Terrorist Groups + Kill/Inc Badges */
  .grp-body{{flex:1 1 0;min-height:0;display:flex;flex-direction:column;justify-content:space-evenly;
    padding:6px 14px 8px;gap:4px;overflow:hidden}}
  .grp-row{{display:flex;flex-direction:column;gap:3px;cursor:pointer;padding:3.5px 7px;border-radius:7px;transition:background .12s,opacity .14s}}
  .grp-row:hover,.grp-row.active{{background:{th["raised"]}}}
  .grp-row.dim-row{{opacity:0.28}}
  .grp-top{{display:flex;align-items:center;justify-content:space-between;gap:8px;font-size:12px}}
  .grp-name{{font-weight:750;color:{th["text"]};white-space:nowrap}}
  .grp-meta{{display:flex;align-items:center;gap:7px;font-variant-numeric:tabular-nums;white-space:nowrap;flex:0 0 auto}}
  .grp-kill{{font-size:11px;color:{th["text3"]};font-weight:650}}
  .grp-badge{{font-size:11px;font-weight:800;padding:1.5px 7px;border-radius:999px;font-variant-numeric:tabular-nums}}
  .grp-cnt{{font-size:12px;font-weight:800;color:{th["text"]};min-width:42px;text-align:right}}
  .grp-trk{{height:7px;border-radius:3.5px;background:{th["raised2"]};overflow:hidden}}
  .grp-bar{{height:100%;border-radius:3.5px;background:{th["blue"]};transition:width 260ms ease}}

  /* Clamped Floating Tooltip (#0B1A30 Obsidian Glass + #38BDF8 Cyan Border) */
  .tip{{position:fixed;display:none;z-index:80;pointer-events:none;min-width:240px;max-width:350px;
    background:{th["tip_bg"]};color:{th["tip_text"]};border:1px solid {th["tip_border"]};border-radius:10px;
    padding:9px 12px;box-shadow:0 12px 28px rgba(0,0,0,0.40);font-size:12px;line-height:1.38;
    font-variant-numeric:tabular-nums}}
  .tip-h{{font-size:13px;font-weight:800;padding-bottom:5px;margin-bottom:6px;border-bottom:1px solid rgba(148, 163, 184, 0.17);
    display:flex;align-items:center;justify-content:space-between;gap:8px}}
  .tip-g{{display:grid;grid-template-columns:auto 1fr;gap:3px 12px;align-items:baseline}}
  .tip-k{{color:{th["tip_muted"]};white-space:nowrap}}
  .tip-v{{font-weight:750;text-align:right;font-variant-numeric:tabular-nums}}

{luxe_kit}{ov_luxe}
  @media (max-height:560px){{
    .map-title{{font-size:15px}}
    .tier-strip{{gap:8px;margin-top:4px}}
    .atk-ring-wrap{{width:118px;height:118px}}
    .atk-body{{grid-template-columns:126px minmax(0,1fr);gap:8px;padding:4px 10px}}
    .grp-body{{padding:4px 10px}}
  }}
</style>
</head>
<body>
<div id="ovCockpit">
  <!-- 2-Column Flagship Bento (Zero Synthesis Strip — Clean Direct Flow from Executive KPIs) -->
  <div class="bento">
    <div class="col-l">
      <!-- Top-Left Hero: High-DPI Realistic Atlas + Curvilinear Bundled Ribbons -->
      <div class="panel">
        <div class="map-head" id="mapHead">
          <div class="map-kicker">{ic_globe}CURVILINEAR LETHALITY ATLAS &middot; {scope_safe}</div>
          <div class="map-title">The Geography of Impact</div>
          <div class="map-ov-tr">
            <div class="ctrl-row">
              <div class="seg" id="segGran">
                <button type="button" class="on" data-g="cities">Cities</button>
                <button type="button" data-g="countries">Countries</button>
              </div>
              <div class="seg" id="segBar">
                <button type="button" class="on" data-b="locations">Locations</button>
                <button type="button" data-b="incidents">Incidents</button>
                <button type="button" data-b="casualties">Casualties</button>
              </div>
            </div>
            <div class="xf-bar" id="xfBar">
              <div id="crumbWrap" style="display:flex;gap:4px;flex-wrap:wrap;justify-content:flex-end"></div>
              <button type="button" class="rst-btn" id="btnResetAll">Reset (Esc)</button>
            </div>
          </div>
        </div>
        <div class="map-stage" id="mapStage">
          <div class="map-legend">
            <div class="ctrl-title">Lethality Lens &middot; <span id="covNote"></span></div>
            <div class="tier-strip" id="tierStrip"></div>
          </div>
          <div class="map-cam" id="mapCam">
            <div class="jump-wrap">
              <input id="inpJump" type="text" placeholder="Jump city / country…" autocomplete="off" aria-label="Jump city or country"/>
              <div class="jump-dd" id="jumpDd"></div>
            </div>
            <button type="button" class="cbtn" id="btnZOut" title="Zoom Out">&minus;</button>
            <span class="csc" id="lblZoom">1.0&times;</span>
            <button type="button" class="cbtn" id="btnZIn" title="Zoom In">+</button>
            <button type="button" class="cbtn" id="btnZReset" title="Reset Global View">&#8962;</button>
          </div>
          <svg id="bundleMap" viewBox="0 0 1240 640" preserveAspectRatio="xMidYMid meet" role="img" aria-label="The Geography of Impact bundled flow atlas">
            <defs>
              <clipPath id="worldClip"><rect x="0" y="130" width="1240" height="510"/></clipPath>
              {atlas_defs}{fx_defs}
            </defs>
            <g clip-path="url(#worldClip)"{fx_mask}>
              <rect x="0" y="130" width="1240" height="510" fill="url(#ovAtlasOcean)"/>
              <g id="layerWorld">{atlas_layers}{fx_lights}</g>
            </g>
            {fx_platform}
            <g id="layerTrunks"></g>
            <g id="layerPulse"></g>
            <g id="layerRibbons"{fx_glow}></g>
            <g id="layerTelemetry" pointer-events="none"></g>
            <g id="layerDots"{fx_glow}></g>
            <g id="layerBars"></g>
            <g id="layerLegend"></g>
          </svg>
        </div>
      </div>

      <!-- Bottom-Left: Incidents / Fatalities Over Time -->
      <div class="panel">
        <div class="phdr">
          <div class="pttl-w">
            <span class="pttl">{ic_trend}Incidents Over Time</span>
            <span class="psub" id="timeSub"><span class="s-long">2012 marks GTD collection shift &middot; Click year to filter</span><span class="s-short">2012 GTD shift &middot; Click a year</span></span>
          </div>
          <div style="display:flex;align-items:center;gap:6px;flex:0 0 auto">
            <span class="peak-pill" id="peakPill"></span>
            <div class="seg" id="segTimeMet">
              <button type="button" class="on" data-m="inc">Incidents</button>
              <button type="button" data-m="fat">Fatalities</button>
            </div>
          </div>
        </div>
        <div class="svg-wrap" id="timeWrap"><svg id="timeSvg"></svg></div>
      </div>
    </div>

    <div class="col-r">
      <!-- Top-Right: Morphing Attack Types Donut -->
      <div class="panel">
        <div class="phdr">
          <div class="pttl-w">
            <span class="pttl">{ic_donut}Attack Types</span>
            <span class="psub"><span class="s-long">Top 5 named methods + Other &middot; Click to filter</span><span class="s-short">Top 5 + Other &middot; Click to filter</span></span>
          </div>
        </div>
        <div class="atk-body">
          <div class="atk-ring-wrap"><svg id="atkSvg" viewBox="0 0 156 156"></svg></div>
          <div class="atk-list" id="atkList"></div>
        </div>
      </div>

      <!-- Bottom-Right: Dynamically Re-Ranked Top Terrorist Groups -->
      <div class="panel">
        <div class="phdr">
          <div class="pttl-w">
            <span class="pttl">{ic_groups}Top Terrorist Groups</span>
            <span class="psub" id="grpSub"><span class="s-long">Named perpetrators &middot; Lethality badge = Kill/Inc</span><span class="s-short">Badge = Kill/Inc</span></span>
          </div>
        </div>
        <div class="grp-body" id="grpBody"></div>
      </div>
    </div>
  </div>
</div>
<div class="tip" id="tip"></div>

<script>
(function() {{
  const P = {safe_payload};
  const TIERS = {safe_tiers};
  const TH = {safe_th};
  const NS = "http://www.w3.org/2000/svg";

  if (P.empty) {{
    document.getElementById("ovCockpit").innerHTML =
      `<div style="display:grid;place-items:center;height:100%;font-size:13px;color:${{TH.text2}}">No incidents match the current filter selection.</div>`;
    return;
  }}

  (function paintLights() {{
    const img = document.getElementById("lightsImg");
    const L = P.lights || [];
    if (!img || !L.length) return;
    const S = 2, B = {LIGHT_BIN}, cv = document.createElement("canvas");
    cv.width = 1240 * S; cv.height = 640 * S;
    const ctx = cv.getContext("2d");
    const spr = document.createElement("canvas"); spr.width = spr.height = 64;
    const sx = spr.getContext("2d"), rg = sx.createRadialGradient(32, 32, 0, 32, 32, 32);
    rg.addColorStop(0, "rgba(226,246,255,1)"); rg.addColorStop(0.14, "rgba(138,218,255,0.85)");
    rg.addColorStop(0.42, "rgba(66,195,255,0.20)"); rg.addColorStop(1, "rgba(40,187,255,0)");
    sx.fillStyle = rg; sx.fillRect(0, 0, 64, 64);
    let mx = 1; for (let i = 2; i < L.length; i += 3) mx = Math.max(mx, L[i]);
    const lm = Math.log1p(mx);
    ctx.globalCompositeOperation = "lighter";
    for (let i = 0; i < L.length; i += 3) {{
      const v = Math.log1p(L[i + 2]) / lm, r = (2.0 + 10 * v) * S;
      ctx.globalAlpha = 0.30 + 0.70 * v;
      ctx.drawImage(spr, L[i] * B * S - r, L[i + 1] * B * S - r, 2 * r, 2 * r);
    }}
    img.setAttribute("href", cv.toDataURL("image/png"));
  }})();

  const TRUNK_X = [718, 752, 786];
  const BAR_BASE_Y = 132;
  const BAR_TOP_Y = 54;
  const BAR_MAX_H = BAR_BASE_Y - BAR_TOP_Y; // 78px with 54px top headroom (>=30px above callout pills)
  const BAR_W = 26;
  const nY = P.years.length;
  const nCities = P.cities.length;
  const nCtries = P.countries.length;

  const st = {{
    gran: nCities > 0 ? "cities" : "countries",
    barMode: "locations",
    timeMet: "inc",
    year: null,     // year value e.g. 2014
    attack: null,   // attack id 0..5
    group: null,    // group id 0..13
    tier: null,     // tier id 0..2
    loc: null,      // {{ gran: 'cities'|'countries', key: id or country name, label }}
    hoverLoc: null,
    cam: {{ tx: 0, ty: 0, sc: 1.0 }},
    drag: null,
    didDrag: false,
    animRaf: null,
  }};

  const el = (tag, attrs = {{}}, parent = null) => {{
    const n = document.createElementNS(NS, tag);
    for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, String(v));
    if (parent) parent.appendChild(n);
    return n;
  }};
  const esc = s => String(s ?? "").replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;");
  const fmtInt = v => v == null ? "not reported" : Math.round(v).toLocaleString("en-US");
  const fmtBar = v => {{
    if (v == null) return "0";
    if (v >= 1_000_000) return (v / 1_000_000).toFixed(1).replace(/\\.0$/, "") + "M";
    if (v >= 100_000) return Math.round(v / 1_000) + "K";
    if (v >= 1_000) return (v / 1_000).toFixed(1).replace(/\\.0$/, "") + "K";
    return String(Math.round(v));
  }};
  const fmtK = v => {{
    if (v == null) return "n/a";
    if (v >= 1_000_000) return (v / 1_000_000).toFixed(1).replace(/\\.0$/, "") + "M";
    if (v >= 10_000) return (v / 1_000).toFixed(1) + "K";
    if (v >= 1_000) return (v / 1_000).toFixed(1) + "K";
    return String(Math.round(v));
  }};
  const tierCol = i => [TH.tier0, TH.tier1, TH.tier2][i];
  const tierTxtCol = i => [TH.bar_txt0, TH.bar_txt1, TH.bar_txt2][i];

  const tip = document.getElementById("tip");
  function showTip(ev, title, col, rows, badgeTxt = "") {{
    const fg = (col === TH.tier2 || col === TH.red) ? "#F8FAFC" : "#050C18";
    const bHtml = badgeTxt ? `<span style="font-size:10.5px;font-weight:800;padding:2px 7px;border-radius:99px;background:${{col}};color:${{fg}}">${{esc(badgeTxt)}}</span>` : "";
    tip.innerHTML = `<div class="tip-h"><span>${{esc(title)}}</span>${{bHtml}}</div><div class="tip-g">${{rows.map(([k, v]) => `<span class="tip-k">${{esc(k)}}</span><span class="tip-v">${{esc(v)}}</span>`).join("")}}</div>`;
    tip.style.display = "block";
    const w = tip.offsetWidth || 240, h = tip.offsetHeight || 135;
    tip.style.left = Math.max(8, Math.min(ev.clientX + 14, window.innerWidth - w - 10)) + "px";
    tip.style.top = Math.max(8, Math.min(ev.clientY - h * 0.4, window.innerHeight - h - 10)) + "px";
  }}
  function hideTip() {{ tip.style.display = "none"; }}

  // Unfiltered annual baselines for ghost comparison line
  const baseByY = Array.from({{ length: nY }}, () => ({{ n: 0, k: 0, kk: 0 }}));
  P.cube.forEach(r => {{ const b = baseByY[r[0]]; b.n += r[4]; b.k += r[5]; b.kk += r[7]; }});

  function classifyTier(casSum, cbKnown) {{
    if (!cbKnown || cbKnown <= 0) return 0;
    const cpi = casSum / cbKnown;
    return cpi < 2.0 ? 0 : (cpi < 6.0 ? 1 : 2);
  }}

  function matchesLocFilter(lk) {{
    if (!st.loc) return true;
    if (st.loc.gran === "cities") return lk === st.loc.id;
    // Country filter matches both cities in that country and the country's residual bucket
    const targetCi = st.loc.ci;
    if (lk < nCities) return P.cities[lk].ci === targetCi;
    return lk === (nCities + targetCi);
  }}

  function filterRows(skipDim = null) {{
    const yWant = st.year !== null ? (st.year - P.years[0]) : -1;
    // First pass ignoring st.tier so we know each location's tier on the current slice
    const baseSlice = [];
    for (let i = 0; i < P.cube.length; i++) {{
      const r = P.cube[i];
      if (skipDim !== "year" && yWant >= 0 && r[0] !== yWant) continue;
      if (skipDim !== "attack" && st.attack !== null && r[1] !== st.attack) continue;
      if (skipDim !== "group" && st.group !== null && r[2] !== st.group) continue;
      if (skipDim !== "loc" && !matchesLocFilter(r[3])) continue;
      baseSlice.push(r);
    }}
    if (skipDim === "tier" || st.tier === null) return baseSlice;

    // Determine qualifying loc_keys for st.tier in the active granularity
    const useCities = st.gran === "cities";
    const locStat = new Map();
    for (let i = 0; i < baseSlice.length; i++) {{
      const r = baseSlice[i];
      const lk = r[3];
      let bucketKey;
      if (useCities) {{
        bucketKey = lk;
      }} else {{
        bucketKey = lk < nCities ? P.cities[lk].ci : (lk < nCities + nCtries ? lk - nCities : -1);
      }}
      if (bucketKey < 0 || (useCities && bucketKey >= nCities)) continue;
      let o = locStat.get(bucketKey);
      if (!o) {{ o = {{ cb: 0, ck: 0 }}; locStat.set(bucketKey, o); }}
      o.cb += r[9]; o.ck += r[10];
    }}
    const allowed = new Set();
    locStat.forEach((o, key) => {{
      if (classifyTier(o.cb, o.ck) === st.tier) allowed.add(key);
    }});
    return baseSlice.filter(r => {{
      const lk = r[3];
      const bKey = useCities ? lk : (lk < nCities ? P.cities[lk].ci : (lk < nCities + nCtries ? lk - nCities : -1));
      return allowed.has(bKey);
    }});
  }}

  // Aggregate geography nodes from rows (either city-level or country-level)
  function aggregateGeo(rows, granMode) {{
    const map = new Map();
    for (let i = 0; i < rows.length; i++) {{
      const r = rows[i];
      const lk = r[3];
      let id = -1;
      if (granMode === "cities") {{
        if (lk < nCities) id = lk;
      }} else {{
        id = lk < nCities ? P.cities[lk].ci : (lk < nCities + nCtries ? lk - nCities : -1);
      }}
      if (id < 0) continue;
      let a = map.get(id);
      if (!a) {{ a = {{ n: 0, k: 0, w: 0, kk: 0, wk: 0, cb: 0, ck: 0 }}; map.set(id, a); }}
      a.n += r[4]; a.k += r[5]; a.w += r[6]; a.kk += r[7]; a.wk += r[8]; a.cb += r[9]; a.ck += r[10];
    }}
    const metaArr = granMode === "cities" ? P.cities : P.countries;
    const nodes = [];
    let maxHdist = 180;
    map.forEach((a, id) => {{
      const m = metaArr[id];
      const tier = classifyTier(a.cb, a.ck);
      const cas = (a.kk > 0 && a.wk > 0) ? (a.k + a.w) : (a.kk > 0 ? a.k : null);
      const hdist = Math.abs(TRUNK_X[tier] - m.x);
      if (hdist > maxHdist) maxHdist = hdist;
      nodes.push({{
        id,
        ci: granMode === "cities" ? m.ci : id,
        lbl: m.lbl,
        ctry: m.ctry,
        x: m.x,
        y: m.y,
        tier,
        n: a.n,
        k: a.kk > 0 ? a.k : null,
        w: a.wk > 0 ? a.w : null,
        cas,
        cpi: a.ck > 0 ? (a.cb / a.ck) : null,
      }});
    }});
    nodes.sort((a, b) => b.n - a.n);
    return {{ nodes, maxHdist }};
  }}

  function computeRibbonPath(x0, y0, tx, maxHdist, rank) {{
    const dx = tx - x0, adx = Math.abs(dx);
    const dnorm = Math.min(1.0, adx / Math.max(maxHdist * 0.72, 180));
    let yEntry = Math.max(BAR_BASE_Y + 18, Math.min(y0 - 20, BAR_BASE_Y + 26 + (1 - dnorm) * 56));
    if (adx < 24) {{
      const dy = Math.max(20, y0 - yEntry);
      return `M${{x0.toFixed(1)}},${{y0.toFixed(1)}}C${{x0.toFixed(1)}},${{(y0 - 0.45 * dy).toFixed(1)}} ${{tx.toFixed(1)}},${{(yEntry + 0.45 * dy).toFixed(1)}} ${{tx.toFixed(1)}},${{yEntry.toFixed(1)}}L${{tx.toFixed(1)}},${{BAR_BASE_Y}}`;
    }}
    const jit = (rank % 7) * 1.4 - 4.2;
    const corrBase = BAR_BASE_Y + 38 + (1 - dnorm) * 62 + jit;
    const lift = Math.min(72, Math.max(24, (y0 - yEntry) * 0.34));
    const yKnee = Math.max(yEntry + 14, Math.min(y0 - lift, Math.max(corrBase, yEntry + (y0 - yEntry) * 0.42)));
    const xm = x0 + dx * 0.48;
    const ym = Math.max(yEntry + 12, Math.min(y0 - 14, yKnee * 0.62 + (yEntry + 28) * 0.38));
    const hx = dx * 0.24, hy = (yEntry - yKnee) * 0.14;
    const p1y = Math.max(ym + 4, y0 - Math.max(26, (y0 - ym) * 0.62));
    const p4y = Math.min(ym - 4, yEntry + Math.max(26, (ym - yEntry) * 0.65));
    return `M${{x0.toFixed(1)}},${{y0.toFixed(1)}}C${{x0.toFixed(1)}},${{p1y.toFixed(1)}} ${{(xm - hx).toFixed(1)}},${{(ym - hy).toFixed(1)}} ${{xm.toFixed(1)}},${{ym.toFixed(1)}}C${{(xm + hx).toFixed(1)}},${{(ym + hy).toFixed(1)}} ${{tx.toFixed(1)}},${{p4y.toFixed(1)}} ${{tx.toFixed(1)}},${{yEntry.toFixed(1)}}L${{tx.toFixed(1)}},${{BAR_BASE_Y}}`;
  }}

  // Camera & Auto-Zoom Engine
  const gWorld = document.getElementById("layerWorld");
  const landPath = document.getElementById("landPath");
  const gTrunks = document.getElementById("layerTrunks");
  const gPulse = document.getElementById("layerPulse");
  const gRibbons = document.getElementById("layerRibbons");
  const gTele = document.getElementById("layerTelemetry");
  const gDots = document.getElementById("layerDots");
  const gBars = document.getElementById("layerBars");
  const gLegend = document.getElementById("layerLegend");
  const svg = document.getElementById("bundleMap");
  const mapStage = document.getElementById("mapStage");
  const lblZoom = document.getElementById("lblZoom");
  const jumpInp = document.getElementById("inpJump");
  const jumpDd = document.getElementById("jumpDd");

  let liveItems = [];
  let activeFocusNodes = [];

  function clampCam(tx, ty, sc) {{
    const s = Math.max(1.0, Math.min(10.0, sc));
    if (s <= 1.005) return {{ tx: 0, ty: 0, sc: 1.0 }};
    return {{
      tx: Math.max(1240 * (1 - s) - 60, Math.min(60, tx)),
      ty: Math.max(640 * (1 - s) - 60, Math.min(134, ty)),
      sc: s,
    }};
  }}

  function worldToScreen(wx, wy) {{
    return {{ sx: wx * st.cam.sc + st.cam.tx, sy: wy * st.cam.sc + st.cam.ty }};
  }}

  function renderCameraFrame() {{
    gWorld.setAttribute("transform", `translate(${{st.cam.tx.toFixed(2)}},${{st.cam.ty.toFixed(2)}}) scale(${{st.cam.sc.toFixed(4)}})`);
    const reg = gWorld.querySelector(".atlas-reg-lbls");
    if (reg) reg.style.opacity = st.cam.sc > 1.8 ? "0" : "1";
    lblZoom.textContent = st.cam.sc.toFixed(1) + "\u00d7";

    gPulse.innerHTML = "";
    const rScale = Math.pow(st.cam.sc, 0.20);
    const maxV = liveItems.length ? Math.max(...liveItems.map(it => it.mVal), 1) : 1;

    liveItems.forEach((it) => {{
      const n = it.n;
      const p = worldToScreen(n.x, n.y);
      const inView = p.sx >= -30 && p.sx <= 1270 && p.sy >= 120 && p.sy <= 670;
      const xC = Math.max(16, Math.min(1224, p.sx));
      const yC = Math.max(144, Math.min(624, p.sy));
      const dStr = computeRibbonPath(xC, yC, it.tx, it.maxHdist, it.rk);
      it.rib.setAttribute("d", dStr);
      it.hit.setAttribute("d", dStr);
      it.dot.setAttribute("cx", p.sx.toFixed(1));
      it.dot.setAttribute("cy", p.sy.toFixed(1));
      const r = (2.7 + 12.2 * Math.sqrt((it.mVal || 0) / maxV)) * rScale;
      it.dot.setAttribute("r", r.toFixed(2));
      it.ring.setAttribute("cx", p.sx.toFixed(1));
      it.ring.setAttribute("cy", p.sy.toFixed(1));
      it.ring.setAttribute("r", (r + 3.2).toFixed(1));
      it.dot.style.display = inView ? "" : "none";
      it.ring.style.display = inView ? "" : "none";
    }});

    // Pulse rings on selected country/city or hovered node
    const targets = activeFocusNodes.slice(0, 6);
    targets.forEach(n => {{
      const p = worldToScreen(n.x, n.y);
      if (p.sy >= 132 && p.sy <= 634) {{
        el("circle", {{ class: "pulse-ring", cx: p.sx.toFixed(1), cy: p.sy.toFixed(1), r: "8" }}, gPulse);
      }}
    }});
    updateTelemetry();
  }}

  function animateCamera(txTarget, tyTarget, scTarget, duration = 450) {{
    if (st.animRaf) {{ cancelAnimationFrame(st.animRaf); st.animRaf = null; }}
    const dst = clampCam(txTarget, tyTarget, scTarget);
    if (duration <= 0) {{ st.cam = dst; renderCameraFrame(); return; }}
    const start = {{ ...st.cam }};
    const t0 = performance.now();
    const step = now => {{
      const u = Math.min(1, (now - t0) / duration);
      const ease = 1 - Math.pow(1 - u, 3);
      st.cam = {{
        tx: start.tx + (dst.tx - start.tx) * ease,
        ty: start.ty + (dst.ty - start.ty) * ease,
        sc: start.sc + (dst.sc - start.sc) * ease,
      }};
      renderCameraFrame();
      if (u < 1) st.animRaf = requestAnimationFrame(step);
      else st.animRaf = null;
    }};
    st.animRaf = requestAnimationFrame(step);
  }}

  function autoFocusForActiveSlice(nodes, hasAnyFilter) {{
    if (!hasAnyFilter) {{
      if (P.initial_camera) {{
        animateCamera(P.initial_camera.tx, P.initial_camera.ty, P.initial_camera.scale, 450);
      }} else if (st.cam.sc > 1.05) {{
        animateCamera(0, 0, 1.0, 420);
      }}
      return;
    }}
    if (!nodes.length) return;
    // Focus top 12 active nodes covering >=75% of filtered volume or selected loc bbox
    let focusSubset = nodes.slice(0, Math.min(nodes.length, 16));
    if (st.loc) {{
      focusSubset = nodes;
    }} else if (nodes.length > 6) {{
      const totN = nodes.reduce((s, n) => s + n.n, 0) || 1;
      let acc = 0, cut = [];
      for (const n of nodes) {{
        cut.push(n); acc += n.n;
        if (acc / totN >= 0.78 && cut.length >= 2) break;
      }}
      focusSubset = cut;
    }}
    let minX = Math.min(...focusSubset.map(n => n.x));
    let maxX = Math.max(...focusSubset.map(n => n.x));
    let minY = Math.min(...focusSubset.map(n => n.y));
    let maxY = Math.max(...focusSubset.map(n => n.y));
    if (st.loc && P.bboxes[st.loc.ctry]) {{
      const [bx0, by0, bx1, by1] = P.bboxes[st.loc.ctry];
      minX = Math.min(minX, bx0); maxX = Math.max(maxX, bx1);
      minY = Math.min(minY, by0); maxY = Math.max(maxY, by1);
    }}
    const bw = Math.max(maxX - minX, 34);
    const bh = Math.max(maxY - minY, 28);
    if (bw > 740 && !st.loc) {{
      animateCamera(0, 0, 1.0, 400);
      return;
    }}
    const sc = Math.min(6.2, Math.max(1.35, Math.min((1200 * 0.66) / bw, (466 * 0.66) / bh)));
    const cx = 0.5 * (minX + maxX), cy = 0.5 * (minY + maxY);
    animateCamera(620 - cx * sc, 385 - cy * sc, sc, 450);
  }}

  function updateTelemetry() {{
    gTele.innerHTML = "";
    const targetId = st.hoverLoc != null ? st.hoverLoc : (st.loc && st.loc.gran === st.gran ? st.loc.id : null);
    if (targetId == null) return;
    const it = liveItems.find(x => x.n.id === targetId);
    if (!it) return;
    const dStr = it.rib.getAttribute("d");
    const col = tierCol(it.n.tier);
    el("path", {{
      class: "rib-pulse",
      d: dStr,
      stroke: TH.text,
      "stroke-width": "1.4",
      "stroke-opacity": "0.55",
    }}, gTele);
    el("path", {{
      d: dStr,
      fill: "none",
      stroke: col,
      "stroke-width": "2.2",
      "stroke-opacity": "0.85",
    }}, gTele);
  }}

  function hasActiveCrossFilter() {{
    return st.year !== null || st.attack !== null || st.group !== null || st.tier !== null || st.loc !== null;
  }}

  function renderAll(triggerAutoZoom = false) {{
    const rowsAll = filterRows(null);

    // Build per-year summary (respects Attack, Group, Tier, Loc)
    const rowsY = filterRows("year");
    const byY = Array.from({{ length: nY }}, () => ({{ n: 0, k: 0, kk: 0 }}));
    rowsY.forEach(r => {{ const b = byY[r[0]]; b.n += r[4]; b.k += r[5]; b.kk += r[7]; }});

    // Build Attack mix summary (respects Year, Group, Tier, Loc)
    const rowsA = filterRows("attack");
    const byA = P.attacks.map(a => ({{ ...a, n: 0, k: 0, kk: 0 }}));
    rowsA.forEach(r => {{ if (byA[r[1]]) {{ byA[r[1]].n += r[4]; byA[r[1]].k += r[5]; byA[r[1]].kk += r[7]; }} }});

    // Build Group ranking summary (respects Year, Attack, Tier, Loc)
    const rowsG = filterRows("group");
    const byG = P.groups.map(g => ({{ ...g, n: 0, k: 0, kk: 0 }}));
    rowsG.forEach(r => {{ if (byG[r[2]]) {{ byG[r[2]].n += r[4]; byG[r[2]].k += r[5]; byG[r[2]].kk += r[7]; }} }});

    // Build Geo nodes for Atlas (respects Year, Attack, Group, Tier)
    const geo = aggregateGeo(rowsAll, st.gran);
    const geoCtry = st.gran === "countries" ? geo : aggregateGeo(rowsAll, "countries");

    renderCrossFilterChips();
    renderAtlas(geo, geoCtry.nodes);
    renderTimeline(byY);
    renderAttacks(byA);
    renderGroups(byG);

    if (triggerAutoZoom) autoFocusForActiveSlice(geo.nodes, hasActiveCrossFilter());
    xfSync();
  }}

  // Live KPI bridge: translate the cockpit's cross-filter state into exact dataset clauses for the Top 4 KPI cards
  function tierAllowedKeys() {{
    const baseSlice = filterRows("tier");
    const useCities = st.gran === "cities";
    const locStat = new Map();
    for (let i = 0; i < baseSlice.length; i++) {{
      const r = baseSlice[i];
      const lk = r[3];
      const bucketKey = useCities ? lk : (lk < nCities ? P.cities[lk].ci : (lk < nCities + nCtries ? lk - nCities : -1));
      if (bucketKey < 0 || (useCities && bucketKey >= nCities)) continue;
      let o = locStat.get(bucketKey);
      if (!o) {{ o = {{ cb: 0, ck: 0 }}; locStat.set(bucketKey, o); }}
      o.cb += r[9]; o.ck += r[10];
    }}
    const allowed = [];
    locStat.forEach((o, key) => {{ if (classifyTier(o.cb, o.ck) === st.tier) allowed.push(key); }});
    return allowed;
  }}
  function xfSync() {{
    if (!window.AEGIS_XF) return;
    const C = [], L = [];
    if (st.loc) {{
      if (st.loc.gran === "cities") {{ const c = P.cities[st.loc.id]; if (c) C.push({{ dim: "city", in: [[c.city, c.ctry]] }}); }}
      else {{ const c = P.countries[st.loc.ci]; if (c) C.push({{ dim: "country", in: [c.ctry] }}); }}
      L.push(st.loc.label);
    }}
    if (st.tier !== null) {{
      const keys = tierAllowedKeys();
      if (st.gran === "cities") C.push({{ dim: "city", in: keys.map(k => [P.cities[k].city, P.cities[k].ctry]) }});
      else C.push({{ dim: "country", in: keys.map(k => P.countries[k].ctry) }});
      L.push(TIERS[st.tier].name);
    }}
    if (st.attack !== null) {{
      const a = P.attacks[st.attack];
      if (a.raw === "Other") C.push({{ dim: "attack", not_in: P.attacks.filter(x => x.raw !== "Other").map(x => x.raw) }});
      else C.push({{ dim: "attack", in: [a.raw] }});
      L.push(a.short);
    }}
    if (st.group !== null) {{
      const g = P.groups[st.group];
      if (!g.named) C.push({{ dim: "named", eq: false }});
      else if (g.raw === "Other named groups") {{
        C.push({{ dim: "group", not_in: P.groups.filter(x => x.named && x.raw !== "Other named groups").map(x => x.raw) }});
        C.push({{ dim: "named", eq: true }});
      }} else C.push({{ dim: "group", in: [g.raw] }});
      L.push(g.short);
    }}
    if (st.year !== null) {{ C.push({{ dim: "year", in: [st.year] }}); L.push(String(st.year)); }}
    window.AEGIS_XF.sync(C, L.join(" · "));
  }}

  function renderCrossFilterChips() {{
    const bar = document.getElementById("xfBar");
    const cw = document.getElementById("crumbWrap");
    const crumbs = [];
    if (st.loc) crumbs.push(["loc", st.loc.label]);
    if (st.tier !== null) crumbs.push(["tier", TIERS[st.tier].name]);
    if (st.attack !== null) crumbs.push(["attack", P.attacks[st.attack].short]);
    if (st.group !== null) crumbs.push(["group", P.groups[st.group].short]);
    if (st.year !== null) crumbs.push(["year", String(st.year)]);
    cw.innerHTML = crumbs.map(([k, lbl]) => `<span class="crumb" data-clr="${{k}}">${{esc(lbl)}} &times;</span>`).join("");
    cw.querySelectorAll(".crumb").forEach(c => c.addEventListener("click", () => {{
      const k = c.dataset.clr;
      if (k === "loc") st.loc = null;
      else if (k === "tier") st.tier = null;
      else if (k === "attack") st.attack = null;
      else if (k === "group") st.group = null;
      else st.year = null;
      renderAll(true);
    }}));
    bar.classList.toggle("show", crumbs.length > 0);
  }}

  function renderAtlas(geo, ctryNodes) {{
    const nodes = geo.nodes;
    const isCity = st.gran === "cities";

    // Update dynamic choropleth intensity across vector country borders
    const cCount = new Map(ctryNodes.map(c => [c.ctry, c.n]));
    const maxC = Math.max(1, ...ctryNodes.map(c => c.n));
    const washCol = "{shared_atlas_engine.atlas_theme_tokens(atlas_mode)["wash_col"]}";
    const washBase = {shared_atlas_engine.atlas_theme_tokens(atlas_mode)["wash_base"]};
    const washSpan = {shared_atlas_engine.atlas_theme_tokens(atlas_mode)["wash_span"]};
    document.querySelectorAll(".atlas-ctry").forEach(p => {{
      const gtd = p.getAttribute("data-gtd") || "";
      const n = cCount.get(gtd) || 0;
      if (n > 0) {{
        const lvl = Math.log1p(n) / Math.log1p(maxC);
        p.setAttribute("fill", washCol);
        p.setAttribute("fill-opacity", (washBase + washSpan * lvl).toFixed(3));
      }} else {{
        p.setAttribute("fill", "none");
        p.setAttribute("fill-opacity", "0");
      }}
    }});

    document.getElementById("covNote").textContent = isCity
      ? `${{nodes.length}} hotspot cities`
      : `${{nodes.length}} countries`;

    const barTotals = [0, 0, 0];
    nodes.forEach(n => {{
      if (st.barMode === "locations") barTotals[n.tier] += 1;
      else if (st.barMode === "incidents") barTotals[n.tier] += n.n;
      else barTotals[n.tier] += (n.cas || 0);
    }});

    // Tier strip chips
    const strip = document.getElementById("tierStrip");
    const bSum = barTotals.reduce((a, b) => a + b, 0) || 1;
    strip.innerHTML = TIERS.map((t, i) => `
      <div class="tier-k ${{st.tier !== null && st.tier !== i ? "dim" : ""}}" data-t="${{i}}" title="${{esc(t.desc)}}" style="--tc:${{tierCol(i)}}">
        <div class="tier-bar" style="background:${{tierCol(i)}}"></div>
        <div class="tier-lbl">${{esc(t.name)}} (${{esc(t.range)}})</div>
        <div class="tier-val" style="color:${{tierCol(i)}}">${{fmtK(barTotals[i])}} &middot; ${{(100 * barTotals[i] / bSum).toFixed(0)}}%</div>
      </div>`).join("");
    strip.querySelectorAll(".tier-k").forEach(k => k.addEventListener("click", () => {{
      const ti = Number(k.dataset.t);
      st.tier = st.tier === ti ? null : ti;
      renderAll(true);
    }}));

    gTrunks.innerHTML = ""; gRibbons.innerHTML = ""; gDots.innerHTML = ""; gBars.innerHTML = ""; gLegend.innerHTML = "";
    liveItems = [];
    activeFocusNodes = st.loc ? nodes : [];

    // Crisp 1.5px trunk spines + tapered base funnel collars feeding full 26px bar bases
    for (let i = 0; i < 3; i++) {{
      const cx = TRUNK_X[i];
      el("line", {{
        x1: cx, y1: BAR_BASE_Y + 2, x2: cx, y2: BAR_BASE_Y + 92,
        stroke: tierCol(i), "stroke-width": "1.5", "stroke-opacity": "0.45",
        "stroke-linecap": "round",
      }}, gTrunks);
      if (barTotals[i] > 0) {{
        el("path", {{
          d: `M${{(cx - 10.8).toFixed(1)}},${{BAR_BASE_Y}} L${{(cx + 10.8).toFixed(1)}},${{BAR_BASE_Y}} L${{(cx + 5.2).toFixed(1)}},${{BAR_BASE_Y + 26}} L${{(cx - 5.2).toFixed(1)}},${{BAR_BASE_Y + 26}} Z`,
          fill: tierCol(i), "fill-opacity": "0.14", "pointer-events": "none",
        }}, gTrunks);
      }}
    }}

    // Assign ordered non-crossing trunk lanes spanning [-10.5 .. +10.5] inside 26px bar bases
    const laneMap = new Map();
    for (let t = 0; t < 3; t++) {{
      const cx = TRUNK_X[t];
      const grp = nodes.filter(n => n.tier === t);
      const leftN = grp.filter(n => n.x < cx).sort((a, b) => (a.x - b.x) || (b.y - a.y));
      const rightN = grp.filter(n => n.x >= cx).sort((a, b) => (a.x - b.x) || (a.y - b.y));
      leftN.forEach((n, idx) => {{
        const frac = leftN.length > 1 ? idx / (leftN.length - 1) : 0.5;
        laneMap.set(n.id, {{ tx: cx - 10.5 + frac * 10.0, rk: idx }});
      }});
      rightN.forEach((n, idx) => {{
        const frac = rightN.length > 1 ? idx / (rightN.length - 1) : 0.5;
        laneMap.set(n.id, {{ tx: cx + 0.5 + frac * 10.0, rk: rightN.length - 1 - idx }});
      }});
    }}

    const metricVal = n => st.barMode === "casualties" ? (n.cas || 0) : n.n;
    const vmax = nodes.length ? Math.max(...nodes.map(metricVal), 1) : 1;
    const drawOrder = [...nodes].sort((a, b) => a.n - b.n);

    drawOrder.forEach((n, idx) => {{
      const col = tierCol(n.tier);
      const frac = Math.sqrt((metricVal(n) || 0) / vmax);
      const baseOp = n.tier === 1 ? 0.34 : 0.44;
      const rib = el("path", {{
        class: "rib",
        stroke: col,
        "stroke-width": (0.85 + 1.9 * frac).toFixed(2),
        "stroke-opacity": (baseOp + 0.30 * frac).toFixed(2),
      }}, gRibbons);
      const hit = el("path", {{
        stroke: "transparent",
        "stroke-width": "9",
        fill: "none",
        style: "cursor:pointer",
      }}, gRibbons);

      // Crisp 1px precision ring (matte, no blur): marks heavy hotspots without any light bloom
      const ring = el("circle", {{
        class: "ring",
        fill: "none",
        stroke: col,
        "stroke-width": "0.8",
        "stroke-opacity": n.n > vmax * 0.25 ? "0.55" : "0",
      }}, gDots);
      const dot = el("circle", {{
        class: "dot",
        fill: col,
        "fill-opacity": "0.94",
        stroke: TH.halo_stroke,
        "stroke-width": "0.9",
      }}, gDots);

      const onEnter = ev => {{
        st.hoverLoc = n.id;
        updateTelemetry();
        showTip(ev, n.lbl, col, [
          ["Incidents", fmtInt(n.n)],
          ["Reported Fatalities", fmtInt(n.k)],
          ["Reported Injuries", fmtInt(n.w)],
          ["Total Casualties", fmtInt(n.cas)],
          ["Casualties / Inc", n.cpi != null ? n.cpi.toFixed(2) : "n/a"],
        ], TIERS[n.tier].name);
      }};
      const onLeave = () => {{ st.hoverLoc = null; updateTelemetry(); hideTip(); }};
      const onClick = ev => {{
        ev.stopPropagation();
        if (st.didDrag) return;
        const already = st.loc && st.loc.id === n.id && st.loc.gran === st.gran;
        st.loc = already ? null : {{ gran: st.gran, id: n.id, ci: n.ci, ctry: n.ctry, label: n.lbl }};
        renderAll(true);
      }};
      [dot, hit].forEach(t => {{
        t.addEventListener("mousemove", onEnter);
        t.addEventListener("mouseleave", onLeave);
        t.addEventListener("click", onClick);
      }});
      const lane = laneMap.get(n.id) || {{ tx: TRUNK_X[n.tier], rk: idx }};
      liveItems.push({{ n, mVal: metricVal(n), maxHdist: geo.maxHdist, tx: lane.tx, rk: lane.rk, rib, hit, dot, ring }});
    }});

    // Top-3 vertical tier summary bars (26px wide, rounded top caps, bold horizontal tabular callout pills)
    const barMax = Math.max(...barTotals, 1);
    el("line", {{ x1: TRUNK_X[0] - BAR_W * 0.65, y1: BAR_BASE_Y, x2: TRUNK_X[2] + BAR_W * 0.65, y2: BAR_BASE_Y, stroke: TH.line2, "stroke-width": "1.2" }}, gBars);
    const pills = TIERS.map((t, i) => {{
      const v = barTotals[i];
      const h = v > 0 ? Math.max(8, BAR_MAX_H * (v / barMax)) : 3;
      const bx = TRUNK_X[i] - BAR_W / 2, by = BAR_BASE_Y - h;
      const col = tierCol(i);
      const rTop = Math.min(5.5, h * 0.45, BAR_W * 0.45);
      if (TH.fx && v > 0) {{
        el("rect", {{ x: (TRUNK_X[i] - 3).toFixed(1), y: Math.max(0, by - 120).toFixed(1), width: 6, height: (BAR_BASE_Y + 70 - Math.max(0, by - 120)).toFixed(1),
          fill: `url(#beam${{i}})`, filter: "url(#fxGlowBig)", "pointer-events": "none",
          opacity: (st.tier !== null && st.tier !== i) ? "0.2" : (0.45 + 0.55 * (v / barMax)).toFixed(2) }}, gBars);
      }}
      const dBar = `M${{bx.toFixed(1)}},${{BAR_BASE_Y}} L${{bx.toFixed(1)}},${{(by + rTop).toFixed(1)}} Q${{bx.toFixed(1)}},${{by.toFixed(1)}} ${{(bx + rTop).toFixed(1)}},${{by.toFixed(1)}} L${{(bx + BAR_W - rTop).toFixed(1)}},${{by.toFixed(1)}} Q${{(bx + BAR_W).toFixed(1)}},${{by.toFixed(1)}} ${{(bx + BAR_W).toFixed(1)}},${{(by + rTop).toFixed(1)}} L${{(bx + BAR_W).toFixed(1)}},${{BAR_BASE_Y}} Z`;
      const rect = el("path", {{
        class: "bar-rect", d: dBar, fill: col, "fill-opacity": (st.tier !== null && st.tier !== i) ? "0.28" : "0.96",
      }}, gBars);

      if (v > 0 && h >= 42) {{
        const pctTxt = Math.round((100 * v) / bSum) + "%";
        el("text", {{
          x: TRUNK_X[i], y: (by + h * 0.55 + 3.5).toFixed(1), fill: tierTxtCol(i),
          "font-size": pctTxt.length >= 4 ? "9.5" : "10.5", "font-weight": "800",
          "text-anchor": "middle", "pointer-events": "none", "font-variant-numeric": "tabular-nums",
        }}, gBars).textContent = pctTxt;
      }}

      rect.addEventListener("click", () => {{ st.tier = st.tier === i ? null : i; renderAll(true); }});
      rect.addEventListener("mousemove", ev => showTip(ev, `${{t.name}} Lethality Tier`, col, [
        ["Threshold", t.threshold],
        [isCity ? "Hotspot Cities" : "Countries", fmtInt(nodes.filter(x => x.tier === i).length)],
        ["Incidents", fmtInt(nodes.filter(x => x.tier === i).reduce((s, x) => s + x.n, 0))],
      ]));
      rect.addEventListener("mouseleave", hideTip);

      const lbl = fmtBar(v);
      const pw = Math.max(26, lbl.length * 7.8 + 10);
      const ph = 19;
      return {{ i, v, h, by, col, lbl, pw, ph, cx: TRUNK_X[i], py: by - ph - 4 }};
    }});

    if (Math.abs(pills[0].cx - pills[1].cx) < (pills[0].pw + pills[1].pw) / 2 + 4 &&
        Math.abs(pills[0].py - pills[1].py) < pills[0].ph + 3) {{
      pills[0].cx = pills[1].cx - (pills[1].pw + pills[0].pw) / 2 - 4;
    }}
    if (Math.abs(pills[2].cx - pills[1].cx) < (pills[2].pw + pills[1].pw) / 2 + 4 &&
        Math.abs(pills[2].py - pills[1].py) < pills[2].ph + 3) {{
      pills[2].cx = pills[1].cx + (pills[1].pw + pills[2].pw) / 2 + 4;
    }}

    pills.forEach(p => {{
      const op = (st.tier !== null && st.tier !== p.i) ? "0.35" : "1";
      if (Math.abs(p.cx - TRUNK_X[p.i]) > 1) {{
        el("line", {{
          x1: TRUNK_X[p.i], y1: p.by.toFixed(1), x2: p.cx.toFixed(1), y2: (p.py + p.ph).toFixed(1),
          stroke: p.col, "stroke-width": "1.2", "stroke-opacity": "0.65", "pointer-events": "none", opacity: op,
        }}, gBars);
      }}
      el("rect", {{
        x: (p.cx - p.pw / 2).toFixed(1), y: p.py.toFixed(1), width: p.pw.toFixed(1), height: p.ph,
        rx: "4.5", fill: TH.panel_solid, "fill-opacity": "0.94",
        stroke: p.col, "stroke-width": "1.15", "stroke-opacity": "0.62", "pointer-events": "none", opacity: op,
      }}, gBars);
      el("text", {{
        x: p.cx.toFixed(1), y: (p.py + p.ph * 0.72).toFixed(1), fill: p.col,
        "font-size": "13", "font-weight": "800", "text-anchor": "middle",
        "font-variant-numeric": "tabular-nums", "pointer-events": "none", opacity: op,
      }}, gBars).textContent = p.lbl;
    }});

    renderLegend(nodes, vmax);
    renderCameraFrame();
  }}

  function renderLegend(nodes, vmax) {{
    gLegend.innerHTML = "";
    if (!nodes.length) return;
    // Frosted card inside bottom-left quadrant with >=14px bottom & left safety margin inside 1240x640 viewBox
    el("rect", {{
      x: 16, y: 478, width: 204, height: 144, rx: 10,
      fill: TH.legend_bg, stroke: TH.legend_border, "stroke-width": "1",
    }}, gLegend);

    const isCas = st.barMode === "casualties";
    const unit = st.gran === "cities" ? "City" : "Country";
    const scaleLbl = isCas ? "Casualties" : "Incidents";
    const lx = 66, baseY = 582;
    const minVal = Math.min(...nodes.map(n => isCas ? (n.cas || 0) : n.n));
    const levels = [vmax, vmax * 0.48, vmax * 0.14];
    const rOf = v => 7.5 + 24.5 * Math.sqrt(Math.max(0, v) / Math.max(vmax, 1));
    const topY = baseY - 2 * rOf(levels[0]);

    el("text", {{ x: 28, y: (topY - 14).toFixed(1), fill: TH.text, "font-size": "11.5", "font-weight": "800" }}, gLegend).textContent = "Size";
    el("text", {{ x: 118, y: (topY - 14).toFixed(1), fill: TH.text, "font-size": "11.5", "font-weight": "800" }}, gLegend).textContent = scaleLbl;

    levels.forEach((lv, i) => {{
      const r = rOf(lv), cy = baseY - r, yt = baseY - 2 * r;
      el("circle", {{ cx: lx, cy: cy.toFixed(1), r: r.toFixed(1), fill: "none", stroke: TH.legend_ring, "stroke-width": i === 0 ? "1.7" : "1.2" }}, gLegend);
      el("line", {{ x1: lx, y1: yt.toFixed(1), x2: 112, y2: yt.toFixed(1), stroke: TH.legend_dash, "stroke-width": "1.1", "stroke-dasharray": "3 2.5" }}, gLegend);
      el("text", {{
        x: 118, y: (yt + 4).toFixed(1), fill: TH.text, "font-size": "11.5", "font-weight": "750",
        "font-variant-numeric": "tabular-nums",
      }}, gLegend).textContent = lv >= 100_000 ? fmtK(lv) : fmtInt(lv);
    }});

    el("text", {{ x: 28, y: 608, fill: TH.text2, "font-size": "11", "font-weight": "750" }}, gLegend).textContent = unit;
    el("circle", {{ cx: lx, cy: 604, r: "4.0", fill: "none", stroke: TH.legend_ring, "stroke-width": "1.4" }}, gLegend);
    el("line", {{ x1: lx + 6, y1: 604, x2: 112, y2: 604, stroke: TH.legend_dash, "stroke-width": "1.1", "stroke-dasharray": "3 2.5" }}, gLegend);
    el("text", {{
      x: 118, y: 608, fill: TH.text, "font-size": "11.5", "font-weight": "750",
      "font-variant-numeric": "tabular-nums",
    }}, gLegend).textContent = minVal >= 100_000 ? fmtK(minVal) : fmtInt(minVal);
  }}

  // Incidents / Fatalities Over Time
  let lastByY = byY_init();
  function byY_init() {{ return baseByY; }}

  function renderTimeline(byY) {{
    lastByY = byY;
    const wrap = document.getElementById("timeWrap"), tSvg = document.getElementById("timeSvg");
    const W = wrap.clientWidth, H = wrap.clientHeight;
    if (W < 60 || H < 40) return;
    tSvg.setAttribute("viewBox", `0 0 ${{W}} ${{H}}`);
    tSvg.innerHTML = "";

    const isFat = st.timeMet === "fat";
    const series = byY.map(d => isFat ? d.k : d.n);
    const baseSer = baseByY.map(d => isFat ? d.k : d.n);
    const hasFilter = hasActiveCrossFilter();

    let pkIdx = 0, pkV = -1;
    series.forEach((v, i) => {{ if (v > pkV) {{ pkV = v; pkIdx = i; }} }});
    const firstPosIdx = series.findIndex(v => v > 0);
    const firstPos = firstPosIdx >= 0 ? series[firstPosIdx] : 1;
    const mult = pkV > 0 && pkIdx > firstPosIdx && firstPosIdx >= 0 && (pkV / firstPos >= 1.3)
      ? ` (${{(pkV / firstPos).toFixed(1)}}× vs ${{P.years[firstPosIdx]}})`
      : "";
    const peakEl = document.getElementById("peakPill");
    peakEl.textContent = pkV > 0 ? `Peak ${{P.years[pkIdx]}} · ${{fmtK(pkV)}}${{mult}}` : "No events";
    peakEl.classList.toggle("fat-mode", isFat);

    const padL = 46, padR = 18, padT = 14, padB = 24;
    const pW = W - padL - padR, pH = H - padT - padB;
    const maxV = Math.max(10, ...series, hasFilter ? 0 : Math.max(...baseSer)) * 1.10;
    const xOf = i => nY <= 1 ? padL + pW / 2 : padL + (i / (nY - 1)) * pW;
    const yOf = v => padT + pH - (v / maxV) * pH;
    // Semantic AEGIS encoding: Electric Blue/Cyan for Incidents, Alert Crimson for Fatalities!
    const col = isFat ? TH.red : TH.time_inc;
    const gradTop = isFat ? TH.red : TH.time_inc;

    const defs = el("defs", {{}}, tSvg);
    const g = el("linearGradient", {{ id: "tGrad", x1: "0%", y1: "0%", x2: "0%", y2: "100%" }}, defs);
    el("stop", {{ offset: "0%", "stop-color": gradTop, "stop-opacity": TH.fx ? "0.62" : "0.20" }}, g);
    el("stop", {{ offset: "100%", "stop-color": gradTop, "stop-opacity": TH.fx ? "0.05" : "0" }}, g);
    if (TH.fx) {{
      const f = el("filter", {{ id: "tGlow", x: "-5%", y: "-40%", width: "110%", height: "180%" }}, defs);
      el("feGaussianBlur", {{ in: "SourceGraphic", stdDeviation: "3.2", result: "b" }}, f);
      const fm = el("feMerge", {{}}, f); el("feMergeNode", {{ in: "b" }}, fm); el("feMergeNode", {{ in: "SourceGraphic" }}, fm);
    }}

    for (let t = 0; t <= 3; t++) {{
      const v = (maxV * t) / 3, y = yOf(v);
      el("line", {{ x1: padL, y1: y, x2: padL + pW, y2: y, stroke: "rgba(148,163,184,0.14)", "stroke-dasharray": t ? "2 3" : "none" }}, tSvg);
      el("text", {{ x: padL - 6, y: y + 3.5, "text-anchor": "end", fill: TH.text3, "font-size": "11", "font-weight": "700" }}, tSvg).textContent = fmtK(v);
    }}

    const idx12 = P.years.indexOf(2012);
    if (idx12 >= 0) {{
      const x12 = xOf(idx12);
      el("line", {{ x1: x12, y1: padT, x2: x12, y2: padT + pH, stroke: TH.violet, "stroke-opacity": "0.9", "stroke-width": "1.2", "stroke-dasharray": "4 3" }}, tSvg);
      el("text", {{ x: x12 - 6, y: padT + 11, "text-anchor": "end", fill: TH.violet, "font-size": "11", "font-weight": "750" }}, tSvg).textContent = "2012 shift";
    }}

    // Ghost baseline line if filtered
    if (hasFilter) {{
      const scaleMax = Math.max(10, ...baseSer) * 1.10;
      const yGhost = v => padT + pH - (v / scaleMax) * pH;
      let gLine = "";
      baseSer.forEach((v, i) => {{ gLine += (i ? "L" : "M") + `${{xOf(i).toFixed(1)}},${{yGhost(v).toFixed(1)}}`; }});
      el("path", {{ d: gLine, fill: "none", stroke: TH.text3, "stroke-opacity": "0.34", "stroke-width": "1.2", "stroke-dasharray": "3 3" }}, tSvg);
    }}

    if (nY >= 2) {{
      let area = `M${{xOf(0).toFixed(1)}},${{(padT + pH).toFixed(1)}}`, line = "";
      series.forEach((v, i) => {{
        const px = xOf(i).toFixed(1), py = yOf(v).toFixed(1);
        area += `L${{px}},${{py}}`; line += (i ? "L" : "M") + `${{px}},${{py}}`;
      }});
      area += `L${{xOf(nY - 1).toFixed(1)}},${{(padT + pH).toFixed(1)}}Z`;
      el("path", {{ d: area, fill: "url(#tGrad)" }}, tSvg);
      el("path", {{ d: line, fill: "none", stroke: col, "stroke-width": "2.5", "stroke-linejoin": "round", "stroke-linecap": "round", filter: TH.fx ? "url(#tGlow)" : "none" }}, tSvg);
    }} else if (nY === 1) {{
      const bw = Math.min(48, pW * 0.4);
      el("rect", {{ x: xOf(0) - bw / 2, y: yOf(series[0]), width: bw, height: padT + pH - yOf(series[0]), rx: "4", fill: col, "fill-opacity": "0.75" }}, tSvg);
    }}

    series.forEach((v, i) => {{
      const isPeak = i === pkIdx && v > 0;
      const isSel = st.year === P.years[i];
      if (isPeak || isSel || nY <= 10) {{
        el("circle", {{
          cx: xOf(i), cy: yOf(v), r: isSel ? "4.8" : "3.5",
          fill: isSel ? TH.gold : col, stroke: TH.panel_solid, "stroke-width": "1.5",
        }}, tSvg);
      }}
      if (nY <= 8 || i % 3 === 0 || i === nY - 1) {{
        const isLast = P.years[i] === P.years[nY - 1];
        el("text", {{
          x: xOf(i), y: H - 5, "text-anchor": "middle",
          fill: isSel ? TH.cyan : (isLast ? TH.gold : TH.text3),
          "font-size": isLast ? "11.5" : "11", "font-weight": isLast ? "850" : "700",
        }}, tSvg).textContent = String(P.years[i]);
      }}
    }});

    const hair = el("line", {{ x1: padL, y1: padT, x2: padL, y2: padT + pH, stroke: TH.gold, "stroke-dasharray": "3 2", visibility: "hidden" }}, tSvg);
    const hit = el("rect", {{ x: padL, y: padT, width: pW, height: pH, fill: "transparent", style: "cursor:crosshair" }}, tSvg);
    hit.addEventListener("mousemove", ev => {{
      const rc = tSvg.getBoundingClientRect();
      const yi = nY <= 1 ? 0 : Math.max(0, Math.min(nY - 1, Math.round(((ev.clientX - rc.left - padL) / pW) * (nY - 1))));
      hair.setAttribute("x1", xOf(yi)); hair.setAttribute("x2", xOf(yi)); hair.setAttribute("visibility", "visible");
      const d = byY[yi];
      const prev = yi > 0 ? byY[yi - 1].n : 0;
      const yoy = yi > 0 && prev > 0 ? `${{((d.n - prev) / prev * 100) >= 0 ? "+" : ""}}${{((d.n - prev) / prev * 100).toFixed(1)}}%` : "baseline";
      showTip(ev, `Year ${{P.years[yi]}}`, col, [
        ["Incidents", fmtInt(d.n)],
        ["Reported Fatalities", d.kk > 0 ? fmtInt(d.k) : "not reported"],
        ["YoY Incident Change", yoy],
        ["Filter Action", "Click to isolate year"],
      ]);
    }});
    hit.addEventListener("mouseleave", () => {{ hair.setAttribute("visibility", "hidden"); hideTip(); }});
    hit.addEventListener("click", ev => {{
      const rc = tSvg.getBoundingClientRect();
      const yi = nY <= 1 ? 0 : Math.max(0, Math.min(nY - 1, Math.round(((ev.clientX - rc.left - padL) / pW) * (nY - 1))));
      const yr = P.years[yi];
      st.year = st.year === yr ? null : yr;
      renderAll(true);
    }});
  }}

  function renderAttacks(byA) {{
    const ordered = [...byA].sort((a, b) => (a.raw === "Other") - (b.raw === "Other") || b.n - a.n);
    const tot = ordered.reduce((s, a) => s + a.n, 0);
    const aSvg = document.getElementById("atkSvg");
    aSvg.innerHTML = "";
    const cx = 78, cy = 78, R = 58, C = 2 * Math.PI * R;
    const sd = el("defs", {{}}, aSvg);
    const sg = el("linearGradient", {{ id: "atkSatin", x1: "0", y1: "0", x2: "0", y2: "1" }}, sd);
    el("stop", {{ offset: "0", "stop-color": "#FFFFFF", "stop-opacity": "0.20" }}, sg);
    el("stop", {{ offset: "0.5", "stop-color": "#FFFFFF", "stop-opacity": "0.03" }}, sg);
    el("stop", {{ offset: "1", "stop-color": "#000000", "stop-opacity": "0.22" }}, sg);
    if (TH.fx) {{
      const f = el("filter", {{ id: "atkGlow", x: "-20%", y: "-20%", width: "140%", height: "140%" }}, sd);
      el("feGaussianBlur", {{ in: "SourceGraphic", stdDeviation: "2.6", result: "b" }}, f);
      const fm = el("feMerge", {{}}, f); el("feMergeNode", {{ in: "b" }}, fm); el("feMergeNode", {{ in: "SourceGraphic" }}, fm);
    }}
    el("circle", {{ cx, cy, r: R - 12, fill: TH.panel_solid, stroke: "rgba(148,163,184,0.12)", "stroke-width": "1" }}, aSvg);
    el("circle", {{ cx, cy, r: R, fill: "none", stroke: TH.raised2, "stroke-width": "18" }}, aSvg);

    let off = 0;
    ordered.forEach(a => {{
      if (a.n <= 0 || tot <= 0) return;
      const len = (a.n / tot) * C;
      const isDim = st.attack !== null && st.attack !== a.id;
      const seg = el("circle", {{
        class: "atk-arc", cx, cy, r: R, fill: "none", stroke: a.col,
        "stroke-width": st.attack === a.id ? "21" : "18",
        "stroke-dasharray": `${{Math.max(0.5, len - 1.4).toFixed(2)}} ${{C.toFixed(2)}}`,
        "stroke-dashoffset": (-off).toFixed(2),
        transform: `rotate(-90 ${{cx}} ${{cy}})`,
        opacity: isDim ? "0.24" : "1",
        filter: TH.fx ? "url(#atkGlow)" : "none",
      }}, aSvg);
      seg.addEventListener("mousemove", ev => showTip(ev, a.raw, a.col, [
        ["Incidents", `${{fmtInt(a.n)}} (${{(100 * a.n / tot).toFixed(1)}}%)`],
        ["Reported Fatalities", a.kk > 0 ? fmtInt(a.k) : "not reported"],
        ["Avg Killed / Inc", a.kk > 0 ? (a.k / a.kk).toFixed(2) : "n/a"],
      ]));
      seg.addEventListener("mouseleave", hideTip);
      seg.addEventListener("click", () => {{ st.attack = st.attack === a.id ? null : a.id; renderAll(true); }});
      off += len;
    }});

    el("circle", {{ cx, cy, r: R, fill: "none", stroke: "url(#atkSatin)", "stroke-width": "18", "pointer-events": "none" }}, aSvg);
    el("circle", {{ cx, cy, r: R + 9.5, fill: "none", stroke: "rgba(81,164,203,0.30)", "stroke-width": "0.8", "pointer-events": "none" }}, aSvg);
    el("circle", {{ cx, cy, r: R - 9.5, fill: "none", stroke: "rgba(148,163,184,0.18)", "stroke-width": "0.8", "pointer-events": "none" }}, aSvg);
    el("text", {{ x: cx, y: cy + 3, "text-anchor": "middle", fill: TH.text, "font-size": "20", "font-weight": "850" }}, aSvg).textContent = fmtK(tot);
    el("text", {{ x: cx, y: cy + 19, "text-anchor": "middle", fill: TH.text3, "font-size": "11", "font-weight": "750" }}, aSvg).textContent = "ATTACKS";

    const list = document.getElementById("atkList");
    list.innerHTML = ordered.map(a => {{
      const sh = tot > 0 ? (100 * a.n / tot) : 0;
      const cls = (st.attack === a.id ? " active" : "") + (st.attack !== null && st.attack !== a.id ? " dim-row" : "");
      return `
        <div class="atk-row${{cls}}" data-aid="${{a.id}}">
          <div class="atk-row-top">
            <span class="atk-name"><span class="atk-dot" style="background:${{a.col}}"></span>${{esc(a.short)}}</span>
            <span class="atk-stat">${{fmtK(a.n)}} &middot; ${{sh.toFixed(1)}}%</span>
          </div>
          <div class="atk-trk"><div class="atk-fill" style="width:${{Math.max(sh > 0 ? 2 : 0, sh).toFixed(1)}}%;background-color:${{a.col}}"></div></div>
        </div>`;
    }}).join("");
    list.querySelectorAll(".atk-row").forEach(row => {{
      const aid = Number(row.dataset.aid);
      const a = byA[aid];
      row.addEventListener("mousemove", ev => showTip(ev, a.raw, a.col, [
        ["Incidents", `${{fmtInt(a.n)}} (${{tot > 0 ? (100 * a.n / tot).toFixed(1) : "0.0"}}%)`],
        ["Reported Fatalities", a.kk > 0 ? fmtInt(a.k) : "not reported"],
      ]));
      row.addEventListener("mouseleave", hideTip);
      row.addEventListener("click", () => {{ st.attack = st.attack === aid ? null : aid; renderAll(true); }});
    }});
  }}

  function renderGroups(byG) {{
    const namedTop = [...byG]
      .filter(g => g.named && g.raw !== "Other named groups" && g.n > 0)
      .sort((a, b) => b.n - a.n)
      .slice(0, 5);
    const maxN = Math.max(1, ...namedTop.map(g => g.n));
    const body = document.getElementById("grpBody");
    if (!namedTop.length) {{
      body.innerHTML = `<div style="text-align:center;font-size:11.5px;color:${{TH.text3}}">No named terrorist groups recorded in this slice.</div>`;
      return;
    }}
    body.innerHTML = namedTop.map(g => {{
      const w = (100 * g.n / maxN).toFixed(1);
      const kpi = g.kk > 0 ? (g.k / g.kk) : null;
      const kpiTxt = kpi != null ? `${{kpi.toFixed(1)}}/inc` : "n/a";
      let bBg = TH.teal_tint, bFg = TH.teal;
      if (kpi != null && kpi >= 6.0) {{ bBg = TH.red_tint; bFg = TH.red_hi; }}
      else if (kpi != null && kpi >= 2.0) {{ bBg = TH.violet_tint; bFg = TH.violet; }}
      const cls = (st.group === g.id ? " active" : "") + (st.group !== null && st.group !== g.id ? " dim-row" : "");
      return `
        <div class="grp-row${{cls}}" data-gid="${{g.id}}">
          <div class="grp-top">
            <span class="grp-name" title="${{esc(g.raw)}}">${{esc(g.short)}}</span>
            <span class="grp-meta">
              <span class="grp-kill">${{g.kk > 0 ? fmtK(g.k) + " killed" : "unreported"}}</span>
              <span class="grp-badge" style="background:${{bBg}};color:${{bFg}}" title="Reported fatalities per known incident">${{kpiTxt}}</span>
              <span class="grp-cnt">${{fmtInt(g.n)}}</span>
            </span>
          </div>
          <div class="grp-trk"><div class="grp-bar" style="width:${{w}}%"></div></div>
        </div>`;
    }}).join("");

    body.querySelectorAll(".grp-row").forEach(row => {{
      const gid = Number(row.dataset.gid);
      const g = byG[gid];
      const kpi = g.kk > 0 ? (g.k / g.kk).toFixed(2) : "n/a";
      row.addEventListener("mousemove", ev => showTip(ev, g.raw, TH.cyan, [
        ["Incidents", fmtInt(g.n)],
        ["Reported Fatalities", g.kk > 0 ? fmtInt(g.k) : "not reported"],
        ["Fatalities / Known Inc", kpi],
        ["Click Action", "Cross-filter cockpit & auto-zoom"],
      ]));
      row.addEventListener("mouseleave", hideTip);
      row.addEventListener("click", () => {{ st.group = st.group === gid ? null : gid; renderAll(true); }});
    }});
  }}

  // Interactive Controls & Pan/Zoom Listeners
  document.querySelectorAll("#segGran button").forEach(b => b.addEventListener("click", () => {{
    document.querySelectorAll("#segGran button").forEach(x => x.classList.remove("on"));
    b.classList.add("on");
    st.gran = b.dataset.g;
    if (st.loc && st.loc.gran !== st.gran) st.loc = null;
    renderAll(false);
  }}));
  document.querySelectorAll("#segBar button").forEach(b => b.addEventListener("click", () => {{
    document.querySelectorAll("#segBar button").forEach(x => x.classList.remove("on"));
    b.classList.add("on");
    st.barMode = b.dataset.b;
    renderAll(false);
  }}));
  document.querySelectorAll("#segTimeMet button").forEach(b => b.addEventListener("click", () => {{
    document.querySelectorAll("#segTimeMet button").forEach(x => x.classList.remove("on"));
    b.classList.add("on");
    st.timeMet = b.dataset.m;
    renderTimeline(lastByY);
  }}));

  function zoomAtSvg(sx, sy, factor, ms = 220) {{
    const nextS = Math.max(1.0, Math.min(10.0, st.cam.sc * factor));
    const ratio = nextS / st.cam.sc;
    animateCamera(sx - (sx - st.cam.tx) * ratio, sy - (sy - st.cam.ty) * ratio, nextS, ms);
  }}
  function svgPt(ev) {{
    const r = svg.getBoundingClientRect();
    const s = Math.min(r.width / 1240, r.height / 640) || 1;
    const ox = r.left + (r.width - 1240 * s) / 2, oy = r.top + (r.height - 640 * s) / 2;
    return {{ x: (ev.clientX - ox) / s, y: (ev.clientY - oy) / s }};
  }}
  mapStage.addEventListener("wheel", ev => {{
    ev.preventDefault();
    const p = svgPt(ev);
    zoomAtSvg(p.x, p.y, ev.deltaY < 0 ? 1.24 : 1 / 1.24, 0);
  }}, {{ passive: false }});
  mapStage.addEventListener("pointerdown", ev => {{
    if (ev.button !== 0 || ev.target.closest(".map-legend,.map-cam,.tip")) return;
    st.didDrag = false;
    st.drag = {{ cx: ev.clientX, cy: ev.clientY, tx: st.cam.tx, ty: st.cam.ty }};
  }});
  window.addEventListener("pointermove", ev => {{
    if (!st.drag) return;
    const dx = ev.clientX - st.drag.cx, dy = ev.clientY - st.drag.cy;
    if (!st.didDrag && Math.hypot(dx, dy) < 4) return;
    st.didDrag = true; mapStage.classList.add("dragging");
    const r = svg.getBoundingClientRect(), s = Math.min(r.width / 1240, r.height / 640) || 1;
    if (st.animRaf) {{ cancelAnimationFrame(st.animRaf); st.animRaf = null; }}
    st.cam = clampCam(st.drag.tx + dx / s, st.drag.ty + dy / s, st.cam.sc);
    renderCameraFrame();
  }});
  window.addEventListener("pointerup", () => {{
    if (st.drag) {{ st.drag = null; mapStage.classList.remove("dragging"); setTimeout(() => {{ st.didDrag = false; }}, 30); }}
  }});

  document.getElementById("btnZIn").addEventListener("click", () => zoomAtSvg(620, 385, 1.5, 220));
  document.getElementById("btnZOut").addEventListener("click", () => zoomAtSvg(620, 385, 1 / 1.5, 220));
  document.getElementById("btnZReset").addEventListener("click", () => {{
    jumpInp.value = ""; jumpDd.classList.remove("open"); animateCamera(0, 0, 1.0, 340);
  }});

  // Quick-jump autocomplete against plotted cities & countries
  function updateJump() {{
    const q = jumpInp.value.trim().toLowerCase();
    const list = st.gran === "cities" ? P.cities : P.countries;
    if (!q) {{ jumpDd.classList.remove("open"); jumpDd.innerHTML = ""; return; }}
    const hits = list.filter(n => n.lbl.toLowerCase().includes(q) || n.ctry.toLowerCase().includes(q)).slice(0, 8);
    if (!hits.length) {{ jumpDd.classList.remove("open"); jumpDd.innerHTML = ""; return; }}
    jumpDd.innerHTML = "";
    hits.forEach(n => {{
      const b = document.createElement("button");
      b.type = "button";
      b.innerHTML = `<span>${{esc(n.lbl)}}</span><span style="color:${{TH.text3}};font-size:11px">${{st.gran === "cities" ? "City" : "Country"}}</span>`;
      b.addEventListener("click", ev => {{
        ev.stopPropagation();
        jumpInp.value = n.lbl; jumpDd.classList.remove("open");
        st.loc = {{ gran: st.gran, id: n.id, ci: st.gran === "cities" ? n.ci : n.id, ctry: n.ctry, label: n.lbl }};
        renderAll(true);
      }});
      jumpDd.appendChild(b);
    }});
    jumpDd.classList.add("open");
  }}
  jumpInp.addEventListener("input", updateJump);
  jumpInp.addEventListener("blur", () => setTimeout(() => jumpDd.classList.remove("open"), 180));

  function resetAll() {{
    st.year = null; st.attack = null; st.group = null; st.tier = null; st.loc = null;
    jumpInp.value = "";
    renderAll(true);
  }}
  document.getElementById("btnResetAll").addEventListener("click", resetAll);
  const ctryMetaByName = new Map(P.countries.map(c => [c.ctry, c]));
  document.querySelectorAll(".atlas-ctry").forEach(p => {{
    p.addEventListener("click", ev => {{
      if (st.didDrag) return;
      const gtd = p.getAttribute("data-gtd") || "";
      const cMeta = ctryMetaByName.get(gtd);
      if (!cMeta) return;
      ev.stopPropagation();
      const already = st.loc && st.loc.gran === "countries" && st.loc.ci === cMeta.id;
      st.loc = already ? null : {{ gran: "countries", id: cMeta.id, ci: cMeta.id, ctry: cMeta.ctry, label: cMeta.ctry }};
      renderAll(true);
    }});
  }});
  window.addEventListener("keydown", ev => {{
    if (document.activeElement === jumpInp) return;
    if (ev.key === "Escape") resetAll();
  }});

  new ResizeObserver(() => renderTimeline(lastByY)).observe(document.getElementById("timeWrap"));
  renderAll(Boolean(P.initial_camera));
  requestAnimationFrame(() => renderTimeline(lastByY));
}})();
</script>
</body>
</html>"""


def render_overview_flagship(
    ctx: Any,
    filter_caption: str = "",
    search_query: str = "",
    stretch_height: bool = True,
) -> None:
    """Streamlit wrapper rendering the Flagship Overview Executive Command inside p_overview_cmd."""
    import theme

    payload = cached_overview_payload(
        ctx.sel,
        search_query=search_query,
        filter_caption=filter_caption,
    )
    if payload.get("empty"):
        st.html(theme.empty_html(
            "No incidents match the current filters.",
            "Try clearing a filter or widening the year range.",
        ))
        return

    import crossfilter

    html_doc = crossfilter.instrument(render_overview_flagship_html(
        payload,
        mode=ctx.mode,
        stretch_height=stretch_height,
    ))
    st.iframe(
        html_doc,
        width="stretch",
        height="stretch" if stretch_height else "content",
        alt="Flagship Overview Executive Command",
    )
