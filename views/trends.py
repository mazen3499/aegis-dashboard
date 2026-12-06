"""Trends: unified Zero-Scroll 'THE RISING WAVE OF GLOBAL TERRORISM (2000-2017)' view."""
from __future__ import annotations

import streamlit as st

import ui
from components import rising_wave_trends


def render(ctx: ui.Ctx) -> None:
    with st.container(key="p_rising_wave", height="stretch"):
        with ui.guarded("The Rising Wave of Global Terrorism"):
            rising_wave_trends.render_rising_wave(ctx, stretch_height=True)
