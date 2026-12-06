"""Groups: 'PERPETRATOR INTELLIGENCE COMMAND CENTER' 4-zone Zero-Scroll cockpit.

Zero external CDNs: unifies four synchronized intelligence zones inside 100vh:
1. Top-Left  (52% x 54%): Perpetrator Threat Quadrant (Scale vs. Lethality / Suicide %)
2. Top-Right (48% x 54%): Top 6 Perpetrator Trajectories (2000-2017 synchronized spark areas)
3. Bot-Left  (42% x 46%): Intelligence Attribution & Claim Gap (5-Tier + Over Time / By Region)
4. Bot-Right (58% x 46%): Zero-Truncation Perpetrator Scorecard + Group Intelligence Dossier Modal
"""
from __future__ import annotations

import json
from typing import Any

import numpy as np
import pandas as pd
import streamlit as st

import core
import skin_ffff
import theme
from components.tactical_command_matrix import format_group_name, format_tactic_target

REGIME_META: dict[str, dict[str, str]] = {
    "apex": {"label": "Apex Mass-Lethality", "color": "#F43F5E", "light": "#E11D48"},
    "lethal": {"label": "Extreme-Lethality Cells", "color": "#2DD4BF", "light": "#0D9488"},
    "attrition": {"label": "High-Volume Attrition", "color": "#38BDF8", "light": "#0284C7"},
    "localized": {"label": "Localized / Emerging", "color": "#A78BFA", "light": "#7C3AED"},
}

REGION_SHORT: dict[str, str] = {
    "Middle East & North Africa": "MENA",
    "South Asia": "South Asia",
    "Sub-Saharan Africa": "Sub-Sah. Africa",
    "Southeast Asia": "SE Asia",
    "Eastern Europe": "East Europe",
    "Western Europe": "West Europe",
    "South America": "South America",
    "North America": "North America",
    "Central America & Caribbean": "Cent. America",
    "East Asia": "East Asia",
    "Central Asia": "Central Asia",
    "Australasia & Oceania": "Oceania",
}

ATTR_TIERS: tuple[tuple[str, str, str], ...] = (
    ("Claimed & Named", "#2DD4BF", "#0D9488"),
    ("Unclaimed (Attributed)", "#A78BFA", "#7C3AED"),
    ("Claimed (Unknown Group)", "#38BDF8", "#0284C7"),
    ("Unclaimed & Unidentified", "#F43F5E", "#E11D48"),
    ("Claim Unknown", "#64748B", "#475569"),
)

_THEMES: dict[str, dict[str, str]] = {
    "dark": {
        "bg": "#050C18",
        "card": "rgba(10, 22, 42, 0.92)",
        "cockpit": "rgba(10, 22, 42, 0.86)",
        "raised": "#0F213D",
        "raised2": "#162D50",
        "line": "rgba(56, 189, 248, 0.20)",
        "line2": "rgba(56, 189, 248, 0.36)",
        "text": "#F8FAFC",
        "text2": "#CBD5E1",
        "text3": "#94A3B8",
        "red": "#F43F5E",
        "red_tint": "rgba(244, 63, 94, 0.16)",
        "amber": "#38BDF8",
        "teal": "#2DD4BF",
        "indigo": "#A78BFA",
        "grid": "rgba(148, 163, 184, 0.14)",
        "tip_bg": "#0B1A30",
        "tip_border": "#38BDF8",
        "tip_shadow": "0 16px 38px rgba(2, 8, 20, 0.70)",
        "modal_bg": "rgba(5, 12, 24, 0.82)",
        "card_shadow": "0 8px 26px rgba(2, 8, 20, 0.42), inset 0 1px 0 rgba(56, 189, 248, 0.14)",
    },
    "light": {
        "bg": "#F4F5FB",
        "card": "#FFFFFF",
        "cockpit": "#FFFFFF",
        "raised": "#F1F5FA",
        "raised2": "#E2E8F0",
        "line": "rgba(15, 23, 42, 0.13)",
        "line2": "rgba(15, 23, 42, 0.24)",
        "text": "#0F172A",
        "text2": "#334155",
        "text3": "#64748B",
        "red": "#E11D48",
        "red_tint": "#FFE4E6",
        "amber": "#0284C7",
        "teal": "#0D9488",
        "indigo": "#7C3AED",
        "grid": "rgba(15, 23, 42, 0.10)",
        "tip_bg": "#0B1A30",
        "tip_border": "#38BDF8",
        "tip_shadow": "0 14px 34px rgba(15, 23, 42, 0.22)",
        "modal_bg": "rgba(15, 23, 42, 0.40)",
        "card_shadow": "0 2px 12px rgba(15, 23, 42, 0.06)",
    },
}
# Dark mode is re-skinned from the single MATTE token source (theme.py): zero neon, matte obsidian.
_THEMES["dark"] = theme.matte_overlay(_THEMES["dark"])
# Zero-yellow mandate: the "amber" accent role (Persistent badges, Peak labels, scrub readout, Suic %) is ice-cyan
_THEMES["dark"]["amber"] = "#38BDF8"


# ffff Batch 2 skin extras (dark only): inner glass for the trajectory multiples, obsidian-steel table header, cool footer strip.
_GROUPS_FFFF = """
.traj-card{background:rgba(7,16,32,0.55) !important;border:1px solid rgba(125,160,210,0.20) !important;border-radius:10px !important;
  box-shadow:inset 0 1px 0 rgba(255,255,255,0.05) !important}
.traj-card:hover,.traj-card.lit{border-color:rgba(56,189,248,0.62) !important;box-shadow:0 0 12px rgba(56,189,248,0.22), inset 0 1px 0 rgba(255,255,255,0.06) !important}
.tc-name{font-weight:500 !important;font-size:clamp(11.5px, 1vw, 14px) !important}
.tc-sub,.tc-stat{font-size:clamp(10.5px, .85vw, 12.5px) !important}
.tc-stat{font-weight:500 !important}
.quad-foot{background:rgba(4,9,19,0.45) !important;border-top-color:rgba(125,160,210,0.14) !important}
table.sc thead th{background:linear-gradient(180deg,#0E1F38,#0A1729) !important;color:#7DD3FC !important;font-weight:400 !important;letter-spacing:.06em !important;
  border-bottom:1px solid rgba(56,189,248,0.30) !important}
table.sc tbody td.grp{font-weight:500 !important;color:#FFFFFF !important}
table.sc tbody tr:hover{background:linear-gradient(90deg, rgba(56,189,248,0.14), rgba(56,189,248,0.02)) !important}
.leth-pill{font-weight:500 !important;border:1px solid color-mix(in srgb, currentColor 45%, transparent)}
.sc-sel,.mini-btn{background:linear-gradient(180deg, rgba(20,36,62,0.85), rgba(7,14,28,0.92)) !important;border-color:rgba(125,160,210,0.30) !important;color:#E2E8F0 !important}
#scCsv{background:linear-gradient(180deg,#1EA4EE,#0284C7) !important;color:#FFFFFF !important;border-color:rgba(125,211,252,0.50) !important}
.q-lbl{font-weight:500 !important}
.attr-bar{box-shadow:inset 0 1px 2px rgba(0,0,0,0.5)}
"""


def _short_attack(att: str) -> str:
    return format_tactic_target(att, "Other")[0]


def _short_target(tgt: str) -> str:
    return format_tactic_target("Bombing/Explosion", tgt)[1]


def _compute_status(annual_inc: list[int], peak_yr: int, last_data_yr: int) -> str:
    if len(annual_inc) <= 1:
        return "persistent"
    if peak_yr == last_data_yr:
        return "expanding"
    tail = annual_inc[-2:]
    prev = annual_inc[-4:-2] if len(annual_inc) >= 4 else annual_inc[:-2]
    r_avg = float(np.mean(tail)) if tail else 0.0
    p_avg = float(np.mean(prev)) if prev else 0.0
    if p_avg > 0 and r_avg > p_avg * 1.15:
        return "expanding"
    if (p_avg > 0 and r_avg < p_avg * 0.80) or (max(annual_inc) > 0 and annual_inc[-1] <= max(annual_inc) * 0.35):
        return "contracting"
    return "persistent"


