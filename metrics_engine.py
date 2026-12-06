"""Canonical single-source-of-truth metrics & data-governance engine for AEGIS.

Wraps ``core.py`` and ``ui.selected(sel)`` to provide reconciled headline KPIs,
YoY / period comparisons, derived lethality rates, suicide comparisons, and dynamic
field-coverage metrics across all 7 dashboard pages.

GTD Integrity Rule:
    Unknown / missing / invalid counts are NEVER imputed as zero. Sums and averages
    operate strictly over valid reported counts (present, finite, >= 0, integer).
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import pandas as pd
import streamlit as st

import core
import crossfilter
import ui

DELTA_FIELDS = ("incidents", "groups", "casualties", "fatalities", "injuries")

DATA_SOURCE_LABEL = "Global Terrorism Database (START, University of Maryland, 2000–2017)"
DATA_INTEGRITY_RULE = (
    "Valid reported counts only; unknown values excluded from sums and averages and never imputed as zero."
)
METHODOLOGY_2012_NOTE = (
    "2012 GTD Collection Methodology Note: post-2011 collection changes mix real trends with improved coverage."
)


def _clean_float(val: float | int | None) -> float | None:
    """Return finite float or None (never NaN or Inf)."""
    if val is None:
        return None
    f = float(val)
    return f if math.isfinite(f) else None


@dataclass(frozen=True)
class FieldCoverage:
    """Coverage telemetry for a single GTD field across the active selection."""

    label: str
    fraction: float | None
    pct: float | None
    known_count: int
    total_count: int
    description: str


@dataclass(frozen=True)
class ExecutiveMetricsSnapshot:
    """Reconciled executive KPI and governance snapshot for an active Selection."""

    sel: core.Selection
    data_years: tuple[int, int]
    kpis: core.Kpis
    incidents: int
    groups: int
    casualties: int | None
    fatalities: int | None
    injuries: int | None
    countries: int
    suicide_count: int
    period_caption: str
    is_single_year: bool
    deltas: dict[str, float | None]
    delta_incidents: float | None
    delta_groups: float | None
    delta_casualties: float | None
    delta_fatalities: float | None
    delta_injuries: float | None
    fatal_split_pct: float | None
    injured_split_pct: float | None
    cas_per_inc: float | None
    fatality_rate_pct: float | None
    mass_casualty_share_pct: float | None
    attribution_share_pct: float | None
    suicide_compare: dict[str, dict[str, float | int | None]]
    coverage_summary: tuple[FieldCoverage, ...]

    @property
    def coverage_map(self) -> dict[str, FieldCoverage]:
        return {item.label: item for item in self.coverage_summary}


def _compute_casualty_split(
    fatalities: int | None,
    injuries: int | None,
) -> tuple[float | None, float | None]:
    """Compute exact Fatal % / Injured % split when both valid sums are available."""
    if fatalities is None or injuries is None:
        return None, None
    total = fatalities + injuries
    if total <= 0:
        return None, None
    fatal_pct = 100.0 * fatalities / total
    injured_pct = 100.0 * injuries / total
    return fatal_pct, injured_pct


def _compute_derived_rates(
    fdf: pd.DataFrame,
    kp: core.Kpis,
) -> tuple[float | None, float | None, float | None, float | None, dict[str, dict[str, float | int | None]]]:
    """Compute derived executive rates strictly over valid reported GTD records."""
    n = len(fdf)
    if n == 0:
        return None, None, None, None, {}

    kv = fdf["nkill_v"].dropna()
    both = fdf[["nkill_v", "nwound_v"]].dropna()
    if len(both) > 0:
        cas_per_inc: float | None = float((both["nkill_v"] + both["nwound_v"]).mean())
    elif kp.fatalities_known > 0 or kp.injuries_known > 0:
        mean_k = (kp.fatalities / kp.fatalities_known) if (kp.fatalities is not None and kp.fatalities_known > 0) else 0.0
        mean_w = (kp.injuries / kp.injuries_known) if (kp.injuries is not None and kp.injuries_known > 0) else 0.0
        cas_per_inc = mean_k + mean_w
    else:
        cas_per_inc = None

    fatality_rate_pct = (100.0 * float((kv > 0).mean())) if len(kv) > 0 else None
    mass_casualty_share_pct = (100.0 * float((kv >= 10).mean())) if len(kv) > 0 else None
    attribution_share_pct = 100.0 * float(fdf["group_named"].mean())

    sc_df = core.suicide_compare(fdf)
    suicide_dict: dict[str, dict[str, float | int | None]] = {}
    for row_name, row in sc_df.iterrows():
        suicide_dict[str(row_name)] = {
            "incidents": int(row["incidents"]),
            "share": _clean_float(row["share"]),
            "fatal_known": int(row["fatal_known"]),
            "fatal_mean": _clean_float(row["fatal_mean"]),
            "fatal_median": _clean_float(row["fatal_median"]),
            "fatal_ge10": _clean_float(row["fatal_ge10"]),
            "injury_known": int(row["injury_known"]),
            "injury_mean": _clean_float(row["injury_mean"]),
            "injury_median": _clean_float(row["injury_median"]),
        }

    return (
        _clean_float(cas_per_inc),
        _clean_float(fatality_rate_pct),
        _clean_float(mass_casualty_share_pct),
        _clean_float(attribution_share_pct),
        suicide_dict,
    )


def _compute_coverage_summary(fdf: pd.DataFrame, kp: core.Kpis) -> tuple[FieldCoverage, ...]:
    """Compute the 4 executive field coverage metrics for the active selection."""
    total = int(kp.incidents)
    if total == 0:
        return (
            FieldCoverage("Fatalities", None, None, 0, 0, "Incidents with a valid fatality count"),
            FieldCoverage("Injuries", None, None, 0, 0, "Incidents with a valid injury count"),
            FieldCoverage("Coordinates", None, None, 0, 0, "Incidents with valid latitude and longitude"),
            FieldCoverage("Named City", None, None, 0, 0, "Incidents with a named city (excluding Unknown)"),
        )

    city_known = int((~core.is_unknown(fdf["city"])).sum())
    specs = (
        ("Fatalities", kp.fatalities_known, "Incidents with a valid fatality count"),
        ("Injuries", kp.injuries_known, "Incidents with a valid injury count"),
        ("Coordinates", kp.coords_known, "Incidents with valid latitude and longitude"),
        ("Named City", city_known, "Incidents with a named city (excluding Unknown)"),
    )
    items = []
    for label, known_cnt, desc in specs:
        frac = known_cnt / total
        items.append(
            FieldCoverage(
                label=label,
                fraction=frac,
                pct=100.0 * frac,
                known_count=int(known_cnt),
                total_count=total,
                description=desc,
            )
        )
    return tuple(items)


def build_snapshot_from_frames(
    fdf: pd.DataFrame,
    sel: core.Selection,
    data_years: tuple[int, int],
    *,
    cur_kpis: core.Kpis | None = None,
    prev_kpis: core.Kpis | None = None,
    period_caption: str = "Single-Year Slice",
    is_single_year: bool = False,
) -> ExecutiveMetricsSnapshot:
    """Assemble a reconciled ExecutiveMetricsSnapshot from pre-filtered frames/KPIs."""
    kp = core.kpis(fdf)
    if is_single_year or prev_kpis is None:
        deltas: dict[str, float | None] = {f: None for f in DELTA_FIELDS}
        caption = "Single-Year Slice"
        single = True
    else:
        ck = cur_kpis if cur_kpis is not None else kp
        deltas = {f: _clean_float(core.pct_change(getattr(ck, f), getattr(prev_kpis, f))) for f in DELTA_FIELDS}
        caption = period_caption
        single = False

    fatal_split, injured_split = _compute_casualty_split(kp.fatalities, kp.injuries)
    cas_per_inc, fat_rate, mass_share, attr_share, suicide_cmp = _compute_derived_rates(fdf, kp)
    coverage = _compute_coverage_summary(fdf, kp)

    return ExecutiveMetricsSnapshot(
        sel=sel,
        data_years=data_years,
        kpis=kp,
        incidents=kp.incidents,
        groups=kp.groups,
        casualties=kp.casualties,
        fatalities=kp.fatalities,
        injuries=kp.injuries,
        countries=kp.countries,
        suicide_count=kp.suicide,
        period_caption=caption,
        is_single_year=single,
        deltas=deltas,
        delta_incidents=deltas["incidents"],
        delta_groups=deltas["groups"],
        delta_casualties=deltas["casualties"],
        delta_fatalities=deltas["fatalities"],
        delta_injuries=deltas["injuries"],
        fatal_split_pct=_clean_float(fatal_split),
        injured_split_pct=_clean_float(injured_split),
        cas_per_inc=cas_per_inc,
        fatality_rate_pct=fat_rate,
        mass_casualty_share_pct=mass_share,
        attribution_share_pct=attr_share,
        suicide_compare=suicide_cmp,
        coverage_summary=coverage,
    )


@st.cache_data(show_spinner=False, max_entries=64)
def compute_snapshot(
    sel: core.Selection,
    data_years: tuple[int, int] = (2000, 2017),
) -> ExecutiveMetricsSnapshot:
    """Cached canonical executive snapshot for the active Selection."""
    fdf = ui.selected(sel)
    comp = core.comparison(sel, data_years)
    is_single = (
        int(sel.years[0]) == int(sel.years[1])
        or comp.previous is None
        or "no earlier" in comp.caption.lower()
    )
    if is_single:
        return build_snapshot_from_frames(
            fdf,
            sel,
            data_years,
            period_caption="Single-Year Slice",
            is_single_year=True,
        )

    cur_fdf = fdf if comp.current == sel else ui.selected(comp.current)
    prev_fdf = ui.selected(comp.previous)
    return build_snapshot_from_frames(
        fdf,
        sel,
        data_years,
        cur_kpis=core.kpis(cur_fdf),
        prev_kpis=core.kpis(prev_fdf),
        period_caption=comp.caption,
        is_single_year=False,
    )


@st.cache_data(show_spinner=False, max_entries=128)
def compute_xf_snapshot(
    sel: core.Selection,
    data_years: tuple[int, int],
    xf: tuple,
) -> ExecutiveMetricsSnapshot:
    """Snapshot of ``df_effective`` = global selection AND the active chart cross-filter clauses.

    A single-year cross-filter folds into the period (single-year KPI semantics: no stale YoY badge). Every other
    clause is applied to the current AND the comparison-period frames, so deltas compare like with like.
    """
    sel_eff, rest = crossfilter.fold_year(sel, xf)
    if not rest:
        return compute_snapshot(sel_eff, data_years)
    fdf = crossfilter.apply(ui.selected(sel_eff), rest)
    comp = core.comparison(sel_eff, data_years)
    is_single = (
        int(sel_eff.years[0]) == int(sel_eff.years[1])
        or comp.previous is None
        or "no earlier" in comp.caption.lower()
    )
    if is_single:
        return build_snapshot_from_frames(fdf, sel_eff, data_years, period_caption="Single-Year Slice",
                                          is_single_year=True)
    cur_fdf = fdf if comp.current == sel_eff else crossfilter.apply(ui.selected(comp.current), rest)
    prev_fdf = crossfilter.apply(ui.selected(comp.previous), rest)
    return build_snapshot_from_frames(
        fdf,
        sel_eff,
        data_years,
        cur_kpis=core.kpis(cur_fdf),
        prev_kpis=core.kpis(prev_fdf),
        period_caption=comp.caption,
        is_single_year=False,
    )


def get_snapshot(
    sel: core.Selection,
    data_years: tuple[int, int] = (2000, 2017),
    xf: tuple = (),
) -> ExecutiveMetricsSnapshot:
    """Public accessor for the cached ExecutiveMetricsSnapshot (``xf``: active cross-filter clauses)."""
    if xf:
        return compute_xf_snapshot(sel, data_years, tuple(xf))
    return compute_snapshot(sel, data_years)


def effective_frame(sel: core.Selection, xf: tuple = ()) -> pd.DataFrame:
    """``df_effective``: the single filtered dataset behind the KPI cards (global filters AND cross-filters)."""
    sel_eff, rest = crossfilter.fold_year(sel, tuple(xf))
    return crossfilter.apply(ui.selected(sel_eff), rest)


def compute_kpis(df_effective: pd.DataFrame) -> core.Kpis:
    """Headline KPIs of an effective frame (empty, single-year and zero-casualty slices are all safe)."""
    return core.kpis(df_effective)


@st.cache_data(show_spinner=False, max_entries=16)
def export_filtered_csv(sel: core.Selection) -> bytes:
    """Serialize the filtered GTD incident records to UTF-8 CSV bytes."""
    rec = core.records(ui.selected(sel), "", "Most recent first")
    return rec.to_csv(index=False).encode("utf-8")


def governance_summary(snapshot: ExecutiveMetricsSnapshot) -> dict:
    """Return structured executive data-governance details for the (i) popover."""
    return {
        "source": DATA_SOURCE_LABEL,
        "integrity_rule": DATA_INTEGRITY_RULE,
        "methodology_2012": METHODOLOGY_2012_NOTE,
        "coverage": snapshot.coverage_summary,
        "incidents": snapshot.incidents,
    }
