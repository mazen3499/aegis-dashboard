"""Human impact: unified 100vh Command Center for casualty trajectory, severity Pareto, attack anatomy, and suicide multiplier."""
from __future__ import annotations

import streamlit as st

import ui
from components import human_impact_command


def render(ctx: ui.Ctx) -> None:
    with st.container(key="p_human_impact", height="stretch"):
        with ui.guarded("Human Impact Command Center"):
            human_impact_command.render_human_impact(ctx, stretch_height=True)