def prepare_groups_command_payload(
    fdf: pd.DataFrame,
    years_range: tuple[int, int] | None = None,
) -> dict[str, Any]:
    """Compute vectorized Perpetrator Intelligence Command Center payload."""
    total = int(len(fdf))
    if total == 0:
        return {"empty": True, "total": 0}

    y0 = int(years_range[0]) if years_range else int(fdf["iyear"].min())
    y1 = int(years_range[1]) if years_range else int(fdf["iyear"].max())
    years = list(range(y0, y1 + 1))

    named_mask = fdf["group_named"].to_numpy()
    named_n = int(named_mask.sum())
    unattr_n = total - named_n

    # --- 1. Intelligence Attribution 5-tier breakdown & temporal series ---
    cl_raw = fdf["claimed"].to_numpy(dtype=np.float64)
    cl_yes = cl_raw == 1.0
    cl_no = cl_raw == 0.0
    cl_unk = ~(cl_yes | cl_no)

    tier_counts = [
        int((named_mask & cl_yes).sum()),
        int((named_mask & cl_no).sum()),
        int((~named_mask & cl_yes).sum()),
        int((~named_mask & cl_no).sum()),
        int(cl_unk.sum()),
    ]

    # Over time (using exact core.attribution_by_year rules; NaN -> None)
    attr_df = core.attribution_by_year(fdf, (y0, y1))
    attr_series: list[dict[str, Any]] = []
    for y in years:
        a_pct = attr_df.loc[y, "attributed_pct"] if y in attr_df.index else np.nan
        c_pct = attr_df.loc[y, "claimed_pct"] if y in attr_df.index else np.nan
        attr_series.append({
            "yr": int(y),
            "attr": round(float(a_pct), 1) if pd.notna(a_pct) and np.isfinite(a_pct) else None,
            "claim": round(float(c_pct), 1) if pd.notna(c_pct) and np.isfinite(c_pct) else None,
        })

    # Top 6 Regions stacked 5-tier breakdown
    reg_s = fdf["region_txt"].astype(str)
    top_regions = reg_s.value_counts().head(6).index.tolist()
    reg_df = pd.DataFrame({
        "reg": reg_s.to_numpy(),
        "named": named_mask.astype(np.int8),
        "t0": (named_mask & cl_yes).astype(np.int8),
        "t1": (named_mask & cl_no).astype(np.int8),
        "t2": (~named_mask & cl_yes).astype(np.int8),
        "t3": (~named_mask & cl_no).astype(np.int8),
        "t4": cl_unk.astype(np.int8),
    })
    rg = reg_df.loc[reg_df["reg"].isin(top_regions)].groupby("reg", sort=False).sum()
    region_bars: list[dict[str, Any]] = []
    for r_name in top_regions:
        if r_name not in rg.index:
            continue
        row = rg.loc[r_name]
        tot_r = int(row["t0"] + row["t1"] + row["t2"] + row["t3"] + row["t4"])
        if tot_r <= 0:
            continue
        counts_r = [int(row[f"t{i}"]) for i in range(5)]
        pcts_r = [round(100.0 * c / tot_r, 1) for c in counts_r]
        named_pct_r = round(100.0 * int(row["named"]) / tot_r, 1)
        region_bars.append({
            "name": r_name,
            "short": REGION_SHORT.get(r_name, r_name[:14]),
            "total": tot_r,
            "named_pct": named_pct_r,
            "counts": counts_r,
            "pcts": pcts_r,
        })

    # --- 2. Named Perpetrator Scorecard & Quadrant ---
    named_df = fdf.loc[named_mask]
    distinct_groups = int(named_df["gname"].nunique()) if not named_df.empty else 0

    if named_df.empty:
        return {
            "empty": False,
            "no_named": True,
            "total": total,
            "named_n": 0,
            "unattr_n": unattr_n,
            "named_pct": 0.0,
            "unattr_pct": 100.0,
            "distinct_groups": 0,
            "years": years,
            "groups": [],
            "quadrant": [],
            "medians": {"inc": 1, "leth": 0.0, "suic": 0.0},
            "trajectories": [],
            "attribution": {
                "tiers": [
                    {"label": lab, "cDark": cd, "cLight": cl, "n": cnt, "pct": round(100.0 * cnt / total, 1)}
                    for (lab, cd, cl), cnt in zip(ATTR_TIERS, tier_counts, strict=False)
                ],
                "over_time": attr_series,
                "regions": region_bars,
            },
        }

    # Aggregate every named group cleanly in vector pass
    g_raw = named_df["gname"].astype(str)
    kv = named_df["nkill_v"].to_numpy(dtype=np.float64)
    wv = named_df["nwound_v"].to_numpy(dtype=np.float64)
    k_ok = np.isfinite(kv)
    w_ok = np.isfinite(wv)
    suic = named_df["suicide"].to_numpy() == 1
    succ_raw = named_df["success"].to_numpy(dtype=np.float64)
    succ_known = (succ_raw == 0.0) | (succ_raw == 1.0)
    cl_n_raw = named_df["claimed"].to_numpy(dtype=np.float64)
    cl_n_known = (cl_n_raw == 0.0) | (cl_n_raw == 1.0)

    slim = pd.DataFrame({
        "g": g_raw.to_numpy(),
        "yr": named_df["iyear"].to_numpy(dtype=np.int32),
        "k": np.where(k_ok, kv, 0.0),
        "k_ok": k_ok.astype(np.int32),
        "w": np.where(w_ok, wv, 0.0),
        "w_ok": w_ok.astype(np.int32),
        "suic": suic.astype(np.int32),
        "succ_y": ((succ_raw == 1.0) & succ_known).astype(np.int32),
        "succ_n": succ_known.astype(np.int32),
        "cl_y": ((cl_n_raw == 1.0) & cl_n_known).astype(np.int32),
        "cl_n": cl_n_known.astype(np.int32),
        "ctry": named_df["country_txt"].astype(str).to_numpy(),
        "att": named_df["attacktype1_txt"].astype(str).to_numpy(),
        "tgt": named_df["targtype1_txt"].astype(str).to_numpy(),
    })

    agg = slim.groupby("g", sort=False).agg(
        inc=("k", "size"),
        kills=("k", "sum"),
        k_ok=("k_ok", "sum"),
        wounds=("w", "sum"),
        w_ok=("w_ok", "sum"),
        suic=("suic", "sum"),
        succ_y=("succ_y", "sum"),
        succ_n=("succ_n", "sum"),
        cl_y=("cl_y", "sum"),
        cl_n=("cl_n", "sum"),
        first_yr=("yr", "min"),
        last_yr=("yr", "max"),
    )
    agg["leth"] = np.where(agg["k_ok"] > 0, agg["kills"] / np.maximum(agg["k_ok"], 1), 0.0)
    agg["suic_pct"] = 100.0 * agg["suic"] / np.maximum(agg["inc"], 1)

    # Quadrant union: Top 24 by incidents U Top 10 by kills, topped up to 30 by incidents
    by_inc = agg.sort_values(["inc", "kills"], ascending=[False, False])
    by_kills = agg.sort_values(["kills", "inc"], ascending=[False, False])
    by_leth = agg.loc[agg["inc"] >= 5].sort_values(["leth", "kills"], ascending=[False, False])

    quad_names: list[str] = []
    for name in list(by_inc.head(24).index) + list(by_kills.head(10).index) + list(by_inc.head(35).index):
        if name not in quad_names:
            quad_names.append(name)
        if len(quad_names) >= 30:
            break

    # Scorecard/Dossier union up to 60 groups
    score_names: list[str] = []
    for name in list(quad_names) + list(by_inc.head(45).index) + list(by_kills.head(25).index) + list(by_leth.head(15).index):
        if name not in score_names:
            score_names.append(name)
        if len(score_names) >= 60:
            break

    # Cross-tabulate only the selected <= 60 groups for instant annual tracks & dossiers
    sub = slim.loc[slim["g"].isin(score_names)]
    gy_inc = pd.crosstab(sub["g"], sub["yr"]).reindex(index=score_names, columns=years, fill_value=0)
    gy_kills = sub.groupby(["g", "yr"], observed=True)["k"].sum().unstack(fill_value=0.0).reindex(index=score_names, columns=years, fill_value=0.0)

    def _top3_map(col: str) -> dict[str, list[list[Any]]]:
        vc = sub.groupby(["g", col], observed=True).size().sort_values(ascending=False)
        out: dict[str, list[list[Any]]] = {}
        for (gn, val), cnt in vc.items():
            lst = out.setdefault(str(gn), [])
            if len(lst) < 3:
                lst.append([str(val), int(cnt)])
        return out

    top_ctry_map = _top3_map("ctry")
    top_att_map = _top3_map("att")
    top_tgt_map = _top3_map("tgt")

    # Quadrant medians
    q_slice = agg.loc[quad_names]
    med_inc = float(q_slice["inc"].median()) if not q_slice.empty else 1.0
    med_leth = float(q_slice["leth"].median()) if not q_slice.empty else 0.0
    med_suic = float(q_slice["suic_pct"].median()) if not q_slice.empty else 0.0

    groups_out: list[dict[str, Any]] = []
    for idx, gn in enumerate(score_names):
        r = agg.loc[gn]
        inc = int(r["inc"])
        k_known = int(r["k_ok"])
        w_known = int(r["w_ok"])
        kills = int(round(float(r["kills"]))) if k_known > 0 else None
        wounds = int(round(float(r["wounds"]))) if w_known > 0 else None
        leth = round(float(r["leth"]), 2) if k_known > 0 else 0.0
        suic_p = round(float(r["suic_pct"]), 1)
        cl_p = round(100.0 * float(r["cl_y"]) / float(r["cl_n"]), 1) if int(r["cl_n"]) > 0 else None
        succ_p = round(100.0 * float(r["succ_y"]) / float(r["succ_n"]), 1) if int(r["succ_n"]) > 0 else None
        fy, ly = int(r["first_yr"]), int(r["last_yr"])
        span = f"{fy}" if fy == ly else f"{fy % 100:02d}\u2013{ly % 100:02d}"

        ann_i = [int(v) for v in gy_inc.loc[gn].tolist()]
        ann_k = [int(round(float(v))) for v in gy_kills.loc[gn].tolist()]
        pk_i = int(np.argmax(ann_i)) if ann_i else 0
        peak_yr = int(years[pk_i]) if years else ly
        peak_val = int(ann_i[pk_i]) if ann_i else inc

        raw_atts = top_att_map.get(gn, [])
        raw_tgts = top_tgt_map.get(gn, [])
        prim_att = _short_attack(raw_atts[0][0]) if raw_atts else "Unknown"

        hi_scale = inc >= med_inc
        hi_leth = leth >= med_leth
        if hi_scale and hi_leth:
            regime = "apex"
        elif (not hi_scale) and hi_leth:
            regime = "lethal"
        elif hi_scale and (not hi_leth):
            regime = "attrition"
        else:
            regime = "localized"

        groups_out.append({
            "id": idx,
            "name": gn,
            "display": format_group_name(gn, max_len=15),
            "incidents": inc,
            "kills": kills,
            "wounds": wounds,
            "lethality": leth,
            "suicide_pct": suic_p,
            "claimed_pct": cl_p,
            "success_pct": succ_p,
            "first": fy,
            "last": ly,
            "span": span,
            "peak_yr": peak_yr,
            "peak_val": peak_val,
            "primary_tactic": prim_att,
            "regime": regime,
            "in_quadrant": gn in quad_names,
            "annual_inc": ann_i,
            "annual_kills": ann_k,
            "top_countries": top_ctry_map.get(gn, []),
            "top_attacks": [[_short_attack(a), n] for a, n in raw_atts],
            "top_targets": [[_short_target(t), n] for t, n in raw_tgts],
        })

    # Top 6 Trajectory cards ordered by incident count
    top6_names = list(by_inc.head(6).index)
    g_by_name = {g["name"]: g for g in groups_out}
    trajectories_out: list[dict[str, Any]] = []
    for gn in top6_names:
        g = g_by_name[gn]
        trajectories_out.append({
            "id": g["id"],
            "name": g["name"],
            "display": g["display"],
            "incidents": g["incidents"],
            "kills": g["kills"],
            "peak_yr": g["peak_yr"],
            "peak_val": g["peak_val"],
            "regime": g["regime"],
            "status": _compute_status(g["annual_inc"], g["peak_yr"], y1),
            "annual_inc": g["annual_inc"],
            "annual_kills": g["annual_kills"],
        })

    return {
        "empty": False,
        "no_named": False,
        "total": total,
        "named_n": named_n,
        "unattr_n": unattr_n,
        "named_pct": round(100.0 * named_n / total, 1),
        "unattr_pct": round(100.0 * unattr_n / total, 1),
        "distinct_groups": distinct_groups,
        "years": years,
        "groups": groups_out,
        "quadrant_ids": [g["id"] for g in groups_out if g["in_quadrant"]],
        "medians": {"inc": round(med_inc, 1), "leth": round(med_leth, 2), "suic": round(med_suic, 1)},
        "trajectories": trajectories_out,
        "attribution": {
            "tiers": [
                {"label": lab, "cDark": cd, "cLight": cl, "n": cnt, "pct": round(100.0 * cnt / total, 1)}
                for (lab, cd, cl), cnt in zip(ATTR_TIERS, tier_counts, strict=False)
            ],
            "over_time": attr_series,
            "regions": region_bars,
        },
    }


