"""AEGIS design system: tokens (dark and light), CSS, icons and HTML builders.

Nothing in this module touches the data. Every colour lives in PALETTES; the CSS reads the active palette
through custom properties and the chart builders receive the same palette as a dict, so the two modes
can never drift apart.
"""
from __future__ import annotations

import base64
import functools
import html
import io
import re
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "assets"
FONTS = ROOT / "static" / "fonts"
LOGO_4K_ORIGINAL = ROOT / "aegis_logo_silver_4k_alpha.png"
# Zero-yellow: the same 4K emblem with its gold rings re-toned to brushed platinum (scripts/build_ffff_assets.py)
_LOGO_PLATINUM = ROOT / "static" / "ffff" / "aegis_logo_platinum.png"
LOGO_4K = _LOGO_PLATINUM if _LOGO_PLATINUM.exists() else LOGO_4K_ORIGINAL
STATIC_URL = "app/static"   # Streamlit static serving (see .streamlit/config.toml)

FONT_SANS = "'Instrument Sans','Segoe UI Variable','Segoe UI',system-ui,-apple-system,sans-serif"

# --------------------------------------------------------------------------------------
# MATTE ARCHITECTURAL OBSIDIAN: the single source of truth for every dark-mode colour.
# Depth comes from luminance steps (canvas -> sidebar -> surface -> elevated), 1px translucent
# slate hairlines, a 1px top specular bevel and a neutral black elevation shadow. No coloured
# shadows, no blur filters, no glows anywhere (enforced by tests/test_zero_neon.py).
# --------------------------------------------------------------------------------------
MATTE = {
    # canvas & surfaces (luminance steps)
    "canvas": "#060C17", "sidebar": "#08111F", "surface": "#0D1829", "elevated": "#132238", "elevated2": "#1A2C45",
    "water": "#060D1A", "land": "#102038", "land_stroke": "#1E3557", "land_active": "#1A3150",
    # structure
    "hairline": "rgba(148, 163, 184, 0.16)", "hairline_strong": "rgba(148, 163, 184, 0.28)",
    "hairline_soft": "rgba(148, 163, 184, 0.10)", "control_border": "#334155",
    "bevel": "inset 0 1px 0 rgba(255, 255, 255, 0.05)",
    "elevation": "0 1px 2px rgba(0, 0, 0, 0.40), inset 0 1px 0 rgba(255, 255, 255, 0.05)",
    "float": "0 12px 28px rgba(0, 0, 0, 0.40)",
    # typography
    "text": "#F8FAFC", "text2": "#CBD5E1", "text3": "#94A3B8", "muted": "#64748B",
    # semantics
    "blue": "#0EA5E9", "sky": "#38BDF8", "steel": "#0369A1",
    "crimson": "#E11D48", "rose": "#F43F5E", "rose_soft": "#FB7185", "crimson_deep": "#BE123C",
    "teal_deep": "#14B8A6", "teal": "#2DD4BF",
    "violet_deep": "#8B5CF6", "violet": "#A78BFA",
    "champagne": "#57A6CB", "champagne_deep": "#488BAA", "champagne_ink": "#B7DBEB",
    "champagne_tint": "rgba(87, 166, 203, 0.12)", "champagne_line": "rgba(87, 166, 203, 0.38)",
    "slate": "#64748B", "grid": "rgba(148, 163, 184, 0.10)",
    "tip_bg": "#0D1829", "tip_border": "#334155",
}
M = MATTE

# --------------------------------------------------------------------------------------
# LUXE: smoked obsidian glass + brushed champagne-gold / cool steel metal (dark mode material layer).
# Depth comes from layered translucent navy surfaces, crisp 1px gradient metal borders (padding-box /
# border-box masking), a 1px top specular catch and grounded black elevation. Never coloured blur glows.
# --------------------------------------------------------------------------------------
LUXE = {
    "canvas_top": "#0D213D", "canvas_mid": "#06101F", "canvas_bot": "#030811",
    "glass": "linear-gradient(158deg, rgba(21, 41, 70, 0.93) 0%, rgba(12, 25, 46, 0.95) 46%, rgba(6, 14, 27, 0.97) 100%)",
    "glass_solid": "#0B172B", "glass_deep": "#091527", "recess": "#081325",
    "gold": "#51A4CB", "gold_hi": "#73C1E5", "gold_lo": "#337D9F", "gold_btn_hi": "#63B6DC", "gold_btn_lo": "#3B90B8",
    "steel": "#38557A", "steel_hi": "#5A7BA6", "steel_lo": "rgba(56, 85, 122, 0.30)",
    "rim_gold": ("linear-gradient(135deg, rgba(162, 217, 243, 1) 0%, rgba(88, 175, 215, 0.70) 16%, "
                 "rgba(90, 123, 166, 0.46) 40%, rgba(56, 85, 122, 0.30) 68%, rgba(88, 175, 215, 0.70) 100%)"),
    "rim_steel": ("linear-gradient(135deg, rgba(168, 196, 230, 0.90) 0%, rgba(90, 123, 166, 0.58) 20%, "
                  "rgba(56, 85, 122, 0.30) 60%, rgba(140, 172, 212, 0.62) 100%)"),
    "rim_soft": ("linear-gradient(150deg, rgba(115, 193, 229, 0.85) 0%, rgba(103, 143, 161, 0.50) 12%, rgba(90, 123, 166, 0.42) 30%, "
                 "rgba(56, 85, 122, 0.24) 62%, rgba(110, 146, 192, 0.46) 100%)"),
    "specular": "inset 0 1px 0 rgba(255, 255, 255, 0.08)",
    "lift": "0 12px 32px rgba(0, 0, 0, 0.55), inset 0 1px 0 rgba(255, 255, 255, 0.08)",
    "lift_hover": "0 16px 38px rgba(0, 0, 0, 0.60), inset 0 1px 0 rgba(255, 255, 255, 0.11)",
    "recess_shadow": "inset 0 1px 2px rgba(0, 0, 0, 0.45), inset 0 -1px 0 rgba(255, 255, 255, 0.04)",
    "seg_gold": "linear-gradient(180deg, #63B6DC 0%, #3B90B8 100%)", "seg_gold_ink": "#08111F",
    "seg_blue": "linear-gradient(180deg, #2596E8 0%, #0D6EC2 100%)", "seg_blue_ink": "#FFFFFF",
    "bar_blue": "linear-gradient(90deg, #0284C7 0%, #38BDF8 100%)",
    "bar_gold": "linear-gradient(90deg, #337D9F 0%, #63B6DC 100%)",
    "sheen": "linear-gradient(180deg, rgba(255, 255, 255, 0.22) 0%, rgba(255, 255, 255, 0) 55%)",
    "text": "#F8FAFC", "sub": "#8FA3BF", "label": "#A9B8CC",
}
L = LUXE

# Component theme keys -> matte token. Every component's dark dict is passed through matte_overlay(),
# so the components, views, charts and the shell can never drift from MATTE.
_MATTE_KEYMAP = {
    "bg": M["canvas"], "bg_center": M["canvas"], "canvas": M["canvas"],
    "panel": M["surface"], "panel_solid": M["surface"], "card": M["surface"], "cockpit": M["surface"],
    "raised": M["elevated"], "raised2": M["elevated2"], "badge_bg": M["elevated"],
    "line": M["hairline"], "line2": M["hairline_strong"], "rule": M["hairline"], "panel_border": M["hairline"],
    "pill_border": M["hairline"], "legend_border": M["hairline"], "hdr_border": M["hairline"],
    "pill_bg": M["elevated"], "seg_bg": M["elevated"], "legend_bg": "rgba(13, 24, 41, 0.94)", "cam_bg": M["surface"],
    "gold": M["champagne"], "amber": M["champagne"], "headline": M["champagne"], "hint": M["champagne"],
    "pulse": M["champagne"], "gold_deep": M["champagne_deep"], "gold_tint": M["champagne_tint"],
    "gold_line": M["champagne_line"],
    "red": M["rose"], "red_hi": M["rose_soft"], "red_tint": "rgba(244, 63, 94, 0.12)",
    "cyan_tint": "rgba(14, 165, 233, 0.12)", "teal_tint": "rgba(45, 212, 191, 0.12)",
    "text": M["text"], "text2": M["text2"], "text3": M["text3"], "grid": M["grid"],
    "tip_bg": M["tip_bg"], "tip_border": M["tip_border"], "tip_shadow": M["float"],
    "panel_shadow": M["elevation"], "card_shadow": M["elevation"], "shadow": M["elevation"], "stage_shadow": M["elevation"],
    "seg_on_bg": M["champagne_tint"], "seg_on_fg": M["champagne_ink"],
    "seg_blue_bg": "rgba(14, 165, 233, 0.16)", "seg_blue_fg": "#E0F2FE",
    "pill_active_bg": M["champagne_tint"], "pill_active_border": M["champagne_line"], "pill_active_text": M["champagne_ink"],
    "on_fg": M["champagne_ink"], "modal_bg": "rgba(6, 12, 23, 0.86)",
    "land": M["land"], "land_stroke": M["land_stroke"], "land_active": M["land_active"], "ocean": M["water"],
    "hdr_grad": M["surface"], "halo_stroke": "rgba(6, 12, 23, 0.85)", "dot_zero_stroke": "rgba(6, 12, 23, 0.85)",
    "badge_ring": M["canvas"], "pupil": M["canvas"],
    "tier0": M["sky"], "tier1": M["champagne"], "tier2": M["rose"],
    "tiers": (M["sky"], M["champagne"], M["rose"]), "glows": (M["sky"], M["champagne"], M["rose"]),
    "bar_txt0": M["canvas"], "bar_txt1": M["canvas"], "bar_text": (M["canvas"], M["canvas"], M["text"]),
}


def matte_overlay(dark: dict) -> dict:
    """Re-skin a component's dark theme dict with the MATTE tokens (only keys it already has)."""
    return {**dark, **{k: v for k, v in _MATTE_KEYMAP.items() if k in dark}}


# --------------------------------------------------------------------------------------
# Unified Project AEGIS Semantic Color System (100% Tableau Executive Suite Parity)
# --------------------------------------------------------------------------------------
AEGIS_SEMANTIC = {
    "dark": {
        "volume": M["blue"],
        "volume_hi": M["sky"],
        "hero_white": M["text"],
        "lethality": M["rose"],
        "lethality_hi": M["rose_soft"],
        "lethality_deep": M["crimson"],
        "gold": M["champagne"],
        "gold_deep": M["champagne_deep"],
        "teal": M["teal"],
        "teal_deep": M["teal_deep"],
        "violet": M["violet"],
        "violet_deep": M["violet_deep"],
        "slate": M["slate"],
        "grid": M["grid"],
        "canvas": M["canvas"],
        "canvas_mid": M["canvas"],
        "sidebar": M["sidebar"],
        "glass": M["surface"],
        "panel": M["surface"],
        "raised": M["elevated"],
        "raised2": M["elevated2"],
        "border_cyan": M["hairline"],
        "border_cyan_hi": M["hairline_strong"],
        "border_gold": M["champagne_line"],
        "tip_bg": M["tip_bg"],
        "tip_border": M["tip_border"],
        "attack_palette": ("#0EA5E9", "#38BDF8", "#A78BFA", "#2DD4BF", "#6366F1", "#64748B"),
        "tiers": (M["sky"], M["violet"], M["rose"]),
    },
    "light": {
        "volume": "#0284C7",
        "volume_hi": "#0EA5E9",
        "hero_white": "#0F172A",
        "lethality": "#E11D48",
        "lethality_hi": "#F43F5E",
        "lethality_deep": "#BE123C",
        "gold": "#3290BB",
        "gold_deep": "#21769D",
        "teal": "#0D9488",
        "teal_deep": "#0F766E",
        "violet": "#7C3AED",
        "violet_deep": "#6D28D9",
        "slate": "#64748B",
        "grid": "rgba(15, 23, 42, 0.10)",
        "canvas": "#F4F5FB",
        "canvas_mid": "#EEF2FA",
        "sidebar": "#FFFFFF",
        "glass": "rgba(255, 255, 255, 0.94)",
        "panel": "#FFFFFF",
        "raised": "#F1F5FA",
        "raised2": "#E2E8F0",
        "border_cyan": "rgba(14, 165, 233, 0.22)",
        "border_cyan_hi": "rgba(2, 132, 199, 0.40)",
        "border_gold": "rgba(50, 144, 187, 0.42)",
        "tip_bg": "#0B1A30",
        "tip_border": "#38BDF8",
        "attack_palette": ("#0284C7", "#0EA5E9", "#7C3AED", "#0D9488", "#4F46E5", "#64748B"),
        "tiers": ("#0284C7", "#7C3AED", "#E11D48"),
    },
}

_SHARED = {
    "red": M["rose"], "red_deep": M["crimson"], "red_soft": M["rose_soft"],
    "indigo": M["blue"], "violet": M["violet"], "violet_deep": M["violet_deep"],
    "green": M["teal"], "orange": M["champagne"], "yellow": M["champagne"],
    "gold": M["champagne"], "gold_deep": M["champagne_deep"],
    "teal": M["teal"], "teal_deep": M["teal_deep"],
    "cyan": M["sky"], "cyan_deep": M["blue"],
    "purple": M["violet"], "slate": M["slate"],
}
PALETTES = {
    "dark": {
        **_SHARED,
        "bg": M["canvas"], "bg_mid": M["canvas"], "side": M["sidebar"],
        "card": M["surface"], "card_solid": M["surface"],
        "raised": M["elevated"], "raised2": M["elevated2"],
        "line": M["hairline"], "line_strong": M["hairline_strong"], "line_soft": M["hairline_soft"],
        "control_border": M["control_border"],
        "gold_line": M["champagne_line"], "gold_tint": M["champagne_tint"], "gold_ink": M["champagne_ink"],
        "text": M["text"], "text2": M["text2"], "text3": M["text3"], "muted": M["muted"],
        "nav_on": M["champagne_tint"],
        "nav_on_text": M["text"], "nav_on_icon": M["champagne"],
        "accent_soft": "rgba(14, 165, 233, 0.14)",
        "red_tint": "rgba(244, 63, 94, 0.12)", "grid": M["grid"],
        "hover_bg": M["tip_bg"], "hover_border": M["tip_border"],
        "map_none": M["land"], "map_line": M["land_stroke"], "track": "#16263C",
        "map_bins": ["#BAE6FD", M["sky"], M["blue"], M["champagne"], M["rose"]],
        "heat": [M["surface"], M["steel"], M["sky"], M["rose"]],
        "shadow": M["elevation"], "float": M["float"], "bevel": M["bevel"],
        "globe": "globe-dark.svg", "page_glow": "transparent",
        "kpi_bg": M["surface"],
        "kpi_border": M["hairline"],
        "kpi_up_bg": "rgba(244, 63, 94, 0.10)", "kpi_up_fg": M["rose_soft"],
        "kpi_dn_bg": "rgba(45, 212, 191, 0.10)", "kpi_dn_fg": M["teal"],
        "kpi_inj": M["teal"], "kpi_amb": M["champagne"],
        "kpi_inc_tint": "rgba(56, 189, 248, 0.10)",
        "kpi_grp_tint": "rgba(167, 139, 250, 0.10)",
        "kpi_amb_tint": "rgba(87, 166, 203, 0.10)",
        "kpi_deep_tint": "rgba(244, 63, 94, 0.10)",
        "kpi_fat_val": M["rose_soft"],
    },
    "light": {
        **_SHARED,
        "red": "#E11D48", "red_deep": "#BE123C", "red_soft": "#F43F5E",
        "indigo": "#0284C7", "violet": "#7C3AED", "violet_deep": "#6D28D9",
        "green": "#0D9488", "orange": "#3290BB", "yellow": "#3290BB",
        "gold": "#3290BB", "gold_deep": "#21769D",
        "teal": "#0D9488", "teal_deep": "#0F766E",
        "cyan": "#0284C7", "cyan_deep": "#0369A1",
        "bg": "#F4F5FB", "bg_mid": "#EDF2FA", "side": "#FFFFFF",
        "card": "#FFFFFF", "card_solid": "#FFFFFF",
        "raised": "#F1F5FA", "raised2": "#E2E8F0",
        "line": "rgba(15, 23, 42, 0.12)", "line_strong": "rgba(15, 23, 42, 0.24)", "line_soft": "rgba(15, 23, 42, 0.07)",
        "control_border": "rgba(15, 23, 42, 0.18)",
        "gold_line": "rgba(50, 144, 187, 0.44)", "gold_tint": "rgba(50, 144, 187, 0.14)", "gold_ink": "#1A5D7C",
        "text": "#0F172A", "text2": "#334155", "text3": "#64748B", "muted": "#64748B",
        "float": "0 12px 28px rgba(15, 23, 42, 0.12)", "bevel": "inset 0 1px 0 rgba(255, 255, 255, 0.6)",
        "nav_on": "linear-gradient(90deg, rgba(50, 144, 187, 0.16), rgba(2, 132, 199, 0.08))",
        "nav_on_text": "#0F172A", "nav_on_icon": "#3290BB",
        "accent_soft": "rgba(2, 132, 199, 0.12)",
        "red_tint": "#FFE4E6", "grid": "rgba(15, 23, 42, 0.09)",
        "hover_bg": "#FFFFFF", "hover_border": "#0284C7",
        "map_none": "#E2E8F0", "map_line": "#FFFFFF", "track": "#E8EEF6",
        "map_bins": ["#E0F2FE", "#7DD3FC", "#0EA5E9", "#3290BB", "#E11D48"],
        "heat": ["#F1F5FA", "#BAE6FD", "#0284C7", "#E11D48"],
        "shadow": "0 1px 2px rgba(15, 23, 42, 0.04), 0 6px 20px rgba(15, 23, 42, 0.06)",
        "globe": "globe-light.svg", "page_glow": "rgba(14, 165, 233, 0.07)",
        "kpi_bg": "#FFFFFF", "kpi_border": "rgba(15, 23, 42, 0.13)",
        "kpi_up_bg": "#FFE4E6", "kpi_up_fg": "#BE123C",
        "kpi_dn_bg": "#CCFBF1", "kpi_dn_fg": "#0F766E",
        "kpi_inj": "#0D9488", "kpi_amb": "#3290BB",
        "kpi_inc_tint": "#E0F2FE",
        "kpi_grp_tint": "#EDE9FE",
        "kpi_amb_tint": "#C6EDFF",
        "kpi_deep_tint": "#FFE4E6",
        "kpi_fat_val": "#E11D48",
    },
}
# Attack-type colours of the donut and every chart that shows attack types (Tableau parity).
SERIES = ["cyan_deep", "cyan", "gold", "red", "teal", "slate"]


