"""Unified cross-filter engine: chart clicks on any of the 7 cockpit pages drive the Top 4 Executive KPI cards.

Every page body is a client-side HTML/SVG cockpit (``st.iframe``) that already cross-filters its own charts in
JavaScript. This module closes the loop back to Python so the KPI strip reads the same slice:

    click in cockpit iframe
      -> ``window.AEGIS_XF.sync(clauses)``           (snippet injected by :func:`instrument`)
      -> CustomEvent ``aegis-xf`` on the app window
      -> native bidirectional ``st.components.v2`` bridge (:func:`mount_bridge`) -> trigger value
      -> :func:`_on_bridge` callback (runs BEFORE the script body, so the KPI strip never lags a click)
      -> ``st.session_state.xf``  -> ``metrics_engine.get_snapshot(sel, years, xf=clauses)``

A clause is ``(dim, op, values)``:

* ``op == "in"`` / ``"not_in"``: membership on a dataset column (``year``, ``attack``, ``target``, ``weapon``,
  ``group``, ``region``, ``country``, ``suicide``), on a (city, country) pair (``city``) or on the Trends severity
  wave tier (``sev_tier``).
* ``op == "range"``: valid reported fatalities within ``[lo, hi]`` (``hi`` None = open) (``kill``).
* ``op == "unknown"``: fatality count not reported (``kill``).
* ``op == "eq"``: a perpetrator group other than Unknown is recorded (``named``).

``df_effective = global Filters/Period selection  AND  every clause``. Unknown counts are never imputed as zero.
The cross-filter belongs to the cockpit that set it: changing page, a global filter, the period, the search or the
theme reloads that cockpit, so the context signature changes and the cross-filter is dropped with it.
"""
from __future__ import annotations

import hashlib
import json
import math
from typing import Any

import numpy as np
import pandas as pd
import streamlit as st

import core

COLUMN_DIMS: dict[str, str] = {
    "year": "iyear",
    "attack": "attacktype1_txt",
    "target": "targtype1_txt",
    "weapon": "weaptype1_txt",
    "group": "gname",
    "region": "region_txt",
    "country": "country_txt",
    "suicide": "suicide",
}
INT_DIMS = frozenset({"year", "suicide", "sev_tier"})
SET_DIMS = frozenset(COLUMN_DIMS) | {"city", "sev_tier"}
DIM_ORDER = ("region", "country", "city", "group", "named", "attack", "weapon", "target", "suicide", "kill",
             "sev_tier", "year")
MAX_VALUES = 600
MAX_STR = 200
CITY_SEP = "␟"

Clause = tuple  # (dim, op, values)


# --------------------------------------------------------------------------------------
# clause normalisation (validates everything that crosses the iframe boundary)
# --------------------------------------------------------------------------------------
def _norm_scalar(dim: str, v: Any) -> int | str | None:
    if dim in INT_DIMS:
        if isinstance(v, bool):
            return None
        try:
            f = float(v)
        except (TypeError, ValueError):
            return None
        return int(f) if math.isfinite(f) and float(int(f)) == f else None
    if dim == "city":
        if isinstance(v, (list, tuple)) and len(v) == 2 and all(isinstance(x, str) for x in v):
            return f"{v[0][:MAX_STR]}{CITY_SEP}{v[1][:MAX_STR]}"
        return None
    return v[:MAX_STR] if isinstance(v, str) and v else None


def normalize(raw: Any) -> tuple[Clause, ...]:
    """Validate client clauses into a canonical, hashable, order-independent tuple (invalid parts are dropped)."""
    if not isinstance(raw, (list, tuple)):
        return ()
    out: list[Clause] = []
    for c in raw[:12]:
        if not isinstance(c, dict):
            continue
        dim = c.get("dim")
        if dim in SET_DIMS:
            for op in ("in", "not_in"):
                vals = c.get(op)
                if isinstance(vals, (list, tuple)):
                    clean = sorted({x for x in (_norm_scalar(dim, v) for v in vals[:MAX_VALUES]) if x is not None},
                                   key=lambda x: (str(type(x)), x))
                    if clean or op == "in":
                        out.append((dim, op, tuple(clean)))
                    break
        elif dim == "kill":
            if c.get("unknown") is True:
                out.append(("kill", "unknown", ()))
            elif isinstance(c.get("range"), (list, tuple)) and len(c["range"]) == 2:
                lo, hi = c["range"]
                try:
                    lo_f = float(lo)
                    hi_f = None if hi is None else float(hi)
                except (TypeError, ValueError):
                    continue
                if math.isfinite(lo_f) and (hi_f is None or (math.isfinite(hi_f) and hi_f >= lo_f)):
                    out.append(("kill", "range", (lo_f, hi_f)))
        elif dim == "named" and isinstance(c.get("eq"), bool):
            out.append(("named", "eq", (bool(c["eq"]),)))
    order = {d: i for i, d in enumerate(DIM_ORDER)}
    return tuple(sorted(set(out), key=lambda cl: (order.get(cl[0], 99), cl[1], repr(cl[2]))))


