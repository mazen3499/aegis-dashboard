"""Regions: unified Zero-Scroll 100vh 'WORLD IN TERROR' Geospatial Command Center."""
from __future__ import annotations

import streamlit as st

import ui
from components import world_in_terror_view


def render(ctx: ui.Ctx) -> None:
    with st.container(key="p_world_terror", height="stretch"):
        with ui.guarded("WORLD IN TERROR Command Center"):
            world_in_terror_view.render_world_in_terror(ctx, stretch_height=True)
