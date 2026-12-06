"""Overview: Ministry-Grade 100vh Flagship Executive Command Cockpit.

Combines the Realistic Shaded-Relief Bundled-Ribbon Atlas, Incidents Over Time,
Morphing Attack Types Donut, and Dynamically Re-Ranked Top Terrorist Groups
(with Kill/Inc lethality badges) in the unified Project AEGIS Obsidian Blue &
Champagne Gold design system.
"""
from __future__ import annotations

import streamlit as st

import ui
from components import overview_flagship_cockpit


def _scope_caption(ctx: ui.Ctx) -> str:
    """Build a concise summary string of active filters for the cockpit header."""
    sel = ctx.sel
    parts = [f"{sel.years[0]}" if sel.years[0] == sel.years[1] else f"{sel.years[0]}–{sel.years[1]}"]
    for vals in (sel.regions, sel.countries, sel.groups, sel.attacks, sel.targets):
        if vals:
            parts.append(vals[0] if len(vals) == 1 else f"{vals[0]} +{len(vals) - 1}")
    return " · ".join(parts)


def render(ctx: ui.Ctx) -> None:
    with st.container(key="p_overview_cmd", height="stretch"):
        with ui.guarded("Flagship Overview Command"):
            overview_flagship_cockpit.render_overview_flagship(
                ctx,
                filter_caption=_scope_caption(ctx),
                search_query=st.session_state.get("rec_query", ""),
                stretch_height=True,
            )