def palette(mode: str) -> dict:
    return PALETTES.get(mode, PALETTES["dark"])


def esc(x) -> str:
    return html.escape(str(x), quote=True)


# --------------------------------------------------------------------------------------
# number formatting
# --------------------------------------------------------------------------------------
def _missing(x) -> bool:
    return x is None or (isinstance(x, float) and np.isnan(x))


def fmt_int(x) -> str:
    return "n/a" if _missing(x) else f"{int(round(x)):,}"


def fmt_pct(x, d: int = 1) -> str:
    return "n/a" if _missing(x) else f"{x:.{d}f}%"


def fmt_share(frac, d: int = 1) -> str:
    """A 0-1 fraction as a percentage; n/a when there is nothing to divide (an empty selection)."""
    return "n/a" if _missing(frac) else f"{100 * frac:.{d}f}%"


def fmt_num(x, d: int = 1) -> str:
    return "n/a" if _missing(x) else f"{x:,.{d}f}"


def fmt_p(p) -> str:
    if _missing(p):
        return "n/a"
    return "< 0.001" if p < 0.001 else f"{p:.3f}"


def fmt_delta(x) -> str:
    return "n/a" if _missing(x) else f"{x:+.1f}%"


# --------------------------------------------------------------------------------------
# icons: Google Material Symbols (Rounded), the icon font Streamlit already bundles, so no download
# and no external request. Each name below is a Material Symbols ligature.
# --------------------------------------------------------------------------------------
ICONS = {
    "overview": "space_dashboard", "incidents": "crisis_alert", "groups": "groups", "regions": "public",
    "trends": "trending_up", "impact": "ecg_heart", "analysis": "query_stats", "data": "database",
    "target": "target", "people": "groups", "casualties": "personal_injury", "fatalities": "deceased",
    "trend_up": "trending_up", "trend_down": "trending_down", "calendar": "calendar_month", "info": "info",
    "flag": "flag", "attack": "explosion", "building": "apartment", "search": "search",
    "timeline": "timeline", "travel_explore": "travel_explore", "city": "location_city", "bomb": "bomb",
    "crosshair": "my_location", "unknown": "question_mark", "claim": "campaign", "warning": "warning",
    "verified": "verified", "bulb": "lightbulb",
}
TOPIC_ICON = {"Trend": "trends", "Geography": "regions", "Method": "attack", "Groups": "groups",
              "Human impact": "impact", "Data quality": "data"}
NAV = [("Overview", "overview"), ("Incidents", "incidents"), ("Groups", "groups"), ("Regions", "regions"),
       ("Trends", "trends"), ("Human Impact", "impact"), ("Analysis", "analysis")]
SYMBOLS = "'Material Symbols Rounded'"


def icon(name: str, size: int = 18, filled: bool = False) -> str:
    """A Material Symbols icon; it takes the surrounding text colour, so it follows the theme."""
    fill = " fill" if filled else ""
    return f'<span class="ms{fill}" style="font-size:{size}px" aria-hidden="true">{ICONS[name]}</span>'


def _img(svg: str, w: int, h: int, cls: str = "", alt: str = "") -> str:
    src = "data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode()
    return f'<img class="{cls}" src="{src}" width="{w}" height="{h}" alt="{esc(alt)}"/>'


@functools.lru_cache(maxsize=1)
def _aegis_logo_b64() -> tuple[str, int, int]:
    """Load official 4K AEGIS emblem as ultra-crisp HiDPI base64 PNG (zero clipping/box)."""
    if LOGO_4K.exists():
        try:
            from PIL import Image

            with Image.open(LOGO_4K) as im:
                im = im.convert("RGBA")
                bbox = im.getbbox()
                if bbox:
                    im = im.crop(bbox)
                target_w = 400  # >4x retina density for the 68px-tall flagship lockup
                ratio = target_w / float(im.width)
                target_h = max(1, int(round(im.height * ratio)))
                im_hd = im.resize((target_w, target_h), Image.Resampling.LANCZOS)
                buf = io.BytesIO()
                im_hd.save(buf, format="PNG", optimize=True)
                return base64.b64encode(buf.getvalue()).decode("ascii"), target_w, target_h
        except Exception:
            raw = LOGO_4K.read_bytes()
            return base64.b64encode(raw).decode("ascii"), 400, 286
    return "", 50, 36


def _shield(collapsed: bool = False) -> str:
    """Flagship emblem: 68px tall (36px on the collapsed rail), aspect kept, no box, no filter, no halo."""
    b64, nw, nh = _aegis_logo_b64()
    h = 36 if collapsed else 76
    w = max(1, int(round(h * (nw / float(max(nh, 1))))))
    if b64:
        return (
            f'<img class="logo aegis-logo" src="data:image/png;base64,{b64}" '
            f'width="{w}" height="{h}" alt="AEGIS emblem" '
            'style="object-fit:contain;background:transparent;border:0;'
            'image-rendering:-webkit-optimize-contrast;display:block;flex:none"/>'
        )
    return _img(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48">'
        '<polygon points="24,4 44,42 36,42 24,18 12,42 4,42" fill="#57A6CB"/>'
        '<circle cx="24" cy="30" r="8" fill="#0EA5E9" opacity=".85"/></svg>',
        w, h, "logo aegis-logo", "AEGIS",
    )


_MEDAL_RIM = ('<linearGradient id="rim" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#73C1E5"/>'
              '<stop offset=".45" stop-color="#5A7BA6" stop-opacity=".55"/><stop offset="1" stop-color="#51A4CB" stop-opacity=".7"/></linearGradient>')
_MEDAL_GLYPH = {
    # crimson concentric radar
    "inc": ('<linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FB7185"/><stop offset="1" stop-color="#BE123C"/></linearGradient>',
            '<circle cx="32" cy="32" r="17" fill="none" stroke="url(#g)" stroke-width="2.6"/>'
            '<circle cx="32" cy="32" r="11" fill="none" stroke="url(#g)" stroke-width="2.4"/>'
            '<circle cx="32" cy="32" r="4.6" fill="url(#g)"/><circle cx="30.6" cy="30.6" r="1.4" fill="#FFE4E6" opacity=".8"/>'
            '<path d="M32 9v6M32 49v6M9 32h6M49 32h6" stroke="#F43F5E" stroke-width="1.6" stroke-linecap="round" opacity=".75"/>'),
    # electric-blue syndicate nodes
    "grp": ('<linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#7DD3FC"/><stop offset="1" stop-color="#0284C7"/></linearGradient>',
            '<circle cx="32" cy="23" r="6.2" fill="url(#g)"/><path d="M21 44c0-7 5-11.5 11-11.5S43 37 43 44z" fill="url(#g)"/>'
            '<circle cx="18.5" cy="27" r="4.6" fill="url(#g)" opacity=".85"/><path d="M10.5 43.5c0-5.4 3.6-8.8 8-8.8 2.3 0 4.2.8 5.6 2.3-1.9 2-2.9 4.2-3.1 6.5z" fill="url(#g)" opacity=".85"/>'
            '<circle cx="45.5" cy="27" r="4.6" fill="url(#g)" opacity=".85"/><path d="M53.5 43.5c0-5.4-3.6-8.8-8-8.8-2.3 0-4.2.8-5.6 2.3 1.9 2 2.9 4.2 3.1 6.5z" fill="url(#g)" opacity=".85"/>'
            '<circle cx="30.4" cy="21.4" r="1.6" fill="#E0F2FE" opacity=".7"/>'),
    # brushed-gold stacked casualty discs
    "cas": ('<linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#A2D9F3"/><stop offset=".5" stop-color="#51A4CB"/><stop offset="1" stop-color="#266C8C"/></linearGradient>',
            ''.join(f'<ellipse cx="{cx}" cy="{cy + 3.2}" rx="9.5" ry="3.6" fill="#205F7C"/><ellipse cx="{cx}" cy="{cy}" rx="9.5" ry="3.6" fill="url(#g)" stroke="#164860" stroke-width=".5"/>'
                    for cx, cy in ((24, 42), (24, 36), (24, 30), (40, 42), (40, 36), (32, 24)))
            + '<ellipse cx="32" cy="23.2" rx="5" ry="1.4" fill="#D6F2FF" opacity=".55"/>'),
    # brushed-steel alert shield with crimson mark
    "fat": ('<linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#C9D6E6"/><stop offset=".5" stop-color="#6F8CB0"/><stop offset="1" stop-color="#34507A"/></linearGradient>',
            '<path d="M32 12l15 5.5v11.2c0 10.2-6.4 18.1-15 21.3-8.6-3.2-15-11.1-15-21.3V17.5z" fill="none" stroke="url(#g)" stroke-width="2.6" stroke-linejoin="round"/>'
            '<path d="M32 16.6l11 4v8.1c0 7.8-4.6 13.8-11 16.6-6.4-2.8-11-8.8-11-16.6v-8.1z" fill="#0E1D33"/>'
            '<rect x="30.2" y="21.5" width="3.6" height="13" rx="1.8" fill="#F43F5E"/><circle cx="32" cy="39.6" r="2.2" fill="#F43F5E"/>'),
}


@functools.lru_cache(maxsize=8)
def medallion(kind: str, size: int = 48) -> str:
    """Sculpted metallic KPI medallion as an <img> data URI (st.html strips inline SVG)."""
    grad, glyph = _MEDAL_GLYPH.get(kind, _MEDAL_GLYPH["inc"])
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">'
           f'<defs>{_MEDAL_RIM}<radialGradient id="disc" cx=".38" cy=".3" r=".78"><stop offset="0" stop-color="#20385C"/>'
           f'<stop offset=".62" stop-color="#0D1C33"/><stop offset="1" stop-color="#070F1E"/></radialGradient>{grad}</defs>'
           '<circle cx="32" cy="32" r="30.5" fill="url(#disc)" stroke="url(#rim)" stroke-width="1.4"/>'
           '<circle cx="32" cy="32" r="26.5" fill="none" stroke="#FFFFFF" stroke-opacity=".06"/>'
           f'{glyph}</svg>')
    return _img(svg, size, size, cls=f"kpi-medal {kind}", alt="")


# --------------------------------------------------------------------------------------
# CSS
# --------------------------------------------------------------------------------------
@functools.lru_cache(maxsize=1)
def font_face_css() -> str:
    """@font-face rules pointing at the statically served fonts (a few hundred bytes, not the font data)."""
    spec = [("Instrument Sans", 400, "instrument-sans-latin-400-normal.woff2"),
            ("Instrument Sans", 500, "instrument-sans-latin-500-normal.woff2"),
            ("Instrument Sans", 600, "instrument-sans-latin-600-normal.woff2")]
    out = []
    for family, weight, fname in spec:
        if not (FONTS / fname).exists():  # falls back to the system font stack
            continue
        out.append(f"@font-face{{font-family:'{family}';font-weight:{weight};font-style:normal;font-display:swap;"
                   f"src:url({STATIC_URL}/fonts/{fname}) format('woff2');}}")
    return "".join(out)


def _root_vars(mode: str, side_collapsed: bool = False) -> str:
    p = palette(mode)
    v = {f"--{k.replace('_', '-')}": val for k, val in p.items() if isinstance(val, str) and k not in ("globe",)}
    v.update({"--sans": FONT_SANS, "--globe": f"url({STATIC_URL}/{p['globe']})",
              "--side-w": "64px" if side_collapsed else "218px",
              "--pad-t": "12px", "--pad-b": "8px", "--head": "52px", "--kpi": "78px",
              "--gap": "12px", "--foot": "18px", "--radius": "10px"})
    scheme = "dark" if mode == "dark" else "light"
    return ":root{color-scheme:" + scheme + ";" + ";".join(f"{k}:{val}" for k, val in v.items()) + "}"


def _nav_icon_css() -> str:
    return "".join(f'div.st-key-nav [data-testid="stRadioGroup"] > div:nth-child({i}) label::before{{content:"{ICONS[ic]}"}}'
                   for i, (_, ic) in enumerate(NAV, start=1))


def _filter_icon_css() -> str:
    pairs = [("f_regions", "regions"), ("f_countries", "flag"), ("f_groups", "groups"), ("f_attacks", "attack"),
             ("f_targets", "building"), ("q", "search")]
    return "".join(f'div.st-key-{k} :is([data-testid="stMultiSelect"] div[role="group"], [data-testid="stTextInputRootElement"])::before'
                   f'{{content:"{ICONS[ic]}"}}' for k, ic in pairs)


