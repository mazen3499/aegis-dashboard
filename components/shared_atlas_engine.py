"""Shared High-DPI Realistic World Atlas Engine (Zero-CDN Multi-Layer SVG).

Powers both the Overview Flagship Atlas (`geo_bundle_map` / `overview_flagship_cockpit`)
and the Trends Rising Wave Atlas (`rising_wave_trends`) with synchronized:
- Flat matte obsidian water (no radial vignette)
- 30-degree Natural Earth graticule + dashed Equator & Tropics + degree labels
- NW -> SE hypsometric shaded-relief landmass gradient + clipped SVG topographic micro-relief
- Sovereign country borders + subtle log-normalized choropleth impact wash
- Crisp 1px slate coastline & zoom-fading regional micro-labels (zero blur, zero glow)
"""
from __future__ import annotations

import functools
import html
import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import numpy as np

WORLD_JSON = Path(__file__).resolve().parent.parent / "assets" / "world_110m_countries.json"

REGION_ANCHORS: tuple[tuple[str, float, float], ...] = (
    ("NORTH AMERICA", -100.0, 44.0),
    ("SOUTH AMERICA", -60.0, -14.0),
    ("EUROPE", 15.0, 51.0),
    ("MENA", 34.0, 27.0),
    ("SUB-SAHARAN AFRICA", 21.0, -2.0),
    ("SOUTH ASIA", 78.0, 22.0),
    ("EAST ASIA", 108.0, 35.0),
    ("SOUTHEAST ASIA", 105.0, 8.0),
)


def atlas_theme_tokens(mode: str) -> dict[str, Any]:
    """Return high-contrast realistic cartographic tokens for Dark or Light mode ("ffff": night-side dark atlas)."""
    if str(mode).lower() == "ffff":
        tok = atlas_theme_tokens("dark")
        tok.update({"ocean_c": "#050D1C", "ocean_m": "#040A16", "ocean_e": "#02060E",
                    "land_hi": "#25395A", "land_mid": "#1B2C48", "land_lo": "#132138",
                    "topo_light": "#B7C7DD", "topo_op": 0.10, "coast_col": "#4A78B4", "coast_w": 0.8, "coast_op": 0.85,
                    "border_col": "#22385A", "border_op": 0.75, "wash_col": "#3B82F6", "wash_base": 0.03, "wash_span": 0.10,
                    "grid_col": "rgba(110, 150, 210, 0.10)", "reg_lbl": "rgba(170, 190, 220, 0.42)"})
        return tok
    if str(mode).lower() == "light":
        return {
            "ocean_c": "#eff6ff",
            "ocean_m": "#dbeafe",
            "ocean_e": "#bfdbfe",
            "land_hi": "#faf6ee",
            "land_mid": "#d5e7ef",
            "land_lo": "#c1d8e3",
            "topo_light": "#ffffff",
            "topo_scale": 0.9,
            "topo_op": 0.26,
            "coast_col": "#475569",
            "coast_w": 0.85,
            "coast_op": 0.60,
            "border_col": "#94a3b8",
            "border_w": 0.60,
            "border_op": 0.78,
            "wash_col": "#0284C7",
            "wash_base": 0.05,
            "wash_span": 0.15,
            "grid_col": "rgba(30, 64, 175, 0.10)",
            "eq_col": "rgba(2, 132, 199, 0.28)",
            "tropic_col": "rgba(30, 64, 175, 0.09)",
            "grat_lbl": "rgba(51, 65, 85, 0.58)",
            "reg_lbl": "rgba(51, 65, 85, 0.50)",
        }
    return {
        "ocean_c": "#071427",
        "ocean_m": "#061121",
        "ocean_e": "#050E1C",
        "land_hi": "#16305A",
        "land_mid": "#13294B",
        "land_lo": "#10223F",
        "topo_light": "#94A3B8",
        "topo_scale": 0.8,
        "topo_op": 0.07,
        "coast_col": "#254A7C",
        "coast_w": 0.70,
        "coast_op": 0.95,
        "border_col": "#1D3A62",
        "border_w": 0.72,
        "border_op": 0.90,
        "wash_col": "#0EA5E9",
        "wash_base": 0.04,
        "wash_span": 0.13,
        "grid_col": "rgba(148, 163, 184, 0.11)",
        "eq_col": "rgba(148, 163, 184, 0.22)",
        "tropic_col": "rgba(148, 163, 184, 0.10)",
        "grat_lbl": "rgba(148, 163, 184, 0.54)",
        "reg_lbl": "rgba(148, 163, 184, 0.44)",
    }


