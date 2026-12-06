"""Analysis: 'TACTICAL DOMINANCE vs. DIVERSITY LEVEL' interactive Zero-Scroll cockpit.

Zero external CDNs: couples a dual-tier proportional Dominance scatter plot (0%-100%)
with Normalized Shannon Diversity Index bars (0%-100%) bridged by sweeping cubic Bezier
harp threads, editorial centered tooltips, and live statistical insight cards.
"""
from __future__ import annotations

import json
import math
from typing import Any

import numpy as np
import pandas as pd
import streamlit as st
from scipy import stats

import core
import skin_ffff
import theme
from components.rising_wave_trends import ATTACK_LANES, LANE_INDEX, LANE_NAMES
from components.world_in_terror_view import COUNTRY_META

REGION_ABBR: dict[str, str] = {
    "Middle East & North Africa": "MENA",
    "South Asia": "S. Asia",
    "Sub-Saharan Africa": "SS Africa",
    "Southeast Asia": "SE Asia",
    "South America": "S. Amer.",
    "Western Europe": "W. Europe",
    "Eastern Europe": "E. Europe",
    "North America": "N. Amer.",
    "Central America & Caribbean": "C. Amer.",
    "East Asia": "E. Asia",
    "Central Asia": "C. Asia",
    "Australasia & Oceania": "Oceania",
}

_THEMES = {
    "dark": {
        "bg": "#050C18",
        "panel": "rgba(10, 22, 42, 0.86)",
        "panel_border": "rgba(56, 189, 248, 0.20)",
        "grid": "rgba(148, 163, 184, 0.14)",
        "text": "#F8FAFC",
        "text2": "#CBD5E1",
        "text3": "#94A3B8",
        "gold": "#A78BFA",
        "coral": "#38BDF8",
        "terracotta": "#F43F5E",
        "pupil": "#050C18",
        "pill_bg": "rgba(7, 17, 34, 0.92)",
        "pill_border": "rgba(56, 189, 248, 0.26)",
        "tip_bg": "#0B1A30",
        "tip_ink": "#F8FAFC",
        "tip_muted": "#94A3B8",
        "tip_border": "#38BDF8",
        "tip_shadow": "0 16px 40px rgba(2, 8, 20, 0.70)",
        "seg_on_bg": "linear-gradient(180deg, #1EA4EE, #0284C7)",
        "seg_on_fg": "#FFFFFF",
        "panel_shadow": "0 8px 26px rgba(2, 8, 20, 0.42), inset 0 1px 0 rgba(125, 211, 252, 0.12)",
    },
    "light": {
        "bg": "#F4F5FB",
        "panel": "#FFFFFF",
        "panel_border": "rgba(15, 23, 42, 0.13)",
        "grid": "rgba(15, 23, 42, 0.10)",
        "text": "#0F172A",
        "text2": "#334155",
        "text3": "#64748B",
        "gold": "#7C3AED",
        "coral": "#0284C7",
        "terracotta": "#E11D48",
        "pupil": "#0F172A",
        "pill_bg": "rgba(255, 255, 255, 0.95)",
        "pill_border": "rgba(15, 23, 42, 0.18)",
        "tip_bg": "#0B1A30",
        "tip_ink": "#F8FAFC",
        "tip_muted": "#94A3B8",
        "tip_border": "#38BDF8",
        "tip_shadow": "0 14px 36px rgba(15, 23, 42, 0.22)",
        "seg_on_bg": "linear-gradient(180deg, #0EA5E9, #0284C7)",
        "seg_on_fg": "#FFFFFF",
        "panel_shadow": "0 2px 12px rgba(15, 23, 42, 0.06)",
    },
}
# Dark mode is re-skinned from the single MATTE token source (theme.py): zero neon, matte obsidian.
_THEMES["dark"] = theme.matte_overlay(_THEMES["dark"])
# Zero-yellow mandate: Monopoly / Low Diversity -> Cyber Violet, active pills -> AEGIS Electric Blue, Spearman -> Platinum White
_THEMES["dark"].update({"gold": "#A78BFA", "coral": "#38BDF8", "terracotta": "#F43F5E", "platinum": "#F8FAFC",
                        "seg_on_bg": "linear-gradient(180deg, #1EA4EE, #0284C7)", "seg_on_fg": "#FFFFFF"})
_THEMES["light"]["platinum"] = "#0F172A"

# ffff Batch 2 skin extras (dark only): blue tactic pills, glass legend chips, accent rails on insight cards.
_AN_FFFF = """
.tac-btn{background:linear-gradient(180deg, rgba(20,38,66,0.55), rgba(7,15,30,0.80)) !important;border-color:rgba(125,160,210,0.24) !important;
  color:#CBD5E1 !important;font-weight:400 !important;border-radius:999px !important}
.tac-btn:hover{border-color:rgba(56,189,248,0.70) !important;color:#FFFFFF !important}
.tac-btn.on{background:linear-gradient(180deg, #1EA4EE, #0284C7) !important;border-color:rgba(125,211,252,0.60) !important;color:#FFFFFF !important;
  font-weight:500 !important;box-shadow:0 0 10px rgba(56,189,248,0.35), inset 0 1px 0 rgba(255,255,255,0.30) !important}
.tier-key{border-top-color:rgba(125,160,210,0.18) !important}
.ins-card::before{height:2px !important;opacity:.9}
.ins-k{display:flex;align-items:center;gap:7px;font-weight:500 !important;color:#94A3B8 !important}
.ins-k .mi{width:clamp(13px, 1.1vw, 17px);height:clamp(13px, 1.1vw, 17px)}
.ins-v{font-weight:600 !important}
.ins-d{color:#CBD5E1 !important;font-weight:300 !important}
"""