BASE_CSS = r"""
/* ---------- Streamlit chrome a dashboard does not need ---------- */
[data-testid="stDecoration"], footer, #MainMenu, [data-testid="stStatusWidget"], [data-testid="stToolbarActions"],
[data-testid="stAppDeployButton"] {display:none !important}
@media (min-width: 1180px){
  header[data-testid="stHeader"], [data-testid="stToolbar"], [data-testid="stSidebarHeader"], [data-testid="stSidebarCollapseButton"],
  [data-testid="stExpandSidebarButton"], [data-testid="stSidebarCollapsedControl"] {display:none !important}
}
[data-testid="stElementContainer"]:has(> style), [data-testid="stElementContainer"]:has(> [data-testid="stHtml"] > style),
[data-testid="stElementContainer"]:has(iframe[srcdoc*="__aegisSearchKey"]){display:none !important}
[data-stale="true"], [data-stale="true"] * {opacity:1 !important; transition:none !important}

/* ---------- base ---------- */
html, body, .stApp, [data-testid="stAppViewContainer"]{background:var(--bg) !important;color:var(--text);font-family:var(--sans)}
.stApp{background:var(--bg) !important}
.stApp, .stApp *{-webkit-font-smoothing:antialiased;-moz-osx-font-smoothing:grayscale}
.stApp :is(input, button, [data-testid="stPopoverButton"]){transition:border-color 150ms ease, background-color 150ms ease, color 150ms ease}
.stApp, .stApp button, .stApp input, .stApp textarea, .stApp label, .stApp p, .stApp div, .stApp span, .stApp li{font-family:var(--sans)}
span[data-testid="stIconMaterial"], span[data-testid="stIconMaterial"] *{font-family:"Material Symbols Rounded","Material Symbols Outlined" !important;letter-spacing:0 !important}
.stApp p, .stApp label, .stApp span{color:inherit}
::selection{background:rgba(56,189,248,.28)}
*{scrollbar-width:thin;scrollbar-color:var(--line-strong) transparent}
.stApp .ms, .ms{font-family:'Material Symbols Rounded' !important;font-weight:normal;font-style:normal;line-height:1;letter-spacing:0 !important;
  text-transform:none;display:inline-block;white-space:nowrap;direction:ltr;font-feature-settings:'liga';-webkit-font-smoothing:antialiased;
  font-variation-settings:'FILL' 0,'wght' 400,'GRAD' 0,'opsz' 24;width:1em;height:1em;overflow:hidden;flex:none;vertical-align:middle}
.stApp .ms.fill, .ms.fill{font-variation-settings:'FILL' 1,'wght' 400,'GRAD' 0,'opsz' 24}

/* ---------- main canvas ---------- */
[data-testid="stMain"]{overflow-x:hidden}
[data-testid="stMainBlockContainer"]{padding:var(--pad-t) 22px var(--pad-b) 22px !important;max-width:none !important}
[data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"]{gap:var(--gap) !important}
[data-testid="stMainBlockContainer"] [data-testid="stVerticalBlock"]{min-width:0}
[data-testid="stElementContainer"]{margin:0 !important}

/* ---------- desktop: header, KPI band and two rows of panels fill exactly one screen ---------- */
@media (min-width: 1180px){
  div.st-key-hdr{height:var(--head) !important;flex:0 0 auto !important;justify-content:center}
  div.st-key-body{height:var(--body) !important;flex:0 0 auto !important}
  :is(div.st-key-body, div[class*="st-key-row_"], div[class*="st-key-p_s_"]) > [data-testid="stLayoutWrapper"]{height:100% !important;flex:1 1 0 !important;min-height:0 !important}
  :is(div.st-key-body, div[class*="st-key-row_"], div[class*="st-key-p_s_"]) > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"]{height:100% !important;align-items:stretch !important;flex-wrap:nowrap !important;gap:var(--gap) !important}
  :is(div.st-key-body, div[class*="st-key-row_"], div[class*="st-key-p_s_"]) > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]{height:100% !important;min-width:0 !important}
  :is(div.st-key-body, div[class*="st-key-row_"], div[class*="st-key-p_s_"]) > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] > [data-testid="stVerticalBlock"]{height:100% !important;gap:var(--gap) !important}
  :is(div.st-key-body, div[class*="st-key-row_"]) > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] > [data-testid="stVerticalBlock"] > [data-testid="stLayoutWrapper"]{flex:1 1 0 !important;min-height:0 !important}
  [data-testid="stLayoutWrapper"]:has(> div.st-key-row_a){flex-grow:var(--fa) !important}
  [data-testid="stLayoutWrapper"]:has(> div.st-key-row_b){flex-grow:calc(1 - var(--fa)) !important}
  div[class*="st-key-row_"]{height:100% !important}
  div[class*="st-key-p_"]{height:100% !important;min-height:0 !important}
  div[class*="st-key-p_"] > [data-testid="stElementContainer"]:has([data-testid="stPlotlyChart"]){flex:1 1 0 !important;height:auto !important;min-height:0}
  div[class*="st-key-p_s_"] [data-testid="stColumn"] > [data-testid="stVerticalBlock"] > [data-testid="stElementContainer"]:has([data-testid="stPlotlyChart"]){flex:1 1 0 !important;height:auto !important;min-height:0 !important}
  div[class*="st-key-p_"] > [data-testid="stElementContainer"]:has(.fill){flex:1 1 0 !important;min-height:0;overflow:hidden}
  div[class*="st-key-p_"] > [data-testid="stElementContainer"]:has(.fill) [data-testid="stHtml"]{height:100%}
}

/* ---------- page header ---------- */
div.st-key-hdr{position:relative;z-index:20}
div.st-key-hdr [data-testid="stHorizontalBlock"]{align-items:center !important;flex-wrap:nowrap !important;gap:9px !important}
.ttl-wrap{border-left:2px solid var(--gold);padding-left:12px;display:flex;flex-direction:column;justify-content:center;gap:4px}
.ttl{font-size:22px;font-weight:700;letter-spacing:-.012em;line-height:1.08;color:var(--text);white-space:nowrap}
.sub{font-size:10px;font-weight:600;color:var(--muted);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;letter-spacing:.14em;text-transform:uppercase;line-height:1.1}
div.st-key-q [data-testid="stTextInputRootElement"], div[class*="st-key-f_"] [data-testid="stMultiSelect"] div[role="group"]{position:relative}
div.st-key-q [data-testid="stTextInputRootElement"]::before, div[class*="st-key-f_"] [data-testid="stMultiSelect"] div[role="group"]::before{position:absolute;left:11px;top:50%;
  transform:translateY(-50%);color:var(--text3);font-family:'Material Symbols Rounded';font-size:18px;line-height:1;width:18px;height:18px;overflow:hidden;
  font-feature-settings:'liga';font-variation-settings:'FILL' 0,'wght' 400,'GRAD' 0,'opsz' 20;z-index:2;pointer-events:none}
div.st-key-q input{padding-left:36px !important}
div.st-key-q [data-testid="stTextInputRootElement"]{height:38px;border-radius:9px !important;background:var(--raised) !important;
  border:1px solid var(--control-border) !important;box-shadow:var(--bevel);transition:border-color 150ms ease}
div.st-key-q [data-testid="stTextInputRootElement"]:hover{border-color:var(--line-strong) !important}
div.st-key-q [data-testid="stTextInputRootElement"]:focus-within{border-color:var(--gold-line) !important}
div.st-key-q [data-testid="stTextInputRootElement"] > div{background:transparent !important;border:0 !important}
.kbd{position:absolute;right:12px;top:50%;transform:translateY(-50%);font-size:11px;color:var(--text3);border:1px solid var(--line-strong);border-radius:5px;padding:1px 6px;pointer-events:none}
div.st-key-hdr [data-testid="stPopoverButton"]{height:38px;min-height:38px;border-radius:9px !important;background:var(--raised) !important;
  border:1px solid var(--control-border) !important;color:var(--text2) !important;padding:0 10px !important;box-shadow:var(--bevel);
  transition:border-color 150ms ease,background-color 150ms ease,color 150ms ease}
div.st-key-hdr [data-testid="stPopoverButton"]:hover{background:var(--raised2) !important;border-color:var(--line-strong) !important;color:var(--text) !important}
div.st-key-pop_date [data-testid="stPopoverButton"]{border:1px solid var(--control-border) !important;color:var(--text) !important;background:var(--raised) !important;padding:0 13px !important;box-shadow:var(--bevel)}
div.st-key-pop_date [data-testid="stPopoverButton"]:hover{border-color:var(--gold-line) !important;background:var(--raised2) !important}
div.st-key-pop_date [data-testid="stPopoverButton"] span[data-testid="stIconMaterial"]{color:var(--gold) !important}
div:is(.st-key-pop_gov, .st-key-pop_gear) [data-testid="stPopoverButton"]{width:36px !important;min-width:36px !important;padding:0 !important;justify-content:center !important}
div:is(.st-key-pop_gov, .st-key-pop_gear) [data-testid="stPopoverButton"] div[aria-hidden="true"]{display:none}
div.st-key-hdr [data-testid="stPopoverButton"] p{font-size:13.5px !important;font-weight:600;white-space:nowrap}
div.st-key-hdr [data-testid="stPopoverButton"] span[data-testid="stIconMaterial"]{font-size:19px !important}

/* ---------- KPI cards ---------- */
.kpis{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;height:var(--kpi)}
.kpi{position:relative;overflow:hidden;display:flex;align-items:center;gap:12px;padding:8px 16px;background:var(--kpi-bg);
  border:1px solid var(--kpi-border);border-radius:var(--radius);box-shadow:var(--shadow);min-width:0;
  transition:border-color 150ms ease}
.kpi:hover{border-color:var(--line-strong)}
.kpi::before{content:"";position:absolute;top:0;left:0;right:0;height:2px;background:var(--cyan)}
.kpi.kpi-inc::before{background:var(--cyan-deep)}
.kpi.kpi-grp::before{background:var(--violet-deep)}
.kpi.kpi-cas::before{background:var(--gold)}
.kpi.kpi-fat::before{background:var(--red-deep)}
.kpi-i{width:40px;height:40px;border-radius:9px;display:grid;place-items:center;flex:none;background:var(--kpi-inc-tint);color:var(--cyan);border:1px solid rgba(56,189,248,.22)}
.kpi-i.inc{background:var(--kpi-inc-tint);color:var(--cyan);border:1px solid rgba(56,189,248,.22)}
.kpi-i.ind,.kpi-i.grp{background:var(--kpi-grp-tint);color:var(--violet);border:1px solid rgba(167,139,250,.22)}
.kpi-i.cas{background:var(--kpi-amb-tint);color:var(--gold);border:1px solid rgba(87,166,203,.26)}
.kpi-i.fat{background:var(--kpi-deep-tint);color:var(--red-soft);border:1px solid rgba(244,63,94,.24)}
.kpi-i.medal{width:46px;height:46px;background:none;border:0;border-radius:50%}
.kpi-i.medal img{width:100%;height:100%;display:block}
.kpi-b{min-width:0;flex:1;display:flex;flex-direction:column;justify-content:center}
.kpi-v{font-size:28px;font-weight:800;line-height:1.04;color:var(--text);letter-spacing:-.02em;font-variant-numeric:tabular-nums;white-space:nowrap}
.kpi.kpi-fat .kpi-v{color:var(--kpi-fat-val)}
.kpi-l{font-size:12.5px;font-weight:600;color:var(--text2);margin-top:2px;line-height:1.15;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.kpi-d{text-align:right;flex:none;display:flex;flex-direction:column;align-items:flex-end;justify-content:center;gap:3px}
.dl,.kpi-pill{font-size:11.5px;font-weight:700;white-space:nowrap;font-variant-numeric:tabular-nums}
.kpi-pill{display:inline-flex;align-items:center;gap:3px;padding:2px 8px;border-radius:999px;line-height:1.2}
.kpi-pill.up{background:var(--kpi-up-bg);color:var(--kpi-up-fg);border:1px solid rgba(244,63,94,.24)}
.kpi-pill.down{background:var(--kpi-dn-bg);color:var(--kpi-dn-fg);border:1px solid rgba(45,212,191,.24)}
.kpi-pill.flat{background:var(--raised);color:var(--text2);border:1px solid var(--line)}
.dl.up{color:var(--red-soft)} .dl.down{color:var(--teal)} .dl.flat{color:var(--text3)}
.dl-c{font-size:10.5px;font-weight:500;color:var(--text3);line-height:1.1;white-space:nowrap}
.kpi-split{margin-top:4px;display:flex;flex-direction:column;gap:3px;min-width:0}
.kpi-sbar{height:3.5px;border-radius:2px;overflow:hidden;display:flex;background:var(--track)}
.kpi-sbar i.f{display:block;height:100%;background:var(--red)}
.kpi-sbar i.w{display:block;height:100%;background:var(--kpi-inj)}
.kpi-stxt{font-size:11px;font-weight:500;line-height:1.1;color:var(--text2);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;font-variant-numeric:tabular-nums}
.kpi-stxt b{color:var(--text);font-weight:700}
.kpi-stxt .sf b{color:var(--red-soft)}
.kpi-stxt .sw b{color:var(--kpi-inj)}
.kpi-stxt .sep{margin:0 4px;color:var(--text3)}
.kpi-stxt .w-short{display:none}
@media (max-width: 1600px){
  .kpi-stxt .w-long{display:none} .kpi-stxt .w-short{display:inline}
  .kpi-stxt .sep{margin:0 3px}
  .kpi-d .dl-c{font-size:10px}
}

/* ---------- panels ---------- */
div[class*="st-key-p_"]{background:var(--card);border:1px solid var(--line);border-radius:var(--radius);padding:13px 16px 12px !important;
  display:flex !important;flex-direction:column !important;gap:6px !important;overflow:hidden;box-sizing:border-box;box-shadow:var(--shadow)}
div[class*="st-key-p_"] > [data-testid="stElementContainer"]{min-height:0}
div[class*="st-key-p_"] [data-testid="stFullScreenFrame"], div[class*="st-key-p_"] [data-testid="stPlotlyChart"]{height:100% !important;min-height:0 !important}
.ph{display:flex;align-items:center;justify-content:space-between;gap:8px;min-height:22px}
.pt{font-weight:600;font-size:15px;color:var(--text);line-height:1.25;display:flex;align-items:center;gap:7px;white-space:nowrap}
.pt .tip{color:var(--text3);cursor:help;display:inline-flex}
.ps{font-size:11.5px;color:var(--text3);line-height:1.3;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;margin-top:-2px}
.fill{height:100%}

/* ---------- sidebar: brand, navigation, globe ---------- */
section[data-testid="stSidebar"]{background:var(--side) !important;border-right:1px solid var(--line) !important;transition:width 150ms ease, min-width 150ms ease, max-width 150ms ease}
@media (min-width: 1180px){ section[data-testid="stSidebar"]{width:var(--side-w) !important;min-width:var(--side-w) !important;max-width:var(--side-w) !important} }
section[data-testid="stSidebar"]{overflow:hidden}
[data-testid="stSidebarContent"]{padding:0 !important;position:relative;z-index:1}
[data-testid="stSidebarUserContent"]{padding:18px 12px 12px !important}
[data-testid="stSidebar"] [data-testid="stVerticalBlock"]{gap:8px !important}
div.st-key-side_hdr{position:relative}
div.st-key-side_hdr div.st-key-side_toggle{position:absolute !important;top:-8px;right:-4px;width:auto !important;z-index:3}
div.st-key-side_toggle button{min-height:24px !important;height:24px !important;width:24px !important;padding:0 !important;border-radius:6px !important;
  background:transparent !important;border:1px solid var(--line) !important;color:var(--muted) !important;transition:border-color 150ms ease,color 150ms ease}
div.st-key-side_toggle button:hover{border-color:var(--line-strong) !important;color:var(--text2) !important}
.brand{display:flex;flex-direction:column;align-items:center;text-align:center;gap:0;padding:2px 0 14px;margin:0 2px 6px;border-bottom:1px solid var(--line)}
.brand.compact{padding:2px 0 10px;margin:0 0 4px}
.brand .aegis-logo{height:68px;width:auto;max-width:150px;object-fit:contain;background:transparent !important;border:0 !important;image-rendering:-webkit-optimize-contrast;flex:none;display:block}
.brand.compact .aegis-logo{height:36px;max-width:46px}
.brand-name{font-size:16px;font-weight:700;letter-spacing:.32em;margin:10px 0 0 .32em;color:#F8FAFC;line-height:1}
.brand-sub{font-size:11px;font-weight:500;color:#94A3B8;margin-top:5px;line-height:1.2;white-space:nowrap;letter-spacing:.01em}
div.st-key-nav [data-testid="stRadioGroup"]{gap:3px;flex-direction:column}
div.st-key-nav label[data-testid="stRadioOption"]{margin:0;padding:8px 11px;border-radius:8px;cursor:pointer;display:flex;align-items:center;gap:11px;
  color:var(--text3);border:1px solid transparent;border-left:3px solid transparent;transition:background-color 150ms ease,border-color 150ms ease,color 150ms ease}
div.st-key-nav label[data-testid="stRadioOption"]::before{width:20px;height:20px;flex:none;overflow:hidden;font-family:'Material Symbols Rounded';font-size:20px;line-height:1;
  font-feature-settings:'liga';font-variation-settings:'FILL' 0,'wght' 400,'GRAD' 0,'opsz' 24;-webkit-font-smoothing:antialiased}
div.st-key-nav label[data-testid="stRadioOption"] > div > div:first-child:not([data-testid]){display:none}
div.st-key-nav label[data-testid="stRadioOption"] p{font-size:13.5px;font-weight:500;color:inherit !important;white-space:nowrap}
div.st-key-nav label[data-testid="stRadioOption"]:hover{background:rgba(148,163,184,.08);color:var(--text2)}
div.st-key-nav label[data-testid="stRadioOption"]:has(input:checked){background:var(--nav-on);color:var(--nav-on-text);
  border:1px solid var(--gold-line);border-left:3px solid var(--gold)}
div.st-key-nav label[data-testid="stRadioOption"]:has(input:checked) p{font-weight:700}
div.st-key-nav label[data-testid="stRadioOption"]:has(input:checked)::before{color:var(--nav-on-icon);font-variation-settings:'FILL' 1,'wght' 400,'GRAD' 0,'opsz' 24}

/* ---------- widgets (both modes) ---------- */
[data-testid="stWidgetLabel"]{margin-bottom:2px !important;min-height:0 !important}
[data-testid="stWidgetLabel"] p{font-size:12px !important;font-weight:500 !important;color:var(--text2) !important}
div[class*="st-key-f_"] [data-testid="stMultiSelect"] div[role="group"]{background:var(--raised) !important;border:1px solid var(--line) !important;border-radius:8px !important;min-height:36px;padding-left:30px !important;max-height:62px;overflow-y:auto}
div[class*="st-key-f_"] [data-testid="stMultiSelect"] div[role="group"]:hover, div[class*="st-key-f_"] [data-testid="stMultiSelect"] div[role="group"]:focus-within{border-color:var(--line-strong) !important}
.stApp [data-testid="stMultiSelect"] input, .stApp [data-testid="stSelectbox"] input{color:var(--text) !important;font-size:12.5px !important;-webkit-text-fill-color:var(--text) !important}
.stApp [data-testid="stMultiSelect"] input::placeholder{color:var(--text2) !important;-webkit-text-fill-color:var(--text2) !important;opacity:1}
.stApp [data-testid="stMultiSelect"] button svg, .stApp [data-testid="stSelectbox"] svg{color:var(--text3) !important}
.stApp input{color:var(--text) !important;-webkit-text-fill-color:var(--text) !important;caret-color:var(--indigo)}
.stApp input::placeholder{color:var(--text3) !important;-webkit-text-fill-color:var(--text3) !important;opacity:1}
div.st-key-q input{font-size:13px !important;background:transparent !important}
.stApp [data-baseweb="select"] [aria-hidden="true"], .stApp [data-baseweb="select"] svg{color:var(--text3) !important}
.stApp [data-baseweb="select"] div[value], .stApp [data-baseweb="select"] [class*="placeholder"]{color:var(--text3) !important;font-size:12.5px !important}
[data-testid="stMultiSelectTagsContainer"] span[role="group"] > span{background:var(--accent-soft) !important;border:1px solid transparent;border-radius:6px !important;height:23px !important}
[data-testid="stMultiSelectTagsContainer"] span[role="group"] > span span{color:var(--text) !important;font-size:11.5px !important}
[data-testid="stMultiSelectTagsContainer"] span[role="group"] > span svg{color:var(--text2) !important}
.stApp [data-testid="stSelectbox"] div[role="group"]{background:var(--raised) !important;border:1px solid var(--line) !important;border-radius:8px !important;min-height:32px}
:is([data-testid="stMultiSelectDropdown"], [data-testid="stSelectboxVirtualDropdown"]){background:var(--hover-bg) !important;border:1px solid var(--control-border) !important;border-radius:10px !important;box-shadow:var(--float) !important;min-width:250px}
:is([data-testid="stMultiSelectDropdown"], [data-testid="stSelectboxVirtualDropdown"]) [role="option"]{color:var(--text) !important;font-size:12.5px !important;background:transparent !important}
:is([data-testid="stMultiSelectDropdown"], [data-testid="stSelectboxVirtualDropdown"]) [role="option"]:is([data-focused="true"], :hover, [aria-selected="true"]){background:var(--raised) !important}
div[data-baseweb="popover"] > div, div[data-baseweb="popover"] ul{background:var(--hover-bg) !important;border-color:var(--control-border) !important}
div[data-baseweb="popover"] ul{border:1px solid var(--control-border) !important;border-radius:10px !important;box-shadow:var(--float) !important}
div[data-baseweb="popover"] li{color:var(--text) !important;font-size:12.5px !important;background:transparent !important}
div[data-baseweb="popover"] li:hover, div[data-baseweb="popover"] li[aria-selected="true"]{background:var(--raised) !important}
[data-testid="stPopoverBody"]{background:var(--hover-bg) !important;border:1px solid var(--control-border) !important;border-radius:10px !important;color:var(--text) !important;box-shadow:var(--float), var(--bevel) !important}
[data-testid="stPopoverBody"] p, [data-testid="stPopoverBody"] li{color:var(--text2);font-size:13px}
[data-testid="stPopoverBody"] strong{color:var(--text)}
[data-testid="stSlider"]{padding:0 6px}
[data-testid="stSlider"] [data-testid="stSliderTickBar"] p, [data-testid="stSliderTickBarMin"], [data-testid="stSliderTickBarMax"]{font-size:11.5px !important;color:var(--text2) !important}
[data-testid="stSlider"] [data-testid="stSliderThumbValue"]{font-size:11.5px;font-weight:600;color:var(--text) !important}
[data-testid="stSlider"] [role="slider"]{background:var(--card-solid) !important;border:2px solid var(--gold) !important;box-shadow:none !important;width:16px !important;height:16px !important}
[data-testid="stForm"]{border:0 !important;padding:0 !important;background:transparent !important}
[data-testid="stForm"] > div > [data-testid="stVerticalBlock"]{gap:9px !important}
button[data-testid^="stBaseButton-primary"]{background:#0EA5E9 !important;border:1px solid #0284C7 !important;color:#060C17 !important;border-radius:8px !important;min-height:40px;font-weight:700 !important;box-shadow:var(--bevel)}
button[data-testid^="stBaseButton-primary"] p, button[data-testid^="stBaseButton-primary"] span{color:#060C17 !important;font-weight:700 !important;font-size:13.5px !important}
button[data-testid^="stBaseButton-primary"]:hover{background:#38BDF8 !important}
button[data-testid^="stBaseButton-secondary"], [data-testid="stDownloadButton"] button{background:var(--raised) !important;border:1px solid var(--line) !important;color:var(--text2) !important;border-radius:8px !important;min-height:30px !important;padding:2px 12px !important}
button[data-testid^="stBaseButton-secondary"] p, [data-testid="stDownloadButton"] button p{font-size:12px !important;color:inherit !important}
button[data-testid^="stBaseButton-secondary"]:hover:not(:disabled), [data-testid="stDownloadButton"] button:hover{border-color:var(--gold-line) !important;color:var(--text) !important}
button[data-testid^="stBaseButton-secondary"]:disabled{opacity:.4}
button[data-testid="stBaseButton-tertiary"]{color:var(--red-soft) !important;padding:0 !important;min-height:0 !important;background:transparent !important}
button[data-testid="stBaseButton-tertiary"] p{font-size:13px !important;font-weight:600 !important;color:var(--red-soft) !important}
button[data-testid="stBaseButton-tertiary"]:disabled p{color:var(--text3) !important}
[data-testid="stToast"]{background:var(--hover-bg) !important;border:1px solid var(--hover-border) !important;color:var(--text) !important}
[data-testid="stTooltipContent"]{background:var(--hover-bg) !important;color:var(--text) !important;border:1px solid var(--hover-border) !important;z-index:9999 !important}
/* segmented radios (map metric, page switches, theme) */
div[class*="st-key-seg_"] [data-testid="stRadioGroup"]{gap:2px;flex-wrap:nowrap;background:var(--raised);border:1px solid var(--line);border-radius:9px;padding:2px;width:max-content;margin-left:auto}
div[class*="st-key-seg_"] label[data-testid="stRadioOption"]{margin:0;padding:3px 10px;border-radius:7px;cursor:pointer;border:1px solid transparent;transition:all .15s ease}
div[class*="st-key-seg_"] label[data-testid="stRadioOption"] > div > div:first-child:not([data-testid]){display:none}
div[class*="st-key-seg_"] label[data-testid="stRadioOption"] p{font-size:12px;font-weight:600;color:var(--text2) !important;white-space:nowrap}
div[class*="st-key-seg_"] label[data-testid="stRadioOption"]:has(input:checked){background:var(--gold-tint);border-color:var(--gold-line)}
div[class*="st-key-seg_"] label[data-testid="stRadioOption"]:has(input:checked) p{color:var(--gold-ink) !important}
div[class*="st-key-phdr"] [data-testid="stHorizontalBlock"]{align-items:center !important;flex-wrap:nowrap !important;gap:8px !important}
div[class*="st-key-phdr"]{flex:0 0 auto !important;height:auto !important}

/* ---------- filters card ---------- */
div.st-key-p_filters{gap:10px !important}
div.st-key-p_filters [data-testid="stHorizontalBlock"]{align-items:center !important;flex-wrap:nowrap !important}
div.st-key-p_filters [data-testid="stColumn"]:last-child{display:flex;justify-content:flex-end}
.fl-note{font-size:11px;color:var(--text3);line-height:1.35}

/* ---------- key insights ---------- */
.ins{display:flex;flex-direction:column}
.ins-i{display:flex;gap:12px;align-items:flex-start;padding:13px 0;border-top:1px solid var(--line)}
.ins-i:first-child{border-top:0;padding-top:4px}
.ins-ic{width:40px;height:40px;border-radius:10px;border:1px solid var(--line);background:var(--raised);display:grid;place-items:center;flex:none;color:var(--indigo)}
.ins-ic.bad{color:var(--red)} .ins-ic.good{color:var(--green)}
.ins-v{font-size:16px;font-weight:600;color:var(--red);line-height:1.15}
.ins-v.good{color:var(--green)} .ins-v.neutral{color:var(--text)}
.ins.grouped{overflow-y:auto;padding-right:4px;margin-right:-6px}
.ins.grouped .ins-i{padding:9px 0}
.ins.grouped .ins-ic{width:34px;height:34px} .ins.grouped .ins-ic .ms{font-size:18px !important}
.ins.grouped .ins-v{font-size:15px}
.ins-h{display:flex;align-items:center;gap:6px;font-size:10.5px;font-weight:600;letter-spacing:.06em;text-transform:uppercase;color:var(--text3);
  padding:10px 0 2px;position:sticky;top:0;background:var(--card);z-index:1}
.ins-h:first-child{padding-top:0}
.ins.grouped .ins-h + .ins-i{border-top:0}
.ps.pi{display:flex;align-items:center;gap:5px;color:var(--text2);margin-top:1px}
.ps.pi .ms{color:var(--yellow);flex:none}
.ps.pi span{overflow:hidden;text-overflow:ellipsis}
.ins-t{font-size:12px;color:var(--text2);line-height:1.35;margin-top:2px}

/* ---------- donut + legend ---------- */
.donut{display:flex;align-items:center;gap:10px;height:100%}
.donut svg{flex:none}
.dn{position:relative;flex:none}
.dn img{display:block}
.dn-t{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;pointer-events:none}
.dn-t b{font-size:20px;font-weight:600;color:var(--text);line-height:1.1}
.dn-t span{font-size:11.5px;color:var(--text2)}
.lg{display:flex;flex-direction:column;gap:7px;flex:1;min-width:0}
.lg-r{display:flex;align-items:center;gap:7px;font-size:11px;color:var(--text2);min-width:0}
.lg-r i{width:9px;height:9px;border-radius:50%;flex:none}
.lg-r span:first-of-type{flex:1;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.lg-r b{font-weight:600;color:var(--text)}

/* ---------- bar list ---------- */
.bars{display:flex;flex-direction:column;justify-content:space-around;height:100%;gap:6px}
.bar{display:grid;grid-template-columns:minmax(70px, 40%) 1fr auto;align-items:center;gap:10px;font-size:12px;color:var(--text2)}
.bar span:first-child{white-space:nowrap;overflow:hidden;text-overflow:ellipsis;color:var(--text)}
.bar-t{height:12px;border-radius:6px;background:var(--track);overflow:hidden}
.bar-t i{display:block;height:100%;border-radius:6px;background:linear-gradient(90deg, var(--cyan-deep), var(--cyan))}
.bar b{font-weight:600;color:var(--text);min-width:44px;text-align:right}

/* ---------- human impact ---------- */
.hi{display:flex;flex-direction:column;gap:12px;height:100%;justify-content:space-between}
.hi-tiles{display:grid;grid-template-columns:1fr 1fr;gap:8px}
.hi-t{border:1px solid var(--line);border-radius:10px;padding:9px 10px;display:flex;gap:8px;align-items:flex-start;background:var(--raised);min-width:0}
.hi-t > div:last-child{min-width:0}
.hi-v{font-size:15px;font-weight:600;color:var(--text);line-height:1.15;white-space:nowrap}
.hi-l{font-size:11.5px;color:var(--text2)}
.split{height:13px;border-radius:7px;overflow:hidden;display:flex;background:var(--track)}
.split i:first-child{background:var(--red)} .split i:last-child{background:var(--teal)}
.split-l{display:flex;gap:18px;font-size:12px;color:var(--text2)}
.split-l span{display:flex;align-items:center;gap:7px}
.split-l i{width:11px;height:11px;border-radius:3px}

/* ---------- tables ---------- */
.tbl-w{height:100%;overflow:auto}
table.tbl{width:100%;border-collapse:collapse;font-size:12px}
table.tbl th{position:sticky;top:0;background:var(--card);text-align:left;font-weight:600;color:var(--text3);font-size:11px;text-transform:uppercase;letter-spacing:.04em;padding:6px 8px;border-bottom:1px solid var(--line);white-space:nowrap}
table.tbl{table-layout:auto}
table.tbl td{padding:6px 8px;border-bottom:1px solid var(--line);color:var(--text2);white-space:nowrap;max-width:150px;overflow:hidden;text-overflow:ellipsis}
table.tbl td.w{max-width:170px}
table.tbl td.n, table.tbl th.n{text-align:right;font-variant-numeric:tabular-nums}
table.tbl td b{color:var(--text);font-weight:600}
table.tbl tr:hover td{background:var(--raised)}
.pill{display:inline-block;padding:1px 7px;border-radius:999px;font-size:11px;background:var(--red-tint);color:var(--red);font-weight:600}
.meter{height:6px;border-radius:3px;background:var(--track);overflow:hidden;min-width:60px}
.meter i{display:block;height:100%;border-radius:3px;background:linear-gradient(90deg,var(--cyan-deep),var(--cyan))}

/* ---------- statistics cards ---------- */
.sc{display:flex;flex-direction:column;height:100%;gap:7px;overflow:hidden}
.sc-h{display:flex;justify-content:space-between;align-items:flex-start;gap:10px}
.sc-name{font-weight:600;font-size:14.5px;color:var(--text);white-space:nowrap}
.sc-q{font-size:12px;color:var(--text2);margin-top:2px}
.badge{font-size:11px;font-weight:600;border-radius:999px;padding:3px 9px;white-space:nowrap;background:var(--raised);color:var(--text2)}
.badge.yes{color:var(--teal);background:rgba(45,212,191,.14)}
.badge.no{color:var(--gold);background:rgba(87,166,203,.12)}
.sc-e{display:flex;align-items:baseline;gap:10px;margin-top:2px}
.sc-ev{font-size:34px;font-weight:600;line-height:1;color:var(--text);letter-spacing:-.01em}
.sc-en{font-size:12px;color:var(--text2)}
.gauge{position:relative;height:6px;border-radius:3px;background:var(--track);margin:2px 0 1px}
.gauge i{position:absolute;top:0;bottom:0;border-radius:3px;background:linear-gradient(90deg, var(--cyan-deep), var(--gold))}
.gauge u{position:absolute;top:-3px;bottom:-3px;width:1px;background:var(--line-strong)}
.gscale{display:flex;justify-content:space-between;font-size:10.5px;color:var(--text3)}
.sc-r{font-size:13.5px;line-height:1.4;color:var(--text);margin:3px 0 0}
.sc-f{margin-top:auto;display:flex;flex-wrap:wrap;gap:4px 14px;font-size:11.5px;color:var(--text3)}
.sc-f b{color:var(--text2);font-weight:600}
div[class*="st-key-p_s_"] [data-testid="stHorizontalBlock"]{gap:22px !important}
.mh{font-size:12.5px;font-weight:600;color:var(--text)}
.mh-s{font-size:11px;color:var(--text3);margin-top:1px}
.pairs{display:flex;flex-direction:column;margin-top:4px}
.pair{display:grid;grid-template-columns:1fr auto;gap:3px 8px;padding:6px 0 6px;border-top:1px solid var(--line);align-items:baseline}
.pair-l{font-size:12px;color:var(--text2);line-height:1.25}
.pair-l b{color:var(--text);font-weight:600}
.pair-v{font-size:11px;color:var(--text3);text-align:right;white-space:nowrap}
.pair-v span{font-size:18px;font-weight:600;color:var(--red);margin-right:6px}
.pair .meter{grid-column:1 / -1}

/* ---------- comparison tiles, definitions, coverage ---------- */
.cmp{display:grid;grid-template-columns:1fr 1fr;gap:10px;height:100%}
.cmp-c{border:1px solid var(--line);border-radius:10px;padding:11px 13px;display:flex;flex-direction:column;gap:4px;background:var(--raised)}
.cmp-t{font-size:13px;font-weight:600;color:var(--text)}
.cmp-s{font-size:11px;color:var(--text3)}
.cmp-v{font-size:28px;font-weight:600;line-height:1.05;color:var(--red);margin-top:4px}
.cmp-l{font-size:11px;color:var(--text2)}
.cmp-r{display:flex;justify-content:space-between;font-size:12px;color:var(--text2);padding-top:5px;border-top:1px solid var(--line);margin-top:3px}
.cmp-r b{color:var(--text);font-weight:600}
.defs{font-size:12.5px;line-height:1.5;color:var(--text2);overflow:auto;height:100%;margin:0 !important;padding:0 !important}
.defs dt, .defs dd{margin-left:0 !important;padding-left:0 !important}
.defs dt{color:var(--text);font-weight:600;margin-top:8px}
.defs dt:first-child{margin-top:0}
.defs dd{margin:1px 0 0}
.cov-r{display:flex;justify-content:space-between;font-size:12px;color:var(--text2);margin-top:9px}
.cov-r b{color:var(--text);font-weight:600}
.cov .meter{margin-top:5px}
.cov .meter i{background:linear-gradient(90deg, var(--cyan-deep), var(--cyan))}

/* ---------- empty, error, footer ---------- */
.empty{display:flex;flex-direction:column;align-items:center;justify-content:center;gap:8px;height:100%;text-align:center;padding:30px}
.empty .big{font-size:22px;font-weight:600;color:var(--text)}
.empty .sm{font-size:13px;color:var(--text2);max-width:440px;line-height:1.45}
.foot{height:var(--foot);display:flex;align-items:center;font-size:11px;color:var(--text3);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}

/* ---------- maps: legend beside the map, zoom buttons bottom left ---------- */
div.st-key-p_map{position:relative}
.mlg{position:absolute;right:16px;bottom:16px;display:flex;flex-direction:column;gap:7px;font-size:11.5px;color:var(--text2);z-index:3;pointer-events:none}
.mlg div{display:flex;align-items:center;gap:8px;white-space:nowrap}
.mlg i{width:13px;height:13px;border-radius:3px;flex:none}
div[class*="st-key-p_"] [data-testid="stElementContainer"]:has(.mlg){position:static;height:0;min-height:0;margin-top:-6px !important}
div.st-key-p_map > [data-testid="stElementContainer"]:has([data-testid="stPlotlyChart"]){width:calc(100% - 112px) !important}
@container (max-width: 430px){
  div.st-key-p_map > [data-testid="stElementContainer"]:has([data-testid="stPlotlyChart"]){width:100% !important;margin-bottom:24px !important}
  .mlg{flex-direction:row;flex-wrap:wrap;justify-content:flex-end;left:16px;right:14px;bottom:9px;gap:3px 10px;font-size:10.5px}
  .mlg i{width:10px;height:10px}
}
.js-plotly-plot .plotly .modebar{background:transparent !important}
div.st-key-p_map .modebar-container{top:auto !important;bottom:8px;height:auto !important}
div.st-key-p_map .modebar{position:absolute;left:4px !important;right:auto !important;bottom:0;top:auto !important;opacity:1 !important}
div.st-key-p_map .modebar-group{display:flex !important;flex-direction:column;gap:6px;background:transparent !important;padding:0 !important}
div.st-key-p_map .modebar-btn{width:28px;height:28px;display:grid !important;place-items:center;border-radius:7px;background:var(--card) !important;border:1px solid var(--line-strong)}
div.st-key-p_map .modebar-btn path{fill:var(--text2) !important}
div.st-key-p_map .modebar-btn:hover path{fill:var(--text) !important}

/* ---------- short screens: drop extras ---------- */
@media (min-width: 1180px) and (max-height: 760px){
  .ins-i{padding:9px 0} .ins-ic{width:34px;height:34px}
  .ps:not(.pi){display:none}
}
@media (min-width: 1180px){
  /* the filters column keeps a usable width whatever the window size (only on pages that render p_filters in the body) */
  div.st-key-body:has(div.st-key-p_filters) > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:first-child{flex:0 0 clamp(196px, 14vw, 232px) !important;width:auto !important}
  div.st-key-body:has(div.st-key-p_filters) > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:last-child{flex:1 1 0 !important;width:auto !important}
  div.st-key-hdr [data-testid="stColumn"]:first-child{flex:1 1 0 !important;width:auto !important;min-width:210px !important}
  div.st-key-hdr [data-testid="stColumn"]:nth-child(2){flex:0 1 255px !important;width:auto !important;min-width:165px !important}
  div.st-key-hdr [data-testid="stColumn"]:nth-child(n+3){flex:0 0 auto !important;width:auto !important}
}
@media (max-width: 1440px) and (min-width: 1180px){
  .kpi{padding:7px 14px;gap:10px} .kpi-v{font-size:26px} .kpi-l{font-size:12px}
  .dl,.kpi-pill{font-size:11.5px} .dl-c{font-size:10.5px}
  .ttl{font-size:22px} .sub{font-size:12px}
  .brand-name{font-size:19px}
  div.st-key-nav label[data-testid="stRadioOption"] p{font-size:13px}
  div.st-key-nav label[data-testid="stRadioOption"]{padding:7px 9px;gap:9px}
}
@media (max-height: 820px) and (min-width: 1180px){
  :root{--head:48px;--gap:10px}
  div.st-key-p_filters{gap:6px !important;padding:11px 13px 10px !important}
  div.st-key-p_filters div[data-testid="stVerticalBlock"]{gap:5px !important}
  div[class*="st-key-f_"] [data-testid="stMultiSelect"] div[role="group"]{min-height:32px}
  div.st-key-p_filters [data-testid="stWidgetLabel"] p{font-size:11.5px !important}
  div.st-key-p_filters button[data-testid^="stBaseButton-primary"]{min-height:34px}
  div.st-key-p_filters .fl-note{display:none}
  [data-testid="stSidebarUserContent"]{padding-top:16px !important}
}
/* panels adapt to their own width (container queries), not just the window */
div[class*="st-key-p_"]{container-type:inline-size}
@container (max-width: 196px){
  .hi-t .kpi-i{display:none} .hi-t{padding:8px 9px} .hi-v{font-size:14.5px} .hi-tiles{gap:6px}
  .split-l{flex-direction:column;gap:3px}
}
@container (max-width: 236px){
  .lg-r{font-size:10.5px} .donut{gap:8px}
  .dn{width:80px !important;height:80px !important} .dn img{width:80px;height:80px} .dn-t b{font-size:13px !important} .dn-t span{font-size:9.5px}
  div[class*="st-key-p_"]{padding-left:13px !important;padding-right:13px !important}
}
@container (max-width: 196px){
  .ins-ic{width:32px;height:32px} .ins-ic .ms{font-size:17px !important} .ins-i{gap:9px}
}
@container (max-width: 140px){
  .ins-ic{display:none}
}

/* ---------- below 1180px: a wrapping, scrolling layout ---------- */
@media (max-width: 1179.98px){
  header[data-testid="stHeader"]{background:transparent !important;height:2.6rem}
  [data-testid="stSidebarHeader"]{padding:10px 12px 0 !important;height:auto}
  [data-testid="stMainBlockContainer"]{padding:46px 14px 14px !important}
  div.st-key-hdr [data-testid="stHorizontalBlock"]{flex-wrap:wrap !important;row-gap:8px}
  div.st-key-hdr [data-testid="stColumn"]{flex:0 0 auto !important;width:auto !important}
  div.st-key-hdr [data-testid="stColumn"]:first-child{flex:1 1 100% !important;width:100% !important}
  div.st-key-hdr [data-testid="stColumn"]:nth-child(2){flex:1 1 200px !important}
  .ttl{font-size:22px;white-space:normal}
  .kpis{grid-template-columns:repeat(auto-fit, minmax(210px, 1fr));height:auto}
  .kpi{padding:12px 14px}
  :is(div.st-key-body, div[class*="st-key-row_"], div[class*="st-key-ov_row"]) [data-testid="stHorizontalBlock"]{flex-wrap:wrap !important;row-gap:var(--gap)}
  :is(div.st-key-body, div[class*="st-key-row_"], div[class*="st-key-ov_row"]) [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]{flex:1 1 calc(50% - var(--gap)) !important;min-width:300px !important}
  div.st-key-body > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]{flex:1 1 100% !important}
  div[class*="st-key-p_"] [data-testid="stElementContainer"]:has([data-testid="stPlotlyChart"]){height:300px !important}
  div.st-key-p_map [data-testid="stElementContainer"]:has([data-testid="stPlotlyChart"]){height:380px !important}
  div[class*="st-key-p_s_"] [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]{flex:1 1 260px !important;min-width:260px !important}
  div[class*="st-key-p_s_"] [data-testid="stElementContainer"]:has([data-testid="stPlotlyChart"]){height:240px !important}
  div[class*="st-key-p_"]{min-height:220px}
  div[class*="st-key-p_"] .fill{height:auto;min-height:200px}
  .tbl-w{max-height:420px}
  .ps, .sub{white-space:normal}
  .foot{height:auto;white-space:normal;padding:4px 0}
}
@media (max-width: 640px){
  :is(div.st-key-body, div[class*="st-key-row_"], div[class*="st-key-ov_row"]) [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]{flex:1 1 100% !important;min-width:0 !important}
  .cmp, .hi-tiles{grid-template-columns:1fr}
}
/* top-bar Filters popover trigger + inner drawer */
div.st-key-pop_filters [data-testid="stPopoverButton"]{height:38px;min-height:38px;border:1px solid var(--control-border) !important;background:var(--raised) !important;color:var(--text) !important;padding:0 12px !important;border-radius:9px !important;box-shadow:var(--bevel)}
div.st-key-pop_filters [data-testid="stPopoverButton"]:hover{border-color:var(--line-strong) !important;background:var(--raised2) !important}
div.st-key-hdr:has(div.st-key-hdr_reset) div.st-key-pop_filters [data-testid="stPopoverButton"]{border-color:var(--gold-line) !important;background:var(--gold-tint) !important;color:var(--text) !important}
div.st-key-hdr_reset button{height:38px !important;min-height:38px !important;border-radius:9px !important;padding:0 10px !important;border:1px solid rgba(244,63,94,.34) !important;background:var(--red-tint) !important;color:var(--red-soft) !important;font-size:12px !important;font-weight:700 !important}
div.st-key-hdr_reset button:hover{border-color:var(--red) !important;background:rgba(244,63,94,.26) !important}
[data-testid="stPopoverBody"]:has(div.st-key-pop_filter_inner){width:332px !important;max-width:92vw !important;max-height:80vh !important;overflow-y:auto !important;padding:14px 16px !important}
[data-testid="stPopoverBody"]:has(div.st-key-pop_gov_inner){width:380px !important;max-width:92vw !important;max-height:82vh !important;overflow-y:auto !important;padding:14px 16px !important}
.gov-wrap{display:flex;flex-direction:column;gap:10px}
.gov-hdr{font-size:13.5px;font-weight:700;color:var(--text);letter-spacing:-.01em;display:flex;align-items:center;gap:6px}
.gov-card{background:var(--raised);border:1px solid var(--line);border-radius:9px;padding:9px 11px}
.gov-k{font-size:10.5px;font-weight:700;text-transform:uppercase;letter-spacing:.05em;color:var(--gold);margin-bottom:3px}
.gov-v{font-size:12px;line-height:1.4;color:var(--text)}
.gov-cov{display:flex;flex-direction:column;gap:7px;margin-top:4px}
.gov-cov-r{display:flex;justify-content:space-between;font-size:11.5px;color:var(--text2);margin-bottom:3px}
.gov-cov-r b{color:var(--text);font-weight:700;font-variant-numeric:tabular-nums}
.gov-note{font-size:11.5px;line-height:1.4;color:var(--text2);border-left:2px solid var(--gold);padding:4px 0 4px 9px}
div.st-key-pop_filter_inner div[data-testid="stVerticalBlock"]{gap:8px !important}
div.st-key-pop_filter_inner [data-testid="stHorizontalBlock"]{align-items:center !important;flex-wrap:nowrap !important}
div.st-key-pop_filter_inner [data-testid="stColumn"]:last-child{display:flex;justify-content:flex-end}
.kpi-sub{font-size:10.5px;color:var(--text3);margin-top:1px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;line-height:1.15}
.peak-pill{display:inline-flex;align-items:center;gap:5px;font-size:11px;font-weight:600;padding:2px 9px;border-radius:999px;background:var(--gold-tint);color:var(--gold);border:1px solid var(--gold-line);white-space:nowrap;flex:none}
"""

