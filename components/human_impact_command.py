"""Human Impact Command Center (`views/human_impact.py`).

Unifies all 4 casualty intelligence zones inside a strict 100vh Zero-Scroll cockpit
connected via a vectorized 4D sparse cube (Year x Severity Band x Attack Method x Suicide):
1. Fatalities vs. Injuries Trajectory (Counts | Fatality Rate %, 2012 GTD shift, explicit 2017)
2. Severity Pareto & Concentration (0, 1, 2-4, 5-9, 10-49, 50+ bars + Amber cumulative curve)
3. Casualty Anatomy by Attack Method (stacked Fatalities + Injuries, Unknown isolated at bottom)
4. Suicide Lethality Multiplier Engine (Mean Fatalities, Mean Casualties, 10+ Rate & disproportionate share)

Zero external CDNs. Unknown counts are never turned into zero.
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
from components.tactical_command_matrix import format_tactic_target

ATTACK_ORDER: tuple[str, ...] = (
    "Bombing/Explosion",
    "Armed Assault",
    "Hostage Taking (Kidnapping)",
    "Assassination",
    "Facility/Infrastructure Attack",
    "Unarmed Assault",
    "Hostage Taking (Barricade Incident)",
    "Hijacking",
    "Unknown",
)
SEVERITY_BANDS: tuple[str, ...] = ("0", "1", "2–4", "5–9", "10–49", "50+")

_THEMES: dict[str, dict[str, str]] = {
    "dark": {
        "bg": "#050C18",
        "panel": "rgba(10, 22, 42, 0.86)",
        "card": "rgba(10, 22, 42, 0.92)",
        "raised": "#0F213D",
        "raised2": "#162D50",
        "line": "rgba(56, 189, 248, 0.20)",
        "line2": "rgba(56, 189, 248, 0.36)",
        "text": "#F8FAFC",
        "text2": "#CBD5E1",
        "text3": "#94A3B8",
        "red": "#F43F5E",
        "red_tint": "rgba(244, 63, 94, 0.16)",
        "cyan": "#2DD4BF",
        "blue": "#0EA5E9",
        "amber": "#38BDF8",
        "violet": "#A78BFA",
        "platinum": "#E2E8F0",
        "indigo": "#0EA5E9",
        "tip_bg": "#0B1A30",
        "tip_border": "#38BDF8",
        "tip_text": "#F8FAFC",
        "tip_muted": "#94A3B8",
        "seg_on_bg": "linear-gradient(180deg, #1EA4EE, #0284C7)",
        "seg_on_fg": "#FFFFFF",
        "shadow": "0 8px 26px rgba(2, 8, 20, 0.42), inset 0 1px 0 rgba(56, 189, 248, 0.14)",
    },
    "light": {
        "bg": "#F4F5FB",
        "panel": "#FFFFFF",
        "card": "#FFFFFF",
        "raised": "#F1F5FA",
        "raised2": "#E2E8F0",
        "line": "rgba(15, 23, 42, 0.13)",
        "line2": "rgba(15, 23, 42, 0.24)",
        "text": "#0F172A",
        "text2": "#334155",
        "text3": "#64748B",
        "red": "#E11D48",
        "red_tint": "#FFE4E6",
        "cyan": "#0D9488",
        "blue": "#0284C7",
        "amber": "#0284C7",
        "violet": "#7C3AED",
        "platinum": "#334155",
        "indigo": "#0284C7",
        "tip_bg": "#0B1A30",
        "tip_border": "#38BDF8",
        "tip_text": "#F8FAFC",
        "tip_muted": "#94A3B8",
        "seg_on_bg": "linear-gradient(180deg, #0EA5E9, #0284C7)",
        "seg_on_fg": "#FFFFFF",
        "shadow": "0 2px 12px rgba(15, 23, 42, 0.06)",
    },
}
# Dark mode is re-skinned from the single MATTE token source (theme.py): zero neon, matte obsidian.
_THEMES["dark"] = theme.matte_overlay(_THEMES["dark"])
# Zero-yellow mandate: accent role -> ice-cyan, active pills -> AEGIS Electric Blue
_THEMES["dark"].update({"amber": "#38BDF8", "seg_on_bg": "linear-gradient(180deg, #1EA4EE, #0284C7)", "seg_on_fg": "#FFFFFF"})


# ffff Batch 2 skin extras (dark only): inner smoked-glass cards, metallic pills, cool table type.
_HI_FFFF = """
.mult-card,.comp-btn,.prop-strip{background:linear-gradient(180deg, rgba(20,38,66,0.62), rgba(7,15,30,0.78)) !important;
  border:1px solid rgba(125,160,210,0.22) !important;box-shadow:inset 0 1px 0 rgba(255,255,255,0.06) !important}