TACTIC_LABELS: dict[str, str] = {a["name"]: a["short"].title().replace("Facility Attack", "Facility") for a in ATTACK_LANES}


def _short_region(r: str) -> str:
    return REGION_ABBR.get(r, r[:9])


def _aggregate_entity_basis(sub: pd.DataFrame, entity_col: str, max_entities: int, metric: str) -> dict:
    """Compute dominance shares, normalized Shannon diversity index (0-100%), and lethality metrics per entity."""
    if sub.empty:
        return {"entities": [], "bubbles": [], "max_bubble": 1, "insights": {}}

    d = sub.copy()
    d["_ent"] = d[entity_col].astype(str)
    d["_val"] = 1.0 if metric == "incidents" else d["nkill_v"].fillna(0).to_numpy(dtype=float)

    ent_totals = d.groupby("_ent", sort=False).agg(
        incidents=("eventid", "count"),
        fatalities=("nkill_v", "sum"),
        fatal_known=("nkill_v", "count"),
        injuries=("nwound_v", "sum"),
        inj_known=("nwound_v", "count"),
        val_sum=("_val", "sum"),
    )
    ent_totals = ent_totals[ent_totals["incidents"] > 0]
    sort_col = "val_sum" if metric == "fatalities" and ent_totals["val_sum"].sum() > 0 else "incidents"
    ent_totals = ent_totals.sort_values([sort_col, "incidents"], ascending=[False, False]).head(max_entities)

    sub_top = d[d["_ent"].isin(ent_totals.index)]
    cell_df = sub_top.groupby(["_ent", "_lane"], sort=False).agg(
        incidents=("eventid", "count"),
        fatalities=("nkill_v", "sum"),
        fatal_known=("nkill_v", "count"),
        injuries=("nwound_v", "sum"),
        inj_known=("nwound_v", "count"),
        val_sum=("_val", "sum"),
    )

    k_max = len(LANE_NAMES)
    ln_k = math.log(k_max)

    entities_out: list[dict] = []
    bubbles_out: list[dict] = []
    max_bubble = 1.0

    for rank_idx, (ename, er) in enumerate(ent_totals.iterrows()):
        iso3 = COUNTRY_META.get(ename, (ename[:3].upper(), None))[0] if entity_col == "country_txt" else _short_region(ename)
        e_inc = int(er["incidents"])
        e_fk = int(er["fatal_known"])
        e_ik = int(er["inj_known"])
        e_fat = int(round(float(er["fatalities"]))) if e_fk > 0 else None
        e_inj = int(round(float(er["injuries"]))) if e_ik > 0 else None

        # Collect metric values across 8 named tactics for normalized Shannon Diversity
        shares: list[tuple[int, float, dict]] = []
        tot_metric = 0.0
        for li in range(k_max):
            if (ename, li) not in cell_df.index:
                continue
            cr = cell_df.loc[(ename, li)]
            c_inc = int(cr["incidents"])
            v = float(cr["incidents"]) if metric == "incidents" else float(cr["val_sum"])
            if v <= 0 and c_inc <= 0:
                continue
            tot_metric += max(v, 0.0)
            shares.append((li, max(v, 0.0), cr))

        denom = tot_metric if tot_metric > 0 else float(max(e_inc, 1))
        h_val = 0.0
        max_dom = 0.0
        top_tactic = ""
        for li, v, _ in shares:
            p = (v / denom) if tot_metric > 0 else 0.0
            if p > 0:
                h_val -= p * math.log(p)
            pct = 100.0 * p
            if pct > max_dom:
                max_dom = pct
                top_tactic = TACTIC_LABELS.get(LANE_NAMES[li], LANE_NAMES[li])

        div_pct = round(100.0 * (h_val / ln_k), 1) if ln_k > 0 and tot_metric > 0 else 0.0
        cas_per_inc = (
            ((e_fat or 0) + (e_inj or 0)) / max(e_fk if e_fk >= e_ik else e_ik, 1)
            if (e_fat is not None or e_inj is not None)
            else None
        )
        fat_per_inc = (e_fat / e_fk) if (e_fat is not None and e_fk > 0) else None

        entities_out.append({
            "idx": rank_idx,
            "name": ename,
            "code": iso3,
            "rank": rank_idx + 1,
            "incidents": e_inc,
            "fatalities": e_fat,
            "injuries": e_inj,
            "diversity_pct": div_pct,
            "max_dominance_pct": round(max_dom, 1),
            "top_tactic": top_tactic,
            "cas_per_inc": round(cas_per_inc, 2) if cas_per_inc is not None else None,
            "fat_per_inc": round(fat_per_inc, 2) if fat_per_inc is not None else None,
            "metric_total": int(round(denom)),
        })

        for li, v, cr in shares:
            c_inc = int(cr["incidents"])
            c_fk = int(cr["fatal_known"])
            c_ik = int(cr["inj_known"])
            c_fat = int(round(float(cr["fatalities"]))) if c_fk > 0 else None
            c_inj = int(round(float(cr["injuries"]))) if c_ik > 0 else None
            dom_pct = 100.0 * (v / denom) if denom > 0 else 0.0
            b_val = v if metric == "fatalities" else float(c_inc)
            if b_val > max_bubble:
                max_bubble = b_val
            c_cpi = ((c_fat or 0) + (c_inj or 0)) / max(c_inc, 1) if (c_fat is not None or c_inj is not None) else None
            c_fpi = (c_fat / c_fk) if (c_fat is not None and c_fk > 0) else None
            tier = 2 if dom_pct >= 50.0 else (1 if dom_pct >= 15.0 else 0)
            bubbles_out.append({
                "e_idx": rank_idx,
                "entity": ename,
                "code": iso3,
                "rank": rank_idx + 1,
                "lane": li,
                "tactic": LANE_NAMES[li],
                "tactic_short": TACTIC_LABELS.get(LANE_NAMES[li], LANE_NAMES[li]),
                "dom_pct": round(dom_pct, 1),
                "div_pct": div_pct,
                "tier": tier,
                "val": int(round(b_val)),
                "entity_total": int(round(denom)),
                "incidents": c_inc,
                "fatalities": c_fat,
                "cas_per_inc": round(c_cpi, 2) if c_cpi is not None else None,
                "fat_per_inc": round(c_fpi, 2) if c_fpi is not None else None,
            })

    # Dynamic statistical insight callouts (with Spearman rank correlation across entities)
    ins: dict[str, Any] = {}
    if entities_out:
        best_mono = max(entities_out, key=lambda e: (e["max_dominance_pct"], e["incidents"]))
        best_div = max(entities_out, key=lambda e: (e["diversity_pct"], e["incidents"]))
        ins["monopoly"] = {
            "entity": best_mono["name"],
            "code": best_mono["code"],
            "tactic": best_mono["top_tactic"],
            "pct": best_mono["max_dominance_pct"],
        }
        ins["diversity"] = {
            "entity": best_div["name"],
            "code": best_div["code"],
            "pct": best_div["diversity_pct"],
            "tactic": best_div["top_tactic"],
        }
        pairs = [(e["max_dominance_pct"], e["fat_per_inc"]) for e in entities_out if e["fat_per_inc"] is not None]
        if len(pairs) >= 5:
            xs = np.array([p[0] for p in pairs])
            ys = np.array([p[1] for p in pairs])
            if np.std(xs) > 0 and np.std(ys) > 0:
                rho, pval = stats.spearmanr(xs, ys)
                ins["corr"] = {"rho": round(float(rho), 2), "p": round(float(pval), 3), "n": len(pairs)}

    return {
        "entities": entities_out,
        "bubbles": bubbles_out,
        "max_bubble": max(max_bubble, 1.0),
        "insights": ins,
    }