SIDEBAR_COLLAPSED_CSS = r"""
@media (min-width: 1180px){
  [data-testid="stSidebarUserContent"]{padding:12px 8px 10px !important}
  div.st-key-nav label[data-testid="stRadioOption"]{justify-content:center !important;padding:9px 0 !important;gap:0 !important}
  div.st-key-nav label[data-testid="stRadioOption"] p{display:none !important}
  div.st-key-nav label[data-testid="stRadioOption"]::before{width:22px;height:22px;font-size:22px}
}
"""

OVERVIEW_BENTO_CSS = r"""
div.st-key-p_map{padding:2px !important}
div.st-key-p_map iframe{display:block !important;width:100% !important;height:100% !important;min-height:0 !important;border:0 !important}
@media (min-width: 1180px){
  :root{--pad-t:8px;--pad-b:6px;--head:44px;--kpi:62px;--gap:8px;--foot:14px}
  [data-testid="stMain"]{overflow-y:hidden !important}
  [data-testid="stMainBlockContainer"]{padding:var(--pad-t) 20px var(--pad-b) 20px !important;height:100vh !important;box-sizing:border-box !important;overflow:hidden !important}
  [data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"]{height:100% !important;gap:var(--gap) !important}
  [data-testid="stElementContainer"]:has(> [data-testid="stHtml"] > .kpis){height:var(--kpi) !important;flex:0 0 auto !important}
  [data-testid="stElementContainer"]:has(> [data-testid="stHtml"] > .foot){height:var(--foot) !important;flex:0 0 auto !important}
  div.st-key-body{height:calc(100vh - var(--pad-t) - var(--pad-b) - var(--head) - var(--kpi) - var(--foot) - var(--gap) * 3 - 2px) !important;flex:0 0 auto !important}
  .kpis{height:var(--kpi) !important}
  .kpi{padding:0 14px !important;gap:11px !important}
  .kpi-i{width:38px !important;height:38px !important}
  .kpi-i .ms{font-size:20px !important}
  .kpi-v{font-size:20px !important}
  .kpi-l{font-size:12px !important;margin-top:1px !important}
  .ttl{font-size:22px !important;line-height:1.05 !important}
  .sub{font-size:10px !important}
  div.st-key-q [data-testid="stTextInputRootElement"]{height:36px !important}
  div.st-key-hdr [data-testid="stPopoverButton"]{height:36px !important;min-height:36px !important}
  div.st-key-pop_filters [data-testid="stPopoverButton"]{height:36px !important;min-height:36px !important}
  div.st-key-hdr_reset button{height:36px !important;min-height:36px !important}
  .foot{font-size:10px !important;line-height:1 !important}

  /* Strict Zero-Scroll Bento Grid: Left 63% (Map 61% / Over Time 39%), Right 37% (Attack 50% / Groups 50%) */
  div.st-key-ov_bento{height:100% !important;min-height:0 !important;display:flex !important;flex-direction:column !important}
  div.st-key-ov_bento > [data-testid="stLayoutWrapper"]{height:100% !important;flex:1 1 0 !important;min-height:0 !important}
  div.st-key-ov_bento > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"]{height:100% !important;align-items:stretch !important;flex-wrap:nowrap !important;gap:var(--gap) !important}
  div.st-key-ov_bento > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]{height:100% !important;min-width:0 !important}
  div.st-key-ov_bento > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:first-child{flex:63 1 0 !important;width:auto !important}
  div.st-key-ov_bento > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:last-child{flex:37 1 0 !important;width:auto !important}
  div.st-key-ov_bento > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] > [data-testid="stVerticalBlock"]{height:100% !important;gap:var(--gap) !important}
  div.st-key-ov_bento > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:first-child > [data-testid="stVerticalBlock"] > [data-testid="stLayoutWrapper"]:first-child{flex:61 1 0 !important;min-height:0 !important}
  div.st-key-ov_bento > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:first-child > [data-testid="stVerticalBlock"] > [data-testid="stLayoutWrapper"]:last-child{flex:39 1 0 !important;min-height:0 !important}
  div.st-key-ov_bento > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:last-child > [data-testid="stVerticalBlock"] > [data-testid="stLayoutWrapper"]{flex:1 1 0 !important;min-height:0 !important}
  div.st-key-p_map > [data-testid="stElementContainer"]:has(iframe){flex:1 1 0 !important;height:100% !important;min-height:0 !important}
  div.st-key-p_map [data-testid="stElementContainer"]:has(iframe) > div{height:100% !important}
  div[class*="st-key-p_"]{padding:10px 14px 10px !important;gap:4px !important}
}
@media (min-width: 1180px) and (max-height: 820px){
  :root{--pad-t:6px;--pad-b:4px;--head:38px;--kpi:60px;--gap:6px;--foot:13px}
  .kpi-i{width:34px !important;height:34px !important}
  .kpi-v{font-size:18px !important}
  .kpi-l{font-size:11.5px !important}
  .kpi-sub{font-size:9.5px !important;margin-top:0 !important}
  .kpi-sub{font-size:10px !important}
  .ttl{font-size:19px !important}
  .sub{display:none !important}
  div.st-key-q [data-testid="stTextInputRootElement"]{height:34px !important}
  div.st-key-hdr [data-testid="stPopoverButton"]{height:34px !important;min-height:34px !important}
  div.st-key-pop_filters [data-testid="stPopoverButton"]{height:34px !important;min-height:34px !important}
  div.st-key-hdr_reset button{height:34px !important;min-height:34px !important}
  div[class*="st-key-p_"]{padding:8px 12px 8px !important;gap:3px !important}
  .ps{display:none !important}
}
@media (max-width: 1179.98px){
  div.st-key-p_map{height:340px !important}
  div.st-key-p_map > [data-testid="stElementContainer"]:has(iframe){flex:1 1 0 !important;height:100% !important;min-height:0 !important}
  div.st-key-p_map [data-testid="stElementContainer"]:has(iframe) > div{height:100% !important}
}
"""

