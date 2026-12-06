"""Analysis: unified Zero-Scroll 'TACTICAL DOMINANCE vs. DIVERSITY LEVEL' cockpit."""
from __future__ import annotations

import streamlit as st

import ui
from components import tactical_dominance_diversity


def render(ctx: ui.Ctx) -> None:
    with st.container(key="p_tactical_dom", height="stretch"):
        with ui.guarded("Tactical Dominance vs. Diversity Level"):
            tactical_dominance_diversity.render_tactical_dominance(ctx, stretch_height=True)
