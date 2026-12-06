"""Groups: Perpetrator Intelligence Command Center (Quadrant, Trajectories, Attribution & Scorecard)."""
from __future__ import annotations

import streamlit as st

import ui
from components import groups_command_center


def render(ctx: ui.Ctx) -> None:
    with st.container(key="p_groups_cmd", height="stretch"):
        with ui.guarded("Perpetrator Intelligence Command Center"):
            groups_command_center.render_groups_command(ctx, stretch_height=True)