def _cockpit_css(container_key: str, *, hide_kpis: bool = False) -> str:
    """Shared Zero-Scroll 100vh full-width iframe cockpit CSS across all 7 views."""
    kpi_900 = "0px" if hide_kpis else "88px"
    kpi_820 = "0px" if hide_kpis else "74px"
    kpi_sel_rule = (
        ""
        if hide_kpis
        else (
            '[data-testid="stElementContainer"]:has(> [data-testid="stHtml"] > .kpis)'
            "{height:var(--kpi) !important;flex:0 0 auto !important}\n"
            "  .kpis{height:var(--kpi) !important}\n"
        )
    )
    kpi_820_extra = (
        ""
        if hide_kpis
        else (
            "  .kpi{padding:5px 14px !important;gap:10px !important}\n"
            "  .kpi-v{font-size:26px !important}\n"
            "  .kpi-l{font-size:12px !important}\n"
            "  .kpi-split{margin-top:3px !important;gap:2px !important}\n"
        )
    )
    body_h = (
        "calc(100vh - var(--pad-t) - var(--pad-b) - var(--head) - var(--foot) - var(--gap) * 2 - 2px)"
        if hide_kpis
        else "calc(100vh - var(--pad-t) - var(--pad-b) - var(--head) - var(--kpi) - var(--foot) - var(--gap) * 3 - 2px)"
    )
    gap_900 = "6px" if hide_kpis else "14px"
    gap_820 = "4px" if hide_kpis else "10px"
    mob_h = "680px" if hide_kpis else "620px"
    sel = f"div.st-key-{container_key}"
    return f"""
{sel}{{padding:0 !important;border:0 !important;background:transparent !important;box-shadow:none !important;position:relative !important}}
{sel} iframe{{display:block !important;width:100% !important;height:100% !important;min-height:0 !important;border:0 !important}}
{sel} [data-testid="stElementContainer"]:has(.sr-only){{position:absolute !important;width:1px !important;height:1px !important;overflow:hidden !important;clip:rect(0,0,0,0) !important;margin:0 !important;padding:0 !important;flex:0 0 0 !important}}
@media (min-width: 1180px){{
  :root{{--pad-t:10px;--pad-b:4px;--head:50px;--kpi:{kpi_900};--gap:{gap_900};--foot:20px}}
  [data-testid="stMain"]{{overflow-y:hidden !important}}
  [data-testid="stMainBlockContainer"]{{padding:var(--pad-t) 18px var(--pad-b) 18px !important;height:100vh !important;box-sizing:border-box !important;overflow:hidden !important}}
  [data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"]{{height:100% !important;gap:var(--gap) !important}}
  {kpi_sel_rule}[data-testid="stElementContainer"]:has(> [data-testid="stHtml"] > .foot){{height:var(--foot) !important;flex:0 0 auto !important}}
  div.st-key-body{{height:{body_h} !important;flex:0 0 auto !important}}
  div.st-key-body > [data-testid="stVerticalBlock"]{{height:100% !important;gap:0 !important}}
  {sel}{{height:100% !important;min-height:0 !important}}
  {sel} > [data-testid="stElementContainer"]:has(iframe){{flex:1 1 0 !important;height:100% !important;min-height:0 !important}}
  {sel} [data-testid="stElementContainer"]:has(iframe) > div{{height:100% !important}}
  .ttl{{font-size:24px !important;line-height:1.05 !important}}
  .sub{{font-size:10.5px !important}}
  div.st-key-q [data-testid="stTextInputRootElement"]{{height:36px !important}}
  div.st-key-hdr [data-testid="stPopoverButton"], div.st-key-pop_filters [data-testid="stPopoverButton"], div.st-key-hdr_reset button{{height:36px !important;min-height:36px !important}}
  .foot{{font-size:10.5px !important;line-height:1.2 !important;padding-bottom:2px}}
}}
@media (min-width: 1180px) and (max-height: 820px){{
  :root{{--pad-t:6px;--pad-b:3px;--head:40px;--kpi:{kpi_820};--gap:{gap_820};--foot:18px}}
{kpi_820_extra}  .ttl{{font-size:19px !important}}
  .sub{{display:none !important}}
  div.st-key-q [data-testid="stTextInputRootElement"]{{height:34px !important}}
  div.st-key-hdr [data-testid="stPopoverButton"], div.st-key-pop_filters [data-testid="stPopoverButton"], div.st-key-hdr_reset button{{height:34px !important;min-height:34px !important}}
}}
@media (max-width: 1179.98px){{
  {sel}{{height:{mob_h} !important}}
  {sel} > [data-testid="stElementContainer"]:has(iframe){{flex:1 1 0 !important;height:100% !important;min-height:0 !important}}
  {sel} [data-testid="stElementContainer"]:has(iframe) > div{{height:100% !important}}
}}
"""