def prepare_tactical_dominance_payload(fdf: pd.DataFrame) -> dict:
    """Precompute Country & Region bases across Incidents & Fatalities for Tactical Dominance vs Diversity."""
    total_all = int(len(fdf))
    if total_all == 0:
        return {"empty": True}

    atk_str = fdf["attacktype1_txt"].astype(str)
    named_mask = atk_str.isin(LANE_NAMES).to_numpy()
    unknown_attacks = int((~named_mask).sum())
    sub = fdf.loc[named_mask].copy()
    if sub.empty:
        return {"empty": True, "unknown_attacks": unknown_attacks}
    sub["_lane"] = atk_str.loc[named_mask].map(LANE_INDEX).to_numpy(dtype=np.int32)

    # Also summarize global hypothesis test highlights dynamically via core.run_stats
    test_notes: list[dict] = []
    for r in core.run_stats(fdf):
        if r.ok:
            test_notes.append({"name": r.name, "stat": f"{r.stat_name}={r.effect:.2f}" if r.effect is not None else r.stat_name})

    return {
        "empty": False,
        "total_all": total_all,
        "total_named": int(named_mask.sum()),
        "unknown_attacks": unknown_attacks,
        "tactics": [{"idx": i, "name": LANE_NAMES[i], "short": TACTIC_LABELS[LANE_NAMES[i]]} for i in range(len(LANE_NAMES))],
        "datasets": {
            "countries_incidents": _aggregate_entity_basis(sub, "country_txt", 14, "incidents"),
            "countries_fatalities": _aggregate_entity_basis(sub, "country_txt", 14, "fatalities"),
            "regions_incidents": _aggregate_entity_basis(sub, "region_txt", 12, "incidents"),
            "regions_fatalities": _aggregate_entity_basis(sub, "region_txt", 12, "fatalities"),
        },
        "stat_badges": test_notes[:2],
    }


@st.cache_data(show_spinner=False, max_entries=32)
def cached_tactical_payload(sel: core.Selection) -> dict:
    import ui

    return prepare_tactical_dominance_payload(ui.selected(sel))


def _safe_json(obj: Any) -> str:
    return (
        json.dumps(obj, separators=(",", ":"))
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("&", "\\u0026")
    )


