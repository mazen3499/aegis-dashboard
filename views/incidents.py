"""Incidents: Tactical & Target Command Matrix (3-Stage Alluvial Flow, 4-Lens Matrix & Live Records)."""
from __future__ import annotations

import streamlit as st

import theme
import ui
from components import tactical_command_matrix


def render(ctx: ui.Ctx) -> None:
    query = st.session_state.get("rec_query", "")
    with st.container(key="p_tactical_cmd", height="stretch"):
        payload = tactical_command_matrix.render_tactical_command(ctx, query=query, stretch_height=True)
        if query and payload.get("firstPlace"):
            st.html(
                f'<span class="sr-only">Search {theme.esc(query)}: '
                f'{theme.esc(payload["firstPlace"])} ({payload["total"]:,} matching)</span>'
            )