_PROJ_REGISTRY: dict[str, Callable[[Any, Any], tuple[Any, Any]]] = {}


def build_atlas_geometry(
    proj_key: str,
    proj_fn: Callable[[Any, Any], tuple[Any, Any]],
    *,
    label_lon: float = -170.0,
) -> dict[str, Any]:
    """Register a projection callback and return cached projected polygons, graticule, and region anchors."""
    _PROJ_REGISTRY[proj_key] = proj_fn
    return _cached_atlas_geometry(proj_key, round(float(label_lon), 2))


@functools.lru_cache(maxsize=8)
def _cached_atlas_geometry(proj_key: str, label_lon: float) -> dict[str, Any]:
    proj_fn = _PROJ_REGISTRY[proj_key]
    raw = json.loads(WORLD_JSON.read_text(encoding="utf-8"))["countries"]

    land_parts: list[str] = []
    countries: list[dict[str, str]] = []
    for c in raw:
        if c.get("name") == "Fr. S. Antarctic Lands":
            continue
        segs: list[str] = []
        for ring in c["rings"]:
            arr = np.asarray(ring, dtype=float)
            if len(arr) < 3 or np.nanmax(arr[:, 1]) < -56.0:
                continue
            for part in np.split(arr, np.flatnonzero(np.abs(np.diff(arr[:, 0])) > 180) + 1):
                if len(part) < 3:
                    continue
                sx, sy = proj_fn(part[:, 0], part[:, 1])
                pts = "L".join(f"{float(vx):.1f},{float(vy):.1f}" for vx, vy in zip(sx, sy, strict=True))
                d_part = f"M{pts}Z"
                segs.append(d_part)
                land_parts.append(d_part)
        if segs:
            gtd = str(c.get("gtd") or c.get("name") or "").strip()
            countries.append({
                "gtd": gtd,
                "name": str(c.get("name") or gtd),
                "d": "".join(segs),
            })

    lat_paths: list[str] = []
    equator_d = ""
    for lat in (-30, 0, 30, 60):
        lons = np.linspace(-172.0, 180.0, 72)
        lats = np.full_like(lons, float(lat))
        sx, sy = proj_fn(lons, lats)
        d = "M" + "L".join(f"{float(x):.1f},{float(y):.1f}" for x, y in zip(sx, sy, strict=True))
        if lat == 0:
            equator_d = d
        else:
            lat_paths.append(d)

    lon_paths: list[str] = []
    for lon in range(-150, 181, 30):
        lats = np.linspace(-56.0, 82.0, 48)
        lons = np.full_like(lats, float(lon))
        sx, sy = proj_fn(lons, lats)
        lon_paths.append("M" + "L".join(f"{float(x):.1f},{float(y):.1f}" for x, y in zip(sx, sy, strict=True)))

    tropic_paths: list[str] = []
    for tlat in (-23.44, 23.44):
        lons = np.linspace(-172.0, 180.0, 72)
        lats = np.full_like(lons, tlat)
        sx, sy = proj_fn(lons, lats)
        tropic_paths.append("M" + "L".join(f"{float(x):.1f},{float(y):.1f}" for x, y in zip(sx, sy, strict=True)))

    grat_labels: list[dict[str, Any]] = []
    for lat, txt in ((60, "60°N"), (30, "30°N"), (0, "0° EQ"), (-30, "30°S")):
        lx, ly = proj_fn(np.array([label_lon]), np.array([float(lat)]))
        grat_labels.append({"x": round(float(lx[0]), 1), "y": round(float(ly[0]) - 3.0, 1), "t": txt})

    region_labels: list[dict[str, Any]] = []
    for label, r_lon, r_lat in REGION_ANCHORS:
        rx, ry = proj_fn(np.array([r_lon]), np.array([r_lat]))
        region_labels.append({"t": label, "x": round(float(rx[0]), 1), "y": round(float(ry[0]), 1)})

    return {
        "land_d": "".join(land_parts),
        "countries": countries,
        "graticule": {
            "grid": "".join(lat_paths + lon_paths),
            "equator": equator_d,
            "tropics": "".join(tropic_paths),
            "labels": grat_labels,
        },
        "region_labels": region_labels,
    }


