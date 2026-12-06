"""Presentation-grade unified 4-card Executive KPI strip for all 7 AEGIS views."""
from __future__ import annotations

import math
from typing import TYPE_CHECKING

import theme
from theme import esc, fmt_delta, fmt_int, fmt_share

if TYPE_CHECKING:
    from metrics_engine import ExecutiveMetricsSnapshot


def _delta_badge_html(delta: float | None, caption: str, *, is_single_year: bool = False) -> str:
    """Render a semantic YoY delta pill and period caption aligned on the right."""
    safe_cap = esc(caption or ("Single-Year Slice" if is_single_year else ""))
    if delta is None or not math.isfinite(float(delta)):
        pill_txt = "&#8212;" if is_single_year else "n/a"
        return f'<div class="kpi-pill flat">{pill_txt}</div><div class="dl-c">{safe_cap}</div>'

    val = float(delta)
    if abs(val) < 0.05:
        cls, arrow = "flat", "&#8594;"
    elif val > 0:
        cls, arrow = "up", "&#8593;"
    else:
        cls, arrow = "down", "&#8595;"
    return f'<div class="kpi-pill {cls}">{arrow} {esc(fmt_delta(val))}</div><div class="dl-c">{safe_cap}</div>'


def _casualty_split_html(snapshot: ExecutiveMetricsSnapshot) -> str:
    """Render the 3px dual-tone micro-split bar and 11px split readout on Total Casualties."""
    f_pct = snapshot.fatal_split_pct
    i_pct = snapshot.injured_split_pct
    if f_pct is not None and i_pct is not None:
        return (
            '<div class="kpi-split">'
            f'<div class="kpi-sbar"><i class="f" style="width:{f_pct:.1f}%"></i>'
            f'<i class="w" style="width:{i_pct:.1f}%"></i></div>'
            f'<div class="kpi-stxt"><span class="sf"><b>{f_pct:.1f}%</b> Fatal</span>'
            f'<span class="sep">&middot;</span>'
            f'<span class="sw"><b>{i_pct:.1f}%</b> <span class="w-long">Injured</span><span class="w-short">Inj.</span></span></div>'
            "</div>"
        )
    if snapshot.casualties is not None:
        missing_lbl = "fatalities" if snapshot.fatalities is None else "injuries"
        return f'<div class="kpi-split"><div class="kpi-stxt">Valid reported only ({esc(missing_lbl)} unreported)</div></div>'
    return ""


def render_kpi_strip(snapshot: ExecutiveMetricsSnapshot, *, cross_filtered: bool = False) -> str:
    """Build the unified 4-card executive KPI strip HTML (no inline <svg>).

    ``snapshot`` is computed from ``df_effective`` (global filters AND any chart cross-filter), so every element of
    every card (value, YoY pill, fatal/injured split text and bar widths) reflects the same slice.
    """
    kp = snapshot.kpis
    cov_text = (
        f"fatalities reported for {fmt_share(kp.fatalities_cov)} of incidents, "
        f"injuries for {fmt_share(kp.injuries_cov)}"
    )

    cards = [
        {
            "accent": "inc",
            "icon": "target",
            "value": fmt_int(snapshot.incidents),
            "label": "Total Incidents",
            "delta": snapshot.delta_incidents,
            "tip": "Unique incidents (eventid) in the active selection",
            "extra": "",
        },
        {
            "accent": "grp",
            "icon": "people",
            "value": fmt_int(snapshot.groups),
            "label": "Terrorist Groups",
            "delta": snapshot.delta_groups,
            "tip": "Distinct named perpetrator groups (Unknown excluded)",
            "extra": "",
        },
        {
            "accent": "cas",
            "icon": "casualties",
            "value": fmt_int(snapshot.casualties),
            "label": "Total Casualties",
            "delta": snapshot.delta_casualties,
            "tip": f"Valid reported fatalities plus valid reported injuries; {cov_text}",
            "extra": _casualty_split_html(snapshot),
        },
        {
            "accent": "fat",
            "icon": "fatalities",
            "value": fmt_int(snapshot.fatalities),
            "label": "Fatalities",
            "delta": snapshot.delta_fatalities,
            "tip": f"Valid reported fatalities; reported for {fmt_share(kp.fatalities_cov)} of incidents",
            "extra": "",
        },
    ]

    cells = []
    for c in cards:
        delta_html = _delta_badge_html(
            c["delta"],
            snapshot.period_caption,
            is_single_year=snapshot.is_single_year,
        )
        cells.append(
            f'<div class="kpi kpi-{c["accent"]}" title="{esc(c["tip"])}">'
            f'<div class="kpi-i medal {c["accent"]}">{theme.medallion(c["accent"], 50)}</div>'
            f'<div class="kpi-b">'
            f'<div class="kpi-v">{esc(c["value"])}</div>'
            f'<div class="kpi-l">{esc(c["label"])}</div>'
            f'{c["extra"]}'
            f"</div>"
            f'<div class="kpi-d">{delta_html}</div>'
            f"</div>"
        )
    xf_attr = ' data-xf="1"' if cross_filtered else ' data-xf="0"'
    return f'<div class="kpis kpis-exec"{xf_attr}>' + "".join(cells) + "</div>"