.comp-btn:hover,.comp-btn.active{border-color:rgba(244,63,94,0.70) !important;box-shadow:0 0 12px rgba(244,63,94,0.20), inset 0 1px 0 rgba(255,255,255,0.06) !important}
.comp-btn.other:hover,.comp-btn.other.active{border-color:rgba(45,212,191,0.70) !important;box-shadow:0 0 12px rgba(45,212,191,0.20), inset 0 1px 0 rgba(255,255,255,0.06) !important}
.mult-x{font-weight:600 !important;font-size:clamp(14px, 1.35vw, 20px) !important}
.mult-l,.comp-t{font-weight:500 !important}
.anat-name{font-weight:500 !important;font-size:clamp(11px, .95vw, 13.5px) !important}
.anat-num{font-weight:500 !important}
.anat-pill{font-weight:500 !important}
.anat-row:hover,.anat-row.active{background:linear-gradient(90deg, rgba(56,189,248,0.14), rgba(56,189,248,0.02)) !important}
.hi-ribbon{flex-basis:clamp(34px, 5vh, 44px) !important}
.btn-rst{background:rgba(9,20,38,0.92) !important;border-color:rgba(125,160,210,0.30) !important}
"""


def _safe_json(obj: Any) -> str:
    return (
        json.dumps(obj, separators=(",", ":"), allow_nan=False)
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("&", "\\u0026")
    )


def prepare_human_impact_payload(
    fdf: pd.DataFrame,
    years_range: tuple[int, int] = (2000, 2017),
) -> dict[str, Any]:
    """Aggregate filtered GTD incidents into a 4D sparse cube for Human Impact cross-filtering."""
    y0, y1 = int(years_range[0]), int(years_range[1])
    years = list(range(y0, y1 + 1))

    if fdf.empty:
        return {
            "empty": True,
            "years": years,
            "bands": list(SEVERITY_BANDS),
            "attacks": [],
            "kpis": {"incidents": 0, "fatalities": None, "injuries": None, "fatCov": 0.0, "injCov": 0.0},
            "baseMedians": {"suicKill": None, "suicInj": None, "otherKill": None, "otherInj": None},
            "cube": [],
        }

    kp = core.kpis(fdf)
    kv = fdf["nkill_v"].to_numpy(dtype=np.float64)
    wv = fdf["nwound_v"].to_numpy(dtype=np.float64)
    k_ok = np.isfinite(kv)
    w_ok = np.isfinite(wv)
    c_ok = k_ok | w_ok

    b_idx = np.full(len(fdf), 6, dtype=np.int8)  # 6 = unknown nkill_v (never treated as 0)
    b_idx[k_ok & (kv == 0)] = 0
    b_idx[k_ok & (kv == 1)] = 1
    b_idx[k_ok & (kv >= 2) & (kv <= 4)] = 2
    b_idx[k_ok & (kv >= 5) & (kv <= 9)] = 3
    b_idx[k_ok & (kv >= 10) & (kv <= 49)] = 4
    b_idx[k_ok & (kv >= 50)] = 5

    att_map = {a: i for i, a in enumerate(ATTACK_ORDER)}
    a_idx = fdf["attacktype1_txt"].astype(str).map(att_map).fillna(8).astype(np.int8).to_numpy()
    y_idx = np.clip(fdf["iyear"].to_numpy(dtype=np.int16) - y0, 0, max(len(years) - 1, 0)).astype(np.int16)
    s_flag = (pd.to_numeric(fdf["suicide"], errors="coerce").fillna(0).to_numpy() == 1).astype(np.int8)

    cube_df = pd.DataFrame({
        "y": y_idx,
        "b": b_idx,
        "a": a_idx,
        "s": s_flag,
        "k": np.where(k_ok, kv, 0.0),
        "kk": k_ok.astype(np.int32),
        "w": np.where(w_ok, wv, 0.0),
        "wk": w_ok.astype(np.int32),
        "ck": c_ok.astype(np.int32),
        "ten": (k_ok & (kv >= 10)).astype(np.int32),
    })

    grp = cube_df.groupby(["y", "b", "a", "s"], observed=True, sort=False).agg(
        n=("k", "size"),
        k=("k", "sum"),
        kk=("kk", "sum"),
        w=("w", "sum"),
        wk=("wk", "sum"),
        ten=("ten", "sum"),
        ck=("ck", "sum"),
    )
    cube = [
        [int(y), int(b), int(a), int(s), int(r.n), int(round(r.k)), int(r.kk), int(round(r.w)), int(r.wk), int(r.ten), int(r.ck)]
        for (y, b, a, s), r in grp.iterrows()
    ]

    sc = core.suicide_compare(fdf)
    def _med(row_name: str, col_name: str) -> int | None:
        if row_name not in sc.index:
            return None
        v = sc.loc[row_name, col_name]
        return int(round(float(v))) if pd.notna(v) else None

    return {
        "empty": False,
        "years": years,
        "bands": list(SEVERITY_BANDS),
        "attacks": [
            {"id": i, "raw": a, "short": format_tactic_target(a, "Other")[0] if a != "Unknown" else "Unknown"}
            for i, a in enumerate(ATTACK_ORDER)
        ],
        "kpis": {
            "incidents": int(kp.incidents),
            "fatalities": int(kp.fatalities) if kp.fatalities is not None else None,
            "injuries": int(kp.injuries) if kp.injuries is not None else None,
            "fatCov": round(100.0 * (kp.fatalities_cov or 0.0), 1),
            "injCov": round(100.0 * (kp.injuries_cov or 0.0), 1),
        },
        "baseMedians": {
            "suicKill": _med("Suicide attacks", "fatal_median"),
            "suicInj": _med("Suicide attacks", "injury_median"),
            "otherKill": _med("Other attacks", "fatal_median"),
            "otherInj": _med("Other attacks", "injury_median"),
        },
        "cube": cube,
    }


@st.cache_data(show_spinner=False, max_entries=32)
def cached_human_impact_payload(sel: core.Selection) -> dict[str, Any]:
    """Compute and cache the Human Impact sparse cube for the global Selection."""
    import ui

    return prepare_human_impact_payload(ui.selected(sel), years_range=sel.years)


def render_human_impact_html(
    payload: dict[str, Any],
    mode: str = "dark",
    stretch_height: bool = True,
) -> str:
    """Render the self-contained 100vh Human Impact Command Center HTML."""
    mode_norm = "light" if str(mode).lower() == "light" else "dark"
    th = _THEMES[mode_norm]
    safe_payload = _safe_json(payload)
    safe_th = _safe_json(th)
    box_css = "width:100%;height:100%;overflow:hidden;" if stretch_height else "width:100%;min-height:600px;"

    suic_n = sum(r[4] for r in payload.get("cube", []) if r[3] == 1)
    tot_n = max(payload.get("kpis", {}).get("incidents", 0), 1)
    suic_pct = 100.0 * suic_n / tot_n
    non_pct = 100.0 - suic_pct
    ic = {k: theme.micro_icon(k, tone="steel") for k in ("trend", "pareto", "anatomy", "flame")}
    ffff_css = skin_ffff.batch2_css(".zone,.hi-ribbon", ".zhdr", ".ztitle", ".zsub,.crumbs", _HI_FFFF) if mode_norm == "dark" else ""

    return f"""<!DOCTYPE html>