_LUXE_CSS_TMPL = r"""
/* ===== LUXE material layer (dark): atmospheric obsidian canvas, smoked glass, brushed metal ===== */
html, body{background:@@canvas_bot@@ !important}
.stApp{background:
   radial-gradient(ellipse 80% 50% at 50% 0%, @@canvas_top@@ 0%, rgba(6,16,31,0) 62%),
   repeating-linear-gradient(0deg, rgba(120,150,190,.028) 0 1px, transparent 1px 56px),
   repeating-linear-gradient(90deg, rgba(120,150,190,.028) 0 1px, transparent 1px 56px),
   linear-gradient(180deg, @@canvas_mid@@ 0%, @@canvas_bot@@ 100%) !important;background-attachment:fixed !important}
[data-testid="stAppViewContainer"], [data-testid="stMain"], [data-testid="stMainBlockContainer"]{background:transparent !important}

/* sidebar: deep navy column, brushed metal edge, atmospheric globe in the bottom-left corner */
section[data-testid="stSidebar"]{background:linear-gradient(180deg,#0B1A31 0%,#071226 42%,#050C19 100%) !important;
  border-right:1px solid transparent !important;border-image:linear-gradient(180deg, rgba(81,164,203,.50), rgba(71,108,155,.30) 38%, rgba(56,85,122,.14) 100%) 1 !important}
section[data-testid="stSidebar"]::after{content:"";position:absolute;left:-92px;bottom:-40px;width:280px;height:280px;pointer-events:none;z-index:0;
  background:url(app/static/aegis-globe-luxe.svg) no-repeat center/contain;opacity:.58}
.brand{border-bottom:0 !important;padding-bottom:4px !important;margin-bottom:8px !important}
.brand::after{content:"";display:block;width:76%;height:1px;margin-top:14px;background:linear-gradient(90deg, transparent, rgba(81,164,203,.70), transparent)}
.brand .aegis-logo{height:76px !important;max-width:160px !important}
.brand-name{font-size:18px !important;font-weight:800 !important;letter-spacing:.14em !important;margin:9px 0 0 .14em !important;
  background:linear-gradient(180deg,#ACDEF6 0%,#63B6DC 46%,#3282A7 100%);-webkit-background-clip:text;background-clip:text;color:transparent !important}
.brand-sub{color:@@sub@@ !important;font-size:11px !important}
div.st-key-nav label[data-testid="stRadioOption"]{padding:9px 12px !important;border-radius:9px !important;color:@@label@@}
div.st-key-nav label[data-testid="stRadioOption"]:hover{background:linear-gradient(90deg, rgba(71,108,155,.16), rgba(71,108,155,.04)) !important;
  border-color:rgba(71,108,155,.30) !important;color:#E2E8F0}
div.st-key-nav label[data-testid="stRadioOption"]:has(input:checked){background:linear-gradient(90deg, rgba(81,164,203,.24) 0%, rgba(81,164,203,.08) 100%) !important;
  border:1px solid rgba(81,164,203,.55) !important;border-left:3px solid #58AFD7 !important;color:#FFFFFF !important;box-shadow:@@specular@@}
div.st-key-nav label[data-testid="stRadioOption"]:has(input:checked)::before{color:@@gold_hi@@ !important}
div.st-key-side_toggle button{background:rgba(8,19,37,.7) !important;border-color:rgba(71,108,155,.35) !important}

/* command header: tapered brushed-gold rule, executive title, tracked subtitle */
.ttl-wrap{border-left:0 !important;position:relative;padding-left:16px !important;gap:5px !important}
.ttl-wrap::before{content:"";position:absolute;left:0;top:1px;bottom:1px;width:2px;border-radius:2px;
  background:linear-gradient(180deg, rgba(81,164,203,0) 0%, #73C1E5 22%, #51A4CB 70%, rgba(81,164,203,0) 100%)}
.ttl{font-size:24px !important;font-weight:700 !important;color:@@text@@ !important;letter-spacing:-.01em !important}
.ttl .acc{background:linear-gradient(180deg,#A2D9F3 0%,#58AFD7 55%,#3B90B8 100%);-webkit-background-clip:text;background-clip:text;color:transparent}
.sub{font-size:10.5px !important;color:@@sub@@ !important;letter-spacing:.16em !important;font-weight:600 !important}

/* recessed obsidian-steel capsule controls */
div.st-key-q [data-testid="stTextInputRootElement"], div.st-key-hdr [data-testid="stPopoverButton"], div.st-key-pop_date [data-testid="stPopoverButton"]{
  background:@@glass_deep@@ !important;border:1px solid rgba(148,163,184,.22) !important;border-radius:12px !important;box-shadow:@@recess_shadow@@ !important}
div.st-key-q [data-testid="stTextInputRootElement"]:hover, div.st-key-hdr [data-testid="stPopoverButton"]:hover{border-color:rgba(81,164,203,.45) !important;background:#0C1B31 !important}
div.st-key-q [data-testid="stTextInputRootElement"]:focus-within{border-color:rgba(81,164,203,.65) !important}
div.st-key-hdr [data-testid="stPopoverButton"] span[data-testid="stIconMaterial"]{color:@@gold_hi@@ !important}

/* executive KPI cards: smoked glass, gradient metal bevel, sculpted medallions */
.kpis{gap:14px !important}
.kpi{border:1px solid transparent !important;border-radius:12px !important;padding:10px 18px 10px 14px !important;gap:14px !important;
  background:@@glass@@ padding-box, @@rim_gold@@ border-box !important;box-shadow:@@lift@@ !important;transition:box-shadow 180ms ease, transform 180ms ease}
.kpi.kpi-grp, .kpi.kpi-fat{background:@@glass@@ padding-box, @@rim_steel@@ border-box !important}
.kpi:hover{transform:translateY(-1px);box-shadow:@@lift_hover@@ !important}
.kpi::before{top:0 !important;left:12% !important;right:12% !important;height:1px !important;background:linear-gradient(90deg, transparent, rgba(255,255,255,.26), transparent) !important}
.kpi::after{content:"";position:absolute;left:0;top:0;width:46px;height:46px;border-top-left-radius:12px;pointer-events:none;
  background:linear-gradient(135deg, rgba(115,193,229,.20) 0%, rgba(115,193,229,0) 55%)}
.kpi.kpi-grp::after, .kpi.kpi-fat::after{background:linear-gradient(135deg, rgba(125,160,205,.18) 0%, rgba(125,160,205,0) 55%)}
.kpi-i.medal{width:50px !important;height:50px !important;background:none !important;border:0 !important;border-radius:50% !important;box-shadow:0 4px 10px rgba(0,0,0,.45)}
.kpi-i.medal img{width:50px;height:50px;display:block}
.kpi-v{font-size:31px !important;font-weight:750 !important;color:@@text@@ !important;letter-spacing:-.015em !important}
.kpi.kpi-fat .kpi-v{color:@@text@@ !important}
.kpi-l{font-size:13px !important;color:#C3CFDF !important;font-weight:550 !important}
.kpi-pill{background:transparent !important;padding:1px 0 !important;border:0 !important;font-size:12.5px !important}
.kpi-pill.down{color:#2DD4BF !important} .kpi-pill.up{color:#FB7185 !important}
.dl-c{color:@@sub@@ !important}
.kpi-sbar{height:4px !important;background:#0A1628 !important;box-shadow:inset 0 0 0 1px rgba(148,163,184,.10)}
.kpi-sbar i.f{background:linear-gradient(90deg,#BE123C,#F43F5E) !important}
.kpi-sbar i.w{background:linear-gradient(90deg,#3B90B8,#63B6DC) !important}
.kpi-stxt .sw b{color:#63B6DC !important}
@media (max-width: 1600px){
  .kpi{padding:9px 14px 9px 12px !important;gap:11px !important}
  .kpi-i.medal, .kpi-i.medal img{width:42px !important;height:42px !important}
  .kpi-v{font-size:26px !important}
  .kpi-l{font-size:12px !important}
}

/* glass panels for Streamlit-native panels (data & methods etc.) */
div[class*="st-key-p_"]{border:1px solid transparent !important;border-radius:12px !important;
  background:@@glass@@ padding-box, @@rim_soft@@ border-box !important;box-shadow:@@lift@@ !important}

/* smoked-glass popovers & dropdowns */
[data-testid="stPopoverBody"]{background:linear-gradient(160deg, rgba(16,32,56,.97), rgba(7,15,29,.985)) padding-box, @@rim_soft@@ border-box !important;
  border:1px solid transparent !important;border-radius:12px !important;box-shadow:0 18px 40px rgba(0,0,0,.55), inset 0 1px 0 rgba(255,255,255,.07) !important;
  -webkit-backdrop-filter:blur(14px) saturate(120%);backdrop-filter:blur(14px) saturate(120%)}
:is([data-testid="stMultiSelectDropdown"], [data-testid="stSelectboxVirtualDropdown"]), div[data-baseweb="popover"] ul{background:#0B172B !important;border-color:rgba(71,108,155,.45) !important}
div[class*="st-key-f_"] [data-testid="stMultiSelect"] div[role="group"], .stApp [data-testid="stSelectbox"] div[role="group"]{background:@@recess@@ !important;
  border-color:rgba(148,163,184,.22) !important;box-shadow:@@recess_shadow@@}
div[class*="st-key-seg_"] [data-testid="stRadioGroup"]{background:@@recess@@ !important;border-color:rgba(148,163,184,.22) !important;box-shadow:@@recess_shadow@@}
div[class*="st-key-seg_"] label[data-testid="stRadioOption"]:has(input:checked){background:@@seg_gold@@ !important;border-color:rgba(162,217,243,.55) !important}
div[class*="st-key-seg_"] label[data-testid="stRadioOption"]:has(input:checked) p{color:@@seg_gold_ink@@ !important;font-weight:700 !important}
button[data-testid^="stBaseButton-primary"]{background:@@seg_blue@@ !important;border:1px solid #3AA5F0 !important;color:#FFFFFF !important;box-shadow:@@specular@@, 0 4px 12px rgba(0,0,0,.35) !important}
button[data-testid^="stBaseButton-primary"] p, button[data-testid^="stBaseButton-primary"] span{color:#FFFFFF !important}
button[data-testid^="stBaseButton-primary"]:hover{background:linear-gradient(180deg,#3BA6F0,#1580D6) !important}
[data-testid="stSlider"] [role="slider"]{background:@@seg_gold@@ !important;border:1px solid #A2D9F3 !important}
.foot{color:#7F93AF !important}
"""