def render_tactical_dominance_html(payload: dict, mode: str = "dark", stretch_height: bool = True) -> str:
    """Render 'Tactical Dominance vs. Diversity Level' as self-contained HTML5 + SVG + JS."""
    th = _THEMES.get(mode, _THEMES["dark"])
    safe_payload = _safe_json(payload)
    safe_th = _safe_json(th)
    box_css = "width:100%;height:100%;overflow:hidden;" if stretch_height else "width:100%;min-height:520px;"
    mode_norm = "light" if mode == "light" else "dark"
    ic = {k: theme.micro_icon(k, tone="steel") for k in ("target", "key", "insight")}
    ins_ic = _safe_json(ic["insight"])
    ffff_css = (skin_ffff.batch2_css(".main-card,.side-box,.ins-card", ".top-bar", ".t-title,.s-hdr", ".t-sub,.s-sub", _AN_FFFF)
                if mode_norm == "dark" else "")

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<style>
  *,*::before,*::after{{box-sizing:border-box}}
  html,body{{{box_css}margin:0;padding:0;background:transparent;color:{th["text"]};
    font-family:'Instrument Sans','Segoe UI Variable','Segoe UI',system-ui,-apple-system,sans-serif;
    user-select:none;-webkit-font-smoothing:antialiased}}
  .cockpit{{display:grid;grid-template-columns:minmax(0, 73fr) minmax(240px, 27fr);gap:10px;width:100%;height:100%;
    padding:2px 2px;background:transparent;overflow:hidden}}

  /* Main Dual-Tier Stage */
  .main-card{{background:{th["panel"]};border:1px solid {th["panel_border"]};border-radius:10px;padding:10px 14px 8px;
    display:flex;flex-direction:column;min-width:0;min-height:0;position:relative;box-shadow:{th["panel_shadow"]};
    transition:border-color 180ms ease}}
  .main-card:hover,.side-box:hover,.ins-card:hover{{border-color:rgba(148, 163, 184, 0.28)}}
  .top-bar{{flex:0 0 auto;display:flex;justify-content:space-between;align-items:center;gap:10px;margin-bottom:4px;flex-wrap:wrap}}
  .t-title{{margin:0;font-size:clamp(14px, 1.45vw, 18px);font-weight:800;letter-spacing:0.01em;color:{th["text"]};display:inline-flex;align-items:center;gap:8px}}
  .t-title::before{{content:"";display:inline-block;width:3px;height:16px;border-radius:2px;background:{th["gold"]};flex:none}}
  .t-sub{{font-size:11px;color:{th["text3"]};margin-top:2px}}
  .ctrl-pair{{display:flex;align-items:center;gap:6px;flex-wrap:wrap}}
  .seg{{display:inline-flex;background:{th["pill_bg"]};border:1px solid {th["pill_border"]};border-radius:8px;padding:2px;gap:2px}}
  .seg button{{border:0;background:transparent;color:{th["text3"]};font:inherit;font-size:11px;font-weight:700;
    padding:3px 9px;border-radius:6px;cursor:pointer;transition:all 120ms ease;white-space:nowrap}}
  .seg button:hover{{color:{th["text"]}}}
  .seg button.on{{background:{th["seg_on_bg"]};color:{th["seg_on_fg"]};box-shadow:inset 0 0 0 1px rgba(125,211,252,0.45)}}

  .svg-wrap{{flex:1 1 0;min-height:0;position:relative}}
  svg#domSvg{{width:100%;height:100%;display:block}}
  .thread{{fill:none;stroke-width:0.95;transition:opacity 150ms ease,stroke-width 150ms ease;pointer-events:none}}
  .bubble{{cursor:pointer;transition:opacity 150ms ease,stroke-width 150ms ease}}
  .div-bar{{cursor:pointer;transition:opacity 150ms ease}}
  .x-lbl{{cursor:pointer;font-weight:700}}
  .dimmed{{opacity:0.08 !important}}
  .lit-thread{{opacity:0.9 !important;stroke-width:1.9px !important}}

  /* Right Companion Sidebar: Interactive Tactic Legend + 3 Statistical Insight Cards */
  .side-rail{{display:flex;flex-direction:column;gap:8px;min-width:0;min-height:0}}
  .side-box{{background:{th["panel"]};border:1px solid {th["panel_border"]};border-radius:10px;padding:9px 12px;
    display:flex;flex-direction:column;min-height:0;box-shadow:{th["panel_shadow"]};transition:border-color 180ms ease}}
  .s-hdr{{font-size:13.5px;font-weight:800;color:{th["text"]};margin-bottom:2px;display:inline-flex;align-items:center;gap:6px}}
  .s-hdr::before{{content:"";display:inline-block;width:3px;height:12px;border-radius:2px;background:{th["gold"]};flex:none}}
  .s-sub{{font-size:11px;color:{th["text3"]};margin-bottom:6px;line-height:1.3}}

  .tac-grid{{display:grid;grid-template-columns:1fr 1fr;gap:4px}}
  .tac-btn{{border:1px solid {th["pill_border"]};background:{th["pill_bg"]};color:{th["text2"]};font:inherit;
    font-size:11px;font-weight:600;padding:4px 7px;border-radius:6px;cursor:pointer;text-align:left;
    white-space:nowrap;overflow:hidden;text-overflow:ellipsis;transition:all 120ms ease}}
  .tac-btn:hover{{border-color:{th["gold"]};color:{th["text"]}}}
  .tac-btn.on{{background:{th["seg_on_bg"]};color:{th["seg_on_fg"]};border-color:{th["gold"]};font-weight:800}}

  .tier-key{{display:flex;flex-direction:column;gap:3px;margin-top:6px;padding-top:6px;border-top:1px solid {th["panel_border"]}}}
  .tk-row{{display:flex;align-items:center;gap:7px;font-size:11px;color:{th["text2"]}}}
  .tk-dot{{width:10px;height:10px;border-radius:50%;flex:none;display:grid;place-items:center}}
  .tk-dot::after{{content:"";width:2.5px;height:2.5px;border-radius:50%;background:{th["pupil"]}}}

  .insights-col{{flex:1 1 0;min-height:0;display:flex;flex-direction:column;gap:6px;justify-content:space-between}}
  .ins-card{{background:{th["panel"]};border:1px solid {th["panel_border"]};border-radius:10px;padding:14px 16px 14px;position:relative;overflow:hidden;
    flex:1 1 0;min-height:0;display:flex;flex-direction:column;justify-content:center;gap:6px;box-shadow:{th["panel_shadow"]};transition:border-color 150ms ease}}
  .ins-card::before{{content:"";position:absolute;left:0;right:0;top:0;height:2px;background:var(--acc, {th["gold"]})}}
  .ins-k{{font-size:10.5px;font-weight:700;text-transform:uppercase;letter-spacing:0.12em;color:{th["text3"]}}}
  .ins-v{{font-size:clamp(17px, 1.5vw, 22px);font-weight:800;line-height:1.12;letter-spacing:-0.01em;font-variant-numeric:tabular-nums}}
  .ins-d{{font-size:11.5px;color:{th["text2"]};line-height:1.4}}

  /* Signature Reference 2 Center-Aligned High-Contrast Tooltip */
  .ed-tip{{position:fixed;display:none;z-index:40;background:{th["tip_bg"]};color:{th["tip_ink"]};
    border:1px solid {th["tip_border"]};border-radius:10px;padding:12px 16px;min-width:210px;max-width:280px;
    box-shadow:{th["tip_shadow"]};pointer-events:none;text-align:center;font-variant-numeric:tabular-nums}}
  .ed-l1{{font-size:12px;color:{th["tip_muted"]};line-height:1.35}}
  .ed-l1 b{{color:{th["tip_ink"]};font-weight:800}}
  .ed-l2{{font-size:14px;font-weight:800;color:{th["tip_ink"]};margin:4px 0 2px}}
  .ed-is{{font-size:11px;color:{th["tip_muted"]};margin:2px 0}}
  .ed-pct{{font-size:18px;font-weight:800;color:{th["tip_ink"]};line-height:1.1;margin:2px 0}}
  .ed-sub{{font-size:11.5px;color:{th["tip_muted"]};margin-bottom:6px;font-variant-numeric:tabular-nums}}
  .ed-div{{border-top:1px solid rgba(148,163,184,0.28);padding-top:6px;display:grid;grid-template-columns:1fr 1fr;gap:3px 10px;
    font-size:12px;text-align:left;font-variant-numeric:tabular-nums}}
  .ed-mk{{color:{th["tip_muted"]}}}
  .ed-mv{{color:{th["tip_ink"]};font-weight:700;text-align:right}}

  @media (max-width: 960px){{
    html,body,.cockpit{{height:auto;overflow:auto}}
    .cockpit{{grid-template-columns:1fr}}
    .svg-wrap{{height:430px}}
  }}
{ffff_css}
</style>
</head>
<body>
<div class="cockpit" id="cockpit">
  <div class="main-card">
    <div class="top-bar">
      <div>
        <h2 class="t-title">{ic["target"]}Tactical Dominance &amp; Diversity Level</h2>
        <div class="t-sub" id="subMeta">Proportional tactic share vs. normalized Shannon entropy across primary named attack methods</div>
      </div>
      <div class="ctrl-pair">
        <div class="seg" id="segEnt">
          <button type="button" data-e="countries" class="on">Top Countries</button>
          <button type="button" data-e="regions">World Regions</button>
        </div>
        <div class="seg" id="segMet">
          <button type="button" data-m="incidents" class="on">Incidents</button>
          <button type="button" data-m="fatalities">Fatalities</button>
        </div>
      </div>
    </div>
    <div class="svg-wrap" id="svgWrap">
      <svg id="domSvg" viewBox="0 0 820 515" preserveAspectRatio="xMidYMid meet" role="img" aria-label="Tactical Dominance and Shannon Diversity Level"></svg>
    </div>
  </div>

  <aside class="side-rail">
    <div class="side-box">
      <div class="s-hdr">{ic["key"]}Tactic Highlight Legend</div>
      <div class="s-sub">Click any Attack Method to isolate its dominance pattern &amp; connecting Bezier threads.</div>
      <div class="tac-grid" id="tacGrid"></div>
      <div class="tier-key">
        <div class="tk-row"><span class="tk-dot" style="background:{th["gold"]}"></span><span><b>Monopoly (&ge; 50%)</b> / Low Diversity (&lt; 55%)</span></div>
        <div class="tk-row"><span class="tk-dot" style="background:{th["coral"]}"></span><span><b>Moderate (15&ndash;49%)</b> / High Diversity (&ge; 55%)</span></div>
        <div class="tk-row"><span class="tk-dot" style="background:{th["terracotta"]}"></span><span><b>Fragmented (&lt; 15%)</b> minor tactic share</span></div>
      </div>
    </div>
    <div class="insights-col" id="insCol"></div>
  </aside>