# --------------------------------------------------------------------------------------
# masks
# --------------------------------------------------------------------------------------
def _isin(s: pd.Series, values: tuple) -> np.ndarray:
    if isinstance(s.dtype, pd.CategoricalDtype):
        s = s.astype(str)
    return s.isin(list(values)).to_numpy(dtype=bool)


def _city_mask(fdf: pd.DataFrame, values: tuple) -> np.ndarray:
    from components import geo_bundle_map as gbm

    _, _, valid_xy = gbm._valid_xy_mask(fdf)
    known = gbm._known_city_mask(fdf, valid_xy)
    def _txt(s: pd.Series) -> pd.Series:
        return s.astype(object).where(s.notna(), "").astype(str).reset_index(drop=True)

    pairs = _txt(fdf["city"]) + CITY_SEP + _txt(fdf["country_txt"])
    return known & pairs.isin(list(values)).to_numpy(dtype=bool)


def clause_mask(fdf: pd.DataFrame, clause: Clause) -> np.ndarray:
    dim, op, vals = clause
    if dim in COLUMN_DIMS:
        m = _isin(fdf[COLUMN_DIMS[dim]], vals)
    elif dim == "city":
        m = _city_mask(fdf, vals)
    elif dim == "sev_tier":
        from components.rising_wave_trends import _classify_severity

        tiers, _ = _classify_severity(fdf)
        m = np.isin(tiers, np.array(vals, dtype=np.int64))
    elif dim == "kill":
        kv = fdf["nkill_v"].to_numpy(dtype=np.float64)
        if op == "unknown":
            return ~np.isfinite(kv)
        lo, hi = vals
        m = np.isfinite(kv) & (kv >= lo) & ((kv <= hi) if hi is not None else True)
        return np.asarray(m, dtype=bool)
    elif dim == "named":
        m = fdf["group_named"].to_numpy(dtype=bool)
        return m if vals[0] else ~m
    else:
        return np.ones(len(fdf), dtype=bool)
    return ~m if op == "not_in" else m


def apply(fdf: pd.DataFrame, clauses: tuple[Clause, ...]) -> pd.DataFrame:
    """``df_effective``: the frame restricted by every clause (no clause = the frame itself)."""
    if not clauses or fdf.empty:
        return fdf
    mask = np.ones(len(fdf), dtype=bool)
    for cl in clauses:
        mask &= clause_mask(fdf, cl)
    return fdf[mask]


def fold_year(sel: core.Selection, clauses: tuple[Clause, ...]) -> tuple[core.Selection, tuple[Clause, ...]]:
    """A single-year cross-filter inside the selected period becomes the period itself (single-year KPI semantics)."""
    rest, years = [], None
    for cl in clauses:
        if cl[0] == "year" and cl[1] == "in" and len(cl[2]) == 1 and years is None \
                and sel.years[0] <= cl[2][0] <= sel.years[1]:
            years = (cl[2][0], cl[2][0])
        else:
            rest.append(cl)
    return (sel.with_years(years) if years else sel), tuple(rest)


# --------------------------------------------------------------------------------------
# labels (the compact chip in the top command bar)
# --------------------------------------------------------------------------------------
_SHORT = {
    "Islamic State of Iraq and the Levant (ISIL)": "ISIL / ISIS",
    "Tehrik-i-Taliban Pakistan (TTP)": "TTP",
    "Communist Party of India - Maoist (CPI-Maoist)": "CPI-Maoist",
    "Middle East & North Africa": "MENA",
    "Private Citizens & Property": "Civilians",
    "Bombing/Explosion": "Bombing",
    "Hostage Taking (Kidnapping)": "Kidnapping",
    "Hostage Taking (Barricade Incident)": "Barricade",
    "Facility/Infrastructure Attack": "Facility Attack",
    "Vehicle (not to include vehicle-borne explosives, i.e., car or truck bombs)": "Vehicle",
}
_SEV = ("Mass Suicide", "Mass Non-Suicide", "Medium Impact", "Low Impact", "Material / Zero")