_MI_PATHS = {
    "globe": '<circle cx="12" cy="12" r="8.5"/><ellipse cx="12" cy="12" rx="3.8" ry="8.5"/><path d="M3.5 12h17M5 7.5h14M5 16.5h14"/>',
    "donut": '<circle cx="12" cy="12" r="8.5"/><circle cx="12" cy="12" r="4"/><path d="M12 3.5V8M20.2 14.5l-4.3-1.2"/>',
    "trend": '<path d="M3.5 17.5l5.5-6 4 3.5 7.5-8.5"/><path d="M15.5 6.5h5v5"/><path d="M3.5 20.5h17" opacity=".5"/>',
    "groups": '<circle cx="12" cy="8.5" r="3.2"/><path d="M6 19.5c0-3.6 2.7-6 6-6s6 2.4 6 6"/><circle cx="5.3" cy="10" r="2.2"/><circle cx="18.7" cy="10" r="2.2"/><path d="M2.5 18c0-2.3 1.3-3.9 3.3-4.3M21.5 18c0-2.3-1.3-3.9-3.3-4.3"/>',
    "flow": '<rect x="2.5" y="4" width="4" height="5" rx="1"/><rect x="2.5" y="15" width="4" height="5" rx="1"/><rect x="17.5" y="9.5" width="4" height="5" rx="1"/><path d="M6.5 6.5c6 0 5 5.5 11 5.5M6.5 17.5c6 0 5-5.5 11-5.5"/>',
    "matrix": '<rect x="3.5" y="3.5" width="7" height="7" rx="1.4"/><rect x="13.5" y="3.5" width="7" height="7" rx="1.4"/><rect x="3.5" y="13.5" width="7" height="7" rx="1.4"/><rect x="13.5" y="13.5" width="7" height="7" rx="1.4"/>',
    "table": '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M3 9h18M3 14h18M9 9v11"/>',
    # Batch 2 (Pages 3-7)
    "quadrant": '<path d="M3.5 3.5v17h17"/><path d="M12 3.5v17M3.5 12h17" opacity=".45"/><circle cx="8" cy="16" r="1.8"/><circle cx="16.5" cy="7.5" r="2.6"/><circle cx="16" cy="16" r="1.4"/>',
    "spark": '<rect x="3" y="4" width="8" height="7" rx="1.5"/><rect x="13" y="4" width="8" height="7" rx="1.5"/><rect x="3" y="13" width="8" height="7" rx="1.5"/><rect x="13" y="13" width="8" height="7" rx="1.5"/><path d="M4.5 9.5l2-2 1.5 1 2-3M14.5 9.5l2-3 1.5 2 2-2"/>',
    "shield": '<path d="M12 3l7.5 3v5.5c0 4.6-3.2 8.2-7.5 9.5-4.3-1.3-7.5-4.9-7.5-9.5V6z"/><path d="M8.7 12.2l2.3 2.3 4.4-4.6"/>',
    "scorecard": '<rect x="3.5" y="3" width="17" height="18" rx="2"/><path d="M7 8h6M7 12h10M7 16h8"/><circle cx="17" cy="8" r="1.4"/>',
    "list": '<path d="M9 6.5h11.5M9 12h11.5M9 17.5h11.5"/><circle cx="4.8" cy="6.5" r="1.3"/><circle cx="4.8" cy="12" r="1.3"/><circle cx="4.8" cy="17.5" r="1.3"/>',
    "regions": '<path d="M3.5 6.5l5.5-2.5 6 2.5 5.5-2.5v13.5l-5.5 2.5-6-2.5-5.5 2.5z"/><path d="M9 4v13.5M15 6.5V20" opacity=".55"/>',
    "bars": '<path d="M4 20.5h16.5" opacity=".5"/><rect x="5" y="11" width="3.2" height="8" rx=".8"/><rect x="10.4" y="6" width="3.2" height="13" rx=".8"/><rect x="15.8" y="13.5" width="3.2" height="5.5" rx=".8"/>',
    "hbars": '<rect x="3.5" y="4.5" width="15" height="3.2" rx=".8"/><rect x="3.5" y="10.4" width="10" height="3.2" rx=".8"/><rect x="3.5" y="16.3" width="6" height="3.2" rx=".8"/>',
    "target": '<circle cx="12" cy="12" r="8.5"/><circle cx="12" cy="12" r="4.6"/><circle cx="12" cy="12" r="1.1"/><path d="M12 1.8v3.4M12 18.8v3.4M1.8 12h3.4M18.8 12h3.4"/>',
    "wave": '<path d="M2.5 15c2.2 0 2.8-6 5-6s2.8 8 5 8 2.8-11 5-11 2.6 5 4 5"/><path d="M2.5 20.5h19" opacity=".5"/>',
    "pareto": '<rect x="4" y="10" width="3.2" height="10" rx=".7"/><rect x="9" y="13" width="3.2" height="7" rx=".7"/><rect x="14" y="15.5" width="3.2" height="4.5" rx=".7"/><path d="M4.5 9l6-3.2 5 -1.3 5-.8"/>',
    "anatomy": '<path d="M3 12h4l2-5 3.5 10 2.5-6.5 1.5 1.5H21"/>',
    "flame": '<path d="M12 21c-3.6 0-6.2-2.6-6.2-6 0-3.7 3.2-5.6 3.9-9.5 2.4 1.5 3.2 3.6 3.1 5.4 1-.6 1.8-1.7 2-3 2 1.8 3.4 4.3 3.4 7.1 0 3.4-2.6 6-6.2 6z"/><path d="M12 21c-1.5 0-2.6-1.1-2.6-2.6 0-1.6 1.4-2.5 2.6-4 1.2 1.5 2.6 2.4 2.6 4 0 1.5-1.1 2.6-2.6 2.6z" opacity=".6"/>',
    "key": '<circle cx="7.5" cy="12" r="4"/><path d="M11.5 12h9M17 12v3.5M20 12v2.5"/>',
    "insight": '<path d="M9 17.5h6M10 21h4"/><path d="M12 3a6 6 0 0 0-3.6 10.8c.7.6 1.1 1.4 1.1 2.2V17h5v-1c0-.8.4-1.6 1.1-2.2A6 6 0 0 0 12 3z"/>',
    "crosshair": '<circle cx="12" cy="12" r="7.5"/><path d="M12 2.5v5M12 16.5v5M2.5 12h5M16.5 12h5"/>',
    "lens": '<circle cx="10.5" cy="10.5" r="6.5"/><path d="M15.3 15.3l5.2 5.2"/><path d="M7.5 10.5h6M10.5 7.5v6" opacity=".6"/>',
}


def micro_icon(name: str, tone: str = "gold", size: int = 17) -> str:
    """Inline metallic micro-icon for iframe cockpit panel titles (brushed gold or cool steel stroke)."""
    stops = (('#A2D9F3', '#51A4CB', '#337D9F') if tone == "gold" else ('#BAE6FD', '#38BDF8', '#0369A1'))
    gid = f"mi-{name}-{tone}"
    return (f'<svg class="mi" width="{size}" height="{size}" viewBox="0 0 24 24" aria-hidden="true">'
            f'<defs><linearGradient id="{gid}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{stops[0]}"/>'
            f'<stop offset=".5" stop-color="{stops[1]}"/><stop offset="1" stop-color="{stops[2]}"/></linearGradient></defs>'
            f'<g fill="none" stroke="url(#{gid})" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">'
            f'{_MI_PATHS[name]}</g></svg>')


def luxe_frame_css(mode: str) -> str:
    """Metallic obsidian-glass panel kit for iframe cockpits (.panel/.phdr/.pttl/.seg). Dark mode only."""
    if mode != "dark":
        return ".mi{display:inline-block;flex:none;vertical-align:middle}"
    return f"""
  .mi{{display:inline-block;flex:none;vertical-align:-3px}}
  .panel{{background:{L["glass"]} padding-box, {L["rim_soft"]} border-box !important;border:1px solid transparent !important;
    border-radius:12px !important;box-shadow:0 10px 26px rgba(0,0,0,0.50), inset 0 1px 0 rgba(255,255,255,0.07) !important}}
  .panel::before{{content:"";position:absolute;top:0;left:16px;right:16px;height:1px;pointer-events:none;z-index:3;
    background:linear-gradient(90deg, rgba(255,255,255,0), rgba(255,255,255,0.20), rgba(255,255,255,0))}}
  .panel::after{{content:"";position:absolute;left:0;top:0;width:110px;height:70px;border-top-left-radius:12px;pointer-events:none;z-index:3;
    background:linear-gradient(135deg, rgba(115,193,229,0.13) 0%, rgba(115,193,229,0) 58%)}}
  .panel:hover{{background:{L["glass"]} padding-box, {L["rim_gold"]} border-box !important}}
  .phdr{{border-bottom:1px solid rgba(148,163,184,0.10) !important;background:linear-gradient(180deg, rgba(255,255,255,0.028), rgba(255,255,255,0)) !important}}
  .pttl{{font-size:15px !important;font-weight:750 !important;letter-spacing:.005em !important;color:{L["text"]} !important;gap:8px !important}}
  .pttl::before{{display:none !important}}
  .psub{{color:{L["sub"]} !important}}
  .seg{{background:{L["recess"]} !important;border:1px solid rgba(148,163,184,0.22) !important;border-radius:999px !important;
    box-shadow:{L["recess_shadow"]} !important;padding:2px !important}}
  .seg button{{border-radius:999px !important;padding:3.5px 11px !important;color:#B4C2D6 !important}}
  .seg button.on{{background:{L["seg_gold"]} !important;color:{L["seg_gold_ink"]} !important;
    box-shadow:inset 0 1px 0 rgba(255,255,255,0.38), 0 1px 2px rgba(0,0,0,0.45) !important}}
  .seg.blue button.on, #segBar button.on{{background:{L["seg_blue"]} !important;color:#FFFFFF !important;
    box-shadow:inset 0 1px 0 rgba(255,255,255,0.28), 0 1px 2px rgba(0,0,0,0.45) !important}}
"""


_LUXE_COLLAPSED ="section[data-testid=\"stSidebar\"]::after{display:none !important}"


@functools.lru_cache(maxsize=4)
def luxe_css(side_collapsed: bool = False) -> str:
    css, root = _LUXE_CSS_TMPL, []
    for k, v in LUXE.items():
        if len(v) > 40:  # long gradients / shadows are declared once as custom properties
            root.append(f"--lx-{k.replace('_', '-')}:{v}")
            v = f"var(--lx-{k.replace('_', '-')})"
        css = css.replace(f"@@{k}@@", v)
    return ":root{" + ";".join(root) + "}" + css + (_LUXE_COLLAPSED if side_collapsed else "")


# Row split (share of the body height taken by the top row) per page.
ROW_SPLIT = {"Overview": 0.53, "Incidents": 0.46, "Groups": 0.5, "Regions": 0.58, "Trends": 0.52,
             "Human Impact": 0.5, "Analysis": 0.5}


_CSS_COMMENT_RE = re.compile(r"/\*.*?\*/", re.S)
_CSS_WS_RE = re.compile(r"\s+")