<html lang="en" data-theme="{mode_norm}">
<head>
<meta charset="utf-8"/>
<style>
  *,*::before,*::after{{box-sizing:border-box;margin:0;padding:0}}
  html,body{{{box_css}background:transparent;color:{th["text"]};
    font-family:'Instrument Sans','Segoe UI Variable','Segoe UI',system-ui,-apple-system,sans-serif;
    user-select:none;-webkit-font-smoothing:antialiased}}

  #hiCockpit{{width:100%;height:100%;display:flex;flex-direction:column;gap:8px;overflow:hidden;background:transparent}}

  /* Slim Top Filter Ribbon */
  .hi-ribbon{{flex:0 0 34px;min-height:34px;display:flex;align-items:center;justify-content:space-between;gap:10px;
    padding:0 12px;background:{th["panel"]};border:1px solid {th["line"]};border-radius:10px;box-shadow:{th["shadow"]};}}
  .seg{{display:inline-flex;background:{th["raised"]};border:1px solid {th["line"]};border-radius:8px;padding:2px;gap:2px}}
  .seg button{{border:0;background:transparent;color:{th["text2"]};font:inherit;font-size:11px;font-weight:700;
    padding:2.5px 9px;border-radius:6px;cursor:pointer;white-space:nowrap;transition:all .14s}}
  .seg button:hover:not(.on){{color:{th["text"]}}}
  .seg button.on{{background:{th["seg_on_bg"]};color:{th["seg_on_fg"]};box-shadow:inset 0 0 0 1px rgba(125,211,252,0.50)}}
  .crumbs{{display:flex;align-items:center;gap:6px;font-size:11px;color:{th["text3"]};min-width:0;overflow:hidden}}
  .crumbs span{{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}
  .crumb-pill{{display:inline-flex;align-items:center;gap:4px;padding:2px 8px;border-radius:99px;
    background:{th["red_tint"]};border:1px solid rgba(239,68,68,0.40);color:{th["red"]};
    font-weight:750;font-size:11px;cursor:pointer;white-space:nowrap;flex:0 0 auto}}
  .btn-rst{{border:1px solid {th["line2"]};background:{th["raised"]};color:{th["text"]};font:inherit;font-size:11px;
    font-weight:750;padding:2px 9px;border-radius:6px;cursor:pointer;display:none;white-space:nowrap}}
  .btn-rst.show{{display:inline-flex}}

  /* 4-Zone Grid (Zero-Scroll 100vh) */
  .hi-grid{{flex:1 1 0;min-height:0;display:grid;grid-template-rows:minmax(0,50fr) minmax(0,50fr);gap:7px;overflow:hidden}}
  .hi-top{{display:grid;grid-template-columns:minmax(0,55fr) minmax(0,45fr);gap:7px;min-height:0;overflow:hidden}}
  .hi-bot{{display:grid;grid-template-columns:minmax(0,55fr) minmax(0,45fr);gap:7px;min-height:0;overflow:hidden}}
  .zone{{background:{th["panel"]};border:1px solid {th["line"]};border-radius:10px;display:flex;flex-direction:column;
    min-height:0;min-width:0;overflow:hidden;box-shadow:{th["shadow"]};transition:border-color .18s ease}}
  .zone:hover{{border-color:rgba(56, 189, 248,0.42)}}
  .zhdr{{flex:0 0 auto;display:flex;align-items:center;justify-content:space-between;gap:8px;
    padding:6px 12px 5px;border-bottom:1px solid {th["line"]};background:{th["card"]}}}
  .ztitle-w{{display:flex;align-items:baseline;gap:8px;min-width:0;overflow:hidden}}
  .ztitle{{font-size:13.5px;font-weight:800;letter-spacing:.01em;color:{th["text"]};white-space:nowrap;display:inline-flex;align-items:center;gap:7px}}
  .ztitle::before{{content:"";display:inline-block;width:3px;height:13px;border-radius:2px;background:{th["amber"]};flex:none}}
  .zsub{{font-size:11px;color:{th["text3"]};white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}
  .zbody{{flex:1 1 0;min-height:0;padding:4px 10px 6px;position:relative;overflow:hidden}}
  .zbody svg{{display:block;width:100%;height:100%}}

  /* Zone 3: Casualty Anatomy by Attack Method */
  .anat-list{{flex:1 1 0;min-height:0;display:grid;grid-auto-rows:minmax(0,1fr);align-content:stretch;
    padding:3px 11px 6px;gap:1px;overflow:hidden}}
  .anat-row{{display:grid;grid-template-columns:116px minmax(0,1fr) 54px 56px 46px;align-items:center;gap:8px;
    padding:0 6px;min-height:0;border-radius:6px;cursor:pointer;transition:background .12s,opacity .14s;font-size:11px}}
  .anat-row:hover,.anat-row.active{{background:{th["raised"]}}}
  .anat-row.dim{{opacity:.28}}
  .anat-row.unk{{border-top:1px dashed {th["line"]};opacity:.82}}
  .anat-name{{font-weight:750;color:{th["text"]};white-space:nowrap}}
  .anat-trk{{height:10px;border-radius:4px;background:{th["raised2"]};display:flex;overflow:hidden}}
  .anat-fat{{height:100%;background:{th["red"]}}}
  .anat-inj{{height:100%;background:{th["cyan"]}}}
  .anat-num{{text-align:right;font-variant-numeric:tabular-nums;font-weight:750;color:{th["text"]}}}
  .anat-pill{{text-align:center;font-variant-numeric:tabular-nums;font-size:11px;font-weight:800;padding:1px 5px;border-radius:4px}}

  /* Zone 4: Suicide Lethality Multiplier Engine */
  .sui-wrap{{flex:1 1 0;min-height:0;display:flex;flex-direction:column;justify-content:space-between;
    padding:clamp(5px,1vh,9px) 12px clamp(6px,1.2vh,12px);gap:clamp(5px,1vh,9px);overflow:hidden}}
  .mult-row{{display:grid;grid-template-columns:repeat(3,1fr);gap:6px}}
  .mult-card{{background:{th["raised"]};border:1px solid {th["line"]};border-radius:8px;padding:clamp(3px,.7vh,6px) 8px;text-align:center;box-shadow:{th["shadow"]}}}
  .mult-x{{font-size:15.5px;font-weight:900;color:{th["amber"]};line-height:1.05;font-variant-numeric:tabular-nums}}
  .mult-l{{font-size:11px;font-weight:750;color:{th["text"]};margin-top:1px}}
  .mult-s{{font-size:11px;color:{th["text3"]};margin-top:1px;font-variant-numeric:tabular-nums}}

  .comp-cards{{display:grid;grid-template-columns:1fr 1fr;gap:9px;flex:1 1 0;min-height:0}}
  .comp-btn{{background:{th["card"]};border:1px solid {th["line"]};border-radius:9px;padding:clamp(5px,.9vh,9px) 11px;display:flex;
    flex-direction:column;justify-content:flex-start;gap:clamp(3px,.6vh,6px);cursor:pointer;text-align:left;font:inherit;color:inherit;min-height:0;overflow:hidden;
    transition:border-color 150ms ease,background-color 150ms ease}}
  .comp-btn:hover,.comp-btn.active{{border-color:{th["red"]};background:{th["raised"]}}}
  .comp-btn.other:hover,.comp-btn.other.active{{border-color:{th["cyan"]};background:{th["raised"]}}}
  .comp-hdr{{display:flex;align-items:baseline;justify-content:space-between;gap:4px}}
  .comp-t{{font-size:12px;font-weight:800;color:{th["text"]}}}
  .comp-sh{{font-size:11px;font-weight:750;color:{th["red"]};font-variant-numeric:tabular-nums;white-space:nowrap}}
  .comp-btn.other .comp-sh{{color:{th["cyan"]}}}
  .comp-metrics{{display:grid;grid-template-columns:1fr 1fr;grid-auto-rows:minmax(0,1fr);align-content:space-evenly;column-gap:12px;row-gap:clamp(3px,.6vh,6px);flex:1 1 0;min-height:0}}
  .comp-m-row{{display:flex;flex-direction:column;gap:1.5px}}
  .comp-m-top{{display:flex;justify-content:space-between;gap:6px;font-size:11px;white-space:nowrap}}
  .comp-k{{color:{th["text3"]}}}.comp-v{{font-weight:800;color:{th["text"]};font-variant-numeric:tabular-nums}}
  .comp-bar-trk{{height:4px;border-radius:2px;background:{th["raised2"]};overflow:hidden}}
  .comp-bar-fill{{height:100%;border-radius:2px}}
  /* Narrow cockpits (laptop 1280px): compact multiplier tiles + one-line 'label | bar | value' metric rows, so every label stays whole */
  .mult-row,.comp-btn{{container-type:inline-size}}
  @container (max-width: 470px){{
    .mult-card{{display:flex;flex-wrap:wrap;justify-content:center;align-items:baseline;column-gap:5px;row-gap:0}}
    .mult-l{{margin-top:0}}.mult-s{{flex-basis:100%;margin-top:0}}
  }}
  @container (max-width: 232px){{
    .comp-metrics{{grid-template-columns:minmax(0,1fr);row-gap:2px;align-content:space-evenly}}
    .comp-m-row{{flex-direction:row;align-items:center;gap:6px}}
    .comp-m-top{{display:contents}}
    .comp-k{{order:0;flex:0 0 auto}}.comp-bar-trk{{order:1;flex:1 1 auto;min-width:14px}}.comp-v{{order:2;flex:0 0 auto}}
  }}

  .prop-strip{{display:flex;flex-direction:column;gap:4px;padding:clamp(5px,.9vh,8px) 11px;background:{th["raised"]};border:1px solid {th["line"]};border-radius:8px;flex:0 0 auto}}
  .prop-hdr{{display:flex;flex-wrap:wrap;column-gap:10px;row-gap:1px;justify-content:space-between;font-size:11px;color:{th["text2"]};font-weight:650;font-variant-numeric:tabular-nums}}
  .prop-bars{{display:grid;grid-template-columns:1fr 1fr;gap:8px}}
  .prop-b{{display:flex;flex-direction:column;gap:2px;font-size:11px;color:{th["text3"]}}}
  .prop-trk{{height:5px;border-radius:3px;background:{th["raised2"]};overflow:hidden}}
  .prop-fill{{height:100%;border-radius:3px;background:{th["red"]}}}

  /* Clamped Tooltips (#0B1A30 Obsidian Glass + #38BDF8 Cyan Border) */
  .tip{{position:fixed;display:none;z-index:80;pointer-events:none;min-width:225px;max-width:315px;
    background:{th["tip_bg"]};color:{th["tip_text"]};border:1px solid {th["tip_border"]};border-radius:10px;
    padding:9px 12px;box-shadow:0 12px 28px rgba(0,0,0,0.40);font-size:12px;line-height:1.38;
    font-variant-numeric:tabular-nums}}
  .tip-h{{font-size:13px;font-weight:800;padding-bottom:4px;margin-bottom:5px;border-bottom:1px solid rgba(148,163,184,0.24)}}
  .tip-g{{display:grid;grid-template-columns:auto 1fr;gap:3px 12px;align-items:baseline}}
  .tip-k{{color:{th["tip_muted"]};white-space:nowrap}}
  .tip-v{{font-weight:750;text-align:right;font-variant-numeric:tabular-nums}}

  @media (max-height:560px){{
    .hi-ribbon{{flex-basis:28px;min-height:28px}}
    .anat-row{{padding:2px 5px;font-size:11px;grid-template-columns:108px minmax(0,1fr) 50px 54px 44px}}
    .mult-x{{font-size:14px}}.mult-card{{padding:4px 6px}}.sui-wrap{{padding:6px 10px 12px;gap:6px}}.comp-btn{{padding:6px 9px}}
  }}
{ffff_css}
</style>
</head>
<body>
<div id="hiCockpit">
  <div class="hi-ribbon">
    <div class="seg" id="segSuic">
      <button type="button" class="on" data-s="all">All Attacks ({payload["kpis"]["incidents"]:,})</button>
      <button type="button" data-s="1">Suicide Only ({suic_pct:.1f}%)</button>
      <button type="button" data-s="0">Non-Suicide ({non_pct:.1f}%)</button>
    </div>
    <div class="crumbs" id="crumbBar">
      <span>Active Lens: {payload["kpis"]["incidents"]:,} incidents · Click any Year, Severity Band, Attack Method, or Suicide card</span>
    </div>
    <button type="button" class="btn-rst" id="btnReset">Reset (Esc)</button>
  </div>

  <div class="hi-grid">
    <div class="hi-top">
      <div class="zone" id="zTraj">
        <div class="zhdr">
          <div class="ztitle-w"><span class="ztitle">{ic["trend"]}Fatalities vs. Injuries Trajectory</span><span class="zsub" id="timeCov"></span></div>
          <div class="seg" id="segTimeMode"><button type="button" class="on" data-m="count">Counts</button><button type="button" data-m="rate">Fatality Rate %</button></div>
        </div>
        <div class="zbody" id="zTimeWrap"><svg id="timeSvg"></svg></div>
      </div>

      <div class="zone" id="zPareto">
        <div class="zhdr">
          <div class="ztitle-w"><span class="ztitle">{ic["pareto"]}Severity Pareto &amp; Concentration</span><span class="zsub" id="parSub">Click band to cross-filter</span></div>
        </div>
        <div class="zbody" id="zParWrap"><svg id="parSvg"></svg></div>
      </div>
    </div>

    <div class="hi-bot">
      <div class="zone" id="zAnatomy">
        <div class="zhdr">
          <div class="ztitle-w"><span class="ztitle">{ic["anatomy"]}Casualty Anatomy by Attack Method</span><span class="zsub">Fatalities + Injuries</span></div>
          <div class="zsub">Total · Fat Rate · Cas/Inc</div>
        </div>
        <div class="anat-list" id="anatList"></div>
      </div>

      <div class="zone" id="zSuicide">
        <div class="zhdr">
          <div class="ztitle-w"><span class="ztitle">{ic["flame"]}Suicide Lethality Multiplier Engine</span><span class="zsub">Click card to isolate mode</span></div>
        </div>
        <div class="sui-wrap" id="suiBody"></div>
      </div>
    </div>
  </div>
</div>
<div class="tip" id="tip"></div>

<script>
(function() {{
  const D = {safe_payload};
  const TH = {safe_th};
  const NS = "http://www.w3.org/2000/svg";

  if (D.empty) {{
    document.getElementById("hiCockpit").innerHTML =
      `<div style="display:grid;place-items:center;height:100%;font-size:13px;color:${{TH.text2}}">No incidents match the current filter selection.</div>`;
    return;
  }}

  const st = {{ suic: "all", band: null, att: null, year: null, timeMode: "count" }};
  const fmtInt = v => v == null ? "not reported" : Math.round(v).toLocaleString("en-US");
  const fmtK = v => v >= 100000 ? (v / 1000).toFixed(0) + "K" : (v >= 1000 ? (v / 1000).toFixed(1) + "K" : String(Math.round(v)));
  const esc = s => String(s ?? "").replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;");

  const el = (tag, attrs = {{}}, parent = null) => {{
    const n = document.createElementNS(NS, tag);
    for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, String(v));
    if (parent) parent.appendChild(n);
    return n;
  }};

  const tip = document.getElementById("tip");
  function showTip(ev, title, rows) {{
    tip.innerHTML = `<div class="tip-h">${{esc(title)}}</div><div class="tip-g">${{rows.map(([k, v]) => `<span class="tip-k">${{esc(k)}}</span><span class="tip-v">${{esc(v)}}</span>`).join("")}}</div>`;
    tip.style.display = "block";
    const pad = 10, tw = tip.offsetWidth || 230, thPx = tip.offsetHeight || 140;
    let x = ev.clientX + 14, y = ev.clientY - thPx * 0.4;
    if (x + tw + pad > window.innerWidth) x = ev.clientX - tw - 14;
    if (y + thPx + pad > window.innerHeight) y = window.innerHeight - thPx - pad;
    if (y < pad) y = pad;
    tip.style.left = Math.max(pad, x) + "px";
    tip.style.top = y + "px";
  }}
  function hideTip() {{ tip.style.display = "none"; }}

  function filterRows(skipDim = null) {{
    return D.cube.filter(r => {{
      if (skipDim !== "suic" && st.suic !== "all" && r[3] !== Number(st.suic)) return false;
      if (skipDim !== "band" && st.band !== null && r[1] !== st.band) return false;
      if (skipDim !== "att" && st.att !== null && r[2] !== st.att) return false;
      if (skipDim !== "year" && st.year !== null && (D.years[r[0]]) !== st.year) return false;
      return true;
    }});
  }}

  function renderAll() {{
    const parts = [];
    if (st.suic !== "all") parts.push(`<span class="crumb-pill" data-clr="suic">${{st.suic === "1" ? "Suicide Only" : "Non-Suicide"}} &times;</span>`);
    if (st.year !== null) parts.push(`<span class="crumb-pill" data-clr="year">Year: ${{st.year}} &times;</span>`);
    if (st.band !== null) parts.push(`<span class="crumb-pill" data-clr="band">Band: ${{D.bands[st.band]}} killed &times;</span>`);
    if (st.att !== null) parts.push(`<span class="crumb-pill" data-clr="att">${{esc(D.attacks[st.att].short)}} &times;</span>`);
    const cb = document.getElementById("crumbBar");
    cb.innerHTML = parts.length
      ? parts.join("")
      : `<span>Active Lens: ${{fmtInt(D.kpis.incidents)}} incidents · Click Year, Severity Band, Attack, or Suicide card</span>`;
    cb.querySelectorAll("[data-clr]").forEach(elC => elC.addEventListener("click", () => {{
      const k = elC.dataset.clr;
      if (k === "suic") setSuic("all");
      else if (k === "year") st.year = null;
      else if (k === "band") st.band = null;
      else st.att = null;
      renderAll();
    }}));
    document.getElementById("btnReset").classList.toggle("show", parts.length > 0);

    renderTimeChart();
    renderParetoChart();
    renderAnatomy();
    renderSuicideEngine();
    xfSync();
  }}

  // Live KPI bridge: suicide lens / severity band / attack method / year -> exact clauses for the Top 4 KPI cards
  const BAND_RANGES = [[0, 0], [1, 1], [2, 4], [5, 9], [10, 49], [50, null]];
  function xfSync() {{
    if (!window.AEGIS_XF) return;
    const C = [], L = [];
    if (st.suic === "1") {{ C.push({{ dim: "suicide", in: [1] }}); L.push("Suicide only"); }}
    else if (st.suic === "0") {{ C.push({{ dim: "suicide", not_in: [1] }}); L.push("Non-suicide"); }}
    if (st.year !== null) {{ C.push({{ dim: "year", in: [st.year] }}); L.push(String(st.year)); }}
    if (st.band !== null) {{
      if (st.band < BAND_RANGES.length) C.push({{ dim: "kill", range: BAND_RANGES[st.band] }});
      else C.push({{ dim: "kill", unknown: true }});
      L.push(`${{D.bands[st.band] || "Unreported"}} killed`);
    }}
    if (st.att !== null) {{
      const a = D.attacks[st.att];
      const named = D.attacks.slice(0, D.attacks.length - 1).map(x => x.raw);
      if (st.att === D.attacks.length - 1) C.push({{ dim: "attack", not_in: named }});
      else C.push({{ dim: "attack", in: [a.raw] }});
      L.push(a.short);
    }}
    window.AEGIS_XF.sync(C, L.join(" · "));
  }}

  function renderTimeChart() {{
    const wrap = document.getElementById("zTimeWrap");
    const svg = document.getElementById("timeSvg");
    const W = wrap.clientWidth, H = wrap.clientHeight;
    if (W < 60 || H < 50) return;
    svg.setAttribute("viewBox", `0 0 ${{W}} ${{H}}`);
    svg.innerHTML = "";
    const rows = filterRows("year");

    const nY = D.years.length;
    const byY = Array.from({{ length: nY }}, () => ({{ n: 0, k: 0, kk: 0, w: 0, wk: 0, ck: 0 }}));
    rows.forEach(r => {{ const o = byY[r[0]]; o.n += r[4]; o.k += r[5]; o.kk += r[6]; o.w += r[7]; o.wk += r[8]; o.ck += r[10]; }});

    const totN = byY.reduce((a, b) => a + b.n, 0);
    const totKK = byY.reduce((a, b) => a + b.kk, 0);
    const totWK = byY.reduce((a, b) => a + b.wk, 0);
    document.getElementById("timeCov").textContent = `${{fmtInt(totN)}} inc · Fat ${{totN ? (100 * totKK / totN).toFixed(1) : 0}}% · Inj ${{totN ? (100 * totWK / totN).toFixed(1) : 0}}%`;

    const padL = 46, padR = 14, padT = 24, padB = 24;
    const pW = W - padL - padR, pH = H - padT - padB;
    const xOf = i => nY <= 1 ? padL + pW / 2 : padL + (i / (nY - 1)) * pW;

    const defs = el("defs", {{}}, svg);
    const fg = el("linearGradient", {{ id: "gFatFill", x1: "0%", y1: "0%", x2: "0%", y2: "100%" }}, defs);
    el("stop", {{ offset: "0%", "stop-color": TH.red, "stop-opacity": "0.28" }}, fg);
    el("stop", {{ offset: "100%", "stop-color": TH.red, "stop-opacity": "0.01" }}, fg);

    if (st.timeMode === "count") {{
      el("line", {{ x1: padL, y1: 11, x2: padL + 16, y2: 11, stroke: TH.red, "stroke-width": "2.4" }}, svg);
      el("text", {{ x: padL + 20, y: 15, fill: TH.text, "font-size": "11", "font-weight": "750" }}, svg).textContent = "Reported Fatalities";
      el("line", {{ x1: padL + 146, y1: 11, x2: padL + 162, y2: 11, stroke: TH.cyan, "stroke-width": "2.4" }}, svg);
      el("text", {{ x: padL + 166, y: 15, fill: TH.text, "font-size": "11", "font-weight": "750" }}, svg).textContent = "Reported Injuries";
    }} else {{
      el("line", {{ x1: padL, y1: 11, x2: padL + 16, y2: 11, stroke: TH.amber, "stroke-width": "2.5" }}, svg);
      el("text", {{ x: padL + 20, y: 15, fill: TH.text, "font-size": "11", "font-weight": "750" }}, svg).textContent = "Fatality Rate % (Killed / Casualties)";
    }}

    const maxRaw = Math.max(...byY.map(d => Math.max(d.k, d.w)), 0);
    const maxV = st.timeMode === "count" ? Math.max(10, Math.ceil(maxRaw / Math.max(1, maxRaw >= 5000 ? 1000 : 10)) * (maxRaw >= 5000 ? 1000 : 10)) : 100;
    const yOf = v => padT + pH - (v / maxV) * pH;

    for (let t = 0; t <= 4; t++) {{
      const v = (maxV * t) / 4, y = yOf(v);
      el("line", {{ x1: padL, y1: y, x2: padL + pW, y2: y, stroke: TH.line, "stroke-dasharray": t ? "2 3" : "none" }}, svg);
      el("text", {{ x: padL - 6, y: y + 3.6, "text-anchor": "end", fill: TH.text3, "font-size": "11", "font-weight": "650" }}, svg).textContent =
        st.timeMode === "count" ? fmtK(v) : `${{v.toFixed(0)}}%`;
    }}

    const idx12 = D.years.indexOf(2012);
    if (idx12 >= 0) {{
      const x12 = xOf(idx12);
      el("line", {{ x1: x12, y1: padT, x2: x12, y2: padT + pH, stroke: TH.violet, "stroke-opacity": "0.75", "stroke-dasharray": "4 3" }}, svg);
      el("text", {{ x: x12 - 5, y: padT + 12, "text-anchor": "end", fill: TH.violet, "font-size": "11", "font-weight": "700" }}, svg).textContent = "2012 shift";
    }}

    if (nY >= 2) {{
      if (st.timeMode === "count") {{
        let kArea = `M${{xOf(0)}},${{padT + pH}}`, kLine = "", wLine = "";
        byY.forEach((d, i) => {{
          const px = xOf(i).toFixed(1);
          kArea += `L${{px}},${{yOf(d.k).toFixed(1)}}`;
          kLine += (i ? "L" : "M") + `${{px}},${{yOf(d.k).toFixed(1)}}`;
          wLine += (i ? "L" : "M") + `${{px}},${{yOf(d.w).toFixed(1)}}`;
        }});
        kArea += `L${{xOf(nY - 1)}},${{padT + pH}}Z`;
        el("path", {{ d: kArea, fill: "url(#gFatFill)" }}, svg);
        el("path", {{ d: wLine, fill: "none", stroke: TH.cyan, "stroke-width": "2.2" }}, svg);
        el("path", {{ d: kLine, fill: "none", stroke: TH.red, "stroke-width": "2.4" }}, svg);
      }} else {{
        let rLine = "";
        byY.forEach((d, i) => {{
          const tot = d.k + d.w;
          const pct = tot > 0 ? (100 * d.k / tot) : 0;
          rLine += (i ? "L" : "M") + `${{xOf(i).toFixed(1)}},${{yOf(pct).toFixed(1)}}`;
        }});
        el("path", {{ d: rLine, fill: "none", stroke: TH.amber, "stroke-width": "2.5" }}, svg);
      }}
    }} else if (nY === 1) {{
      const d = byY[0];
      if (st.timeMode === "count") {{
        el("rect", {{ x: xOf(0) - 24, y: yOf(d.k), width: 20, height: padT + pH - yOf(d.k), rx: 3, fill: TH.red }}, svg);
        el("rect", {{ x: xOf(0) + 4, y: yOf(d.w), width: 20, height: padT + pH - yOf(d.w), rx: 3, fill: TH.cyan }}, svg);
      }} else {{
        const tot = d.k + d.w, pct = tot > 0 ? (100 * d.k / tot) : 0;
        el("rect", {{ x: xOf(0) - 18, y: yOf(pct), width: 36, height: padT + pH - yOf(pct), rx: 3, fill: TH.amber }}, svg);
      }}
    }}

    if (st.year !== null) {{
      const yi = D.years.indexOf(st.year);
      if (yi >= 0) el("rect", {{ x: xOf(yi) - 10, y: padT, width: 20, height: pH, fill: TH.red_tint, rx: "3" }}, svg);
    }}

    D.years.forEach((yr, yi) => {{
      const isLast = yi === nY - 1;
      if (nY <= 8 || yi % 3 === 0 || isLast) {{
        el("text", {{
          x: xOf(yi), y: H - 5, "text-anchor": "middle",
          fill: isLast ? TH.amber : TH.text3,
          "font-size": "11", "font-weight": isLast ? "850" : "650",
        }}, svg).textContent = String(yr);
      }}
    }});

    const xHair = el("line", {{ x1: padL, y1: padT, x2: padL, y2: padT + pH, stroke: TH.amber, "stroke-dasharray": "3 2", visibility: "hidden" }}, svg);
    const hit = el("rect", {{ x: padL, y: padT, width: pW, height: pH, fill: "transparent", style: "cursor:crosshair" }}, svg);
    hit.addEventListener("mousemove", ev => {{
      const rc = svg.getBoundingClientRect();
      const yi = nY <= 1 ? 0 : Math.max(0, Math.min(nY - 1, Math.round(((ev.clientX - rc.left - padL) / pW) * (nY - 1))));
      xHair.setAttribute("x1", xOf(yi)); xHair.setAttribute("x2", xOf(yi)); xHair.setAttribute("visibility", "visible");
      const d = byY[yi], cas = d.k + d.w;
      showTip(ev, `Year ${{D.years[yi]}}`, [
        ["Incidents", fmtInt(d.n)],
        ["Reported Fatalities", d.kk > 0 ? fmtInt(d.k) : "not reported"],
        ["Reported Injuries", d.wk > 0 ? fmtInt(d.w) : "not reported"],
        ["Fatality Rate %", (d.kk > 0 && cas > 0) ? `${{(100 * d.k / cas).toFixed(1)}}%` : "n/a"],
        ["Avg Casualties/Inc", d.ck > 0 ? (cas / d.ck).toFixed(2) : "n/a"],
      ]);
    }});
    hit.addEventListener("mouseleave", () => {{ xHair.setAttribute("visibility", "hidden"); hideTip(); }});
    hit.addEventListener("click", ev => {{
      const rc = svg.getBoundingClientRect();
      const yi = nY <= 1 ? 0 : Math.max(0, Math.min(nY - 1, Math.round(((ev.clientX - rc.left - padL) / pW) * (nY - 1))));
      const yr = D.years[yi];
      st.year = st.year === yr ? null : yr;
      renderAll();
    }});
  }}

  function renderParetoChart() {{
    const wrap = document.getElementById("zParWrap");
    const svg = document.getElementById("parSvg");
    const W = wrap.clientWidth, H = wrap.clientHeight;
    if (W < 60 || H < 50) return;
    svg.setAttribute("viewBox", `0 0 ${{W}} ${{H}}`);
    svg.innerHTML = "";
    const rows = filterRows("band").filter(r => r[1] < 6);
    const bAgg = Array.from({{ length: 6 }}, () => ({{ n: 0, k: 0 }}));
    rows.forEach(r => {{ bAgg[r[1]].n += r[4]; bAgg[r[1]].k += r[5]; }});

    const sumN = bAgg.reduce((a, b) => a + b.n, 0);
    const sumK = bAgg.reduce((a, b) => a + b.k, 0);
    if (!sumN) {{
      document.getElementById("parSub").textContent = "No known fatality counts in slice";
      el("text", {{ x: W / 2, y: H / 2, "text-anchor": "middle", fill: TH.text3, "font-size": "11.5" }}, svg).textContent =
        "No known fatality counts reported in this selection.";
      return;
    }}
    const totN = Math.max(1, sumN), totK = Math.max(1, sumK);
    const incPct = bAgg.map(b => 100 * b.n / totN);
    const fatPct = bAgg.map(b => sumK > 0 ? 100 * b.k / totK : 0);
    let cum = 0;
    const cumPct = fatPct.map(p => (cum += p));
    const tailInc = (incPct[4] + incPct[5]).toFixed(1);
    const tailFat = (fatPct[4] + fatPct[5]).toFixed(1);
    document.getElementById("parSub").textContent = `${{tailInc}}% mass attacks (10+) drive ${{tailFat}}% of fatalities`;

    const padL = 44, padR = 42, padT = 26, padB = 26;
    const pW = W - padL - padR, pH = H - padT - padB;
    const maxBar = Math.max(50, Math.ceil(Math.max(...incPct, ...fatPct) / 10) * 10);
    const yBar = p => padT + pH - (p / maxBar) * pH;
    const yCum = p => padT + pH - (p / 100) * pH;

    el("rect", {{ x: padL, y: 7, width: 10, height: 8, rx: 2, fill: TH.indigo }}, svg);
    el("text", {{ x: padL + 14, y: 15, fill: TH.text, "font-size": "11", "font-weight": "700" }}, svg).textContent = "Incidents %";
    el("rect", {{ x: padL + 94, y: 7, width: 10, height: 8, rx: 2, fill: TH.red }}, svg);
    el("text", {{ x: padL + 108, y: 15, fill: TH.text, "font-size": "11", "font-weight": "700" }}, svg).textContent = "Fatalities %";
    el("line", {{ x1: padL + 188, y1: 11, x2: padL + 202, y2: 11, stroke: TH.platinum, "stroke-width": "2.2" }}, svg);
    el("text", {{ x: padL + 206, y: 15, fill: TH.platinum, "font-size": "11", "font-weight": "750" }}, svg).textContent = "Cum. Fatalities %";

    [0, 25, 50, 75, 100].forEach(v => {{
      if (v > maxBar) return;
      const y = yBar(v);
      el("line", {{ x1: padL, y1: y, x2: padL + pW, y2: y, stroke: TH.line, "stroke-dasharray": v ? "2 3" : "none" }}, svg);
      el("text", {{ x: padL - 6, y: y + 3.6, "text-anchor": "end", fill: TH.text3, "font-size": "11" }}, svg).textContent = `${{v}}%`;
    }});
    [0, 50, 100].forEach(p => {{
      el("text", {{ x: padL + pW + 6, y: yCum(p) + 3.6, fill: TH.platinum, "font-size": "11", "font-weight": "700" }}, svg).textContent = `${{p}}%`;
    }});

    const grpW = pW / 6, bw = Math.min(20, grpW * 0.34);
    let cumPath = "";
    bAgg.forEach((b, bi) => {{
      const cx = padL + (bi + 0.5) * grpW;
      const isDim = st.band !== null && st.band !== bi;
      const g = el("g", {{ style: "cursor:pointer", opacity: isDim ? "0.24" : "1" }}, svg);
      const h1 = (incPct[bi] / maxBar) * pH, h2 = (fatPct[bi] / maxBar) * pH;
      el("rect", {{ x: cx - bw - 1.5, y: yBar(incPct[bi]), width: bw, height: h1, rx: "3", fill: TH.indigo }}, g);
      el("rect", {{ x: cx + 1.5, y: yBar(fatPct[bi]), width: bw, height: h2, rx: "3", fill: TH.red }}, g);
      if (incPct[bi] >= 4) el("text", {{ x: cx - bw / 2 - 2, y: yBar(incPct[bi]) - 4, "text-anchor": "middle", fill: TH.indigo, "font-size": "11", "font-weight": "750" }}, g).textContent = `${{incPct[bi].toFixed(0)}}%`;
      if (fatPct[bi] >= 4) el("text", {{ x: cx + bw / 2 + 2, y: yBar(fatPct[bi]) - 4, "text-anchor": "middle", fill: TH.red, "font-size": "11", "font-weight": "750" }}, g).textContent = `${{fatPct[bi].toFixed(0)}}%`;
      el("text", {{ x: cx, y: H - 5, "text-anchor": "middle", fill: st.band === bi ? TH.amber : TH.text3, "font-size": "11", "font-weight": "750" }}, g).textContent = D.bands[bi];
      el("rect", {{ x: cx - grpW * 0.45, y: padT, width: grpW * 0.9, height: pH, fill: "transparent" }}, g);

      g.addEventListener("mousemove", ev => showTip(ev, `Severity Band: ${{D.bands[bi]}} killed`, [
        ["Incidents", `${{fmtInt(b.n)}} (${{incPct[bi].toFixed(1)}}%)`],
        ["Fatalities", `${{fmtInt(b.k)}} (${{fatPct[bi].toFixed(1)}}%)`],
        ["Cumulative Fatalities", `${{cumPct[bi].toFixed(1)}}%`],
      ]));
      g.addEventListener("mouseleave", hideTip);
      g.addEventListener("click", () => {{ st.band = st.band === bi ? null : bi; renderAll(); }});

      cumPath += (bi ? "L" : "M") + `${{cx.toFixed(1)}},${{yCum(cumPct[bi]).toFixed(1)}}`;
    }});

    if (sumK > 0) {{
      el("path", {{ d: cumPath, fill: "none", stroke: TH.platinum, "stroke-width": "2.1", "pointer-events": "none" }}, svg);
      cumPct.forEach((p, bi) => {{
        const cx = padL + (bi + 0.5) * grpW;
        el("circle", {{ cx, cy: yCum(p), r: "3", fill: TH.platinum, stroke: TH.panel, "stroke-width": "1.2", "pointer-events": "none" }}, svg);
      }});
    }}
  }}

  function renderAnatomy() {{
    const rows = filterRows("att");
    const agg = D.attacks.map(a => ({{ ...a, n: 0, k: 0, kk: 0, w: 0, wk: 0, ck: 0 }}));
    rows.forEach(r => {{ const o = agg[r[2]]; if (o) {{ o.n += r[4]; o.k += r[5]; o.kk += r[6]; o.w += r[7]; o.wk += r[8]; o.ck += r[10]; }} }});
    const present = agg.filter(o => o.n > 0);
    present.forEach(o => {{
      o.cas = o.k + o.w;
      o.hasCounts = (o.kk + o.wk) > 0;
      o.fRate = o.cas > 0 ? (100 * o.k / o.cas) : null;
      o.cpi = o.ck > 0 ? (o.cas / o.ck) : null;
    }});

    const named = present.filter(o => o.raw !== "Unknown").sort((a, b) => b.cas - a.cas);
    const unk = present.find(o => o.raw === "Unknown");
    const ordered = unk ? [...named, unk] : named;
    const maxCas = Math.max(1, ...ordered.map(o => o.cas));

    const list = document.getElementById("anatList");
    list.innerHTML = ordered.map(o => {{
      const fW = (100 * o.k / maxCas).toFixed(2), wW = (100 * o.w / maxCas).toFixed(2);
      const rVal = o.fRate ?? 0;
      // Zero-yellow fatality-rate pills: teal low (<45%), cyber violet mid (45-70%), crimson high (>=70%)
      const rTone = o.fRate == null ? null : (rVal >= 70 ? ["rgba(244,63,94,0.12)", TH.red, "rgba(244,63,94,0.30)"]
        : rVal >= 45 ? ["rgba(167,139,250,0.14)", TH.violet, "rgba(167,139,250,0.40)"]
        : ["rgba(45,212,191,0.10)", TH.cyan, "rgba(45,212,191,0.28)"]);
      const rBg = rTone ? rTone[0] : TH.raised;
      const rFg = rTone ? rTone[1] : TH.text3;
      const rBd = rTone ? rTone[2] : TH.line;
      const dimCls = st.att !== null && st.att !== o.id ? "dim" : "";
      const actCls = st.att === o.id ? "active" : "";
      const unkCls = o.raw === "Unknown" ? "unk" : "";
      return `
        <div class="anat-row ${{dimCls}} ${{actCls}} ${{unkCls}}" data-aid="${{o.id}}">
          <span class="anat-name">${{esc(o.short)}}</span>
          <div class="anat-trk"><div class="anat-fat" style="width:${{fW}}%"></div><div class="anat-inj" style="width:${{wW}}%"></div></div>
          <span class="anat-num">${{o.hasCounts ? fmtK(o.cas) : "n/r"}}</span>
          <span class="anat-pill" style="background:${{rBg}};color:${{rFg}};border:1px solid ${{rBd}}">${{o.fRate != null ? o.fRate.toFixed(1) + "%" : "n/a"}}</span>
          <span class="anat-num" style="color:${{TH.text3}}">${{o.cpi != null ? o.cpi.toFixed(1) : "n/a"}}</span>
        </div>`;
    }}).join("");

    list.querySelectorAll(".anat-row").forEach(elR => {{
      const aid = Number(elR.dataset.aid);
      const o = agg[aid];
      elR.addEventListener("mousemove", ev => showTip(ev, o.raw, [
        ["Incidents", fmtInt(o.n)],
        ["Reported Fatalities", o.kk > 0 ? fmtInt(o.k) : "not reported"],
        ["Reported Injuries", o.wk > 0 ? fmtInt(o.w) : "not reported"],
        ["Total Casualties", o.hasCounts ? fmtInt(o.cas) : "not reported"],
        ["Fatality Rate %", o.fRate != null ? `${{o.fRate.toFixed(1)}}%` : "n/a"],
        ["Casualties / Inc", o.cpi != null ? o.cpi.toFixed(2) : "n/a"],
      ]));
      elR.addEventListener("mouseleave", hideTip);
      elR.addEventListener("click", () => {{ st.att = st.att === aid ? null : aid; renderAll(); }});
    }});
  }}

  function renderSuicideEngine() {{
    const rows = filterRows("suic");
    const stats = [0, 1].map(() => ({{ n: 0, k: 0, kk: 0, w: 0, wk: 0, ten: 0, ck: 0 }}));
    rows.forEach(r => {{ const s = stats[r[3]]; s.n += r[4]; s.k += r[5]; s.kk += r[6]; s.w += r[7]; s.wk += r[8]; s.ten += r[9]; s.ck += r[10]; }});
    const totN = Math.max(1, stats[0].n + stats[1].n);
    const totK = Math.max(1, stats[0].k + stats[1].k);
    const totCas = Math.max(1, stats[0].k + stats[0].w + stats[1].k + stats[1].w);

    const calc = s => ({{
      n: s.n,
      shN: (100 * s.n / totN).toFixed(1),
      meanK: s.kk > 0 ? s.k / s.kk : null,
      meanW: s.wk > 0 ? s.w / s.wk : null,
      meanC: s.ck > 0 ? (s.k + s.w) / s.ck : null,
      tenP: s.kk > 0 ? 100 * s.ten / s.kk : null,
      kSh: (stats[0].kk + stats[1].kk) > 0 ? (100 * s.k / totK).toFixed(1) : "0.0",
      cSh: (stats[0].ck + stats[1].ck) > 0 ? (100 * (s.k + s.w) / totCas).toFixed(1) : "0.0",
    }});
    const sS = calc(stats[1]), sO = calc(stats[0]);
    const multStr = (a, b) => (a != null && b != null && b > 0) ? (a / b).toFixed(1) + "\u00d7" : "\u2014";
    const mFat = multStr(sS.meanK, sO.meanK);
    const mCas = multStr(sS.meanC, sO.meanC);
    const mTen = multStr(sS.tenP, sO.tenP);
    const isBaseSplit = st.band === null && st.att === null && st.year === null;

    const maxKMean = Math.max(0.1, sS.meanK || 0, sO.meanK || 0);
    const maxWMean = Math.max(0.1, sS.meanW || 0, sO.meanW || 0);
    const maxTenP = Math.max(1, sS.tenP || 0, sO.tenP || 0);
    const barRow = (lbl, valTxt, frac, col, vCol = TH.text) => `
      <div class="comp-m-row">
        <div class="comp-m-top"><span class="comp-k">${{lbl}}</span><span class="comp-v" style="color:${{vCol}}">${{valTxt}}</span></div>
        <div class="comp-bar-trk"><div class="comp-bar-fill" style="width:${{Math.max(2, Math.min(100, frac * 100)).toFixed(1)}}%;background:${{col}}"></div></div>
      </div>`;

    document.getElementById("suiBody").innerHTML = `
      <div class="mult-row">
        <div class="mult-card"><div class="mult-x">${{mFat}}</div><div class="mult-l">Mean Fatalities</div><div class="mult-s">${{sS.meanK != null ? sS.meanK.toFixed(1) : "n/a"}} vs ${{sO.meanK != null ? sO.meanK.toFixed(1) : "n/a"}}</div></div>
        <div class="mult-card"><div class="mult-x">${{mCas}}</div><div class="mult-l">Mean Casualties</div><div class="mult-s">${{sS.meanC != null ? sS.meanC.toFixed(1) : "n/a"}} vs ${{sO.meanC != null ? sO.meanC.toFixed(1) : "n/a"}}</div></div>
        <div class="mult-card"><div class="mult-x">${{mTen}}</div><div class="mult-l">10+ Fatality Rate</div><div class="mult-s">${{sS.tenP != null ? sS.tenP.toFixed(1) + "%" : "n/a"}} vs ${{sO.tenP != null ? sO.tenP.toFixed(1) + "%" : "n/a"}}</div></div>
      </div>
      <div class="comp-cards">
        <button type="button" class="comp-btn ${{st.suic === "1" ? "active" : ""}}" id="cardSuic">
          <div class="comp-hdr"><span class="comp-t">Suicide Attacks</span><span class="comp-sh">${{fmtInt(sS.n)}} (${{sS.shN}}%)</span></div>
          <div class="comp-metrics">
            ${{barRow("Mean fatalities / inc", sS.meanK != null ? sS.meanK.toFixed(1) : "n/a", (sS.meanK || 0) / maxKMean, TH.red, TH.red)}}
            ${{barRow("Median fatalities", isBaseSplit && D.baseMedians.suicKill != null ? String(D.baseMedians.suicKill) : "\u2014", isBaseSplit && D.baseMedians.suicKill ? 1.0 : 0.04, TH.red)}}
            ${{barRow("Mean injuries / inc", sS.meanW != null ? sS.meanW.toFixed(1) : "n/a", (sS.meanW || 0) / maxWMean, TH.red)}}
            ${{barRow("10+ killed attacks", sS.tenP != null ? sS.tenP.toFixed(1) + "%" : "n/a", (sS.tenP || 0) / maxTenP, TH.red)}}
          </div>
        </button>
        <button type="button" class="comp-btn other ${{st.suic === "0" ? "active" : ""}}" id="cardOther">
          <div class="comp-hdr"><span class="comp-t">Non-Suicide Attacks</span><span class="comp-sh">${{fmtInt(sO.n)}} (${{sO.shN}}%)</span></div>
          <div class="comp-metrics">
            ${{barRow("Mean fatalities / inc", sO.meanK != null ? sO.meanK.toFixed(1) : "n/a", (sO.meanK || 0) / maxKMean, TH.cyan, TH.cyan)}}
            ${{barRow("Median fatalities", isBaseSplit && D.baseMedians.otherKill != null ? String(D.baseMedians.otherKill) : "\u2014", 0.03, TH.cyan)}}
            ${{barRow("Mean injuries / inc", sO.meanW != null ? sO.meanW.toFixed(1) : "n/a", (sO.meanW || 0) / maxWMean, TH.cyan)}}
            ${{barRow("10+ killed attacks", sO.tenP != null ? sO.tenP.toFixed(1) + "%" : "n/a", (sO.tenP || 0) / maxTenP, TH.cyan)}}
          </div>
        </button>
      </div>
      <div class="prop-strip">
        <div class="prop-hdr"><span>Disproportionate Impact · <b>${{sS.shN}}% Suicide Incidents</b></span><span><b>${{sS.kSh}}% Fatalities</b> · <b>${{sS.cSh}}% Casualties</b></span></div>
        <div class="prop-bars">
          <div class="prop-b"><span>Fatalities Share (${{sS.kSh}}%)</span><div class="prop-trk"><div class="prop-fill" style="width:${{sS.kSh}}%"></div></div></div>
          <div class="prop-b"><span>Total Casualties Share (${{sS.cSh}}%)</span><div class="prop-trk"><div class="prop-fill" style="width:${{sS.cSh}}%;background:${{TH.amber}}"></div></div></div>
        </div>
      </div>
    `;
    document.getElementById("cardSuic").addEventListener("click", () => setSuic(st.suic === "1" ? "all" : "1"));
    document.getElementById("cardOther").addEventListener("click", () => setSuic(st.suic === "0" ? "all" : "0"));
  }}

  function setSuic(v) {{
    st.suic = v;
    document.getElementById("segSuic").querySelectorAll("button").forEach(b => b.classList.toggle("on", b.dataset.s === v));
    renderAll();
  }}

  document.getElementById("segSuic").querySelectorAll("button").forEach(b => b.addEventListener("click", () => setSuic(b.dataset.s)));
  document.getElementById("segTimeMode").querySelectorAll("button").forEach(b => b.addEventListener("click", () => {{
    document.getElementById("segTimeMode").querySelectorAll("button").forEach(x => x.classList.remove("on"));
    b.classList.add("on");
    st.timeMode = b.dataset.m;
    renderTimeChart();
  }}));
  document.getElementById("btnReset").addEventListener("click", () => {{
    st.band = null; st.att = null; st.year = null; setSuic("all");
  }});
  window.addEventListener("keydown", e => {{
    if (e.key === "Escape") {{ st.band = null; st.att = null; st.year = null; setSuic("all"); }}
  }});

  new ResizeObserver(() => {{ renderTimeChart(); renderParetoChart(); }}).observe(document.getElementById("zTimeWrap"));
  renderAll();
  requestAnimationFrame(renderAll);
}})();
</script>
</body>
</html>"""


def render_human_impact(ctx: Any, stretch_height: bool = True) -> None:
    """Streamlit wrapper rendering the Human Impact Command Center inside p_human_impact."""
    import theme

    payload = cached_human_impact_payload(ctx.sel)
    if payload.get("empty"):
        st.html(theme.empty_html(
            "No incidents match the current filters.",
            "Try clearing a filter or widening the year range.",
        ))
        return

    import crossfilter

    html_doc = crossfilter.instrument(render_human_impact_html(
        payload,
        mode=ctx.mode,
        stretch_height=stretch_height,
    ))
    st.iframe(
        html_doc,
        width="stretch",
        height="stretch" if stretch_height else "content",
        alt="Human Impact Command Center",
    )