def _short(v: Any) -> str:
    s = str(v)
    if CITY_SEP in s:
        s = s.split(CITY_SEP)[0]
    return _SHORT.get(s, s)


def clause_label(cl: Clause) -> str:
    dim, op, vals = cl
    if dim == "kill":
        if op == "unknown":
            return "Fatalities unreported"
        lo, hi = vals
        lo_i = int(lo)
        if hi is None:
            return f"{lo_i}+ killed"
        hi_i = int(hi)
        return f"{lo_i} killed" if lo_i == hi_i else f"{lo_i}–{hi_i} killed"
    if dim == "named":
        return "Named groups" if vals[0] else "Unknown perpetrator"
    if dim == "suicide":
        return "Suicide only" if (op == "in" and vals == (1,)) or (op == "not_in" and vals == (0,)) else "Non-suicide"
    if dim == "sev_tier":
        return " + ".join(_SEV[v] for v in vals if 0 <= v < len(_SEV)) or "Severity"
    if op == "not_in":
        return f"Other {dim}s" if dim != "city" else "Other cities"
    if len(vals) == 1:
        return _short(vals[0])
    noun = {"city": "cities", "country": "countries"}.get(dim, f"{dim}s")
    return f"{len(vals)} {noun}"


def label_for(clauses: tuple[Clause, ...], hint: str = "") -> str:
    hint = " ".join(str(hint or "").split())[:60]
    if hint:
        return hint
    # "Other named groups" is (group not_in top-N) + (named eq True): show one phrase, not two
    parts = [clause_label(c) for c in clauses if not (c[0] == "named" and any(o[0] == "group" for o in clauses))]
    return " · ".join(parts)


def plain(text: str) -> str:
    """Strip characters Streamlit's button-label markdown would interpret."""
    out = "".join(ch for ch in str(text) if ch not in "*_`[]()#<>|~\\$:")
    return out.strip() or "Cross-filter"


# --------------------------------------------------------------------------------------
# session state
# --------------------------------------------------------------------------------------
STATE_KEY = "xf"
EPOCH_KEY = "xf_epoch"
CTX_KEY = "xf_ctx_current"
BRIDGE_KEY = "xf_bridge"


def context_sig(page: str, sel: core.Selection, mode: str, rec_query: str, epoch: int) -> str:
    """Identity of the cockpit document on screen; a cross-filter is only valid for the cockpit that set it."""
    raw = json.dumps([page, list(sel.years), sel.regions, sel.countries, sel.attacks, sel.targets, sel.groups, mode,
                      rec_query or "", int(epoch)], default=list)
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()[:16]


def init_state() -> None:
    ss = st.session_state
    ss.setdefault(STATE_KEY, None)
    ss.setdefault(EPOCH_KEY, 0)


def active(ctx: str) -> tuple[Clause, ...]:
    """Clauses valid for the cockpit identified by ``ctx`` (a stale cross-filter is dropped here)."""
    ss = st.session_state
    xf = ss.get(STATE_KEY)
    if not xf:
        return ()
    if xf.get("ctx") != ctx:
        ss[STATE_KEY] = None
        return ()
    return tuple(xf.get("clauses") or ())


def active_label() -> str:
    xf = st.session_state.get(STATE_KEY)
    return xf.get("label", "") if xf else ""


def clear(bump: bool = True) -> None:
    """Drop the cross-filter; ``bump`` reloads the cockpit so its own highlight state resets with it."""
    ss = st.session_state
    had = bool(ss.get(STATE_KEY))
    ss[STATE_KEY] = None
    if bump and had:
        ss[EPOCH_KEY] = int(ss.get(EPOCH_KEY, 0)) + 1


def set_from_message(detail: Any) -> bool:
    """Apply one bridge message; returns True when the state changed. Messages from a stale cockpit are ignored."""
    ss = st.session_state
    try:
        msg = json.loads(detail) if isinstance(detail, str) else detail
    except (TypeError, ValueError):
        return False
    if not isinstance(msg, dict) or msg.get("ctx") != ss.get(CTX_KEY):
        return False
    clauses = normalize(msg.get("clauses"))
    if not clauses:
        changed = bool(ss.get(STATE_KEY))
        ss[STATE_KEY] = None
        return changed
    ss[STATE_KEY] = {"ctx": msg["ctx"], "clauses": clauses, "label": label_for(clauses, msg.get("label", ""))}
    return True