def css_block(page: str, mode: str, side_collapsed: bool = False) -> str:
    """The full <style> block for a page in a colour mode."""
    body = ("calc(100vh - var(--pad-t) - var(--pad-b) - var(--head) - var(--kpi) - var(--foot) - var(--gap) * 3 - 2px)")
    local = f":root{{--body:{body};--fa:{ROW_SPLIT.get(page, 0.5)}}}"
    side_extra = SIDEBAR_COLLAPSED_CSS if side_collapsed else ""
    extra_map = {
        "Overview": _cockpit_css("p_overview_cmd", hide_kpis=False),
        "Incidents": _cockpit_css("p_tactical_cmd", hide_kpis=False),
        "Groups": _cockpit_css("p_groups_cmd", hide_kpis=False),
        "Regions": _cockpit_css("p_world_terror", hide_kpis=False),
        "Trends": _cockpit_css("p_rising_wave", hide_kpis=False),
        "Human Impact": _cockpit_css("p_human_impact", hide_kpis=False),
        "Analysis": _cockpit_css("p_tactical_dom", hide_kpis=False),
    }
    extra = extra_map.get(page, "")
    raw_css = f"{font_face_css()}{_root_vars(mode, side_collapsed=side_collapsed)}{local}{BASE_CSS}{side_extra}{extra}{_nav_icon_css()}{_filter_icon_css()}"
    compact = _CSS_WS_RE.sub(" ", _CSS_COMMENT_RE.sub("", raw_css)).strip()
    return f"<style>{compact}</style>"


def luxe_block(mode: str, side_collapsed: bool = False) -> str:
    """Second <style> block: the dark LUXE material layer (empty in light mode). Injected right after css_block."""
    if mode != "dark":
        return ""
    compact = _CSS_WS_RE.sub(" ", _CSS_COMMENT_RE.sub("", luxe_css(side_collapsed))).strip()
    return f"<style>{compact}</style>"


# --------------------------------------------------------------------------------------
# HTML builders
# --------------------------------------------------------------------------------------
def brand_html(collapsed: bool = False) -> str:
    if collapsed:
        return f'<div class="brand compact">{_shield(collapsed=True)}</div>'
    return (f'<div class="brand">{_shield(collapsed=False)}<div class="brand-name">AEGIS</div>'
            '<div class="brand-sub">Global Terrorism Dashboard</div></div>')


def title_html(title: str, subtitle: str) -> str:
    head, _, last = str(title).rpartition(" ")
    ttl = f'{esc(head)} <span class="acc">{esc(last)}</span>' if head else esc(title)
    return f'<div class="ttl-wrap"><div class="ttl">{ttl}</div><div class="sub">{esc(subtitle)}</div></div>'


def kbd_html() -> str:
    return '<span class="kbd">Ctrl K</span>'


def info_tip(text: str) -> str:
    return f'<span class="tip" title="{esc(text)}">{icon("info", 15)}</span>' if text else ""


def panel_header(title: str, info: str = "", subtitle: str = "", right: str = "", insight: dict | None = None) -> str:
    sub = f'<div class="ps">{esc(subtitle)}</div>' if subtitle else ""
    if insight:
        sub += (f'<div class="ps pi {insight.get("tone", "neutral")}" title="{esc(insight["line"])}">'
                f'{icon("bulb", 14, filled=True)}<span>{esc(insight["line"])}</span></div>')
    return f'<div class="ph"><div class="pt">{esc(title)}{info_tip(info)}</div>{right}</div>{sub}'


def delta_html(pct: float | None, caption: str, good_when_down: bool = True) -> str:
    """Change badge: increases in harm are red, decreases green (the dashboard counts harm, so down is good)."""
    if _missing(pct):
        return f'<div class="dl flat">no comparison</div><div class="dl-c">{esc(caption)}</div>'
    cls = "flat" if abs(pct) < 0.05 else ("up" if (pct > 0) == good_when_down else "down")
    arrow = "&#8593;" if pct > 0 else "&#8595;" if pct < 0 else "&#8594;"
    return f'<div class="dl {cls}">{arrow} {esc(fmt_delta(pct))}</div><div class="dl-c">{esc(caption)}</div>'


def kpi_cards(items: list[dict]) -> str:
    """items: {icon, value, label, delta, caption, tip, indigo, sub}"""
    cells = []
    for it in items:
        cls = "kpi-i ind" if it.get("indigo") else "kpi-i"
        sub_html = f'<div class="kpi-sub">{esc(it["sub"])}</div>' if it.get("sub") else ""
        cells.append(f'<div class="kpi" title="{esc(it.get("tip", ""))}"><div class="{cls}">{icon(it["icon"], 24, filled=True)}</div>'
                     f'<div class="kpi-b"><div class="kpi-v">{esc(it["value"])}</div><div class="kpi-l">{esc(it["label"])}</div>{sub_html}</div>'
                     f'<div class="kpi-d">{delta_html(it.get("delta"), it.get("caption", ""))}</div></div>')
    return '<div class="kpis">' + "".join(cells) + "</div>"


def _insight_row(it: dict) -> str:
    tone = it.get("tone", "bad")
    return (f'<div class="ins-i"><div class="ins-ic {tone}">{icon(it["icon"], 20)}</div>'
            f'<div><div class="ins-v {tone}">{esc(it["value"])}</div><div class="ins-t">{esc(it["text"])}</div></div></div>')


def insights_html(items: list[dict], grouped: bool = False) -> str:
    """Key insights: icon tile, value, sentence. Grouped lists get a heading per topic and scroll inside the panel."""
    if not grouped:
        return '<div class="ins fill">' + "".join(_insight_row(it) for it in items) + "</div>"
    parts, topic = [], None
    for it in items:
        if it["topic"] != topic:
            topic = it["topic"]
            parts.append(f'<div class="ins-h">{icon(TOPIC_ICON.get(topic, "bulb"), 14)}{esc(topic)}</div>')
        parts.append(_insight_row(it))
    return '<div class="ins grouped fill">' + "".join(parts) + "</div>"


def donut_html(rows: list[tuple[str, int, float]], total: int, colors: list[str], track: str, center_label: str = "Incidents",
               size: int = 150) -> str:
    """Donut (one arc per row) with a legend; rows are (label, count, percent)."""
    r, w = size / 2 - 12, 22
    circ = 2 * np.pi * r
    arcs, offset = [], 0.0
    for (_, _, pct), color in zip(rows, colors, strict=False):
        length = circ * pct / 100
        gap = 2 if len(rows) > 1 and length > 4 else 0
        arcs.append(f'<circle cx="{size / 2}" cy="{size / 2}" r="{r:.1f}" fill="none" stroke="{color}" stroke-width="{w}" '
                    f'stroke-dasharray="{max(length - gap, 0):.2f} {circ:.2f}" stroke-dashoffset="{-offset:.2f}" '
                    f'transform="rotate(-90 {size / 2} {size / 2})"/>')
        offset += length
    ring = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {size} {size}">'
            f'<circle cx="{size / 2}" cy="{size / 2}" r="{r:.1f}" fill="none" stroke="{track}" stroke-width="{w}"/>{"".join(arcs)}</svg>')
    alt = f"{center_label} by type: " + ", ".join(f"{lab} {pct:.1f}%" for lab, _, pct in rows)
    svg = (f'<div class="dn" style="width:{size}px;height:{size}px">{_img(ring, size, size, alt=alt)}'
           f'<div class="dn-t"><b style="font-size:{size * 0.15:.0f}px">{total:,}</b><span>{esc(center_label)}</span></div></div>')
    legend = "".join(f'<div class="lg-r" data-filter-val="{esc(label)}" style="cursor:pointer" title="{esc(label)}: {n:,}"><i style="background:{c}"></i><span>{esc(label)}</span><b>{pct:.1f}%</b></div>'
                     for (label, n, pct), c in zip(rows, colors, strict=False))
    return f'<div class="donut fill">{svg}<div class="lg">{legend}</div></div>'


def bars_html(rows: list[tuple[str, str, float, str]]) -> str:
    """Horizontal bar list; rows are (label shown, full label, value, value text)."""
    if not rows:
        return '<div class="empty fill"><div class="sm">Nothing to rank in this selection.</div></div>'
    top = max(v for _, _, v, _ in rows) or 1
    items = "".join(f'<div class="bar" data-filter-val="{esc(full)}" style="cursor:pointer" title="{esc(full)}: {esc(txt)}"><span>{esc(lab)}</span>'
                    f'<div class="bar-t"><i style="width:{max(100 * v / top, 1.5):.1f}%"></i></div><b>{esc(txt)}</b></div>'
                    for lab, full, v, txt in rows)
    return f'<div class="bars fill">{items}</div>'


def human_impact_html(injured: int | None, killed: int | None, d_inj, d_kill, caption: str, cov_inj: str, cov_kill: str) -> str:
    total = (injured or 0) + (killed or 0)
    k_share = 100 * (killed or 0) / total if total else 0
    tiles = [("casualties", fmt_int(injured), "Injured", d_inj, cov_inj, "ind"), ("fatalities", fmt_int(killed), "Killed", d_kill, cov_kill, "")]
    t = "".join(f'<div class="hi-t" title="{esc(cov)}"><div class="kpi-i {cls}" style="width:30px;height:30px">{icon(ic, 17, filled=True)}</div>'
                f'<div><div class="hi-v">{esc(v)}</div><div class="hi-l">{esc(lab)}</div>{delta_html(d, caption)}</div></div>'
                for ic, v, lab, d, cov, cls in tiles)
    return (f'<div class="hi fill"><div class="hi-tiles">{t}</div>'
            f'<div><div class="split"><i style="width:{k_share:.1f}%"></i><i style="width:{100 - k_share:.1f}%"></i></div></div>'
            f'<div class="split-l"><span><i style="background:var(--red)"></i>Killed ({k_share:.1f}%)</span>'
            f'<span><i style="background:var(--teal)"></i>Injured ({100 - k_share:.1f}%)</span></div></div>')


def map_legend_html(classes: list[tuple[float, float, str, str]]) -> str:
    rows = "".join(f'<div><i style="background:{color}"></i>{esc(label)}</div>' for *_, label, color in classes)
    return f'<div class="mlg">{rows}</div>'


def table_html(columns: list[tuple[str, str]], rows: list[list[str]]) -> str:
    """columns: (title, 'n' for numeric or ''); cells are pre-escaped HTML."""
    head = "".join(f'<th class="{c}">{esc(t)}</th>' for t, c in columns)
    body = "".join("<tr>" + "".join(f'<td class="{c}">{cell}</td>' for (_, c), cell in zip(columns, row, strict=True)) + "</tr>"
                   for row in rows)
    return f'<div class="tbl-w fill"><table class="tbl"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'


def meter_html(frac: float) -> str:
    return f'<div class="meter"><i style="width:{100 * max(min(frac, 1), 0):.1f}%"></i></div>'


def coverage_html(rows: list[tuple[str, float | None, str]]) -> str:
    out = []
    for label, frac, tip in rows:
        pct = 0.0 if frac is None else 100 * frac
        out.append(f'<div title="{esc(tip)}"><div class="cov-r"><span>{esc(label)}</span><b>{"n/a" if frac is None else f"{pct:.1f}%"}</b></div>'
                   f'<div class="meter"><i style="width:{pct:.1f}%"></i></div></div>')
    return '<div class="cov fill">' + "".join(out) + "</div>"


def definitions_html(items: list[tuple[str, str]]) -> str:
    return '<dl class="defs fill">' + "".join(f"<dt>{esc(t)}</dt><dd>{esc(d)}</dd>" for t, d in items) + "</dl>"


def gauge_html(value: float, lo: float, hi: float) -> str:
    span = hi - lo
    pos = lambda x: 100 * (x - lo) / span
    if lo < 0:  # bipolar: fill from zero
        a, b = sorted((pos(0), pos(value)))
        zero = f'<u style="left:{pos(0):.1f}%"></u>'
    else:
        a, b, zero = 0, pos(value), ""
    scale = f'<div class="gscale"><span>{lo:g}</span><span>{hi:g}</span></div>'
    return f'<div class="gauge">{zero}<i style="left:{a:.1f}%;width:{max(b - a, 0.8):.1f}%"></i></div>{scale}'


def stat_card_html(r, reading: str) -> str:
    if not r.ok:
        return (f'<div class="sc"><div class="sc-h"><div class="sc-name">{esc(r.name)}</div><span class="badge">not run</span></div>'
                f'<div class="sc-q">{esc(r.question)}</div><p class="sc-r">{esc(r.note or "Not enough data in this selection.")}</p></div>')
    sig = r.p_holm is not None and r.p_holm < 0.05
    badge = ('<span class="badge yes">Significant (Holm)</span>' if sig else '<span class="badge no">Not significant (Holm)</span>')
    foot = [f"<span>n = <b>{r.n:,}</b></span>", f"<span>{esc(r.stat_name)} = <b>{r.statistic:,.3f}</b></span>",
            f"<span>Holm-adjusted p <b>{fmt_p(r.p_holm)}</b></span>"]
    if r.note:
        foot.append(f"<span>{esc(r.note)}</span>")
    return (f'<div class="sc"><div class="sc-h"><div class="sc-name">{esc(r.name)}</div>{badge}</div>'
            f'<div class="sc-q">{esc(r.question)}</div>'
            f'<div class="sc-e"><span class="sc-ev">{r.effect:+.3f}</span><span class="sc-en">{esc(r.effect_name)}</span></div>'
            f'{gauge_html(r.effect, r.effect_lo, r.effect_hi)}'
            f'<p class="sc-r">{esc(reading)}</p><div class="sc-f">{"".join(foot)}</div></div>')


def mini_header(title: str, subtitle: str = "") -> str:
    sub = f'<div class="mh-s">{esc(subtitle)}</div>' if subtitle else ""
    return f'<div><div class="mh">{esc(title)}</div>{sub}</div>'


def pairs_html(pairs) -> str:
    """Most over-represented attack/target pairs: (attack label, target label, observed/expected, observed)."""
    head = mini_header("Most over-represented pairs", "Observed divided by expected under independence, pairs with 200+ incidents")
    if not pairs:
        return head + '<div class="fl-note">No attack and target pair has 200 or more incidents in this selection.</div>'
    top = max(p[2] for p in pairs)
    rows = "".join(
        f'<div class="pair"><div class="pair-l"><b>{esc(a)}</b> on {esc(t)}</div>'
        f'<div class="pair-v"><span>{ratio:.1f}×</span>{obs:,} incidents</div>{meter_html(ratio / top)}</div>'
        for a, t, ratio, obs in pairs)
    return head + f'<div class="pairs">{rows}</div>'


def compare_html(t) -> str:
    cards = []
    for name, row in t.iterrows():
        cards.append(
            f'<div class="cmp-c"><div class="cmp-t">{esc(name)}</div>'
            f'<div class="cmp-s">{int(row["incidents"]):,} incidents ({fmt_pct(row["share"])} of the selection)</div>'
            f'<div class="cmp-v">{fmt_num(row["fatal_mean"])}</div><div class="cmp-l">mean reported fatalities per incident</div>'
            f'<div class="cmp-r"><span>Median fatalities</span><b>{fmt_num(row["fatal_median"], 0)}</b></div>'
            f'<div class="cmp-r"><span>Incidents with 10+ fatalities</span><b>{fmt_pct(row["fatal_ge10"])}</b></div>'
            f'<div class="cmp-r"><span>Mean reported injuries</span><b>{fmt_num(row["injury_mean"])}</b></div>'
            f'<div class="cmp-r"><span>Fatality count known for</span><b>{int(row["fatal_known"]):,}</b></div></div>')
    return '<div class="cmp fill">' + "".join(cards) + "</div>"


def empty_html(msg: str, title: str = "No incidents match these filters") -> str:
    return f'<div class="empty fill"><div class="big">{esc(title)}</div><div class="sm">{esc(msg)}</div></div>'


def error_html(what: str) -> str:
    return ('<div class="empty err fill"><div class="big">This panel could not be drawn</div>'
            f'<div class="sm">{esc(what)}: the error has been logged. The rest of the view is unaffected.</div></div>')


def footer_html(text: str) -> str:
    return f'<div class="foot">{esc(text)}</div>'