</div>
<div class="ed-tip" id="edTip"></div>

<script>
(function() {{
  const P = {safe_payload};
  const TH = {safe_th};
  const INS_IC = {ins_ic};
  const NS = "http://www.w3.org/2000/svg";

  const svg = document.getElementById("domSvg");
  const tacGrid = document.getElementById("tacGrid");
  const insCol = document.getElementById("insCol");
  const edTip = document.getElementById("edTip");

  if (P.empty) {{
    document.getElementById("cockpit").innerHTML = '<div style="grid-column:1/-1;margin:auto;text-align:center;color:' + TH.text2 + '"><h3>No tactical breakdown available</h3><p>Widen your filter selection to view Dominance vs. Diversity metrics.</p></div>';
    return;
  }}

  let entMode = "countries";
  let metMode = "incidents";
  let selectedTactic = null;
  let hoveredEntity = null;
  let pinnedEntName = null;  // clicked country/region bar: live KPI cross-filter (click again to clear)

  function curEntities() {{
    const ds = P.datasets[`${{entMode}}_${{metMode}}`];
    return (ds && ds.entities) || [];
  }}
  function pinnedIdx() {{
    if (pinnedEntName === null) return null;
    const i = curEntities().findIndex(e => e.name === pinnedEntName);
    return i >= 0 ? i : null;
  }}
  function xfSync() {{
    if (!window.AEGIS_XF) return;
    const C = [], L = [];
    if (selectedTactic !== null && P.tactics[selectedTactic]) {{
      C.push({{ dim: "attack", in: [P.tactics[selectedTactic].name] }});
      L.push(P.tactics[selectedTactic].short);
    }}
    if (pinnedEntName !== null) {{
      C.push({{ dim: entMode === "regions" ? "region" : "country", in: [pinnedEntName] }});
      L.push(pinnedEntName);
    }}
    window.AEGIS_XF.sync(C, L.join(" · "));
  }}

  function el(tag, attrs, parent) {{
    const n = document.createElementNS(NS, tag);
    for (const [k, v] of Object.entries(attrs || {{}})) n.setAttribute(k, v);
    if (parent) parent.appendChild(n);
    return n;
  }}
  function esc(s) {{ return String(s ?? "").replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;"); }}
  function fmtInt(v) {{ return v === null || v === undefined ? "n/a" : Math.round(v).toLocaleString("en-US"); }}

  function positionTip(ev) {{
    edTip.style.display = "block";
    const pad = 10, w = edTip.offsetWidth || 210, h = edTip.offsetHeight || 190;
    let x = ev.clientX + 16, y = ev.clientY - h * 0.48;
    if (x + w + pad > window.innerWidth) x = ev.clientX - w - 16;
    if (y + h + pad > window.innerHeight) y = window.innerHeight - h - pad;
    if (y < pad) y = pad;
    edTip.style.left = Math.max(pad, x) + "px";
    edTip.style.top = y + "px";
  }}
  function hideTip() {{ edTip.style.display = "none"; }}

  function showBubbleTip(b, ev) {{
    const unit = metMode === "fatalities" ? "fatalities" : "incidents";
    const cpiStr = b.cas_per_inc !== null ? b.cas_per_inc.toFixed(2) : "n/a";
    const fStr = b.fat_per_inc !== null ? b.fat_per_inc.toFixed(2) : "n/a";
    edTip.innerHTML = `
      <div class="ed-l1"><b>${{esc(b.tactic_short)}}</b> tactic dominance in</div>
      <div class="ed-l2">${{esc(b.entity)}}</div>
      <div class="ed-is">is</div>
      <div class="ed-pct">${{b.dom_pct.toFixed(1)}}%</div>
      <div class="ed-sub">${{fmtInt(b.val)}} of ${{fmtInt(b.entity_total)}} ${{unit}}</div>
      <div class="ed-div">
        <span class="ed-mk">Diversity Score:</span><span class="ed-mv">${{b.div_pct.toFixed(1)}}%</span>
        <span class="ed-mk">Rank:</span><span class="ed-mv">#${{b.rank}}</span>
        <span class="ed-mk">Avg Cas/Inc:</span><span class="ed-mv">${{cpiStr}}</span>
        <span class="ed-mk">Fatalities/Inc:</span><span class="ed-mv">${{fStr}}</span>
      </div>`;
    positionTip(ev);
  }}

  function showBarTip(e, ev) {{
    const unit = metMode === "fatalities" ? "Fatalities" : "Incidents";
    const cpiStr = e.cas_per_inc !== null ? e.cas_per_inc.toFixed(2) : "n/a";
    edTip.innerHTML = `
      <div class="ed-l1"><b>Tactical Diversity Level</b> for</div>
      <div class="ed-l2">${{esc(e.name)}}</div>
      <div class="ed-is">is</div>
      <div class="ed-pct">${{e.diversity_pct.toFixed(1)}}%</div>
      <div class="ed-sub">Shannon index H / ln(8)</div>
      <div class="ed-div">
        <span class="ed-mk">Peak Tactic:</span><span class="ed-mv">${{esc(e.top_tactic)}} (${{e.max_dominance_pct}}%)</span>
        <span class="ed-mk">${{unit}}:</span><span class="ed-mv">${{fmtInt(e.metric_total)}}</span>
        <span class="ed-mk">Volume Rank:</span><span class="ed-mv">#${{e.rank}}</span>
        <span class="ed-mk">Avg Cas/Inc:</span><span class="ed-mv">${{cpiStr}}</span>
      </div>`;
    positionTip(ev);
  }}

  function renderTacButtons() {{
    tacGrid.innerHTML = "";
    P.tactics.forEach(t => {{
      const b = document.createElement("button");
      b.type = "button";
      b.className = "tac-btn" + (selectedTactic === t.idx ? " on" : "");
      b.textContent = t.short;
      b.title = t.name;
      b.addEventListener("click", () => {{
        selectedTactic = selectedTactic === t.idx ? null : t.idx;
        renderTacButtons();
        applyFocus();
      }});
      tacGrid.appendChild(b);
    }});
  }}

  function renderInsights(ins) {{
    insCol.innerHTML = "";
    const cards = [];
    if (ins.monopoly) {{
      cards.push({{
        k: "Highest Single-Tactic Monopoly",
        v: `${{ins.monopoly.entity}} (${{ins.monopoly.pct}}%)`,
        c: TH.gold,
        d: `Dominated by ${{ins.monopoly.tactic}} share across reported named tactics.`,
      }});
    }}
    if (ins.diversity) {{
      cards.push({{
        k: "Highest Multi-Tactic Diversity",
        v: `${{ins.diversity.entity}} (${{ins.diversity.pct}}%)`,
        c: TH.coral,
        d: `Broadest Shannon balance across tactics (top share ${{ins.diversity.tactic}}).`,
      }});
    }}
    if (ins.corr) {{
      const dir = ins.corr.rho >= 0 ? "positive" : "negative";
      cards.push({{
        k: `Dominance vs. Lethality (n=${{ins.corr.n}})`,
        v: `Spearman \u03c1 = ${{ins.corr.rho >= 0 ? "+" : ""}}${{ins.corr.rho.toFixed(2)}}`,
        c: TH.platinum,
        d: `${{dir.charAt(0).toUpperCase() + dir.slice(1)}} rank link (p=${{ins.corr.p.toFixed(3)}}) between peak dominance and fatalities/inc.`,
      }});
    }} else if (P.stat_badges && P.stat_badges.length) {{
      cards.push({{
        k: "Global Statistical Context",
        v: P.stat_badges[0].stat,
        c: TH.text,
        d: `${{P.stat_badges[0].name}} computed over valid GTD counts.`,
      }});
    }}
    cards.forEach(cd => {{
      const d = document.createElement("div");
      d.className = "ins-card";
      d.style.setProperty("--acc", cd.c);
      d.innerHTML = `<div class="ins-k">${{INS_IC}}${{esc(cd.k)}}</div><div class="ins-v" style="color:${{cd.c}}">${{esc(cd.v)}}</div><div class="ins-d">${{esc(cd.d)}}</div>`;
      insCol.appendChild(d);
    }});
  }}

  function renderChart() {{
    const ds = P.datasets[`${{entMode}}_${{metMode}}`];
    const ents = ds.entities || [];
    const bubs = ds.bubbles || [];
    const maxB = ds.max_bubble || 1;
    renderInsights(ds.insights || {{}});

    document.getElementById("subMeta").textContent =
      `Showing top ${{ents.length}} ${{entMode}} by ${{metMode}} (${{P.total_named.toLocaleString("en-US")}} named incidents; excl. ${{P.unknown_attacks.toLocaleString("en-US")}} Unknown)`;

    svg.innerHTML = "";
    if (!ents.length) return;

    const x0 = 48, x1 = 798;
    const topY0 = 38, topY1 = 216;
    const botY0 = 338, botY1 = 488;
    const nE = ents.length;
    const colW = (x1 - x0) / nE;
    const barW = Math.max(14, Math.min(34, colW * 0.54));

    // Upper Tier Label & Grid (Tactical Dominance 0% - 100%)
    const tH1 = el("text", {{ x: x0, y: 21, fill: TH.text, "font-size": "14", "font-weight": "800" }}, svg);
    tH1.textContent = "Tactical Dominance";
    [[100, topY0], [50, (topY0 + topY1) / 2], [0, topY1]].forEach(([pct, y]) => {{
      el("line", {{ x1: x0, y1: y.toFixed(1), x2: x1, y2: y.toFixed(1), stroke: TH.grid, "stroke-width": "0.9", "stroke-dasharray": "2,3" }}, svg);
      const lb = el("text", {{ x: x0 - 6, y: (y + 3.8).toFixed(1), "text-anchor": "end", fill: TH.text3, "font-size": "11", "font-weight": "600" }}, svg);
      lb.textContent = pct + "%";
    }});

    // Lower Tier Label & Grid (Diversity Level 0% - 100%)
    const tH2 = el("text", {{ x: x0, y: 318, fill: TH.text, "font-size": "14", "font-weight": "800" }}, svg);
    tH2.textContent = "Diversity Level";
    [[100, botY0], [50, (botY0 + botY1) / 2], [0, botY1]].forEach(([pct, y]) => {{
      el("line", {{ x1: x0, y1: y.toFixed(1), x2: x1, y2: y.toFixed(1), stroke: TH.grid, "stroke-width": "0.9", "stroke-dasharray": "2,3" }}, svg);
      const lb = el("text", {{ x: x0 - 6, y: (y + 3.8).toFixed(1), "text-anchor": "end", fill: TH.text3, "font-size": "11", "font-weight": "600" }}, svg);
      lb.textContent = pct + "%";
    }});

    const gThreads = el("g", {{ id: "gThreads" }}, svg);
    const gBars = el("g", {{ id: "gBars" }}, svg);
    const gBubbles = el("g", {{ id: "gBubbles" }}, svg);

    // Coordinate helpers
    const colX = (idx) => x0 + (idx + 0.5) * colW;
    const entTopBarY = ents.map(e => botY1 - (e.diversity_pct / 100.0) * (botY1 - botY0));

    // Draw Lower-Tier Shannon Diversity Bars + X-axis Entity Codes
    ents.forEach((e, idx) => {{
      const cx = colX(idx);
      const by = entTopBarY[idx];
      const bh = Math.max(3, botY1 - by);
      const col = e.diversity_pct >= 55.0 ? TH.coral : TH.gold;

      const rect = el("rect", {{
        x: (cx - barW / 2).toFixed(1), y: by.toFixed(1), width: barW.toFixed(1), height: bh.toFixed(1),
        rx: "2", fill: col, "fill-opacity": "0.94", class: "div-bar", "data-ent": idx,
      }}, gBars);

      const xLbl = el("text", {{
        x: cx.toFixed(1), y: (botY1 + 17).toFixed(1), "text-anchor": "middle", fill: TH.text2,
        "font-size": "11", class: "x-lbl", "data-ent": idx,
      }}, gBars);
      xLbl.textContent = e.code;

      [rect, xLbl].forEach(node => {{
        node.style.cursor = "pointer";
        node.addEventListener("mouseenter", () => {{ hoveredEntity = idx; applyFocus(); }});
        node.addEventListener("mousemove", (ev) => showBarTip(e, ev));
        node.addEventListener("mouseleave", () => {{ hoveredEntity = null; hideTip(); applyFocus(); }});
        node.addEventListener("click", () => {{
          pinnedEntName = pinnedEntName === e.name ? null : e.name;
          applyFocus();
        }});
      }});
    }});

    // Sort bubbles so smaller niche dots render crisply on top of huge dominance bubbles
    const sortedBubs = [...bubs].sort((a, b) => b.val - a.val);
    sortedBubs.forEach(b => {{
      const cx = colX(b.e_idx);
      const cy = topY1 - (b.dom_pct / 100.0) * (topY1 - topY0);
      const by = entTopBarY[b.e_idx];
      const r = 2.4 + 21.5 * Math.sqrt(Math.max(b.val, 0) / maxB);
      const col = b.tier === 2 ? TH.gold : (b.tier === 1 ? TH.coral : TH.terracotta);

      // Sweeping graceful Bezier harp-string thread connecting upper pupil -> lower Diversity Bar crown
      const bow = (b.lane - 3.5) * 11.5;
      const spread = (b.e_idx % 2 === 0 ? 1 : -1) * Math.min(26, Math.abs(by - cy) * 0.14);
      const c1x = cx + bow * 0.8 + spread * 0.45;
      const c1y = cy + (by - cy) * 0.36;
      const c2x = cx - bow * 0.55 - spread * 0.35;
      const c2y = cy + (by - cy) * 0.72;
      const threadD = `M${{cx.toFixed(1)}},${{cy.toFixed(1)}}C${{c1x.toFixed(1)}},${{c1y.toFixed(1)}} ${{c2x.toFixed(1)}},${{c2y.toFixed(1)}} ${{cx.toFixed(1)}},${{by.toFixed(1)}}`;

      el("path", {{
        d: threadD, stroke: col, opacity: "0.28",
        class: "thread", "data-ent": b.e_idx, "data-lane": b.lane,
      }}, gThreads);

      const grp = el("g", {{ class: "bubble", "data-ent": b.e_idx, "data-lane": b.lane }}, gBubbles);
      el("circle", {{
        cx: cx.toFixed(1), cy: cy.toFixed(1), r: r.toFixed(2),
        fill: col, "fill-opacity": "0.82", stroke: col, "stroke-width": "1", "stroke-opacity": "1",
      }}, grp);
      // Signature dark center pupil dot matching Reference 2
      el("circle", {{
        cx: cx.toFixed(1), cy: cy.toFixed(1), r: Math.max(1.0, Math.min(2.3, r * 0.14)).toFixed(2),
        fill: TH.pupil, "pointer-events": "none",
      }}, grp);

      grp.addEventListener("mouseenter", () => {{ hoveredEntity = b.e_idx; applyFocus(); }});
      grp.addEventListener("mousemove", (ev) => showBubbleTip(b, ev));
      grp.addEventListener("mouseleave", () => {{ hoveredEntity = null; hideTip(); applyFocus(); }});
      grp.addEventListener("click", () => {{
        selectedTactic = selectedTactic === b.lane ? null : b.lane;
        renderTacButtons();
        applyFocus();
      }});
    }});

    applyFocus();
  }}

  function applyFocus() {{
    const tFoc = selectedTactic;
    const eFoc = hoveredEntity !== null ? hoveredEntity : pinnedIdx();
    xfSync();
    document.querySelectorAll(".bubble, .thread").forEach(n => {{
      const ne = Number(n.dataset.ent), nl = Number(n.dataset.lane);
      const matchT = tFoc === null || nl === tFoc;
      const matchE = eFoc === null || ne === eFoc;
      if (matchT && matchE) {{
        n.classList.remove("dimmed");
        if (n.classList.contains("thread") && (tFoc !== null || eFoc !== null)) n.classList.add("lit-thread");
        else n.classList.remove("lit-thread");
      }} else {{
        n.classList.add("dimmed");
        n.classList.remove("lit-thread");
      }}
    }});
    document.querySelectorAll(".div-bar, .x-lbl").forEach(n => {{
      const ne = Number(n.dataset.ent);
      if (eFoc === null || ne === eFoc) n.classList.remove("dimmed");
      else n.classList.add("dimmed");
    }});
  }}

  document.querySelectorAll("#segEnt button").forEach(btn => {{
    btn.addEventListener("click", () => {{
      if (entMode !== btn.dataset.e) pinnedEntName = null;  // a country pin does not carry over to regions
      entMode = btn.dataset.e;
      document.querySelectorAll("#segEnt button").forEach(x => x.classList.toggle("on", x === btn));
      renderChart();
    }});
  }});
  document.querySelectorAll("#segMet button").forEach(btn => {{
    btn.addEventListener("click", () => {{
      metMode = btn.dataset.m;
      document.querySelectorAll("#segMet button").forEach(x => x.classList.toggle("on", x === btn));
      renderChart();
    }});
  }});

  renderTacButtons();
  renderChart();
}})();
</script>
</body>
</html>"""


def render_tactical_dominance(ctx: Any, stretch_height: bool = True) -> None:
    """Streamlit wrapper rendering 'Tactical Dominance vs. Diversity Level' on Analysis."""
    import crossfilter

    payload = cached_tactical_payload(ctx.sel)
    html_doc = crossfilter.instrument(render_tactical_dominance_html(payload, mode=ctx.mode, stretch_height=stretch_height))
    st.iframe(
        html_doc,
        width="stretch",
        height="stretch" if stretch_height else "content",
        alt="Tactical Dominance vs. Diversity Level",
    )