def _on_bridge() -> None:
    val = st.session_state.get(BRIDGE_KEY)
    detail = val.get("xf") if hasattr(val, "get") else getattr(val, "xf", None)
    if detail:
        set_from_message(detail)


# --------------------------------------------------------------------------------------
# native bidirectional bridge (Streamlit components v2: runs in the app document, no iframe)
# --------------------------------------------------------------------------------------
_BRIDGE_JS = """
export default function(component) {
  const { setTriggerValue } = component;
  window.__aegisXfSend = (detail) => setTriggerValue('xf', detail);
  if (!window.__aegisXfBound) {
    window.__aegisXfBound = true;
    window.addEventListener('aegis-xf', (e) => {
      if (typeof e.detail === 'string' && window.__aegisXfSend) window.__aegisXfSend(e.detail);
    });
  }
}
"""
_bridge = st.components.v2.component("aegis_xf_bridge", js=_BRIDGE_JS, html="<span></span>")


def mount_bridge() -> None:
    """Mount the hidden bridge (call once per run, at a fixed position)."""
    _bridge(key=BRIDGE_KEY, on_xf_change=_on_bridge)


# Compact obsidian-cyan active-filter chip inline in the top command bar (zero extra row height, zero yellow) and the
# hidden bridge element (display:none removes it from layout; its script still runs).
CHIP_CSS = """<style>
div[class*="st-key-xf_bridge"]{display:none !important}
div.st-key-hdr_xf{min-width:0 !important}
div.st-key-hdr_xf button{height:var(--ctl, 38px) !important;min-height:var(--ctl, 38px) !important;width:100% !important;max-width:100% !important;
  border-radius:clamp(11px, 1vw, 16px) !important;padding:0 clamp(8px, .7vw, 14px) !important;overflow:hidden !important;
  border:1px solid rgba(56,189,248,.62) !important;color:#F0F9FF !important;
  background:linear-gradient(180deg, rgba(14,165,233,.24), rgba(3,36,66,.62)) !important;
  box-shadow:0 0 14px rgba(56,189,248,.24), 0 8px 20px rgba(0,0,0,.40), inset 0 1px 0 rgba(255,255,255,.10) !important}
div.st-key-hdr_xf button:hover{border-color:#38BDF8 !important;background:linear-gradient(180deg, rgba(30,164,238,.36), rgba(2,58,98,.66)) !important}
div.st-key-hdr_xf button > div, div.st-key-hdr_xf button [data-testid="stMarkdownContainer"]{min-width:0 !important;overflow:hidden !important}
div.st-key-hdr_xf button p{font-size:clamp(11.5px, .82vw, 14px) !important;font-weight:500 !important;color:#F0F9FF !important;
  white-space:nowrap !important;overflow:hidden !important;text-overflow:ellipsis !important;max-width:100% !important}
div.st-key-hdr_xf button span[data-testid="stIconMaterial"]{color:#38BDF8 !important;font-size:clamp(16px, 1.1vw, 20px) !important}
@media (min-width: 1180px){
  div.st-key-hdr:has(div.st-key-hdr_xf) [data-testid="stColumn"]:first-child{min-width:clamp(214px, 17vw, 420px) !important}
  div.st-key-hdr:has(div.st-key-hdr_xf) [data-testid="stColumn"]:nth-child(2){flex:0 1 clamp(176px, 15vw, 340px) !important;min-width:168px !important}
}
</style>"""


# --------------------------------------------------------------------------------------
# cockpit instrumentation
# --------------------------------------------------------------------------------------
def snippet(ctx: str) -> str:
    return (
        "<script>(function(){var CTX=" + json.dumps(ctx) + ",last='[]',timer=null;"
        "window.AEGIS_XF={sync:function(clauses,label){"
        "var c=(clauses||[]).filter(Boolean);var key=JSON.stringify(c);if(key===last)return;last=key;"
        "var detail=JSON.stringify({ctx:CTX,clauses:c,label:label||''});if(timer)clearTimeout(timer);"
        "timer=setTimeout(function(){try{var P=window.parent;"
        "P.dispatchEvent(new P.CustomEvent('aegis-xf',{detail:detail}));}catch(e){}},40);}};})();</script>"
    )


def instrument(html_doc: str) -> str:
    """Inject the AEGIS_XF sync snippet (bound to the current cockpit context) at the top of ``<head>``."""
    ctx = st.session_state.get(CTX_KEY) or ""
    tag = snippet(ctx)
    i = html_doc.find("<head>")
    if i >= 0:
        return html_doc[: i + 6] + tag + html_doc[i + 6:]
    return tag + html_doc