@st.cache_data(show_spinner=False, max_entries=64)
def cached_groups_command_payload(sel: core.Selection) -> dict[str, Any]:
    """Cached wrapper keyed by global Selection."""
    import ui

    return prepare_groups_command_payload(ui.selected(sel), years_range=sel.years)


def render_groups_command_html(payload: dict[str, Any], mode: str = "dark") -> str:
    """Serialize Perpetrator Intelligence Command Center payload into zero-CDN HTML5 + SVG + JS."""
    th = _THEMES.get(mode, _THEMES["dark"])
    safe_data = json.dumps(payload, separators=(",", ":"), allow_nan=False).replace("</", "<\\/")
    safe_regimes = json.dumps(REGIME_META, separators=(",", ":"))
    is_light = "true" if mode == "light" else "false"
    ic = {k: theme.micro_icon(k, tone="steel") for k in ("quadrant", "spark", "shield", "scorecard")}
    ffff_css = skin_ffff.batch2_css(".zone", ".zhdr,.quad-foot", ".ztitle", ".zsub", _GROUPS_FFFF) if mode == "dark" else ""

    return f"""<!DOCTYPE html>
<html lang="en" data-theme="{mode}">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width,initial-scale=1"/>
<style>
*,*::before,*::after{{box-sizing:border-box;margin:0;padding:0}}
:root{{
  --font:'Instrument Sans','Segoe UI Variable','Segoe UI',system-ui,-apple-system,sans-serif;
  --mono:'JetBrains Mono','Cascadia Code','Consolas',monospace;
  --bg:{th["bg"]};--card:{th["card"]};--cockpit:{th["cockpit"]};--raised:{th["raised"]};--raised2:{th["raised2"]};
  --line:{th["line"]};--line2:{th["line2"]};--text:{th["text"]};--text2:{th["text2"]};--text3:{th["text3"]};
  --red:{th["red"]};--red-tint:{th["red_tint"]};--amber:{th["amber"]};--teal:{th["teal"]};--indigo:{th["indigo"]};
  --grid:{th["grid"]};--tip-bg:{th["tip_bg"]};--tip-border:{th["tip_border"]};--tip-shadow:{th["tip_shadow"]};
  --modal-bg:{th["modal_bg"]};--shadow:{th["card_shadow"]};--gap:8px;
}}
html,body{{height:100%;width:100%;overflow:hidden;background:transparent;color:var(--text);font-family:var(--font);-webkit-font-smoothing:antialiased}}

/* 4-Zone Zero-Scroll Grid Architecture */
.cockpit{{
  height:100%;width:100%;
  display:grid;
  grid-template-rows:minmax(0,54fr) minmax(0,46fr);
  gap:var(--gap);
  overflow:hidden;
  position:relative;
}}
.row-top{{display:grid;grid-template-columns:minmax(0,52fr) minmax(0,48fr);gap:var(--gap);min-height:0;overflow:hidden}}
.row-bot{{display:grid;grid-template-columns:minmax(0,42fr) minmax(0,58fr);gap:var(--gap);min-height:0;overflow:hidden}}
.zone{{
  background:var(--cockpit);border:1px solid var(--line);border-radius:10px;
  display:flex;flex-direction:column;min-height:0;min-width:0;overflow:hidden;
  box-shadow:var(--shadow);position:relative;
  transition:border-color .18s ease;
}}
.zone:hover{{border-color:rgba(56, 189, 248,.42)}}

/* Card Headers & Pills */
.zhdr{{
  flex:0 0 auto;display:flex;align-items:center;justify-content:space-between;gap:6px;
  padding:6px 11px 5px;border-bottom:1px solid var(--line);background:var(--card);
}}
.ztitle-wrap{{display:flex;align-items:baseline;gap:7px;min-width:0;overflow:hidden}}
.ztitle{{font-size:13.5px;font-weight:800;letter-spacing:.02em;white-space:nowrap;color:var(--text);display:inline-flex;align-items:center;gap:7px}}
.ztitle::before{{content:"";display:inline-block;width:3px;height:13px;border-radius:2px;background:var(--amber);flex:none}}
.zsub{{font-size:11px;color:var(--text3);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;font-variant-numeric:tabular-nums}}
.zctrls{{display:flex;align-items:center;gap:5px;flex:0 0 auto}}
.seg{{display:inline-flex;background:var(--raised);border:1px solid var(--line);border-radius:7px;padding:2px;gap:2px}}
.seg button{{
  border:0;background:transparent;color:var(--text2);font-family:var(--font);
  font-size:11px;font-weight:650;padding:2px 7px;border-radius:5px;cursor:pointer;white-space:nowrap;
}}
.seg button:hover{{color:var(--text)}}
.seg button.on{{background:linear-gradient(180deg,#1EA4EE,#0284C7);color:#FFFFFF;box-shadow:inset 0 0 0 1px rgba(125,211,252,0.50)}}
html[data-theme="light"] .seg button.on{{background:linear-gradient(180deg,#0EA5E9,#0284C7);color:#FFFFFF}}
.xchip{{
  display:none;align-items:center;gap:5px;padding:2px 8px;border-radius:99px;
  background:var(--red-tint);border:1px solid rgba(239,59,79,.42);color:var(--red);
  font-size:11px;font-weight:750;cursor:pointer;white-space:nowrap;
}}
.xchip.show{{display:inline-flex}}
.mini-btn{{
  height:23px;min-width:23px;padding:0 6px;border-radius:6px;border:1px solid var(--line);
  background:var(--raised);color:var(--text2);font-family:var(--font);font-size:11px;font-weight:750;
  cursor:pointer;display:inline-flex;align-items:center;justify-content:center;
}}
.mini-btn:hover:not(:disabled){{color:var(--text);border-color:var(--line2)}}
.mini-btn:disabled{{opacity:.36;cursor:default}}
.dos-trigger{{border-color:rgba(148, 163, 184, 0.28);color:#38BDF8}}

/* Zone 1: Quadrant */
.quad-body{{flex:1;min-height:0;position:relative;overflow:hidden}}
#quadSvg{{display:block;width:100%;height:100%}}
.q-bub{{cursor:pointer;transition:opacity .15s,stroke-width .15s}}
.q-lbl{{pointer-events:none;font-weight:750}}
.quad-foot{{
  flex:0 0 23px;display:flex;align-items:center;justify-content:space-between;gap:8px;
  padding:0 11px;border-top:1px solid var(--line);background:var(--card);font-size:11px;color:var(--text3);
}}
.q-leg{{display:flex;align-items:center;gap:9px;flex-wrap:nowrap;white-space:nowrap}}
.q-leg-item{{display:inline-flex;align-items:center;gap:4px}}
.q-dot{{width:8px;height:8px;border-radius:50%;display:inline-block}}

/* Zone 2: 3x2 Synchronized Trajectories Small Multiples */
.traj-grid{{
  flex:1;min-height:0;padding:6px;display:grid;
  grid-template-columns:repeat(3,minmax(0,1fr));
  grid-template-rows:repeat(2,minmax(0,1fr));
  gap:6px;overflow:hidden;
}}
.traj-card{{
  background:var(--card);border:1px solid var(--line);border-radius:10px;
  padding:5px 8px 4px;display:flex;flex-direction:column;min-height:0;min-width:0;
  cursor:pointer;transition:border-color .14s,opacity .15s,background .14s;
}}
.traj-card:hover,.traj-card.lit{{border-color:var(--amber)}}
.traj-card.dim{{opacity:.28}}
.tc-top{{display:flex;align-items:center;justify-content:space-between;gap:4px}}
.tc-name{{font-size:12px;font-weight:800;color:var(--text);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}
.tc-stat{{font-size:11px;font-weight:750;padding:1px 6px;border-radius:99px;white-space:nowrap}}
.tc-stat.expanding{{background:var(--red-tint);color:var(--red)}}
.tc-stat.contracting{{background:rgba(34,195,166,.16);color:var(--teal)}}
.tc-stat.persistent{{background:rgba(56,189,248,.16);color:var(--amber)}}
.tc-sub{{display:flex;align-items:center;justify-content:space-between;font-size:11px;color:var(--text3);margin-top:2px;font-variant-numeric:tabular-nums;white-space:nowrap}}
.tc-scrub{{color:var(--amber);font-weight:750}}
.tc-svg-wrap{{flex:1;min-height:0;margin-top:2px}}
.tc-svg-wrap svg{{display:block;width:100%;height:100%}}

/* Zone 3: Attribution & Claim Gap */
.attr-strip{{flex:0 0 auto;padding:6px 11px 4px;border-bottom:1px dashed var(--line);display:flex;flex-direction:column;gap:4px}}
.attr-bar-hdr{{display:flex;align-items:center;justify-content:space-between;font-size:11px;color:var(--text2);font-weight:650}}
.attr-bar-hdr b{{color:var(--text)}}
.attr-bar{{height:9px;border-radius:5px;overflow:hidden;display:flex;background:var(--raised)}}
.attr-seg{{height:100%;cursor:pointer;transition:opacity .12s}}
.attr-seg:hover{{opacity:.85}}
.attr-body{{flex:1;min-height:0;padding:4px 8px 4px;position:relative;overflow:hidden}}
#attrSvg{{display:block;width:100%;height:100%}}

/* Zone 4: Zero-Truncation Perpetrator Scorecard */
.sc-ctrl{{display:flex;align-items:center;gap:4px;flex:0 0 auto}}
.sc-sel{{
  height:23px;border-radius:6px;border:1px solid var(--line);background:var(--raised);
  color:var(--text);font-family:var(--font);font-size:11px;font-weight:650;padding:0 5px;outline:none;cursor:pointer;
}}
.pg-txt{{font-size:11px;color:var(--text3);font-variant-numeric:tabular-nums;min-width:34px;text-align:center;white-space:nowrap}}
.sc-wrap{{flex:1;min-height:0;overflow-y:auto;overflow-x:hidden}}
.sc-wrap::-webkit-scrollbar{{width:5px}}
.sc-wrap::-webkit-scrollbar-thumb{{background:var(--line2);border-radius:3px}}
table.sc{{width:100%;border-collapse:collapse;table-layout:fixed;font-size:11px}}
table.sc thead th{{
  position:sticky;top:0;z-index:2;background:var(--raised);color:var(--text3);
  font-size:11px;font-weight:800;letter-spacing:.02em;text-transform:uppercase;
  text-align:left;padding:4px 4px;border-bottom:1px solid var(--line);white-space:nowrap;
}}
table.sc thead th.num,table.sc tbody td.num{{text-align:right;font-variant-numeric:tabular-nums}}
table.sc tbody tr{{border-bottom:1px solid var(--line);cursor:pointer;transition:background .1s,opacity .14s}}
table.sc tbody tr:hover{{background:var(--raised)}}
table.sc tbody tr.pin-row{{background:var(--red-tint)}}
table.sc tbody tr.dim-row{{opacity:.32}}
table.sc tbody td{{padding:4px 4px;white-space:nowrap;overflow:hidden;text-overflow:clip;color:var(--text2);line-height:1.15}}
table.sc tbody td.grp{{color:var(--text);font-weight:750}}
table.sc tbody td.inc-cell{{position:relative;color:var(--text);font-weight:700}}
.inc-bar{{display:block;height:2px;border-radius:1px;background:var(--indigo);margin-top:2px;margin-left:auto;opacity:.85}}
.leth-pill{{display:inline-block;padding:1px 5px;border-radius:4px;font-size:11px;font-weight:800;font-variant-numeric:tabular-nums}}
table.sc tbody td.kill{{color:var(--red);font-weight:750}}
table.sc tbody td.suic{{color:var(--amber);font-weight:700}}
table.sc tbody td.span{{font-family:var(--mono);font-size:11px;color:var(--text3);letter-spacing:-.03em}}
table.sc tbody td.tac{{font-size:11px;color:var(--text2);font-weight:650}}

/* Tooltip */
.tooltip{{
  position:fixed;z-index:80;pointer-events:none;display:none;min-width:215px;max-width:300px;
  background:var(--tip-bg);border:1px solid var(--tip-border);border-radius:10px;padding:9px 12px;
  box-shadow:var(--tip-shadow);font-variant-numeric:tabular-nums;
}}
.tip-head{{font-size:13px;font-weight:800;color:var(--text);margin-bottom:5px;padding-bottom:4px;border-bottom:1px solid var(--line);display:flex;align-items:center;gap:6px}}
.tip-dot{{width:8px;height:8px;border-radius:50%;flex:0 0 8px}}
.tip-grid{{display:grid;grid-template-columns:1fr auto;gap:3px 12px;font-size:12px}}
.tip-k{{color:var(--text3)}}
.tip-v{{color:var(--text);font-weight:750;text-align:right;font-variant-numeric:tabular-nums}}
.tip-hint{{margin-top:5px;padding-top:4px;border-top:1px dashed var(--line);font-size:11px;color:var(--text3)}}

/* Inline Group Intelligence Dossier Modal */
.dossier-bg{{
  position:absolute;inset:0;z-index:60;background:var(--modal-bg);
  display:none;align-items:center;justify-content:center;padding:14px;
}}
.dossier-bg.open{{display:flex}}
.dossier{{width:min(650px,96%);background:var(--card);border:1px solid var(--line2);border-radius:10px;box-shadow:var(--tip-shadow);overflow:hidden}}
.dos-hdr{{display:flex;align-items:center;justify-content:space-between;padding:11px 16px;background:var(--raised);border-bottom:1px solid var(--line)}}
.dos-tag{{font-family:var(--mono);font-size:11px;font-weight:750;letter-spacing:.05em;text-transform:uppercase}}
.dos-title{{font-size:15px;font-weight:800;color:var(--text);margin-top:2px}}
.dos-close{{width:26px;height:26px;border-radius:7px;border:1px solid var(--line);background:transparent;color:var(--text2);cursor:pointer;font-size:16px;display:grid;place-items:center}}
.dos-close:hover{{background:var(--raised2);color:var(--text)}}
.dos-body{{padding:13px 16px;display:flex;flex-direction:column;gap:11px}}
.dos-kpis{{display:grid;grid-template-columns:repeat(6,1fr);gap:7px}}
.dos-kpi{{background:var(--raised);border:1px solid var(--line);border-radius:8px;padding:6px 8px}}
.dos-kpi-l{{font-size:11px;color:var(--text3);text-transform:uppercase;letter-spacing:.03em;font-weight:750}}
.dos-kpi-v{{font-size:14.5px;font-weight:800;margin-top:2px;font-variant-numeric:tabular-nums}}
.dos-cols{{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}}
.dos-col{{background:var(--raised);border:1px solid var(--line);border-radius:9px;padding:8px 10px}}
.dos-col h4{{font-size:11px;text-transform:uppercase;letter-spacing:.04em;color:var(--text3);margin-bottom:5px}}
.dos-li{{display:flex;justify-content:space-between;gap:6px;font-size:11px;padding:2px 0;color:var(--text2)}}
.dos-li b{{color:var(--text);font-variant-numeric:tabular-nums}}
.dos-spark{{background:var(--raised);border:1px solid var(--line);border-radius:9px;padding:7px 10px}}
.dos-spark-hdr{{display:flex;justify-content:space-between;font-size:11px;color:var(--text3);margin-bottom:4px}}
.dos-spark-hdr b{{color:var(--text2)}}

.empty-state{{height:100%;width:100%;display:grid;place-items:center;background:var(--cockpit);border:1px solid var(--line);border-radius:10px;text-align:center;color:var(--text2);padding:24px}}

@media (max-width:1180px){{
  table.sc{{font-size:11px}}
  table.sc thead th,table.sc tbody td{{padding:3.5px 3.5px}}
  .tc-name{{font-size:11.5px}}
  .tc-sub{{font-size:11px}}
}}
{ffff_css}
</style>
</head>
<body>
<div id="groupsCockpit" style="height:100%;width:100%"></div>
<div class="tooltip" id="tip"></div>

<script>
(() => {{
  const D = {safe_data};
  const REGIMES = {safe_regimes};
  const IS_LIGHT = {is_light};
  const NS = "http://www.w3.org/2000/svg";
  const mount = document.getElementById("groupsCockpit");

  if (D.empty) {{
    mount.innerHTML = `<div class="empty-state"><div><h3>No matching incidents</h3><p>Widen your filters via the top bar to explore Perpetrator Intelligence.</p></div></div>`;
    return;
  }}

  const fmtInt = v => v == null ? "\u2013" : Math.round(v).toLocaleString("en-US");
  const fmtK = v => {{
    if (v == null || v === 0) return "0";
    if (v >= 10000) return (v / 1000).toFixed(1) + "k";
    if (v >= 1000) return (v / 1000).toFixed(1) + "k";
    return String(Math.round(v));
  }};
  const esc = s => String(s ?? "").replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;");
  const regColor = reg => {{
    const m = REGIMES[reg] || REGIMES.localized;
    return IS_LIGHT ? m.light : m.color;
  }};

  mount.innerHTML = `
    <section class="cockpit">
      <div class="row-top">
        <!-- ZONE 1: Threat Quadrant -->
        <div class="zone" id="zQuad">
          <div class="zhdr">
            <div class="ztitle-wrap">
              <span class="ztitle">{ic["quadrant"]}Perpetrator Threat Quadrant</span>
              <span class="zsub" id="quadSub">Top ${{D.quadrant_ids ? D.quadrant_ids.length : 0}} · Log Scale vs. Intensity</span>
            </div>
            <div class="zctrls">
              <span class="xchip" id="pinChip" title="Clear pinned group (Esc)"><span id="pinChipTxt"></span> &times;</span>
              <button class="mini-btn dos-trigger" id="btnOpenDos" style="display:none">Dossier</button>
              <div class="seg" id="quadYSeg">
                <button class="on" data-y="leth">Kill / Inc</button>
                <button data-y="suic">Suicide %</button>
              </div>
            </div>
          </div>
          <div class="quad-body" id="quadWrap">
            <svg id="quadSvg" xmlns="http://www.w3.org/2000/svg"></svg>
          </div>
          <div class="quad-foot">
            <div class="q-leg">
              <span class="q-leg-item"><span class="q-dot" style="background:${{regColor('apex')}}"></span>Apex</span>
              <span class="q-leg-item"><span class="q-dot" style="background:${{regColor('lethal')}}"></span>Lethal Cell</span>
              <span class="q-leg-item"><span class="q-dot" style="background:${{regColor('attrition')}}"></span>Attrition</span>
              <span class="q-leg-item"><span class="q-dot" style="background:${{regColor('localized')}}"></span>Localized</span>
            </div>
            <span>Size = Total Killed · Click bubble to cross-filter</span>
          </div>
        </div>

        <!-- ZONE 2: Top 6 Synchronized Trajectories -->
        <div class="zone" id="zTraj">
          <div class="zhdr">
            <div class="ztitle-wrap">
              <span class="ztitle">{ic["spark"]}Top 6 Perpetrator Trajectories</span>
              <span class="zsub">${{D.years[0]}}\u2013${{D.years[D.years.length - 1]}} · Sync Hover</span>
            </div>
            <div class="zctrls">
              <span class="zsub" id="trajYearReadout" style="color:var(--amber);font-weight:750">Hover to scrub year</span>
            </div>
          </div>
          <div class="traj-grid" id="trajGrid"></div>
        </div>
      </div>

      <div class="row-bot">
        <!-- ZONE 3: Intelligence Attribution & Claim Gap -->
        <div class="zone" id="zAttr">
          <div class="zhdr">
            <div class="ztitle-wrap">
              <span class="ztitle">{ic["shield"]}Intelligence Attribution &amp; Claim Gap</span>
            </div>
            <div class="zctrls">
              <div class="seg" id="attrSeg">
                <button class="on" data-view="time">Over Time</button>
                <button data-view="region">By Region</button>
              </div>
            </div>
          </div>
          <div class="attr-strip">
            <div class="attr-bar-hdr">
              <span><b>${{D.named_pct}}% Named</b> (${{fmtInt(D.named_n)}}) · <b>${{D.unattr_pct}}% Unattributed</b> (${{fmtInt(D.unattr_n)}})</span>
              <span>5-Tier Attribution</span>
            </div>
            <div class="attr-bar" id="attrBar"></div>
          </div>
          <div class="attr-body" id="attrWrap">
            <svg id="attrSvg" xmlns="http://www.w3.org/2000/svg"></svg>
          </div>
        </div>

        <!-- ZONE 4: Zero-Truncation Perpetrator Intelligence Scorecard -->
        <div class="zone" id="zScore">
          <div class="zhdr">
            <div class="ztitle-wrap">
              <span class="ztitle">{ic["scorecard"]}Perpetrator Intelligence Scorecard</span>
              <span class="zsub">${{fmtInt(D.distinct_groups)}} named</span>
            </div>
            <div class="sc-ctrl">
              <select class="sc-sel" id="scSort" aria-label="Sort perpetrator scorecard">
                <option value="kills">Most Killed</option>
                <option value="incidents">Most Incidents</option>
                <option value="lethality">Deadliest / Inc</option>
                <option value="suicide">Highest Suicide %</option>
              </select>
              <button class="mini-btn" id="scPrev">&lsaquo;</button>
              <span class="pg-txt" id="scPg">1 / 1</span>
              <button class="mini-btn" id="scNext">&rsaquo;</button>
              <button class="mini-btn" id="scCsv" title="Export scorecard CSV">CSV</button>
            </div>
          </div>
          <div class="sc-wrap" id="scWrap">
            <table class="sc">
              <thead>
                <tr>
                  <th style="width:20.0%">Group</th>
                  <th class="num" style="width:12.5%">Incidents</th>
                  <th class="num" style="width:11.0%">Killed</th>
                  <th class="num" style="width:11.0%">Kill/Inc</th>
                  <th class="num" style="width:9.5%">Suic %</th>
                  <th style="width:11.5%">Span</th>
                  <th class="num" style="width:7.5%">Peak</th>
                  <th style="width:17.0%">Top Tactic</th>
                </tr>
              </thead>
              <tbody id="scBody"></tbody>
            </table>
          </div>
        </div>
      </div>

      <!-- Group Intelligence Dossier Modal -->
      <div class="dossier-bg" id="dosBg">
        <div class="dossier" role="dialog" aria-modal="true" aria-labelledby="dosTitle">
          <div class="dos-hdr">
            <div>
              <div class="dos-tag" id="dosRegime">PERPETRATOR DOSSIER</div>
              <div class="dos-title" id="dosTitle">Group</div>
            </div>
            <button class="dos-close" id="dosClose" title="Close (Esc)">&times;</button>
          </div>
          <div class="dos-body" id="dosBody"></div>
        </div>
      </div>
    </section>
  `;

  if (D.no_named) {{
    document.getElementById("quadWrap").innerHTML = `<div class="empty-state" style="border:0"><div><h3>No named perpetrator groups</h3><p>All ${{fmtInt(D.total)}} incidents in this filter slice are unattributed (Unknown).</p></div></div>`;
    document.getElementById("trajGrid").innerHTML = `<div style="grid-column:1/-1;display:grid;place-items:center;color:var(--text3);font-size:12px">No named group trajectories available.</div>`;
    document.getElementById("scBody").innerHTML = `<tr><td colspan="8" style="text-align:center;padding:24px;color:var(--text3)">No named perpetrator groups in this filter selection.</td></tr>`;
    renderAttrStrip();
    renderAttribution();
    return;
  }}

  const state = {{
    quadY: "leth",
    attrView: "time",
    sort: "kills",
    page: 1,
    pageSize: 8,
    hoverId: null,
    pinnedId: null,
    scrubIdx: null,
  }};

  const gMap = new Map(D.groups.map(g => [g.id, g]));
  function el(tag, attrs = {{}}, parent = null) {{
    const n = document.createElementNS(NS, tag);
    for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, String(v));
    if (parent) parent.appendChild(n);
    return n;
  }}

  const tipEl = document.getElementById("tip");
  function showTip(ev, title, color, rows, hint = "") {{
    tipEl.innerHTML = `
      <div class="tip-head"><span class="tip-dot" style="background:${{color}}"></span><span>${{esc(title)}}</span></div>
      <div class="tip-grid">${{rows.map(([k, v]) => `<div class="tip-k">${{esc(k)}}</div><div class="tip-v">${{esc(v)}}</div>`).join("")}}</div>
      ${{hint ? `<div class="tip-hint">${{esc(hint)}}</div>` : ""}}
    `;
    tipEl.style.display = "block";
    moveTip(ev);
  }}
  function moveTip(ev) {{
    const pad = 12, tw = tipEl.offsetWidth || 225, th = tipEl.offsetHeight || 135;
    let x = ev.clientX + pad, y = ev.clientY + pad;
    if (x + tw > window.innerWidth - 8) x = ev.clientX - tw - pad;
    if (y + th > window.innerHeight - 8) y = ev.clientY - th - pad;
    tipEl.style.left = Math.max(6, x) + "px";
    tipEl.style.top = Math.max(6, y) + "px";
  }}
  function hideTip() {{ tipEl.style.display = "none"; }}

  // --- ZONE 1: Quadrant with Smart Anti-Collision Labels ---
  function renderQuadrant() {{
    const wrap = document.getElementById("quadWrap");
    const svg = document.getElementById("quadSvg");
    const W = wrap.clientWidth, H = wrap.clientHeight;
    if (W < 60 || H < 60) return;

    svg.setAttribute("viewBox", `0 0 ${{W}} ${{H}}`);
    svg.innerHTML = "";
    const qGroups = D.quadrant_ids.map(id => gMap.get(id)).filter(Boolean);
    if (!qGroups.length) return;

    const padL = 48, padR = 18, padT = 24, padB = 34;
    const pW = Math.max(40, W - padL - padR), pH = Math.max(40, H - padT - padB);

    const minInc = Math.max(1, Math.min(...qGroups.map(g => g.incidents)));
    const maxInc = Math.max(minInc + 1, ...qGroups.map(g => g.incidents));
    const logLo = Math.log10(Math.max(1, minInc * 0.65));
    const logHi = Math.log10(maxInc * 1.38);
    const xOf = v => padL + ((Math.log10(Math.max(1, v)) - logLo) / Math.max(logHi - logLo, 0.2)) * pW;

    const isSuic = state.quadY === "suic";
    const peakLeth = Math.max(...qGroups.map(g => g.lethality), 2);
    const maxYRaw = isSuic
      ? Math.max(20, Math.ceil((Math.max(...qGroups.map(g => g.suicide_pct), 10) + 5) / 10) * 10)
      : Math.max(6, Math.ceil((peakLeth * 1.15) / 5) * 5);
    const yOf = val => {{
      if (isSuic) return padT + pH - (Math.min(val, maxYRaw) / maxYRaw) * pH;
      return padT + pH - (Math.sqrt(Math.max(0, val)) / Math.sqrt(maxYRaw)) * pH;
    }};

    const dimTxt = IS_LIGHT ? "#475569" : "#94a3b8";
    const gridStroke = IS_LIGHT ? "rgba(15,23,42,.10)" : "rgba(148,163,184,.16)";
    const textCol = IS_LIGHT ? "#0f172a" : "#f1f5f9";

    // Watermarks (positioned in clear top/bottom strip above & below bubble cloud)
    const wmCol = IS_LIGHT ? "rgba(15,23,42,.26)" : "rgba(255,255,255,.22)";
    const wmEls = [];
    const wm = (attrs, txt) => {{ const t = el("text", {{ fill: wmCol, "font-size": 11, "font-weight": 850, "letter-spacing": "0.06em", class: "q-wm", ...attrs }}, svg); t.textContent = txt; wmEls.push(t); }};
    wm({{ x: padL + 6, y: 14 }}, "LETHAL CELLS");
    wm({{ x: padL + pW - 6, y: 14, "text-anchor": "end" }}, "APEX THREATS");
    wm({{ x: padL + 6, y: padT + pH - 6 }}, "LOCALIZED");
    wm({{ x: padL + pW - 6, y: padT + pH - 6, "text-anchor": "end" }}, "CHRONIC ATTRITION");

    // X log ticks
    [1, 5, 10, 50, 100, 500, 1000, 5000, 10000].forEach(tk => {{
      const x = xOf(tk);
      if (x < padL + 8 || x > padL + pW - 8) return;
      el("line", {{ x1: x, y1: padT, x2: x, y2: padT + pH, stroke: gridStroke, "stroke-dasharray": "2 3" }}, svg);
      el("text", {{ x, y: padT + pH + 14, "text-anchor": "middle", fill: dimTxt, "font-size": 11, "font-weight": 650 }}, svg).textContent = tk >= 1000 ? `${{tk / 1000}}k` : String(tk);
    }});
    el("text", {{ x: padL + pW / 2, y: H - 4, "text-anchor": "middle", fill: dimTxt, "font-size": 11, "font-weight": 700 }}, svg).textContent = "TOTAL INCIDENTS (LOG SCALE)";

    // Y ticks
    const yTicks = isSuic
      ? [0, 10, 20, 30, 40, 50, 75, 100].filter(v => v <= maxYRaw)
      : [0, 2, 5, 10, 25, 50, 75].filter(v => v <= maxYRaw);
    yTicks.forEach(tk => {{
      const y = yOf(tk);
      el("line", {{ x1: padL, y1: y, x2: padL + pW, y2: y, stroke: gridStroke, "stroke-dasharray": "2 3" }}, svg);
      el("text", {{ x: padL - 6, y: y + 3.6, "text-anchor": "end", fill: dimTxt, "font-size": 11, "font-weight": 650 }}, svg).textContent = isSuic ? `${{tk}}%` : String(tk);
    }});
    el("text", {{
      x: 13, y: padT + pH / 2, transform: `rotate(-90 13 ${{padT + pH / 2}})`,
      "text-anchor": "middle", fill: dimTxt, "font-size": 11, "font-weight": 700,
    }}, svg).textContent = isSuic ? "SUICIDE SHARE %" : "FATALITIES PER INCIDENT";

    // Median dashed crosshairs
    const medX = xOf(D.medians.inc);
    const medY = yOf(isSuic ? D.medians.suic : D.medians.leth);
    if (medX > padL && medX < padL + pW) el("line", {{ x1: medX, y1: padT, x2: medX, y2: padT + pH, stroke: dimTxt, "stroke-opacity": 0.45, "stroke-dasharray": "4 3" }}, svg);
    if (medY > padT && medY < padT + pH) el("line", {{ x1: padL, y1: medY, x2: padL + pW, y2: medY, stroke: dimTxt, "stroke-opacity": 0.45, "stroke-dasharray": "4 3" }}, svg);

    const maxKills = Math.max(1, ...qGroups.map(g => g.kills || 0));
    const placedBubbles = qGroups.map(g => {{
      const r = 4.5 + 15.5 * Math.sqrt((g.kills || 1) / maxKills);
      const yVal = isSuic ? g.suicide_pct : g.lethality;
      return {{ g, cx: xOf(g.incidents), cy: yOf(yVal), r, col: regColor(g.regime) }};
    }}).sort((a, b) => b.r - a.r);

    const gBubLayer = el("g", {{}}, svg);
    const gLblLayer = el("g", {{}}, svg);

    placedBubbles.forEach(b => {{
      const g = b.g;
      el("circle", {{
        cx: b.cx.toFixed(1), cy: b.cy.toFixed(1), r: (b.r + 3.2).toFixed(1),
        fill: "none", stroke: b.col, "stroke-opacity": 0.28, "stroke-width": 1.2,
        class: "q-bub", "data-gid": g.id,
      }}, gBubLayer);
      const c = el("circle", {{
        cx: b.cx.toFixed(1), cy: b.cy.toFixed(1), r: b.r.toFixed(1),
        fill: b.col, "fill-opacity": 0.82, stroke: IS_LIGHT ? "#ffffff" : b.col, "stroke-width": 1, "stroke-opacity": 1,
        class: "q-bub", "data-gid": g.id,
      }}, gBubLayer);

      c.addEventListener("mouseenter", ev => {{
        state.hoverId = g.id;
        syncHighlight();
        showTip(ev, g.name, b.col, [
          ["Strategic Regime", REGIMES[g.regime]?.label || g.regime],
          ["Incidents", fmtInt(g.incidents)],
          ["Fatalities", fmtInt(g.kills)],
          ["Kill / Incident", String(g.lethality)],
          ["Suicide Share", `${{g.suicide_pct}}%`],
          ["Primary Tactic", g.primary_tactic],
          ["Active Span", `${{g.first}}\u2013${{g.last}} (Peak ${{g.peak_yr}})`],
        ], "Click to filter · Click again to clear");
      }});
      c.addEventListener("mousemove", moveTip);
      c.addEventListener("mouseleave", () => {{ state.hoverId = null; syncHighlight(); hideTip(); }});
      c.addEventListener("click", () => handleGroupClick(g.id));
    }});

    // Anti-collision label placement for top 10 priority groups (highest kills / incidents)
    const labelTargets = [...placedBubbles]
      .sort((a, b) => ((b.g.kills || 0) + b.g.incidents * 3) - ((a.g.kills || 0) + a.g.incidents * 3))
      .slice(0, 10);
    const usedBoxes = placedBubbles.map(b => ({{ x1: b.cx - b.r, y1: b.cy - b.r, x2: b.cx + b.r, y2: b.cy + b.r }}));
    // Quadrant watermarks are obstacles too: a bubble label never sits on "CHRONIC ATTRITION" & co.
    wmEls.forEach(t => {{ const bb = t.getBBox(); usedBoxes.push({{ x1: bb.x - 4, y1: bb.y - 3, x2: bb.x + bb.width + 4, y2: bb.y + bb.height + 3 }}); }});
    const offsets = [[1, -1], [-1, -1], [0, -1], [1, 0], [-1, 0], [1, 1], [0, 1], [-1, 1]];
    const measure = el("text", {{ "font-size": 11, class: "q-lbl", visibility: "hidden" }}, svg);

    labelTargets.forEach((b, rank) => {{
      const txt = b.g.display;
      measure.textContent = txt;
      const lw = Math.max(txt.length * 6.5, measure.getComputedTextLength()) + 8;
      const cands = offsets.map(([dx, dy]) => {{
        const anchor = dx < 0 ? "end" : (dx === 0 ? "middle" : "start");
        return {{ dx, dy, anchor, px: b.cx + dx * (b.r + 4), py: b.cy + dy * (b.r + 6) + 3, lift: 0 }};
      }});
      // Apex labels (top 3) stay ABOVE their own bubble: before any side/below slot, try a lifted slot straight
      // above it, clamped inside the plot, joined to the bubble by a hairline leader (Taliban next to ISIL at 5k).
      if (rank < 3) {{
        const cxClamp = Math.max(padL + 2 + lw / 2, Math.min(padL + pW - 2 - lw / 2, b.cx));
        const lifted = [6, 12, 18, 24, 30, 38, 46].map(lift => ({{
          dx: 0, dy: -1, anchor: "middle", px: cxClamp, py: b.cy - (b.r + 6) + 3 - lift, lift,
        }}));
        cands.splice(3, 0, ...lifted);
      }}
      for (const c of cands) {{
        const bx1 = c.anchor === "end" ? c.px - lw : (c.anchor === "middle" ? c.px - lw / 2 : c.px);
        const bx2 = bx1 + lw;
        const by1 = c.py - 11, by2 = c.py + 3;
        if (bx1 < padL + 2 || bx2 > padL + pW - 2 || by1 < padT + 2 || by2 > padT + pH - 2) continue;
        const clash = usedBoxes.some(u => !(bx2 < u.x1 || bx1 > u.x2 || by2 < u.y1 || by1 > u.y2));
        if (!clash) {{
          usedBoxes.push({{ x1: bx1, y1: by1, x2: bx2, y2: by2 }});
          if (c.lift > 0) {{
            el("line", {{
              x1: b.cx.toFixed(1), y1: (b.cy - b.r - 1).toFixed(1), x2: c.px.toFixed(1), y2: (c.py + 3).toFixed(1),
              stroke: textCol, "stroke-opacity": 0.38, "stroke-width": 0.8, class: "q-lead", "data-gid": b.g.id,
              "pointer-events": "none",
            }}, gLblLayer);
          }}
          el("text", {{
            x: c.px.toFixed(1), y: c.py.toFixed(1), "text-anchor": c.anchor,
            fill: textCol, "font-size": 11, class: "q-lbl", "data-gid": b.g.id,
          }}, gLblLayer).textContent = txt;
          break;
        }}
      }}
    }});
    syncHighlight();
  }}

  // --- ZONE 2: Synchronized Top 6 Trajectories ---
  function renderTrajectories() {{
    const grid = document.getElementById("trajGrid");
    grid.innerHTML = "";
    const years = D.years;
    const nY = years.length;
    const statusLabel = {{ expanding: "\u2191 Expanding", contracting: "\u2193 Contracting", persistent: "\u25cf Persistent" }};

    D.trajectories.forEach(t => {{
      const col = regColor(t.regime);
      const card = document.createElement("div");
      card.className = "traj-card";
      card.dataset.gid = String(t.id);
      card.innerHTML = `
        <div class="tc-top">
          <span class="tc-name" title="${{esc(t.name)}}">${{esc(t.display)}}</span>
          <span class="tc-stat ${{t.status}}">${{statusLabel[t.status] || t.status}}</span>
        </div>
        <div class="tc-sub">
          <span>${{fmtInt(t.incidents)}} inc · ${{fmtK(t.kills)}} killed</span>
          <span class="tc-scrub" data-scrub="${{t.id}}">Peak ${{t.peak_yr}}</span>
        </div>
        <div class="tc-svg-wrap"><svg viewBox="0 0 220 76" preserveAspectRatio="none"></svg></div>
      `;
      const svg = card.querySelector("svg");
      const X0 = 8, X1 = 212, Y0 = 8, Y1 = 59;
      const W = X1 - X0, H = Y1 - Y0;
      const maxV = Math.max(1, ...t.annual_inc);
      const xOf = i => (nY <= 1 ? X0 + W / 2 : X0 + (i / (nY - 1)) * W);
      const yOf = v => Y1 - (v / maxV) * H;

      let areaD = `M${{xOf(0).toFixed(1)}},${{Y1}}`;
      let lineD = "";
      t.annual_inc.forEach((v, i) => {{
        const px = xOf(i).toFixed(1), py = yOf(v).toFixed(1);
        areaD += `L${{px}},${{py}}`;
        lineD += (i === 0 ? `M${{px}},${{py}}` : `L${{px}},${{py}}`);
      }});
      areaD += `L${{xOf(nY - 1).toFixed(1)}},${{Y1}}Z`;

      el("path", {{ d: areaD, fill: col, "fill-opacity": IS_LIGHT ? 0.16 : 0.22 }}, svg);
      el("path", {{ d: lineD, fill: "none", stroke: col, "stroke-width": 1.8 }}, svg);

      const pkIdx = years.indexOf(t.peak_yr);
      if (pkIdx >= 0) {{
        el("circle", {{ cx: xOf(pkIdx).toFixed(1), cy: yOf(t.peak_val).toFixed(1), r: 3.3, fill: col, stroke: IS_LIGHT ? "#ffffff" : "#071428", "stroke-width": 1.3 }}, svg);
      }}
      const yrCol = IS_LIGHT ? "#475569" : "#94a3b8";
      el("text", {{ x: X0, y: 73, fill: yrCol, "font-size": 11, "font-weight": 700 }}, svg).textContent = String(years[0]);
      el("text", {{ x: X1, y: 73, "text-anchor": "end", fill: col, "font-size": 11, "font-weight": 800 }}, svg).textContent = String(years[nY - 1]);

      // Sync crosshair hairline & dot
      const xHair = el("line", {{ class: "traj-hair", x1: X0, y1: Y0, x2: X0, y2: Y1, stroke: "var(--amber)", "stroke-width": 1.2, "stroke-dasharray": "2.5 2", visibility: "hidden" }}, svg);
      const xDot = el("circle", {{ class: "traj-dot", cx: X0, cy: Y1, r: 3.2, fill: "var(--amber)", visibility: "hidden" }}, svg);
      xHair.dataset.gid = String(t.id);
      xDot.dataset.gid = String(t.id);

      const hit = el("rect", {{ x: 0, y: 0, width: 220, height: 76, fill: "transparent" }}, svg);
      hit.addEventListener("mousemove", ev => {{
        const r = svg.getBoundingClientRect();
        const frac = Math.max(0, Math.min(1, ((ev.clientX - r.left) / Math.max(r.width, 1) * 220 - X0) / Math.max(W, 1)));
        state.scrubIdx = Math.round(frac * (nY - 1));
        state.hoverId = t.id;
        syncScrub();
        syncHighlight();
      }});
      card.addEventListener("mouseleave", () => {{
        state.scrubIdx = null;
        state.hoverId = null;
        syncScrub();
        syncHighlight();
      }});
      card.addEventListener("click", () => handleGroupClick(t.id));
      grid.appendChild(card);
    }});
  }}

  function syncScrub() {{
    const hdrReadout = document.getElementById("trajYearReadout");
    const years = D.years;
    const nY = years.length;
    if (state.scrubIdx === null) {{
      hdrReadout.textContent = "Hover to scrub year";
      document.querySelectorAll(".traj-hair,.traj-dot").forEach(n => n.setAttribute("visibility", "hidden"));
      D.trajectories.forEach(t => {{
        const s = document.querySelector(`[data-scrub="${{t.id}}"]`);
        if (s) s.textContent = `Peak ${{t.peak_yr}}`;
      }});
      return;
    }}
    const yi = state.scrubIdx;
    hdrReadout.textContent = `Scrub Year: ${{years[yi]}}`;
    const hx = nY <= 1 ? 110 : 8 + (yi / (nY - 1)) * 204;
    D.trajectories.forEach(t => {{
      const card = document.querySelector(`.traj-card[data-gid="${{t.id}}"]`);
      if (!card) return;
      const v = t.annual_inc[yi] || 0;
      const k = t.annual_kills[yi] || 0;
      const maxV = Math.max(1, ...t.annual_inc);
      const hy = 59 - (v / maxV) * 51;
      const hair = card.querySelector(".traj-hair"), dot = card.querySelector(".traj-dot");
      hair.setAttribute("x1", hx.toFixed(1)); hair.setAttribute("x2", hx.toFixed(1)); hair.setAttribute("visibility", "visible");
      dot.setAttribute("cx", hx.toFixed(1)); dot.setAttribute("cy", hy.toFixed(1)); dot.setAttribute("visibility", "visible");
      const s = card.querySelector(`[data-scrub="${{t.id}}"]`);
      if (s) s.textContent = `${{years[yi]}}: ${{fmtInt(v)}} (${{fmtK(k)}} K)`;
    }});
  }}

  // --- ZONE 3: Attribution & Claim Gap ---
  function renderAttrStrip() {{
    const bar = document.getElementById("attrBar");
    bar.innerHTML = "";
    D.attribution.tiers.forEach(t => {{
      if (t.n <= 0) return;
      const seg = document.createElement("div");
      seg.className = "attr-seg";
      seg.style.width = `${{Math.max(0.6, t.pct)}}%`;
      const col = IS_LIGHT ? t.cLight : t.cDark;
      seg.style.background = col;
      seg.addEventListener("mousemove", ev => showTip(ev, t.label, col, [
        ["Incidents", fmtInt(t.n)],
        ["Share of Total", `${{t.pct}}%`],
      ]));
      seg.addEventListener("mouseleave", hideTip);
      bar.appendChild(seg);
    }});
  }}

  function renderAttribution() {{
    const wrap = document.getElementById("attrWrap");
    const svg = document.getElementById("attrSvg");
    const W = wrap.clientWidth, H = wrap.clientHeight;
    if (W < 60 || H < 50) return;
    svg.setAttribute("viewBox", `0 0 ${{W}} ${{H}}`);
    svg.innerHTML = "";

    const dimTxt = IS_LIGHT ? "#475569" : "#94a3b8";
    const textCol = IS_LIGHT ? "#0f172a" : "#f1f5f9";
    const gridStroke = IS_LIGHT ? "rgba(15,23,42,.10)" : "rgba(148,163,184,.16)";

    if (state.attrView === "time") {{
      const rows = D.attribution.over_time;
      const nY = rows.length;
      const padL = 38, padR = 14, padT = 24, padB = 24;
      const pW = Math.max(40, W - padL - padR), pH = Math.max(30, H - padT - padB);
      const xOf = i => (nY <= 1 ? padL + pW / 2 : padL + (i / (nY - 1)) * pW);
      const yOf = p => padT + pH - (p / 100) * pH;

      const cAttr = IS_LIGHT ? "#4f46e5" : "#818cf8";
      const cClaim = IS_LIGHT ? "#E11D48" : "#F43F5E";

      // Legend header inside chart
      el("line", {{ x1: padL, y1: 11, x2: padL + 14, y2: 11, stroke: cAttr, "stroke-width": 2.4 }}, svg);
      el("text", {{ x: padL + 18, y: 15, fill: textCol, "font-size": 11, "font-weight": 700 }}, svg).textContent = "Named Attribution %";
      el("line", {{ x1: padL + 150, y1: 11, x2: padL + 164, y2: 11, stroke: cClaim, "stroke-width": 2.2, "stroke-dasharray": "4 2.5" }}, svg);
      el("text", {{ x: padL + 168, y: 15, fill: textCol, "font-size": 11, "font-weight": 700 }}, svg).textContent = "Claim Rate (of Named)";

      [0, 25, 50, 75, 100].forEach(p => {{
        const y = yOf(p);
        el("line", {{ x1: padL, y1: y, x2: padL + pW, y2: y, stroke: gridStroke, "stroke-dasharray": p ? "2 3" : "none" }}, svg);
        el("text", {{ x: padL - 5, y: y + 3.6, "text-anchor": "end", fill: dimTxt, "font-size": 11, "font-weight": 650 }}, svg).textContent = `${{p}}%`;
      }});

      // Covert Attribution Gap polygon where attr > claim
      const ptsA = rows.map((r, i) => r.attr != null ? [xOf(i), yOf(r.attr)] : null);
      const ptsC = rows.map((r, i) => r.claim != null ? [xOf(i), yOf(r.claim)] : null);
      let gapD = "";
      const validGap = rows.map((r, i) => (r.attr != null && r.claim != null ? i : -1)).filter(i => i >= 0);
      if (validGap.length >= 2) {{
        gapD = validGap.map((idx, k) => `${{k === 0 ? "M" : "L"}}${{ptsA[idx][0].toFixed(1)}},${{ptsA[idx][1].toFixed(1)}}`).join("") +
          [...validGap].reverse().map(idx => `L${{ptsC[idx][0].toFixed(1)}},${{ptsC[idx][1].toFixed(1)}}`).join("") + "Z";
        el("path", {{ d: gapD, fill: cAttr, "fill-opacity": IS_LIGHT ? 0.12 : 0.16 }}, svg);
      }}

      const drawSeries = (pts, stroke, dash) => {{
        let d = "";
        pts.forEach(pt => {{ if (pt) d += (d ? "L" : "M") + `${{pt[0].toFixed(1)}},${{pt[1].toFixed(1)}}`; }});
        if (d) el("path", {{ d, fill: "none", stroke, "stroke-width": 2.1, "stroke-dasharray": dash || "none" }}, svg);
      }};
      drawSeries(ptsA, cAttr, "");
      drawSeries(ptsC, cClaim, "4 2.5");

      // Explicit X ticks with 2017 anchored
      const ticks = new Set([0, nY - 1]);
      const step = nY <= 7 ? 1 : (nY <= 12 ? 2 : 3);
      for (let i = 0; i < nY; i += step) if (nY - 1 - i >= 2) ticks.add(i);
      [...ticks].sort((a, b) => a - b).forEach(yi => {{
        const x = xOf(yi), isLast = yi === nY - 1;
        el("text", {{ x: x.toFixed(1), y: H - 5, "text-anchor": "middle", fill: isLast ? cAttr : dimTxt, "font-size": 11, "font-weight": isLast ? 850 : 650 }}, svg).textContent = String(rows[yi].yr);
      }});

      const xLine = el("line", {{ x1: padL, y1: padT, x2: padL, y2: padT + pH, stroke: cAttr, "stroke-width": 1.1, "stroke-dasharray": "3 2", visibility: "hidden" }}, svg);
      const hit = el("rect", {{ x: padL, y: padT, width: pW, height: pH, fill: "transparent", style: "cursor:crosshair" }}, svg);
      hit.addEventListener("mousemove", ev => {{
        const rc = svg.getBoundingClientRect();
        const frac = Math.max(0, Math.min(1, ((ev.clientX - rc.left) - padL) / Math.max(pW, 1)));
        const yi = Math.round(frac * (nY - 1));
        const hx = xOf(yi), row = rows[yi];
        xLine.setAttribute("x1", hx.toFixed(1)); xLine.setAttribute("x2", hx.toFixed(1)); xLine.setAttribute("visibility", "visible");
        const gap = row.attr != null && row.claim != null ? `${{(row.attr - row.claim).toFixed(1)}} pts` : "\u2013";
        showTip(ev, `Year ${{row.yr}} Attribution`, cAttr, [
          ["Named Attribution", row.attr != null ? `${{row.attr}}%` : "n/a"],
          ["Claimed (of Named)", row.claim != null ? `${{row.claim}}%` : "n/a"],
          ["Covert Gap", gap],
        ]);
      }});
      hit.addEventListener("mouseleave", () => {{ xLine.setAttribute("visibility", "hidden"); hideTip(); }});
    }} else {{
      // Top 6 Regions 100%-stacked horizontal bars
      const regs = D.attribution.regions;
      if (!regs.length) return;
      const leftW = 114, rightW = 56, padT = 8, padB = 8;
      const barW = Math.max(40, W - leftW - rightW);
      const rowH = (H - padT - padB) / regs.length;
      const tierCols = D.attribution.tiers.map(t => (IS_LIGHT ? t.cLight : t.cDark));

      regs.forEach((rg, ri) => {{
        const ry = padT + ri * rowH;
        const bh = Math.min(16, Math.max(9, rowH * 0.56));
        const by = ry + (rowH - bh) / 2;
        el("text", {{ x: leftW - 7, y: ry + rowH / 2 + 3.6, "text-anchor": "end", fill: textCol, "font-size": 11, "font-weight": 700 }}, svg).textContent = rg.short;
        let xCur = leftW;
        rg.pcts.forEach((p, ti) => {{
          const sw = (p / 100) * barW;
          if (sw > 0.4) {{
            const rect = el("rect", {{ x: xCur.toFixed(1), y: by.toFixed(1), width: sw.toFixed(1), height: bh.toFixed(1), fill: tierCols[ti] }}, svg);
            rect.addEventListener("mousemove", ev => showTip(ev, `${{rg.name}} · ${{D.attribution.tiers[ti].label}}`, tierCols[ti], [
              ["Incidents", `${{fmtInt(rg.counts[ti])}} (${{p}}%)`],
              ["Region Total", fmtInt(rg.total)],
              ["Named Share", `${{rg.named_pct}}%`],
            ]));
            rect.addEventListener("mouseleave", hideTip);
          }}
          xCur += sw;
        }});
        el("text", {{ x: leftW + barW + 6, y: ry + rowH / 2 + 3.6, fill: dimTxt, "font-size": 11, "font-weight": 750 }}, svg).textContent = `${{rg.named_pct}}%`;
      }});
    }}
  }}

  // --- ZONE 4: Zero-Truncation Scorecard ---
  function renderScorecard() {{
    const list = [...D.groups];
    if (state.sort === "kills") list.sort((a, b) => (b.kills ?? -1) - (a.kills ?? -1) || b.incidents - a.incidents);
    else if (state.sort === "incidents") list.sort((a, b) => b.incidents - a.incidents || (b.kills ?? -1) - (a.kills ?? -1));
    else if (state.sort === "lethality") list.sort((a, b) => b.lethality - a.lethality || b.incidents - a.incidents);
    else list.sort((a, b) => b.suicide_pct - a.suicide_pct || b.incidents - a.incidents);

    const wrapH = document.getElementById("scWrap").clientHeight || 220;
    state.pageSize = Math.max(6, Math.min(12, Math.floor((wrapH - 24) / 25)));
    const pages = Math.max(1, Math.ceil(list.length / state.pageSize));
    state.page = Math.min(Math.max(1, state.page), pages);
    const start = (state.page - 1) * state.pageSize;
    const slice = list.slice(start, start + state.pageSize);
    const maxInc = Math.max(1, ...D.groups.map(g => g.incidents));

    document.getElementById("scPg").textContent = `${{state.page}} / ${{pages}}`;
    document.getElementById("scPrev").disabled = state.page <= 1;
    document.getElementById("scNext").disabled = state.page >= pages;

    const tbody = document.getElementById("scBody");
    tbody.innerHTML = slice.map(g => {{
      // Zero-yellow lethality pills: crimson >= 5 (deadliest), cyber violet 2-5 (mid), teal < 2 (low)
      const lBg = g.lethality >= 15 ? "rgba(244,63,94,.24)" : g.lethality >= 5 ? "rgba(244,63,94,.16)" : g.lethality >= 2 ? "rgba(167,139,250,.18)" : "rgba(45,212,191,.14)";
      const lFg = g.lethality >= 5 ? "var(--red)" : g.lethality >= 2 ? "var(--indigo)" : "var(--teal)";
      const pctW = Math.max(6, Math.round(100 * g.incidents / maxInc));
      return `
        <tr data-gid="${{g.id}}">
          <td class="grp" title="${{esc(g.name)}}">${{esc(g.display)}}</td>
          <td class="num inc-cell">${{fmtInt(g.incidents)}}<span class="inc-bar" style="width:${{pctW}}%"></span></td>
          <td class="num kill">${{fmtInt(g.kills)}}</td>
          <td class="num"><span class="leth-pill" style="background:${{lBg}};color:${{lFg}}">${{g.lethality.toFixed(1)}}</span></td>
          <td class="num suic">${{g.suicide_pct.toFixed(1)}}%</td>
          <td class="span">${{esc(g.span)}}</td>
          <td class="num">${{g.peak_yr}}</td>
          <td class="tac" title="${{esc(g.primary_tactic)}}">${{esc(g.primary_tactic)}}</td>
        </tr>
      `;
    }}).join("");

    tbody.querySelectorAll("tr[data-gid]").forEach(tr => {{
      const gid = Number(tr.dataset.gid);
      tr.addEventListener("mouseenter", () => {{ state.hoverId = gid; syncHighlight(); }});
      tr.addEventListener("mouseleave", () => {{ state.hoverId = null; syncHighlight(); }});
      tr.addEventListener("click", () => handleGroupClick(gid));
    }});
    syncHighlight();
  }}

  // Click pins the group as the page cross-filter (live Top 4 KPI cards); clicking it again un-pins it.
  // The full dossier stays one click away via the "Open Dossier" button shown while a group is pinned.
  function handleGroupClick(gid) {{
    if (state.pinnedId === gid) {{
      clearPin();
      return;
    }}
    state.pinnedId = gid;
    const g = gMap.get(gid);
    if (g) {{
      document.getElementById("pinChipTxt").textContent = g.display;
      document.getElementById("pinChip").classList.add("show");
      document.getElementById("btnOpenDos").style.display = "inline-flex";
    }}
    syncHighlight();
    xfSync();
  }}

  function clearPin() {{
    state.pinnedId = null;
    document.getElementById("pinChip").classList.remove("show");
    document.getElementById("btnOpenDos").style.display = "none";
    syncHighlight();
    xfSync();
  }}

  function xfSync() {{
    if (!window.AEGIS_XF) return;
    const g = state.pinnedId !== null ? gMap.get(state.pinnedId) : null;
    window.AEGIS_XF.sync(g ? [{{ dim: "group", in: [g.name] }}] : [], g ? g.display : "");
  }}

  function syncHighlight() {{
    const foc = state.hoverId !== null ? state.hoverId : state.pinnedId;
    document.querySelectorAll(".q-bub").forEach(n => {{
      const id = Number(n.dataset.gid);
      n.style.opacity = foc === null ? (n.getAttribute("fill") === "none" ? "0.28" : "0.80") : (id === foc ? "1" : "0.14");
    }});
    document.querySelectorAll(".q-lbl, .q-lead").forEach(n => {{
      const id = Number(n.dataset.gid);
      n.style.opacity = foc === null || id === foc ? "1" : "0.18";
    }});
    document.querySelectorAll(".traj-card").forEach(c => {{
      const id = Number(c.dataset.gid);
      c.classList.toggle("lit", foc !== null && id === foc);
      c.classList.toggle("dim", foc !== null && id !== foc);
    }});
    document.querySelectorAll("#scBody tr[data-gid]").forEach(tr => {{
      const id = Number(tr.dataset.gid);
      tr.classList.toggle("pin-row", state.pinnedId !== null && id === state.pinnedId);
      tr.classList.toggle("dim-row", foc !== null && id !== foc);
    }});
  }}

  function openDossier(gid) {{
    const g = gMap.get(gid);
    if (!g) return;
    const reg = REGIMES[g.regime] || REGIMES.localized;
    const regEl = document.getElementById("dosRegime");
    regEl.textContent = `${{reg.label.toUpperCase()}} · ACTIVE ${{g.first}}\u2013${{g.last}} (PEAK ${{g.peak_yr}})`;
    regEl.style.color = regColor(g.regime);
    document.getElementById("dosTitle").textContent = g.name;

    const listRows = items => (items && items.length)
      ? items.map(([k, v]) => `<div class="dos-li"><span>${{esc(k)}}</span><b>${{fmtInt(v)}}</b></div>`).join("")
      : `<div class="dos-li"><span>No records</span><b>\u2013</b></div>`;

    const maxY = Math.max(1, ...g.annual_inc);
    const nY = D.years.length;
    const bars = g.annual_inc.map((v, i) => {{
      const bw = 420 / Math.max(nY, 1) - 3;
      const bx = 6 + i * (420 / Math.max(nY, 1));
      const bh = v > 0 ? Math.max(3, (v / maxY) * 34) : 1.5;
      return `<rect x="${{bx.toFixed(1)}}" y="${{(40 - bh).toFixed(1)}}" width="${{Math.max(4, bw).toFixed(1)}}" height="${{bh.toFixed(1)}}" rx="1.5" fill="${{regColor(g.regime)}}" fill-opacity="${{D.years[i] === g.peak_yr ? 1 : 0.55}}"/>`;
    }}).join("");

    document.getElementById("dosBody").innerHTML = `
      <div class="dos-kpis">
        <div class="dos-kpi"><div class="dos-kpi-l">Incidents</div><div class="dos-kpi-v">${{fmtInt(g.incidents)}}</div></div>
        <div class="dos-kpi"><div class="dos-kpi-l">Fatalities</div><div class="dos-kpi-v" style="color:var(--red)">${{fmtInt(g.kills)}}</div></div>
        <div class="dos-kpi"><div class="dos-kpi-l">Wounded</div><div class="dos-kpi-v" style="color:var(--amber)">${{fmtInt(g.wounds)}}</div></div>
        <div class="dos-kpi"><div class="dos-kpi-l">Kill / Inc</div><div class="dos-kpi-v">${{g.lethality.toFixed(2)}}</div></div>
        <div class="dos-kpi"><div class="dos-kpi-l">Suicide %</div><div class="dos-kpi-v">${{g.suicide_pct}}%</div></div>
        <div class="dos-kpi"><div class="dos-kpi-l">Claimed / Succ</div><div class="dos-kpi-v" style="font-size:12.5px">${{g.claimed_pct != null ? g.claimed_pct + '%' : 'n/a'}} · ${{g.success_pct != null ? g.success_pct + '%' : 'n/a'}}</div></div>
      </div>
      <div class="dos-cols">
        <div class="dos-col"><h4>Top 3 Countries</h4>${{listRows(g.top_countries)}}</div>
        <div class="dos-col"><h4>Top 3 Attack Methods</h4>${{listRows(g.top_attacks)}}</div>
        <div class="dos-col"><h4>Top 3 Target Sectors</h4>${{listRows(g.top_targets)}}</div>
      </div>
      <div class="dos-spark">
        <div class="dos-spark-hdr"><span>Annual Activity Profile (${{D.years[0]}}\u2013${{D.years[nY - 1]}})</span><b>Peak: ${{g.peak_yr}} (${{fmtInt(g.peak_val)}} incidents)</b></div>
        <svg viewBox="0 0 432 44" style="width:100%;height:42px;display:block">${{bars}}</svg>
      </div>
    `;
    document.getElementById("dosBg").classList.add("open");
  }}

  // Wire controls
  document.getElementById("quadYSeg").querySelectorAll("button").forEach(b => {{
    b.addEventListener("click", () => {{
      document.getElementById("quadYSeg").querySelectorAll("button").forEach(x => x.classList.remove("on"));
      b.classList.add("on");
      state.quadY = b.dataset.y;
      renderQuadrant();
    }});
  }});
  document.getElementById("attrSeg").querySelectorAll("button").forEach(b => {{
    b.addEventListener("click", () => {{
      document.getElementById("attrSeg").querySelectorAll("button").forEach(x => x.classList.remove("on"));
      b.classList.add("on");
      state.attrView = b.dataset.view;
      renderAttribution();
    }});
  }});
  document.getElementById("scSort").addEventListener("change", e => {{
    state.sort = e.target.value; state.page = 1; renderScorecard();
  }});
  document.getElementById("scPrev").addEventListener("click", () => {{ state.page--; renderScorecard(); }});
  document.getElementById("scNext").addEventListener("click", () => {{ state.page++; renderScorecard(); }});
  document.getElementById("scCsv").addEventListener("click", () => {{
    const cols = ["name","incidents","kills","wounds","lethality","suicide_pct","claimed_pct","first","last","peak_yr","primary_tactic"];
    const csv = [cols.join(","), ...D.groups.map(g => cols.map(c => `"${{String(g[c] ?? "").replace(/"/g,'""')}}"`).join(","))].join("\\n");
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([csv], {{ type: "text/csv;charset=utf-8" }}));
    a.download = "gtd_perpetrator_scorecard.csv";
    a.click();
  }});
  document.getElementById("pinChip").addEventListener("click", clearPin);
  document.getElementById("btnOpenDos").addEventListener("click", () => {{ if (state.pinnedId !== null) openDossier(state.pinnedId); }});
  document.getElementById("dosClose").addEventListener("click", () => document.getElementById("dosBg").classList.remove("open"));
  document.getElementById("dosBg").addEventListener("click", e => {{ if (e.target.id === "dosBg") e.currentTarget.classList.remove("open"); }});
  window.addEventListener("keydown", e => {{
    if (e.key === "Escape") {{
      const dos = document.getElementById("dosBg");
      if (dos.classList.contains("open")) dos.classList.remove("open");
      else if (state.pinnedId !== null) clearPin();
    }}
  }});

  renderAttrStrip();
  renderTrajectories();
  renderScorecard();
  const ro = new ResizeObserver(() => {{
    renderQuadrant();
    renderAttribution();
    renderScorecard();
  }});
  ro.observe(document.getElementById("quadWrap"));
  ro.observe(document.getElementById("attrWrap"));
  ro.observe(document.getElementById("scWrap"));
  requestAnimationFrame(() => {{ renderQuadrant(); renderAttribution(); renderScorecard(); }});
}})();
</script>
</body>
</html>"""


def render_groups_command(ctx: Any, stretch_height: bool = True) -> dict[str, Any]:
    """Streamlit wrapper rendering the Groups Perpetrator Intelligence Command Center."""
    import crossfilter

    payload = cached_groups_command_payload(ctx.sel)
    html_doc = crossfilter.instrument(render_groups_command_html(payload, mode=ctx.mode))
    st.iframe(
        html_doc,
        width="stretch",
        height="stretch" if stretch_height else "content",
        alt="Perpetrator Intelligence Command Center",
    )
    return payload