def normalize_country_counts(counts: dict[str, int] | None) -> dict[str, float]:
    """Convert raw country incident counts into log-normalized [0, 1] choropleth intensities."""
    if not counts:
        return {}
    clean = {str(k): int(v) for k, v in counts.items() if v and int(v) > 0}
    if not clean:
        return {}
    vmax = max(clean.values())
    denom = float(np.log1p(vmax)) or 1.0
    return {k: round(float(np.log1p(v) / denom), 3) for k, v in clean.items()}


def render_atlas_defs(
    mode: str,
    prefix: str,
    ocean_rect: tuple[float, float, float, float],
    land_d: str,
) -> str:
    """Return SVG <defs> elements for the matte water fill, hypsometric land relief and topography."""
    tok = atlas_theme_tokens(mode)
    px = html.escape(prefix, quote=True)
    x, y, w, h = ocean_rect
    return (
        f'<linearGradient id="{px}Ocean" x1="0%" y1="0%" x2="0%" y2="100%">'
        f'<stop offset="0%" stop-color="{tok["ocean_c"]}"/>'
        f'<stop offset="56%" stop-color="{tok["ocean_m"]}"/>'
        f'<stop offset="100%" stop-color="{tok["ocean_e"]}"/>'
        f'</linearGradient>'
        f'<linearGradient id="{px}LandGrad" x1="12%" y1="6%" x2="88%" y2="94%">'
        f'<stop offset="0%" stop-color="{tok["land_hi"]}"/>'
        f'<stop offset="52%" stop-color="{tok["land_mid"]}"/>'
        f'<stop offset="100%" stop-color="{tok["land_lo"]}"/>'
        f'</linearGradient>'
        f'<filter id="{px}TopoRelief" x="0%" y="0%" width="100%" height="100%">'
        f'<feTurbulence type="fractalNoise" baseFrequency="0.022" numOctaves="3" seed="11" result="noise"/>'
        f'<feDiffuseLighting in="noise" lighting-color="{tok["topo_light"]}" surfaceScale="{tok["topo_scale"]}" result="lit">'
        f'<feDistantLight azimuth="315" elevation="52"/>'
        f'</feDiffuseLighting>'
        f'<feComponentTransfer in="lit" result="soft"><feFuncA type="linear" slope="{tok["topo_op"]}"/></feComponentTransfer>'
        f'</filter>'
        f'<clipPath id="{px}LandClip"><path d="{land_d}"/></clipPath>'
        f'<clipPath id="{px}RectClip"><rect x="{x}" y="{y}" width="{w}" height="{h}"/></clipPath>'
    )


def render_atlas_layers(
    mode: str,
    prefix: str,
    ocean_rect: tuple[float, float, float, float],
    geom: dict[str, Any],
    *,
    country_lvls: dict[str, float] | None = None,
    show_ocean: bool = True,
    show_region_labels: bool = True,
    border_rx: float = 0.0,
    include_land_id: str | None = None,
    dynamic_country_class: str = "atlas-ctry",
    region_font_size: float = 7.4,
    grat_font_size: float = 7.2,
) -> str:
    """Return multi-layer SVG markup for graticule, matte landmasses, relief, borders, and labels."""
    tok = atlas_theme_tokens(mode)
    px = html.escape(prefix, quote=True)
    x, y, w, h = ocean_rect
    lvls = country_lvls or {}
    grat = geom["graticule"]

    parts: list[str] = []
    if show_ocean:
        rx_attr = f' rx="{border_rx}"' if border_rx > 0 else ""
        parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}"{rx_attr} fill="url(#{px}Ocean)"/>')

    parts.append(
        f'<g class="atlas-grat" pointer-events="none">'
        f'<path d="{grat["grid"]}" fill="none" stroke="{tok["grid_col"]}" stroke-width="0.65"/>'
        f'<path d="{grat["tropics"]}" fill="none" stroke="{tok["tropic_col"]}" stroke-width="0.6" stroke-dasharray="2 4"/>'
        f'<path d="{grat["equator"]}" fill="none" stroke="{tok["eq_col"]}" stroke-width="0.85" stroke-dasharray="4 3"/>'
        + "".join(
            f'<text x="{lb["x"]}" y="{lb["y"]}" fill="{tok["grat_lbl"]}" '
            f'font-size="{grat_font_size}" font-weight="600" letter-spacing="0.04em">{html.escape(lb["t"])}</text>'
            for lb in grat["labels"]
        )
        + "</g>"
    )

    # NW->SE hypsometric base fill + clipped topographic relief (no shelf bloom)
    land_id_attr = f' id="{html.escape(include_land_id, quote=True)}"' if include_land_id else ""
    parts.append(f'<path{land_id_attr} class="atlas-land" d="{geom["land_d"]}" fill="url(#{px}LandGrad)"/>')
    parts.append(
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" '
        f'clip-path="url(#{px}LandClip)" filter="url(#{px}TopoRelief)" pointer-events="none"/>'
    )

    # Sovereign country borders + subtle log-normalized impact wash
    ctry_paths: list[str] = []
    c_cls = html.escape(dynamic_country_class, quote=True)
    for c in geom["countries"]:
        lvl = float(lvls.get(c["gtd"], 0.0))
        fill_attr = tok["wash_col"] if lvl > 0 else "none"
        f_op = f"{tok['wash_base'] + tok['wash_span'] * lvl:.3f}" if lvl > 0 else "0"
        gtd_esc = html.escape(c["gtd"], quote=True)
        ctry_paths.append(
            f'<path class="{c_cls}" data-gtd="{gtd_esc}" d="{c["d"]}" '
            f'fill="{fill_attr}" fill-opacity="{f_op}" '
            f'stroke="{tok["border_col"]}" stroke-width="{tok["border_w"]}" stroke-opacity="{tok["border_op"]}" '
            f'stroke-linejoin="round"/>'
        )
    parts.append(f'<g class="atlas-countries">{"".join(ctry_paths)}</g>')

    # Luminous coastline rim
    parts.append(
        f'<path d="{geom["land_d"]}" fill="none" stroke="{tok["coast_col"]}" '
        f'stroke-width="{tok["coast_w"]}" stroke-opacity="{tok["coast_op"]}" '
        f'stroke-linejoin="round" pointer-events="none"/>'
    )

    if show_region_labels:
        parts.append(
            '<g class="atlas-reg-lbls" pointer-events="none" style="transition:opacity 180ms ease">'
            + "".join(
                f'<text x="{rl["x"]}" y="{rl["y"]}" text-anchor="middle" fill="{tok["reg_lbl"]}" '
                f'font-size="{region_font_size}" font-weight="700" letter-spacing="0.14em">{html.escape(rl["t"])}</text>'
                for rl in geom["region_labels"]
            )
            + "</g>"
        )

    return "".join(parts)
