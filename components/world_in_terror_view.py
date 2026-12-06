"""Unified Zero-Scroll 'WORLD IN TERROR' Command Center for the Regions page.

Zero external CDNs: reuses the local 1:110m Natural Earth country polygons for both the
interactive Canvas2D hotspot map and the 12 vector Region mini-silhouettes, driven by a
complete client-side cross-filtering cube over valid GTD totals.
"""
from __future__ import annotations

import functools
import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import streamlit as st

import core
import skin_ffff
import theme

APP_DIR = Path(__file__).resolve().parent.parent
WORLD_JSON = APP_DIR / "assets" / "world_110m_countries.json"

# Circa-2010 UN World Population mid-period estimate used when global geography is unfiltered.
UN_WORLD_POP_2010 = 6_956_823_603

# Verified ISO-3 codes + mid-period (circa 2010) UN/World Bank population per GTD country_txt.
COUNTRY_META: dict[str, tuple[str, int | None]] = {
    "Afghanistan": ("AFG", 29_185_507),
    "Albania": ("ALB", 2_913_021),
    "Algeria": ("DZA", 35_977_455),
    "Angola": ("AGO", 23_356_246),
    "Argentina": ("ARG", 40_895_752),
    "Armenia": ("ARM", 2_877_319),
    "Australia": ("AUS", 22_031_750),
    "Austria": ("AUT", 8_363_404),
    "Azerbaijan": ("AZE", 9_054_332),
    "Bahamas": ("BHS", 354_942),
    "Bahrain": ("BHR", 1_240_862),
    "Bangladesh": ("BGD", 147_575_430),
    "Belarus": ("BLR", 9_490_583),
    "Belgium": ("BEL", 10_895_586),
    "Belize": ("BLZ", 322_453),
    "Benin": ("BEN", 9_199_259),
    "Bhutan": ("BTN", 685_503),
    "Bolivia": ("BOL", 10_048_590),
    "Bosnia-Herzegovina": ("BIH", 3_705_472),
    "Brazil": ("BRA", 195_713_635),
    "Bulgaria": ("BGR", 7_395_599),
    "Burkina Faso": ("BFA", 15_605_217),
    "Burundi": ("BDI", 8_675_602),
    "Cambodia": ("KHM", 14_312_212),
    "Cameroon": ("CMR", 20_341_241),
    "Canada": ("CAN", 34_004_889),
    "Central African Republic": ("CAF", 4_386_768),
    "Chad": ("TCD", 11_952_136),
    "Chile": ("CHL", 17_062_536),
    "China": ("CHN", 1_337_705_000),
    "Colombia": ("COL", 44_901_544),
    "Costa Rica": ("CRI", 4_577_378),
    "Croatia": ("HRV", 4_295_427),
    "Cuba": ("CUB", 11_225_832),
    "Cyprus": ("CYP", 1_112_612),
    "Czech Republic": ("CZE", 10_474_410),
    "Democratic Republic of the Congo": ("COD", 64_563_854),
    "Denmark": ("DNK", 5_547_683),
    "Djibouti": ("DJI", 840_198),
    "Dominican Republic": ("DOM", 9_695_121),
    "East Timor": ("TLS", 1_093_523),
    "Ecuador": ("ECU", 15_011_117),
    "Egypt": ("EGY", 82_761_235),
    "Equatorial Guinea": ("GNQ", 943_639),
    "Eritrea": ("ERI", 3_170_435),
    "Estonia": ("EST", 1_331_475),
    "Ethiopia": ("ETH", 87_639_964),
    "Fiji": ("FJI", 859_818),
    "Finland": ("FIN", 5_363_352),
    "France": ("FRA", 65_027_507),
    "Gabon": ("GAB", 1_624_140),
    "Gambia": ("GMB", 1_793_197),
    "Georgia": ("GEO", 3_786_695),
    "Germany": ("DEU", 81_776_930),
    "Ghana": ("GHA", 24_779_619),
    "Greece": ("GRC", 11_121_341),
    "Guatemala": ("GTM", 14_259_687),
    "Guinea": ("GIN", 10_192_176),
    "Guinea-Bissau": ("GNB", 1_522_599),
    "Guyana": ("GUY", 749_436),
    "Haiti": ("HTI", 9_949_322),
    "Honduras": ("HND", 8_317_470),
    "Hong Kong": ("HKG", 7_024_200),
    "Hungary": ("HUN", 10_000_023),
    "Iceland": ("ISL", 318_041),
    "India": ("IND", 1_234_281_170),
    "Indonesia": ("IDN", 241_834_215),
    "International": ("INT", None),
    "Iran": ("IRN", 73_762_519),
    "Iraq": ("IRQ", 30_762_701),
    "Ireland": ("IRL", 4_560_155),
    "Israel": ("ISR", 7_623_600),
    "Italy": ("ITA", 59_277_417),
    "Ivory Coast": ("CIV", 20_532_950),
    "Jamaica": ("JAM", 2_810_460),
    "Japan": ("JPN", 128_070_000),
    "Jordan": ("JOR", 7_261_539),
    "Kazakhstan": ("KAZ", 16_321_872),
    "Kenya": ("KEN", 42_030_676),
    "Kosovo": ("XKX", 1_775_680),
    "Kuwait": ("KWT", 2_991_884),
    "Kyrgyzstan": ("KGZ", 5_447_900),
    "Laos": ("LAO", 6_246_274),
    "Latvia": ("LVA", 2_097_555),
    "Lebanon": ("LBN", 4_953_045),
    "Lesotho": ("LSO", 1_995_581),
    "Liberia": ("LBR", 3_891_356),
    "Libya": ("LBY", 6_197_663),
    "Macedonia": ("MKD", 2_070_741),
    "Madagascar": ("MDG", 21_151_640),
    "Malawi": ("MWI", 14_539_612),
    "Malaysia": ("MYS", 28_208_035),
    "Maldives": ("MDV", 365_734),
    "Mali": ("MLI", 15_049_353),
    "Malta": ("MLT", 414_508),
    "Mauritania": ("MRT", 3_494_195),
    "Mexico": ("MEX", 113_661_809),
    "Moldova": ("MDA", 2_861_487),
    "Montenegro": ("MNE", 619_428),
    "Morocco": ("MAR", 32_343_389),
    "Mozambique": ("MOZ", 23_531_574),
    "Myanmar": ("MMR", 50_600_818),
    "Namibia": ("NAM", 2_118_874),
    "Nepal": ("NPL", 27_013_212),
    "Netherlands": ("NLD", 16_615_394),
    "New Zealand": ("NZL", 4_350_700),
    "Nicaragua": ("NIC", 5_824_065),
    "Niger": ("NER", 16_464_025),
    "Nigeria": ("NGA", 158_503_197),
    "Norway": ("NOR", 4_889_252),
    "Pakistan": ("PAK", 179_424_641),
    "Panama": ("PAN", 3_642_687),
    "Papua New Guinea": ("PNG", 7_310_507),
    "Paraguay": ("PRY", 6_248_020),
    "Peru": ("PER", 29_027_674),
    "Philippines": ("PHL", 93_966_780),
    "Poland": ("POL", 38_042_794),
    "Portugal": ("PRT", 10_573_100),
    "Qatar": ("QAT", 1_856_327),
    "Republic of the Congo": ("COG", 4_273_731),
    "Romania": ("ROU", 20_246_871),
    "Russia": ("RUS", 142_849_468),
    "Rwanda": ("RWA", 10_039_338),
    "Saudi Arabia": ("SAU", 27_421_461),
    "Senegal": ("SEN", 12_678_148),
    "Serbia": ("SRB", 7_291_436),
    "Serbia-Montenegro": ("SCG", 7_900_000),
    "Sierra Leone": ("SLE", 6_415_634),
    "Slovak Republic": ("SVK", 5_391_428),
    "Slovenia": ("SVN", 2_048_583),
    "Solomon Islands": ("SLB", 527_861),
    "Somalia": ("SOM", 12_043_883),
    "South Africa": ("ZAF", 51_216_964),
    "South Korea": ("KOR", 49_554_112),
    "South Sudan": ("SSD", 9_508_364),
    "Spain": ("ESP", 46_576_897),
    "Sri Lanka": ("LKA", 20_261_737),
    "St. Lucia": ("LCA", 174_085),
    "Sudan": ("SDN", 34_545_013),
    "Swaziland": ("SWZ", 1_064_837),
    "Sweden": ("SWE", 9_378_126),
    "Switzerland": ("CHE", 7_824_909),
    "Syria": ("SYR", 21_362_529),
    "Taiwan": ("TWN", 23_162_123),
    "Tajikistan": ("TJK", 7_527_394),
    "Tanzania": ("TZA", 44_346_525),
    "Thailand": ("THA", 67_195_028),
    "Togo": ("TGO", 6_421_679),
    "Trinidad and Tobago": ("TTO", 1_328_147),
    "Tunisia": ("TUN", 10_635_244),
    "Turkey": ("TUR", 72_326_988),
    "Turkmenistan": ("TKM", 5_087_210),
    "Uganda": ("UGA", 32_428_167),
    "Ukraine": ("UKR", 45_870_741),
    "United Arab Emirates": ("ARE", 8_549_988),
    "United Kingdom": ("GBR", 62_766_365),
    "United States": ("USA", 309_327_143),
    "Uruguay": ("URY", 3_359_275),
    "Uzbekistan": ("UZB", 28_562_400),
    "Venezuela": ("VEN", 28_439_940),
    "Vietnam": ("VNM", 87_967_651),
    "West Bank and Gaza Strip": ("PSE", 4_048_403),
    "Western Sahara": ("ESH", 480_000),
    "Yemen": ("YEM", 23_154_855),
    "Yugoslavia": ("YUG", 10_500_000),
    "Zambia": ("ZMB", 13_605_984),
    "Zimbabwe": ("ZWE", 12_697_723),
}

REGION_ORDER: tuple[str, ...] = (
    "North America",
    "Central America & Caribbean",
    "South America",
    "Western Europe",
    "Eastern Europe",
    "Middle East & North Africa",
    "Sub-Saharan Africa",
    "Central Asia",
    "South Asia",
    "East Asia",
    "Southeast Asia",
    "Australasia & Oceania",
)

REGION_SHORT: dict[str, str] = {
    "Middle East & North Africa": "MENA",
    "Central America & Caribbean": "C. Am. & Carib.",
    "Australasia & Oceania": "Oceania & Aus.",
    "Sub-Saharan Africa": "Sub-Sah. Africa",
}

WEAPON_SHORT: dict[str, str] = {
    "Vehicle (not to include vehicle-borne explosives, i.e., car or truck bombs)": "Vehicle",
    "Sabotage Equipment": "Sabotage",
}

GROUP_SHORT: dict[str, str] = {
    "Islamic State of Iraq and the Levant (ISIL)": "ISIL (ISIS)",
    "Tehrik-i-Taliban Pakistan (TTP)": "Taliban (TTP)",
    "Communist Party of India - Maoist (CPI-Maoist)": "CPI-Maoist",
    "Kurdistan Workers' Party (PKK)": "PKK",
    "Revolutionary Armed Forces of Colombia (FARC)": "FARC",
    "New People's Army (NPA)": "NPA",
    "Houthi extremists (Ansar Allah)": "Houthi extremists",
    "Bangsamoro Islamic Freedom Movement (BIFM)": "BIFM",
    "Moro Islamic Liberation Front (MILF)": "MILF",
}

MAP_W = 1000.0
MAP_H = 520.0
MAP_PAD_X = 20.0
MAP_BOTTOM = 498.0

_THEMES = {
    "dark": {
        "bg": "#050C18",
        "panel": "rgba(10, 22, 42, 0.86)",
        "panel_border": "rgba(56, 189, 248, 0.20)",
        "ocean": "#061121",
        "land": "#102442",
        "land_active": "#1A3762",
        "land_stroke": "#1E3F6B",
        "text": "#F8FAFC",
        "text2": "#CBD5E1",
        "text3": "#94A3B8",
        "hint": "#38BDF8",
        "hdr_grad": "linear-gradient(90deg, rgba(10, 25, 47, 0.96) 0%, rgba(15, 38, 70, 0.96) 46%, rgba(56, 189, 248, 0.16) 74%, rgba(10, 25, 47, 0.96) 100%)",
        "hdr_border": "rgba(56, 189, 248, 0.45)",
        "bar_yes": "#64748B",
        "bar_no": "#38BDF8",
        "pill_bg": "rgba(7, 17, 34, 0.92)",
        "pill_border": "rgba(56, 189, 248, 0.28)",
        "tip_bg": "#0B1A30",
        "tip_border": "#38BDF8",
        "tip_text": "#F8FAFC",
        "tip_muted": "#94A3B8",
        "dot_zero": "#38BDF8",
        "dot_zero_stroke": "rgba(5, 12, 24, 0.85)",
        "heat_stops": ("#0EA5E9", "#38BDF8", "#8B5CF6", "#FB7185", "#E11D48"),
        "badge_bg": "#0F213D",
        "panel_shadow": "0 8px 26px rgba(2, 8, 20, 0.42), inset 0 1px 0 rgba(56, 189, 248, 0.14)",
    },
    "light": {
        "bg": "#F4F5FB",
        "panel": "#FFFFFF",
        "panel_border": "rgba(15, 23, 42, 0.13)",
        "ocean": "#E8EEF6",
        "land": "#CBD5E1",
        "land_active": "#94A3B8",
        "land_stroke": "#F8FAFC",
        "text": "#0F172A",
        "text2": "#334155",
        "text3": "#64748B",
        "hint": "#0284C7",
        "hdr_grad": "linear-gradient(90deg, #0A192F 0%, #102A4C 52%, #1E3A5F 100%)",
        "hdr_border": "rgba(2, 132, 199, 0.45)",
        "bar_yes": "#64748B",
        "bar_no": "#0284C7",
        "pill_bg": "rgba(255, 255, 255, 0.95)",
        "pill_border": "rgba(15, 23, 42, 0.18)",
        "tip_bg": "#0B1A30",
        "tip_border": "#38BDF8",
        "tip_text": "#F8FAFC",
        "tip_muted": "#94A3B8",
        "dot_zero": "#E0F2FE",
        "dot_zero_stroke": "rgba(15, 23, 42, 0.55)",
        "heat_stops": ("#0284C7", "#0EA5E9", "#7C3AED", "#E11D48", "#9F1239"),
        "badge_bg": "#F1F5FA",
        "panel_shadow": "0 2px 12px rgba(15, 23, 42, 0.06)",
    },
}
# Dark mode is re-skinned from the single MATTE token source (theme.py): zero neon, matte obsidian.
_THEMES["dark"] = theme.matte_overlay(_THEMES["dark"])
_THEMES["dark"]["hint"] = "#38BDF8"  # zero-yellow accent role


# ffff Batch 2 skin extras (dark only)
_WIT_FFFF = """
.map-stage{border:1px solid transparent !important;border-radius:14px !important;
  background:#061121 padding-box, """ + skin_ffff.RIM + """ border-box !important;box-shadow:0 14px 30px rgba(0,0,0,0.55) !important}
.hdr-band{flex-basis:clamp(34px, 5vh, 46px) !important;height:auto !important;min-height:34px !important}
.perp-val,.wpn-val,.ctry-val{opacity:.995}
.hdr-band::before{background:linear-gradient(180deg, rgba(56,189,248,0), #7DD3FC 30%, #38BDF8 70%, rgba(56,189,248,0)) !important;box-shadow:0 0 8px rgba(56,189,248,0.6)}
.hdr-title{text-transform:uppercase !important;letter-spacing:.05em !important;font-size:clamp(13.5px, 1.25vw, 18px) !important;display:inline-flex !important;align-items:center !important;gap:clamp(6px, .6vw, 9px) !important}
.p-ttl{overflow:visible !important}
.mini-seg{background:rgba(6,12,24,0.80) !important;border:1px solid rgba(125,160,210,0.26) !important;border-radius:999px !important}
.mini-seg button{border-radius:999px !important;color:#E2E8F0 !important;font-weight:400 !important}
.mini-seg button.on{background:""" + skin_ffff.SEG_ON + """ !important;color:#FFFFFF !important;font-weight:500 !important;
  box-shadow:0 0 10px rgba(56,189,248,0.40), inset 0 0 0 1px rgba(125,211,252,0.50) !important}
.tel-pill{background:rgba(6,12,24,0.70) !important;border-color:rgba(125,160,210,0.32) !important}
.map-legends,.map-btns,.map-search,.map-zoom-tag{background:rgba(9,20,38,0.92) !important;border-color:rgba(125,160,210,0.30) !important}
.reg-card{background:rgba(7,16,32,0.55) !important;border-color:rgba(125,160,210,0.14) !important}
.ctry-total{border-top-color:rgba(125,160,210,0.22) !important}
.wpn-badge{background:linear-gradient(180deg,#14233C,#0A1426) !important;border-color:rgba(125,160,210,0.40) !important}
"""


def _project_ne(lon: np.ndarray, lat: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    lam, phi = np.radians(lon), np.radians(lat)
    p2 = phi * phi
    p4 = p2 * p2
    x = lam * (0.8707 - 0.131979 * p2 + p4 * (-0.013791 + p4 * (0.003971 * p2 - 0.001529 * p4)))
    y = phi * (1.007226 + p2 * (0.015085 + p4 * (-0.044475 + 0.028874 * p2 - 0.005916 * p4)))
    return x, y


_NE_X0 = float(_project_ne(np.array([-172.0]), np.array([0.0]))[0][0])
_NE_X1 = float(_project_ne(np.array([180.0]), np.array([0.0]))[0][0])
_NE_Y0 = float(_project_ne(np.array([0.0]), np.array([-56.0]))[1][0])
_NE_SCALE = (MAP_W - 2.0 * MAP_PAD_X) / (_NE_X1 - _NE_X0)


def _proj_map(lon: float | np.ndarray, lat: float | np.ndarray) -> tuple[Any, Any]:
    lon_c = np.clip(lon, -172.0, 180.0)
    lat_c = np.clip(lat, -56.0, 83.6)
    px, py = _project_ne(lon_c, lat_c)
    sx = MAP_PAD_X + (px - _NE_X0) * _NE_SCALE
    sy = MAP_BOTTOM - (py - _NE_Y0) * _NE_SCALE
    return sx, sy


def _country_iso3(name: str) -> tuple[str, int | None]:
    if name in COUNTRY_META:
        return COUNTRY_META[name]
    clean = "".join(ch for ch in name.upper() if ch.isalnum())[:3] or "UNK"
    return (clean, None)


def _short_group(name: str) -> str:
    if name in GROUP_SHORT:
        return GROUP_SHORT[name]
    if len(name) <= 20:
        return name
    return name[:19].rstrip(" -(") + "…"


def _short_weapon(name: str) -> str:
    return WEAPON_SHORT.get(name, name)


@functools.lru_cache(maxsize=1)
def _basemap_polygons() -> list[dict]:
    """Projected vector SVG path per country polygon, cached for zero-CDN Canvas2D Path2D rendering."""
    raw = json.loads(WORLD_JSON.read_text(encoding="utf-8"))["countries"]
    out: list[dict] = []
    for c in raw:
        gtd = str(c.get("gtd") or c.get("name") or "")
        if gtd == "Fr. S. Antarctic Lands":
            continue
        segs: list[str] = []
        boxes: list[tuple[float, float, float, float, float]] = []
        for ring in c["rings"]:
            arr = np.asarray(ring, dtype=float)
            if len(arr) < 3 or np.nanmax(arr[:, 1]) < -56.0:
                continue
            for part in np.split(arr, np.flatnonzero(np.abs(np.diff(arr[:, 0])) > 180) + 1):
                if len(part) < 3:
                    continue
                sx, sy = _proj_map(part[:, 0], part[:, 1])
                coords = "L".join(f"{vx:.1f},{vy:.1f}" for vx, vy in zip(sx, sy, strict=True))
                segs.append(f"M{coords}Z")
                x0, x1 = float(np.min(sx)), float(np.max(sx))
                y0, y1 = float(np.min(sy)), float(np.max(sy))
                boxes.append((max(x1 - x0, 1.0) * max(y1 - y0, 1.0), x0, y0, x1, y1))
        if segs:
            best = max(boxes, key=lambda b: b[0])
            out.append({"gtd": gtd, "d": "".join(segs), "bbox": [round(best[1], 1), round(best[2], 1), round(best[3], 1), round(best[4], 1)]})
    return out


@functools.lru_cache(maxsize=1)
def _country_to_region() -> dict[str, str]:
    d = pd.DataFrame({"c": core.load_data()["country_txt"].astype(str), "r": core.load_data()["region_txt"].astype(str)})
    return d.drop_duplicates("c").set_index("c")["r"].to_dict()


@functools.lru_cache(maxsize=1)
def _region_silhouettes() -> dict[str, dict]:
    """Generate crisp scaled 110x50 SVG vector paths for all 12 GTD regions from world_110m_countries.json."""
    c2r = _country_to_region()
    raw = json.loads(WORLD_JSON.read_text(encoding="utf-8"))["countries"]
    reg_parts: dict[str, list[tuple[np.ndarray, np.ndarray]]] = {r: [] for r in REGION_ORDER}

    for c in raw:
        gtd = str(c.get("gtd") or "")
        reg = c2r.get(gtd)
        if not reg or reg not in reg_parts:
            continue
        for ring in c["rings"]:
            arr = np.asarray(ring, dtype=float)
            if len(arr) < 3 or np.nanmax(arr[:, 1]) < -56.0:
                continue
            for part in np.split(arr, np.flatnonzero(np.abs(np.diff(arr[:, 0])) > 180) + 1):
                if len(part) < 3:
                    continue
                lon = part[:, 0].copy()
                lat = part[:, 1].copy()
                # Keep eastern Chukotka (Russia) attached east of Siberia and drop distant island outliers from silhouette bounds
                if reg == "Eastern Europe" and float(np.mean(lon)) < -10.0:
                    continue
                if reg == "Australasia & Oceania" and float(np.mean(lon)) < 100.0:
                    continue
                px, py = _project_ne(np.clip(lon, -180.0, 180.0), np.clip(lat, -56.0, 83.6))
                reg_parts[reg].append((px, -py))

    w_box, h_box, pad = 110.0, 48.0, 4.0
    out: dict[str, dict] = {}
    for reg, polys in reg_parts.items():
        if not polys:
            out[reg] = {"d": "", "short": REGION_SHORT.get(reg, reg)}
            continue
        xs = np.concatenate([p[0] for p in polys])
        ys = np.concatenate([p[1] for p in polys])
        min_x, max_x = float(np.min(xs)), float(np.max(xs))
        min_y, max_y = float(np.min(ys)), float(np.max(ys))
        span_x = max(max_x - min_x, 1e-4)
        span_y = max(max_y - min_y, 1e-4)
        sc = min((w_box - 2 * pad) / span_x, (h_box - 2 * pad) / span_y)
        ox = (w_box - span_x * sc) / 2.0 - min_x * sc
        oy = (h_box - span_y * sc) / 2.0 - min_y * sc
        d_segs = []
        for px, py in polys:
            sx = px * sc + ox
            sy = py * sc + oy
            d_segs.append("M" + "L".join(f"{vx:.1f},{vy:.1f}" for vx, vy in zip(sx, sy, strict=True)) + "Z")
        out[reg] = {"d": "".join(d_segs), "short": REGION_SHORT.get(reg, reg)}
    return out


def prepare_command_payload(
    fdf: pd.DataFrame,
    years_range: tuple[int, int] = (2000, 2017),
    focus_countries: tuple[str, ...] = (),
    focus_regions: tuple[str, ...] = (),
) -> dict:
    """Build compact exact multi-dimensional cross-filter cube + spatial hotspot cells for Regions cockpit."""
    yr_lo, yr_hi = int(years_range[0]), int(years_range[1])
    years_list = list(range(yr_lo, yr_hi + 1))

    if fdf.empty:
        return {
            "empty": True,
            "years": years_list,
            "countries": [],
            "regions": list(REGION_ORDER),
            "groups": [],
            "weapons": [],
            "cube": {"y": [], "c": [], "r": [], "g": [], "w": [], "s1": [], "s0": [], "k": [], "wnd": []},
            "spots": {"x": [], "y": [], "c": [], "r": [], "lbl": []},
            "sp_cells": {"s": [], "y": [], "w": [], "g": [], "a": [], "k": [], "wnd": []},
            "world_pop": UN_WORLD_POP_2010,
            "focus": None,
        }

    # Preserve canonical index tables for Regions (12), Weapons, Countries, Groups
    y_map = {y: i for i, y in enumerate(years_list)}
    reg_list = list(REGION_ORDER) + sorted({str(r) for r in fdf["region_txt"].unique()} - set(REGION_ORDER))
    r_map = {r: i for i, r in enumerate(reg_list)}

    ctry_names = sorted(fdf["country_txt"].astype(str).unique())
    c_map = {c: i for i, c in enumerate(ctry_names)}
    countries_meta = []
    for c in ctry_names:
        iso3, pop = _country_iso3(c)
        countries_meta.append({"name": c, "iso3": iso3, "pop": pop})

    # Weapon categories sorted by fatalities in current filter
    wp_names = sorted(fdf["weaptype1_txt"].astype(str).unique())
    w_map = {w: i for i, w in enumerate(wp_names)}
    weapons_meta = [{"name": w, "short": _short_weapon(w)} for w in wp_names]

    # Groups: keep every distinct group in selection; mark Unknown as -1 so perpetrators chart skips Unknown
    is_unk_g = core.is_unknown(fdf["gname"]).to_numpy()
    raw_g = fdf["gname"].astype(str).to_numpy()
    grp_totals = fdf.loc[~is_unk_g].groupby("gname", observed=True)["nkill_v"].sum().sort_values(ascending=False)
    grp_list = [str(g) for g in grp_totals.index]
    g_map = {g: i for i, g in enumerate(grp_list)}
    groups_meta = [{"name": g, "short": _short_group(g)} for g in grp_list]

    yi_arr = np.fromiter((y_map[int(y)] for y in fdf["iyear"].to_numpy()), dtype=np.int32, count=len(fdf))
    ci_arr = np.fromiter((c_map[str(c)] for c in fdf["country_txt"].to_numpy()), dtype=np.int32, count=len(fdf))
    ri_arr = np.fromiter((r_map[str(r)] for r in fdf["region_txt"].to_numpy()), dtype=np.int32, count=len(fdf))
    wi_arr = np.fromiter((w_map[str(w)] for w in fdf["weaptype1_txt"].to_numpy()), dtype=np.int32, count=len(fdf))
    gi_arr = np.fromiter((-1 if unk else g_map[str(g)] for unk, g in zip(is_unk_g, raw_g, strict=True)), dtype=np.int32, count=len(fdf))

    succ = pd.to_numeric(fdf["success"], errors="coerce").fillna(-1).to_numpy()
    s1_arr = (succ == 1).astype(np.int32)
    s0_arr = (succ == 0).astype(np.int32)
    nk_arr = fdf["nkill_v"].fillna(0).to_numpy(dtype=np.float64)
    nw_arr = fdf["nwound_v"].fillna(0).to_numpy(dtype=np.float64)

    fact_df = pd.DataFrame({
        "y": yi_arr, "c": ci_arr, "r": ri_arr, "g": gi_arr, "w": wi_arr,
        "s1": s1_arr, "s0": s0_arr, "k": nk_arr, "wnd": nw_arr,
    })
    cube_df = fact_df.groupby(["y", "c", "r", "g", "w"], sort=False, as_index=False).sum()

    # Spatial hotspot clustering on 0.2deg rounded bins (~22km at equator) for crisp 60fps cross-filtering
    xy_mask = fdf["has_xy"].to_numpy()
    if xy_mask.any():
        la = pd.to_numeric(fdf.loc[xy_mask, "latitude"], errors="coerce").to_numpy(dtype=np.float64)
        lo = pd.to_numeric(fdf.loc[xy_mask, "longitude"], errors="coerce").to_numpy(dtype=np.float64)
        rlat = np.round(la / 0.2) * 0.2
        rlon = np.round(lo / 0.2) * 0.2

        city_ser = fdf.loc[xy_mask, "city"].astype(str).str.strip()
        ctry_ser = fdf.loc[xy_mask, "country_txt"].astype(str)
        is_unk_c = city_ser.str.lower().isin({"", "unknown", "nan", "none"}).to_numpy()
        lbl_arr = np.where(is_unk_c, ctry_ser.to_numpy(), (city_ser + ", " + ctry_ser).to_numpy())

        sp_base = pd.DataFrame({
            "rlat": rlat,
            "rlon": rlon,
            "c": ci_arr[xy_mask],
            "r": ri_arr[xy_mask],
            "y": yi_arr[xy_mask],
            "w": wi_arr[xy_mask],
            "g": gi_arr[xy_mask],
            "k": nk_arr[xy_mask],
            "wnd": nw_arr[xy_mask],
            "lbl": lbl_arr,
        })
        # Representative spot metadata (sorted by lethality then frequency)
        spot_grp = sp_base.groupby(["rlat", "rlon"], sort=False, as_index=False).agg(
            c=("c", "first"), r=("r", "first"), k_tot=("k", "sum"), n_tot=("k", "count"), lbl=("lbl", "first"),
        )
        spot_grp = spot_grp.sort_values(["k_tot", "n_tot"], ascending=[True, True]).reset_index(drop=True)
        spot_grp["si"] = np.arange(len(spot_grp), dtype=np.int32)
        sx_arr, sy_arr = _proj_map(spot_grp["rlon"].to_numpy(), spot_grp["rlat"].to_numpy())

        sp_idx_map = sp_base[["rlat", "rlon"]].merge(spot_grp[["rlat", "rlon", "si"]], on=["rlat", "rlon"], how="left")
        sp_base["si"] = sp_idx_map["si"].to_numpy(dtype=np.int32)
        sp_cells_df = sp_base.groupby(["si", "y", "w", "g"], sort=False, as_index=False).agg(
            a=("k", "count"), k=("k", "sum"), wnd=("wnd", "sum"),
        )
        spots_payload = {
            "x": [round(float(v), 1) for v in sx_arr],
            "y": [round(float(v), 1) for v in sy_arr],
            "c": spot_grp["c"].astype(int).tolist(),
            "r": spot_grp["r"].astype(int).tolist(),
            "lbl": spot_grp["lbl"].tolist(),
        }
        sp_cells_payload = {
            "s": sp_cells_df["si"].astype(int).tolist(),
            "y": sp_cells_df["y"].astype(int).tolist(),
            "w": sp_cells_df["w"].astype(int).tolist(),
            "g": sp_cells_df["g"].astype(int).tolist(),
            "a": sp_cells_df["a"].astype(int).tolist(),
            "k": [int(round(v)) for v in sp_cells_df["k"]],
            "wnd": [int(round(v)) for v in sp_cells_df["wnd"]],
        }
    else:
        spots_payload = {"x": [], "y": [], "c": [], "r": [], "lbl": []}
        sp_cells_payload = {"s": [], "y": [], "w": [], "g": [], "a": [], "k": [], "wnd": []}

    focus = None
    if focus_countries or focus_regions:
        # Compute map initial focus target if global Sidebar/Popover has a geo filter active
        poly_boxes = {p["gtd"]: p["bbox"] for p in _basemap_polygons()}
        target_countries = list(focus_countries) if focus_countries else [
            c for c in ctry_names if _country_to_region().get(c) in set(focus_regions)
        ]
        boxes = [poly_boxes[c] for c in target_countries if c in poly_boxes]
        if boxes:
            focus = {
                "bbox": [
                    min(b[0] for b in boxes),
                    min(b[1] for b in boxes),
                    max(b[2] for b in boxes),
                    max(b[3] for b in boxes),
                ],
                "label": focus_countries[0] if len(focus_countries) == 1 else (
                    focus_regions[0] if len(focus_regions) == 1 else "Selection"
                ),
            }

    return {
        "empty": False,
        "years": years_list,
        "countries": countries_meta,
        "regions": reg_list,
        "groups": groups_meta,
        "weapons": weapons_meta,
        "cube": {
            "y": cube_df["y"].astype(int).tolist(),
            "c": cube_df["c"].astype(int).tolist(),
            "r": cube_df["r"].astype(int).tolist(),
            "g": cube_df["g"].astype(int).tolist(),
            "w": cube_df["w"].astype(int).tolist(),
            "s1": cube_df["s1"].astype(int).tolist(),
            "s0": cube_df["s0"].astype(int).tolist(),
            "k": [int(round(v)) for v in cube_df["k"]],
            "wnd": [int(round(v)) for v in cube_df["wnd"]],
        },
        "spots": spots_payload,
        "sp_cells": sp_cells_payload,
        "world_pop": UN_WORLD_POP_2010,
        "focus": focus,
    }


@st.cache_data(show_spinner=False, max_entries=32)
def cached_command_payload(sel: core.Selection) -> dict:
    """Cached Command Center multi-dimensional payload keyed on global Selection."""
    import ui

    return prepare_command_payload(
        ui.selected(sel),
        years_range=sel.years,
        focus_countries=sel.countries,
        focus_regions=sel.regions,
    )


def _safe_json(obj: Any) -> str:
    return (
        json.dumps(obj, separators=(",", ":"))
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("&", "\\u0026")
    )


def render_world_in_terror_html(payload: dict, mode: str = "dark", stretch_height: bool = True) -> str:
    """Render the unified self-contained 'WORLD IN TERROR' Command Center HTML5 + Canvas2D + SVG app."""
    th = _THEMES.get(mode, _THEMES["dark"])
    polys = _basemap_polygons()
    silhouettes = _region_silhouettes()

    safe_payload = _safe_json(payload)
    safe_polys = _safe_json(polys)
    safe_sil = _safe_json(silhouettes)
    safe_th = _safe_json(th)
    box_css = "width:100%;height:100%;overflow:hidden;" if stretch_height else "width:100%;min-height:680px;"
    ic = {k: theme.micro_icon(k, tone="steel") for k in ("globe", "target", "regions", "groups", "bars", "crosshair")}
    ffff_css = (skin_ffff.batch2_css(".panel:not(.map-stage),.hdr-band", ".p-head,.time-hdr", ".p-ttl", ".p-sub,.hdr-sub", _WIT_FFFF)
                if mode == "dark" else "")

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<style>
  *,*::before,*::after{{box-sizing:border-box}}
  html,body{{{box_css}margin:0;padding:0;background:transparent;color:{th["text"]};
    font-family:'Instrument Sans','Segoe UI Variable','Segoe UI',system-ui,-apple-system,sans-serif;
    user-select:none;-webkit-font-smoothing:antialiased}}
  .cockpit{{display:flex;flex-direction:column;width:100%;height:100%;gap:7px;padding:1px 2px 2px;
    background:transparent;overflow:hidden}}

  /* 1. Compact Single-Row Regional Command Header (~32px) */
  .hdr-band{{flex:0 0 32px;height:32px;min-height:32px;border-radius:10px;padding:0 12px;
    background:{th["hdr_grad"]};border:1px solid {th["hdr_border"]};
    display:flex;align-items:center;justify-content:space-between;gap:10px;position:relative;overflow:hidden}}
  .hdr-band::before{{content:"";position:absolute;left:0;top:7px;bottom:7px;width:2px;border-radius:1px;background:#38BDF8;pointer-events:none}}
  .hdr-left{{position:relative;z-index:1;display:flex;align-items:center;gap:10px;min-width:0;overflow:hidden}}
  .hdr-title{{margin:0;font-size:clamp(13.5px, 1.15vw, 15px);font-weight:850;letter-spacing:0.05em;line-height:1;
    color:{th["text"]};text-transform:uppercase;white-space:nowrap}}
  .hdr-pills{{display:flex;flex-wrap:nowrap;align-items:center;gap:5px;min-width:0;overflow:hidden}}
  .hdr-sub{{font-size:11px;font-weight:600;color:{th["text3"]};letter-spacing:0.03em;white-space:nowrap}}
  .cf-chip{{display:inline-flex;align-items:center;gap:4px;background:rgba(255,255,255,0.18);color:#fff;
    border:1px solid rgba(255,255,255,0.38);border-radius:999px;padding:1px 8px;font-size:11px;font-weight:650;
    cursor:pointer;white-space:nowrap;max-width:155px;overflow:hidden;text-overflow:ellipsis}}
  .cf-chip:hover{{background:rgba(255,255,255,0.28)}}
  .hdr-right{{position:relative;z-index:1;display:flex;align-items:center;gap:7px;flex:0 0 auto}}
  .tel-pill{{display:inline-flex;align-items:center;gap:5px;background:rgba(0,0,0,0.28);border:1px solid rgba(255,255,255,0.24);
    border-radius:999px;padding:2px 9px;font-size:11px;line-height:1.2;color:rgba(255,255,255,0.88);white-space:nowrap;
    font-variant-numeric:tabular-nums}}
  .tel-lbl{{color:rgba(255,255,255,0.78);font-weight:600}}
  .tel-val{{color:#ffffff;font-weight:800;font-size:11.5px}}
  .hdr-info{{display:inline-grid;place-items:center;width:20px;height:20px;border-radius:50%;
    background:rgba(255,255,255,0.18);border:1px solid rgba(255,255,255,0.34);color:#ffffff;
    font-size:11px;font-weight:800;cursor:help;flex:none}}
  .hdr-reset{{display:none;border:1px solid rgba(255,255,255,0.45);background:rgba(15,15,20,0.45);
    color:#ffffff;font:inherit;font-size:11px;font-weight:700;padding:2px 9px;border-radius:6px;cursor:pointer;white-space:nowrap}}
  .hdr-reset.show{{display:inline-flex;align-items:center;gap:4px}}
  .hdr-reset:hover{{background:rgba(255,255,255,0.22)}}

  /* 2. Upper Workspace (~56% H): Dangerous Countries | Center Map | 12 Region Silhouettes */
  .upper-zone{{flex:56 1 0;min-height:0;display:grid;grid-template-columns:minmax(188px, 16fr) minmax(0, 64fr) minmax(222px, 20fr);gap:6px}}

  /* 3. Lower Workspace (~44% H): Perpetrators | Dual Timeline | Weapons + SVG Icons */
  .lower-zone{{flex:44 1 0;min-height:0;display:grid;grid-template-columns:27fr 46fr 27fr;gap:6px}}

  .panel{{background:{th["panel"]};border:1px solid {th["panel_border"]};border-radius:10px;padding:6px 10px;
    display:flex;flex-direction:column;min-width:0;min-height:0;position:relative;box-shadow:{th["panel_shadow"]};
    transition:border-color 180ms ease}}
  .panel:hover{{border-color:rgba(56, 189, 248,0.42)}}
  .p-head{{flex:0 0 auto;display:flex;justify-content:space-between;align-items:center;gap:6px;margin-bottom:2px}}
  .p-ttl{{font-size:clamp(13.5px, 1.05vw, 14.5px);font-weight:750;color:{th["text"]};line-height:1.15;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;
    display:inline-flex;align-items:center;gap:6px}}
  .p-ttl::before{{content:"";display:inline-block;width:3px;height:12px;border-radius:2px;background:{th["hint"]};flex:none}}
  .p-sub{{font-size:11px;color:{th["hint"]};line-height:1.15;margin-bottom:3px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;flex:0 0 auto}}
  .mini-seg{{display:inline-flex;background:{th["ocean"]};border:1px solid {th["pill_border"]};border-radius:7px;padding:2px;gap:2px;flex:none}}
  .mini-seg button{{border:0;background:transparent;color:{th["text3"]};font:inherit;font-size:11px;font-weight:700;
    padding:1.5px 7px;border-radius:5px;cursor:pointer;transition:all 120ms ease}}
  .mini-seg button.on{{background:linear-gradient(180deg,#1EA4EE,#0284C7);color:#FFFFFF}}

  /* Left Ticker: Most Dangerous Countries */
  .ctry-scroll{{flex:1 1 0;min-height:0;overflow-y:auto;padding-right:2px;padding-bottom:0;scrollbar-width:thin;scroll-snap-type:y mandatory;
    scrollbar-color:rgba(148,163,184,0.28) transparent}}
  .ctry-scroll::-webkit-scrollbar{{width:4px}}
  .ctry-scroll::-webkit-scrollbar-thumb{{background:rgba(148,163,184,0.28);border-radius:2px}}
  .ctry-row{{display:flex;justify-content:space-between;align-items:center;padding:1.5px 5px;border-radius:4px;
    cursor:pointer;font-size:11px;line-height:1.35;font-variant-numeric:tabular-nums;transition:background 100ms ease}}
  .ctry-row:hover{{background:rgba(225,29,72,0.16)}}
  .ctry-row.sel{{background:rgba(225,29,72,0.28);outline:1px solid rgba(225,29,72,0.6)}}
  .ctry-row.dim{{opacity:0.32}}
  .ctry-iso{{font-weight:700;color:{th["text2"]};letter-spacing:0.03em}}
  .ctry-val{{font-weight:700}}
  .ctry-row{{scroll-snap-align:start}}
  .ctry-total{{flex:0 0 auto;margin-top:auto !important;border-top:1px solid {th["panel_border"]};margin-top:3px;padding-top:3px;
    display:flex;justify-content:space-between;font-size:11px;font-weight:700;color:{th["text"]};font-variant-numeric:tabular-nums}}

  /* Center Map Stage */
  .map-stage{{padding:0;overflow:hidden;background:{th["ocean"]}}}
  canvas#hotCanvas{{width:100%;height:100%;display:block;cursor:grab}}
  canvas#hotCanvas.dragging{{cursor:grabbing}}
  .map-ctrl{{position:absolute;top:8px;left:8px;z-index:5;display:flex;flex-direction:column;gap:4px;pointer-events:none}}
  .map-ctrl > *{{pointer-events:auto}}
  .map-search-wrap{{position:relative}}
  .map-search{{width:162px;border:1px solid {th["pill_border"]};background:{th["pill_bg"]};color:{th["text"]};
    font:inherit;font-size:11px;padding:4px 8px;border-radius:6px;outline:none;}}
  .map-search::placeholder{{color:{th["text3"]}}}
  .map-search:focus{{border-color:#38BDF8;width:190px}}
  .map-dd{{position:absolute;top:calc(100% + 4px);left:0;width:220px;max-height:170px;overflow-y:auto;
    background:{th["pill_bg"]};border:1px solid {th["pill_border"]};border-radius:7px;padding:3px;
    box-shadow:0 12px 28px rgba(0,0,0,0.40);display:none;z-index:12}}
  .map-dd.open{{display:block}}
  .map-dd button{{display:flex;width:100%;justify-content:space-between;border:0;background:transparent;color:{th["text"]};
    font:inherit;font-size:11px;padding:4px 6px;border-radius:4px;cursor:pointer;text-align:left}}
  .map-dd button:hover{{background:rgba(56, 189, 248,0.22);color:#38BDF8}}
  .map-btns{{display:flex;flex-direction:column;width:28px;background:{th["pill_bg"]};border:1px solid {th["pill_border"]};
    border-radius:7px;overflow:hidden;}}
  .map-btns button{{border:0;border-bottom:1px solid {th["panel_border"]};background:transparent;color:{th["text2"]};
    font:inherit;font-size:13px;font-weight:700;height:24px;cursor:pointer;display:grid;place-items:center}}
  .map-btns button:last-child{{border-bottom:0}}
  .map-btns button:hover{{background:rgba(56, 189, 248,0.22);color:#38BDF8}}
  .map-zoom-tag{{font-size:11px;font-weight:700;padding:2px 7px;border-radius:5px;background:{th["pill_bg"]};
    border:1px solid {th["pill_border"]};color:{th["text2"]};width:fit-content;font-variant-numeric:tabular-nums}}

  .map-legends{{position:absolute;top:8px;right:8px;z-index:5;background:{th["pill_bg"]};border:1px solid {th["pill_border"]};
    border-radius:8px;padding:5px 9px;pointer-events:none}}
  .leg-title{{font-size:11px;font-weight:700;color:{th["text2"]};margin-bottom:2px;letter-spacing:0.02em}}
  .leg-ramp{{display:flex;align-items:center;gap:1px}}
  .leg-swatch{{width:18px;height:8px;border-radius:1px}}
  .leg-labels{{display:flex;justify-content:space-between;gap:5px;font-size:11px;color:{th["text3"]};margin-top:2px;font-variant-numeric:tabular-nums}}
  .leg-size{{display:flex;align-items:center;gap:8px;margin-top:5px;padding-top:4px;border-top:1px solid {th["panel_border"]}}}
  .leg-dots{{display:flex;align-items:center;gap:7px}}
  .leg-dot-item{{display:flex;flex-direction:column;align-items:center;font-size:11px;color:{th["text3"]};font-variant-numeric:tabular-nums}}

  /* Right Rail: 12 Region Mini-Silhouettes (2x6 Zero-Scroll Grid) */
  .reg-grid{{flex:1 1 0;min-height:0;display:grid;grid-template-columns:repeat(2, minmax(0, 1fr));
    grid-template-rows:repeat(6, minmax(0, 1fr));gap:3px}}
  .reg-card{{border:1px solid transparent;border-radius:6px;padding:2px 4px;display:flex;flex-direction:column;
    align-items:center;justify-content:space-between;cursor:pointer;min-height:0;overflow:hidden;
    background:rgba(148,163,184,0.05);transition:transform 120ms ease, border-color 120ms ease, opacity 120ms ease}}
  .reg-card:hover{{transform:translateY(-1px);border-color:rgba(56, 189, 248,0.52)}}
  .reg-card.sel{{border-color:#38BDF8;background:rgba(56, 189, 248,0.18);box-shadow:inset 0 0 0 1px rgba(56, 189, 248,0.38)}}
  .reg-card.dim{{opacity:0.28}}
  .reg-name{{font-size:11px;font-weight:650;color:{th["text2"]};white-space:nowrap;overflow:hidden;text-overflow:ellipsis;
    max-width:100%;line-height:1.12;text-align:center}}
  .reg-svg{{width:100%;flex:1 1 0;min-height:14px;display:block}}

  /* Bottom-Left: By Who? Right-Aligned Bars */
  .perp-list{{flex:1 1 0;min-height:0;display:grid;grid-template-rows:repeat(8, minmax(0, 1fr));gap:2px}}
  .perp-row{{display:grid;grid-template-columns:minmax(84px, 44%) minmax(0, 56%);align-items:center;gap:6px;
    cursor:pointer;border-radius:4px;padding:0 3px;transition:opacity 120ms ease, background 120ms ease}}
  .perp-row:hover{{background:rgba(225,29,72,0.12)}}
  .perp-row.sel{{background:rgba(225,29,72,0.22);outline:1px solid rgba(225,29,72,0.55)}}
  .perp-row.dim{{opacity:0.28}}
  .perp-lbl{{font-size:11px;font-weight:600;color:{th["text2"]};white-space:nowrap;overflow:hidden;text-overflow:ellipsis;text-align:left}}
  .perp-track{{position:relative;height:82%;max-height:20px;display:flex;justify-content:flex-end;align-items:center}}
  .perp-bar{{height:100%;border-radius:2px 0 0 2px;display:flex;align-items:center;justify-content:flex-end;padding-right:5px;
    min-width:4px;transition:width 180ms ease}}
  .perp-val{{font-size:11px;font-weight:700;font-variant-numeric:tabular-nums;white-space:nowrap;padding:0 4px}}

  /* Bottom-Center: Dual-Axis Timeline */
  .time-hdr{{display:flex;align-items:center;justify-content:space-between;gap:6px;flex:0 0 auto}}
  .time-leg{{display:flex;align-items:center;gap:8px;font-size:11px;color:{th["text2"]};white-space:nowrap}}
  .sw-box{{display:inline-block;width:8px;height:8px;border-radius:1px;vertical-align:middle;margin-right:3px}}
  .sw-line{{display:inline-block;width:12px;height:3px;border-radius:2px;background:#e11d48;vertical-align:middle;margin-right:3px}}
  .time-wrap{{flex:1 1 0;min-height:0;position:relative}}
  svg#timeSvg{{width:100%;height:100%;display:block}}

  /* Bottom-Right: How? Weapon Bars + Vector SVG Icons */
  .wpn-list{{flex:1 1 0;min-height:0;display:grid;grid-template-rows:repeat(7, minmax(0, 1fr));gap:2px}}
  .wpn-row{{display:grid;grid-template-columns:minmax(66px, 29%) minmax(0, 1fr) 24px;align-items:center;gap:5px;
    cursor:pointer;border-radius:4px;padding:0 3px;transition:opacity 120ms ease, background 120ms ease}}
  .wpn-row:hover{{background:rgba(225,29,72,0.12)}}
  .wpn-row.sel{{background:rgba(225,29,72,0.22);outline:1px solid rgba(225,29,72,0.55)}}
  .wpn-row.dim{{opacity:0.28}}
  .wpn-lbl{{font-size:11px;font-weight:600;color:{th["text2"]};white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}
  .wpn-track{{height:82%;max-height:20px;display:flex;align-items:center;gap:4px}}
  .wpn-bar{{height:100%;border-radius:2px 999px 999px 2px;display:flex;align-items:center;padding-left:5px;
    min-width:4px;transition:width 180ms ease}}
  .wpn-val{{font-size:11px;font-weight:700;font-variant-numeric:tabular-nums;white-space:nowrap}}
  .wpn-badge{{width:22px;height:22px;border-radius:50%;display:grid;place-items:center;background:{th["badge_bg"]};
    border:1.5px solid {th["panel_border"]};box-shadow:0 1px 2px rgba(0,0,0,0.40);flex:none}}
  .wpn-badge svg{{width:13px;height:13px;display:block}}

  /* Floating Clamped Tooltip */
  .tip{{position:fixed;display:none;z-index:40;background:{th["tip_bg"]};color:{th["tip_text"]};
    border:1px solid {th["tip_border"]};border-radius:10px;padding:9px 12px;min-width:205px;max-width:290px;
    box-shadow:0 12px 28px rgba(0,0,0,0.40);pointer-events:none;font-size:12px;line-height:1.38;
    font-variant-numeric:tabular-nums}}
  .tip-t{{font-weight:800;font-size:13px;margin-bottom:5px;padding-bottom:4px;border-bottom:1px solid {th["panel_border"]}}}
  .tip-g{{display:grid;grid-template-columns:auto 1fr;gap:3px 12px}}
  .tip-k{{color:{th["tip_muted"]}}}
  .tip-v{{font-weight:750;text-align:right;font-variant-numeric:tabular-nums}}

  @media (max-width: 900px){{
    html,body,.cockpit{{height:auto;overflow:auto}}
    .hdr-band{{height:auto;flex-wrap:wrap;padding:6px 10px}}
    .upper-zone,.lower-zone{{grid-template-columns:1fr;flex:none}}
    .map-stage{{height:320px}}
    .ctry-scroll{{max-height:200px}}
    .reg-grid{{grid-template-columns:repeat(3, 1fr);grid-template-rows:auto}}
    .reg-card{{height:56px}}
    .perp-list,.wpn-list{{min-height:210px}}
    .time-wrap{{height:220px}}
  }}
{ffff_css}
</style>
</head>
<body>
<div class="cockpit" id="cockpit">
  <header class="hdr-band">
    <div class="hdr-left">
      <h1 class="hdr-title">{ic["globe"]}WORLD IN TERROR &middot; REGIONAL COMMAND</h1>
      <div class="hdr-pills" id="cfPills">
        <span class="hdr-sub">2000&ndash;2017 &middot; Click to cross-filter</span>
      </div>
    </div>
    <div class="hdr-right">
      <div class="tel-pill" title="Reported GTD incidents in active regional scope">
        <span class="tel-lbl">Scope</span>
        <span class="tel-val" id="kAtt">&ndash;</span>
      </div>
      <div class="tel-pill" title="Annualized fatalities per 100,000 population across active geography">
        <span class="tel-lbl">Killed/100K</span>
        <span class="tel-val" id="kRate">&ndash;</span>
      </div>
      <span class="hdr-info" id="hdrInfo" aria-label="Regional command methodology">&#8505;</span>
      <button type="button" class="hdr-reset" id="btnReset" title="Clear cross-filter (Esc)">Reset &times;</button>
    </div>
  </header>

  <section class="upper-zone">
    <div class="panel">
      <div class="p-head">
        <div class="p-ttl" title="Most Dangerous Countries">{ic["target"]}Dangerous Countries</div>
      </div>
      <div class="p-sub" style="display:flex;justify-content:space-between;align-items:center;gap:4px">
        <span id="ctrySub">N killed / 100K</span>
        <div class="mini-seg" id="ctryMet">
          <button type="button" data-m="rate" class="on">100K</button>
          <button type="button" data-m="killed">Killed</button>
        </div>
      </div>
      <div class="ctry-scroll" id="ctryList"></div>
      <div class="ctry-total" id="ctryTotal"><span>Total</span><span id="ctryTotalVal">&ndash;</span></div>
    </div>

    <div class="panel map-stage" id="mapStage">
      <canvas id="hotCanvas"></canvas>
      <div class="map-ctrl">
        <div class="map-search-wrap">
          <input type="text" class="map-search" id="mapSearch" placeholder="Search country / city..." autocomplete="off"/>
          <div class="map-dd" id="mapDd"></div>
        </div>
        <div class="map-btns">
          <button type="button" id="mIn" title="Zoom In">+</button>
          <button type="button" id="mOut" title="Zoom Out">&minus;</button>
          <button type="button" id="mHome" title="Reset Map View">&#8962;</button>
        </div>
        <div class="map-zoom-tag" id="mZoomTag">1.0&times;</div>
      </div>
      <div class="map-legends">
        <div class="leg-title">N Killed</div>
        <div class="leg-ramp" id="legRamp"></div>
        <div class="leg-labels"><span>0</span><span>1</span><span>5-10</span><span>25-50</span><span>100-200</span><span>500+</span></div>
        <div class="leg-size">
          <div class="leg-title" style="margin:0">Size</div>
          <div class="leg-dots" id="legDots"></div>
        </div>
      </div>
    </div>

    <div class="panel">
      <div class="p-head"><div class="p-ttl">{ic["regions"]}World Regions</div></div>
      <div class="p-sub">Click region silhouette to filter</div>
      <div class="reg-grid" id="regGrid"></div>
    </div>
  </section>

  <section class="lower-zone">
    <div class="panel">
      <div class="p-head"><div class="p-ttl">{ic["groups"]}By Who? Perpetrators</div></div>
      <div class="p-sub">Click bar to filter &middot; Excl. Unknown</div>
      <div class="perp-list" id="perpList"></div>
    </div>

    <div class="panel">
      <div class="time-hdr">
        <div>
          <div class="p-ttl">{ic["bars"]}Terror Attacks vs Kills over time</div>
        </div>
        <div class="time-leg">
          <span>Success?</span>
          <span><i class="sw-box" style="background:{th["bar_no"]};border:1px solid {th["panel_border"]}"></i>No</span>
          <span><i class="sw-box" style="background:{th["bar_yes"]}"></i>Yes</span>
          <span><i class="sw-line"></i>Kills</span>
        </div>
      </div>
      <div class="p-sub">Hover points for exact breakdown &middot; Click year bar to filter</div>
      <div class="time-wrap" id="timeWrap">
        <svg id="timeSvg"></svg>
      </div>
    </div>

    <div class="panel">
      <div class="p-head"><div class="p-ttl">{ic["crosshair"]}How? &mdash; Weapon Type</div></div>
      <div class="p-sub">Click weapon or badge to filter</div>
      <div class="wpn-list" id="wpnList"></div>
    </div>
  </section>
</div>
<div class="tip" id="tip"></div>

<script>
(function() {{
  const P = {safe_payload};
  const POLYS = {safe_polys};
  const SIL = {safe_sil};
  const TH = {safe_th};

  const tip = document.getElementById("tip");
  const cfPills = document.getElementById("cfPills");
  const btnReset = document.getElementById("btnReset");
  const ctryList = document.getElementById("ctryList");
  const ctryTotalVal = document.getElementById("ctryTotalVal");
  const ctrySub = document.getElementById("ctrySub");
  const regGrid = document.getElementById("regGrid");
  const perpList = document.getElementById("perpList");
  const wpnList = document.getElementById("wpnList");
  const timeWrap = document.getElementById("timeWrap");
  const timeSvg = document.getElementById("timeSvg");
  const canvas = document.getElementById("hotCanvas");
  const mapStage = document.getElementById("mapStage");
  const mapSearch = document.getElementById("mapSearch");
  const mapDd = document.getElementById("mapDd");
  const mZoomTag = document.getElementById("mZoomTag");

  if (P.empty) {{
    document.getElementById("cockpit").innerHTML = '<div style="margin:auto;text-align:center;color:' + TH.text2 + '"><h3>No incidents match the active filter</h3><p>Widen your filter or click Reset.</p></div>';
    return;
  }}

  const cPaths = POLYS.map(p => ({{ gtd: p.gtd, bbox: p.bbox, path: new Path2D(p.d) }}));
  const cBboxMap = new Map(POLYS.map(p => [p.gtd, p.bbox]));
  const cf = {{ country: null, region: null, group: null, year: null, weapon: null }};
  let ctryMetric = "rate";

  // Map camera state inside 1000 x 520 world canvas
  let mCam = {{ tx: 0, ty: 0, sc: 1.0 }};
  let mAnim = null;
  let visibleSpots = [];
  let hoveredSpot = null;
  let didDrag = false;
  let pulseBbox = null;

  function fmtK(v) {{
    if (v === null || v === undefined || !isFinite(v)) return "\u2013";
    if (Math.abs(v) >= 1_000_000) return (v / 1_000_000).toFixed(1) + "M";
    if (Math.abs(v) >= 10_000) return (v / 1_000).toFixed(1) + "K";
    if (Math.abs(v) >= 1_000) return (v / 1_000).toFixed(1) + "K";
    return Math.round(v).toLocaleString("en-US");
  }}
  function fmtInt(v) {{ return Math.round(v || 0).toLocaleString("en-US"); }}
  function esc(s) {{ return String(s ?? "").replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;"); }}

  function hexToRgb(hex) {{
    const h = hex.replace("#", "");
    return [parseInt(h.slice(0,2),16), parseInt(h.slice(2,4),16), parseInt(h.slice(4,6),16)];
  }}
  const HEAT_RGB = TH.heat_stops.map(hexToRgb);
  function heatColor(t) {{
    const u = Math.max(0, Math.min(1, t));
    const idx = u * (HEAT_RGB.length - 1);
    const i0 = Math.floor(idx), i1 = Math.min(HEAT_RGB.length - 1, i0 + 1);
    const f = idx - i0;
    const r = Math.round(HEAT_RGB[i0][0] + (HEAT_RGB[i1][0] - HEAT_RGB[i0][0]) * f);
    const g = Math.round(HEAT_RGB[i0][1] + (HEAT_RGB[i1][1] - HEAT_RGB[i0][1]) * f);
    const b = Math.round(HEAT_RGB[i0][2] + (HEAT_RGB[i1][2] - HEAT_RGB[i0][2]) * f);
    return `rgb(${{r}},${{g}},${{b}})`;
  }}
  function contrastInk(t) {{
    return t > 0.42 ? "#ffffff" : "#0f172a";
  }}

  function dotColorByKills(k) {{
    if (k <= 0) return TH.dot_zero;
    if (k === 1) return HEAT_RGB ? "#ffe4e1" : "#fff";
    if (k <= 10) return "#ffb4a2";
    if (k <= 50) return "#fb7185";
    if (k <= 200) return "#e11d48";
    if (k <= 500) return "#b91c1c";
    return "#7f091d";
  }}

  function weaponSvg(wName, color) {{
    const s = wName.toLowerCase();
    const stroke = color || TH.text;
    if (s.startsWith("vehicle")) {{
      return `<svg viewBox="0 0 24 24" fill="none" stroke="${{stroke}}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 14l2-5h11l3 3 2 2v3h-2M6 17a2 2 0 1 0 0-.01M17 17a2 2 0 1 0 0-.01M8 17h7"/></svg>`;
    }}
    if (s.includes("explos")) {{
      return `<svg viewBox="0 0 24 24" fill="none" stroke="${{stroke}}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="10" cy="14" r="6"/><path d="M14.5 9.5L17 7M17 7l3-1M17 7l1-3M19 10l2-1"/></svg>`;
    }}
    if (s.includes("firearm")) {{
      return `<svg viewBox="0 0 24 24" fill="none" stroke="${{stroke}}" stroke-width="2" stroke-linecap="round"><circle cx="12" cy="12" r="7"/><path d="M12 2v4M12 18v4M2 12h4M18 12h4M12 12h.01"/></svg>`;
    }}
    if (s.includes("incendiary")) {{
      return `<svg viewBox="0 0 24 24" fill="none" stroke="${{stroke}}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3c2 4 6 6 6 11a6 6 0 1 1-12 0c0-3 1.5-5.5 3-7 0 2 1.5 3 2.5 3 .5-2 .5-4 .5-7z"/></svg>`;
    }}
    if (s.includes("melee")) {{
      return `<svg viewBox="0 0 24 24" fill="none" stroke="${{stroke}}" stroke-width="2" stroke-linecap="round"><path d="M19 3L9 13M14 14l4 4M7 11l6 6M5 19l4-4"/></svg>`;
    }}
    if (s.includes("chem") || s.includes("bio")) {{
      return `<svg viewBox="0 0 24 24" fill="none" stroke="${{stroke}}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M9 3h6M10 3v5l-5 9a2 2 0 0 0 1.7 3h10.6A2 2 0 0 0 19 17l-5-9V3"/></svg>`;
    }}
    if (s.includes("sabotage")) {{
      return `<svg viewBox="0 0 24 24" fill="none" stroke="${{stroke}}" stroke-width="2" stroke-linecap="round"><circle cx="12" cy="12" r="3"/><path d="M12 3v3M12 18v3M4.9 4.9l2.1 2.1M17 17l2.1 2.1M3 12h3M18 12h3"/></svg>`;
    }}
    return `<svg viewBox="0 0 24 24" fill="none" stroke="${{stroke}}" stroke-width="2.2" stroke-linecap="round"><circle cx="7" cy="12" r="1"/><circle cx="12" cy="12" r="1"/><circle cx="17" cy="12" r="1"/></svg>`;
  }}

  function showTip(html, clientX, clientY) {{
    tip.innerHTML = html;
    tip.style.display = "block";
    const pad = 10, w = tip.offsetWidth || 200, h = tip.offsetHeight || 110;
    let x = clientX + 14, y = clientY - h * 0.4;
    if (x + w + pad > window.innerWidth) x = clientX - w - 14;
    if (y + h + pad > window.innerHeight) y = window.innerHeight - h - pad;
    if (y < pad) y = pad;
    if (x < pad) x = pad;
    tip.style.left = x + "px";
    tip.style.top = y + "px";
  }}
  function hideTip() {{ tip.style.display = "none"; }}

  // Dangerous Countries: size the list to a whole number of rows so no row is ever cut at the bottom (scroll for the rest)
  function fitCtryRows() {{
    ctryList.style.flex = "1 1 0"; ctryList.style.height = "";
    const first = ctryList.firstElementChild;
    if (!first) return;
    const rh = first.getBoundingClientRect().height;
    if (rh <= 0) return;
    const n = Math.max(1, Math.floor((ctryList.clientHeight + 0.5) / rh));
    ctryList.style.flex = "0 0 auto"; ctryList.style.height = (n * rh) + "px";
  }}
  window.addEventListener("resize", fitCtryRows);

  // Static map legend build
  (function initLegends() {{
    const ramp = document.getElementById("legRamp");
    const stops = ["#0B1A30","#0E3660","#0EA5E9","#38BDF8","#8B5CF6","#FB7185","#F43F5E","#E11D48"];
    stops.forEach(c => {{
      const s = document.createElement("span");
      s.className = "leg-swatch";
      s.style.background = c;
      ramp.appendChild(s);
    }});
    const dots = document.getElementById("legDots");
    [[0, 2.5], [1000, 7], [2000, 10.5], [3500, 14]].forEach(([val, r]) => {{
      const item = document.createElement("div");
      item.className = "leg-dot-item";
      item.innerHTML = `<span style="width:${{r}}px;height:${{r}}px;border-radius:50%;background:${{TH.text2}};display:inline-block;margin-bottom:1px"></span><span>${{fmtK(val)}}</span>`;
      dots.appendChild(item);
    }});
  }})();

  function clampMapCam(tx, ty, sc, cw, ch) {{
    const s = Math.max(1.0, Math.min(12.0, sc));
    if (s <= 1.001) return {{ tx: 0, ty: 0, sc: 1.0 }};
    const fit = Math.min(cw / 1000, ch / 520) || 1;
    const minTx = -(1000 * s - cw / fit) - 60;
    const maxTx = 60;
    const minTy = -(520 * s - ch / fit) - 50;
    const maxTy = 50;
    return {{ tx: Math.max(minTx, Math.min(maxTx, tx)), ty: Math.max(minTy, Math.min(maxTy, ty)), sc: s }};
  }}

  function animateMapTo(tx, ty, sc, ms = 420) {{
    if (mAnim) cancelAnimationFrame(mAnim);
    const r = canvas.getBoundingClientRect();
    const dst = clampMapCam(tx, ty, sc, r.width || 700, r.height || 360);
    const s0 = {{ ...mCam }};
    const t0 = performance.now();
    function step(now) {{
      const p = Math.min(1, (now - t0) / Math.max(ms, 1));
      const e = 1 - Math.pow(1 - p, 3);
      mCam = {{ tx: s0.tx + (dst.tx - s0.tx) * e, ty: s0.ty + (dst.ty - s0.ty) * e, sc: s0.sc + (dst.sc - s0.sc) * e }};
      drawMap();
      if (p < 1) mAnim = requestAnimationFrame(step);
      else mAnim = null;
    }}
    mAnim = requestAnimationFrame(step);
  }}

  function autoZoomBbox(bbox, ms = 450) {{
    if (!bbox) {{ animateMapTo(0, 0, 1.0, ms); return; }}
    const [x0, y0, x1, y1] = bbox;
    const bw = Math.max(x1 - x0, 22), bh = Math.max(y1 - y0, 18);
    const sc = Math.min(7.5, Math.max(1.0, Math.min((1000 * 0.68) / bw, (520 * 0.68) / bh)));
    const cx = 0.5 * (x0 + x1), cy = 0.5 * (y0 + y1);
    animateMapTo(500 - cx * sc, 260 - cy * sc, sc, ms);
  }}

  function focusRegionBox(rIdx) {{
    const boxes = [];
    const sc = P.spots.c, sr = P.spots.r, sx = P.spots.x, sy = P.spots.y;
    for (let i = 0; i < sr.length; i++) {{
      if (sr[i] === rIdx) boxes.push([sx[i], sy[i]]);
    }}
    if (!boxes.length) return null;
    let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
    for (const [x, y] of boxes) {{
      if (x < x0) x0 = x; if (x > x1) x1 = x;
      if (y < y0) y0 = y; if (y > y1) y1 = y;
    }}
    return [x0, y0, x1, y1];
  }}

  function drawMap() {{
    const rect = canvas.getBoundingClientRect();
    const w = Math.max(rect.width, 100), h = Math.max(rect.height, 100);
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    if (canvas.width !== Math.round(w * dpr) || canvas.height !== Math.round(h * dpr)) {{
      canvas.width = Math.round(w * dpr);
      canvas.height = Math.round(h * dpr);
    }}
    const ctx = canvas.getContext("2d");
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.fillStyle = TH.ocean;
    ctx.fillRect(0, 0, w, h);

    const fit = Math.min(w / 1000, h / 520);
    const ox = (w - 1000 * fit) / 2;
    const oy = (h - 520 * fit) / 2;

    ctx.save();
    ctx.translate(ox, oy);
    ctx.scale(fit, fit);
    ctx.translate(mCam.tx, mCam.ty);
    ctx.scale(mCam.sc, mCam.sc);

    // 1. Landmass polygons
    const selCName = cf.country !== null ? P.countries[cf.country].name : null;
    for (let i = 0; i < cPaths.length; i++) {{
      const cp = cPaths[i];
      const isActiveC = selCName && cp.gtd === selCName;
      ctx.fillStyle = isActiveC ? TH.land_active : TH.land;
      ctx.fill(cp.path);
      ctx.strokeStyle = isActiveC ? "#e11d48" : TH.land_stroke;
      ctx.lineWidth = (isActiveC ? 1.2 : 0.45) / mCam.sc;
      ctx.stroke(cp.path);
    }}
    ctx.restore();

    // 2. Hotspot bubbles in screen space (crisp radius damping on zoom + 1px matte severity rim, zero bloom)
    const kMax = visibleSpots.length ? visibleSpots[visibleSpots.length - 1].k : 1;
    const rZoomDamp = Math.pow(mCam.sc, 0.28);
    for (let i = 0; i < visibleSpots.length; i++) {{
      const s = visibleSpots[i];
      const px = ox + (s.x * mCam.sc + mCam.tx) * fit;
      const py = oy + (s.y * mCam.sc + mCam.ty) * fit;
      s.px = px;
      s.py = py;
      if (px < -24 || px > w + 24 || py < -24 || py > h + 24) continue;

      const rWorld = s.k <= 0 ? 1.3 : 1.7 + 13.8 * Math.sqrt(s.k / Math.max(kMax, 1));
      const rPix = Math.max(1.2, (rWorld * fit * Math.pow(mCam.sc, 0.55)) / rZoomDamp);
      s.pr = rPix;

      const col = dotColorByKills(s.k);
      if (s.k >= 100) {{
        ctx.save();
        ctx.strokeStyle = "rgba(225, 29, 72, 0.70)";
        ctx.lineWidth = 1;
        ctx.beginPath();
        ctx.arc(px, py, rPix + 2.2, 0, Math.PI * 2);
        ctx.stroke();
        ctx.restore();
      }}
      ctx.beginPath();
      ctx.arc(px, py, rPix, 0, Math.PI * 2);
      ctx.globalAlpha = 0.86;
      ctx.fillStyle = col;
      ctx.fill();
      ctx.globalAlpha = 1;
      if (s.k === 0 || hoveredSpot === s) {{
        ctx.lineWidth = hoveredSpot === s ? 1.8 : 0.7;
        ctx.strokeStyle = hoveredSpot === s ? "#ffffff" : TH.dot_zero_stroke;
        ctx.stroke();
      }}
    }}
    mZoomTag.textContent = mCam.sc.toFixed(1) + "\u00d7";
  }}

  function updateCrossFilter() {{
    const C = P.cube;
    const nRows = C.y.length;
    const nC = P.countries.length, nR = P.regions.length, nG = P.groups.length, nY = P.years.length, nW = P.weapons.length;

    // Cross-filter accumulators
    const kByY_s1 = new Int32Array(nY), kByY_s0 = new Int32Array(nY), kByY_k = new Float64Array(nY), kByY_w = new Float64Array(nY);
    const c_att = new Int32Array(nC), c_k = new Float64Array(nC), c_w = new Float64Array(nC);
    const r_att = new Int32Array(nR), r_k = new Float64Array(nR), r_w = new Float64Array(nR);
    const g_att = new Int32Array(nG), g_k = new Float64Array(nG), g_w = new Float64Array(nG);
    const w_att = new Int32Array(nW), w_k = new Float64Array(nW), w_w = new Float64Array(nW);

    let totAtt = 0, totK = 0, totW = 0;
    const activeYearsSet = new Set();

    for (let i = 0; i < nRows; i++) {{
      const yi = C.y[i], ci = C.c[i], ri = C.r[i], gi = C.g[i], wi = C.w[i];
      const matchY = cf.year === null || cf.year === yi;
      const matchC = cf.country === null || cf.country === ci;
      const matchR = cf.region === null || cf.region === ri;
      const matchG = cf.group === null || cf.group === gi;
      const matchW = cf.weapon === null || cf.weapon === wi;

      const s1 = C.s1[i], s0 = C.s0[i], att = s1 + s0, kk = C.k[i], ww = C.wnd[i];

      // Each dimension aggregates cleanly ignoring ONLY its own filter so user can still switch within the dimension!
      if (matchY && matchR && matchG && matchW) {{ c_att[ci] += att; c_k[ci] += kk; c_w[ci] += ww; }}
      if (matchY && matchC && matchG && matchW) {{ r_att[ri] += att; r_k[ri] += kk; r_w[ri] += ww; }}
      if (matchY && matchC && matchR && matchW && gi >= 0) {{ g_att[gi] += att; g_k[gi] += kk; g_w[gi] += ww; }}
      if (matchY && matchC && matchR && matchG) {{ w_att[wi] += att; w_k[wi] += kk; w_w[wi] += ww; }}
      if (matchC && matchR && matchG && matchW) {{ kByY_s1[yi] += s1; kByY_s0[yi] += s0; kByY_k[yi] += kk; kByY_w[yi] += ww; }}

      if (matchY && matchC && matchR && matchG && matchW) {{
        totAtt += att; totK += kk; totW += ww;
        if (att > 0) activeYearsSet.add(yi);
      }}
    }}

    // Number of active years for Killed per 100K denominator
    const nYearsEff = cf.year !== null ? 1 : Math.max(P.years.length, 1);
    let popDenom = 0;
    if (cf.country !== null) {{
      popDenom = P.countries[cf.country].pop || 0;
    }} else if (cf.region !== null) {{
      const seenC = new Set();
      for (let i = 0; i < nRows; i++) {{
        if (C.r[i] === cf.region && !seenC.has(C.c[i])) {{
          seenC.add(C.c[i]);
          popDenom += P.countries[C.c[i]].pop || 0;
        }}
      }}
    }} else {{
      popDenom = P.world_pop;
    }}
    const globalRate = popDenom > 0 ? (totK / (popDenom * nYearsEff)) * 100000 : null;

    // 1. Update Compact Regional Telemetry Strip + Active Cross-Filter Breadcrumbs
    const elYears = document.getElementById("kYears");
    if (elYears) elYears.textContent = cf.year !== null ? "1" : String(P.years.length);
    const elAtt = document.getElementById("kAtt");
    if (elAtt) elAtt.textContent = fmtK(totAtt);
    const elWnd = document.getElementById("kWnd");
    if (elWnd) elWnd.textContent = fmtK(totW);
    const elKill = document.getElementById("kKill");
    if (elKill) elKill.textContent = fmtK(totK);
    const elRate = document.getElementById("kRate");
    if (elRate) elRate.textContent = globalRate !== null ? globalRate.toFixed(2) : "\u2013";

    const chips = [];
    if (cf.region !== null) chips.push(["region", P.regions[cf.region]]);
    if (cf.country !== null) chips.push(["country", P.countries[cf.country].iso3]);
    if (cf.group !== null) chips.push(["group", P.groups[cf.group].short]);
    if (cf.year !== null) chips.push(["year", String(P.years[cf.year])]);
    if (cf.weapon !== null) chips.push(["weapon", P.weapons[cf.weapon].short]);
    if (chips.length) {{
      cfPills.innerHTML = "";
      chips.forEach(([k, val]) => {{
        const b = document.createElement("span");
        b.className = "cf-chip";
        b.innerHTML = `${{esc(val)}} &times;`;
        b.addEventListener("click", () => {{
          cf[k] = null;
          if (k === "country" || k === "region") animateMapTo(0, 0, 1.0);
          updateCrossFilter();
        }});
        cfPills.appendChild(b);
      }});
      btnReset.classList.add("show");
    }} else {{
      const y0 = P.years[0], y1 = P.years[P.years.length - 1];
      const yLbl = y0 === y1 ? String(y0) : `${{y0}}\u2013${{y1}}`;
      cfPills.innerHTML = `<span class="hdr-sub">${{yLbl}} &middot; Click to cross-filter</span>`;
      btnReset.classList.remove("show");
    }}

    // 2. Render Most Dangerous Countries
    const cRows = [];
    for (let ci = 0; ci < nC; ci++) {{
      if (c_att[ci] <= 0 && cf.country !== ci) continue;
      const meta = P.countries[ci];
      const rate = meta.pop ? (c_k[ci] / (meta.pop * nYearsEff)) * 100000 : null;
      if (ctryMetric === "rate" && rate === null) continue;
      cRows.push({{ ci, name: meta.name, iso3: meta.iso3, pop: meta.pop, att: c_att[ci], k: c_k[ci], w: c_w[ci], rate: rate || 0, val: ctryMetric === "rate" ? (rate || 0) : c_k[ci] }});
    }}
    cRows.sort((a, b) => b.val - a.val || b.k - a.k);
    const cMax = cRows.length ? Math.max(cRows[0].val, 0.001) : 1;
    ctrySub.textContent = ctryMetric === "rate" ? "N killed / 100K" : "Total killed";
    ctryTotalVal.textContent = ctryMetric === "rate" ? (globalRate !== null ? globalRate.toFixed(2) : "\u2013") : fmtK(totK);
    ctryList.innerHTML = "";
    cRows.forEach(r => {{
      const t = Math.pow(r.val / cMax, 0.45);
      const col = heatColor(0.15 + 0.85 * t);
      const row = document.createElement("div");
      const cls = cf.country === r.ci ? " sel" : (cf.country !== null ? " dim" : "");
      row.className = "ctry-row" + cls;
      row.innerHTML = `<span class="ctry-iso">${{esc(r.iso3)}}</span><span class="ctry-val" style="color:${{col}}">${{ctryMetric === "rate" ? r.rate.toFixed(2) : fmtK(r.k)}}</span>`;
      row.addEventListener("mousemove", (ev) => showTip(`<div class="tip-t">${{esc(r.name)}} (${{r.iso3}})</div><div class="tip-g"><span class="tip-k">Killed/100K:</span><span class="tip-v">${{r.pop ? r.rate.toFixed(2) : "n/a"}}</span><span class="tip-k">Killed:</span><span class="tip-v">${{fmtInt(r.k)}}</span><span class="tip-k">Wounded:</span><span class="tip-v">${{fmtInt(r.w)}}</span><span class="tip-k">Attacks:</span><span class="tip-v">${{fmtInt(r.att)}}</span></div>`, ev.clientX, ev.clientY));
      row.addEventListener("mouseleave", hideTip);
      row.addEventListener("click", () => {{
        cf.country = cf.country === r.ci ? null : r.ci;
        if (cf.country !== null) autoZoomBbox(cBboxMap.get(r.name));
        else autoZoomBbox(cf.region !== null ? focusRegionBox(cf.region) : null);
        updateCrossFilter();
      }});
      ctryList.appendChild(row);
    }});
    fitCtryRows();

    // 3. Render 12 World Region Mini-Silhouettes
    const rMax = Math.max(...Array.from(r_k), 1);
    regGrid.innerHTML = "";
    for (let ri = 0; ri < Math.min(12, nR); ri++) {{
      const rName = P.regions[ri];
      const sil = SIL[rName] || {{ d: "", short: rName }};
      const valK = r_k[ri];
      const t = valK > 0 ? Math.pow(valK / rMax, 0.42) : 0;
      const fillCol = valK > 0 ? heatColor(0.08 + 0.92 * t) : TH.land;
      const card = document.createElement("div");
      const cls = cf.region === ri ? " sel" : (cf.region !== null || r_att[ri] === 0 ? " dim" : "");
      card.className = "reg-card" + cls;
      card.innerHTML = `<div class="reg-name">${{esc(sil.short)}}</div><svg class="reg-svg" viewBox="0 0 110 48"><path d="${{sil.d}}" fill="${{fillCol}}" stroke="${{TH.land_stroke}}" stroke-width="0.6"/></svg>`;
      card.addEventListener("mousemove", (ev) => showTip(`<div class="tip-t">${{esc(rName)}}</div><div class="tip-g"><span class="tip-k">Terror Attacks:</span><span class="tip-v">${{fmtInt(r_att[ri])}}</span><span class="tip-k">Killed:</span><span class="tip-v">${{fmtInt(valK)}}</span><span class="tip-k">Wounded:</span><span class="tip-v">${{fmtInt(r_w[ri])}}</span></div>`, ev.clientX, ev.clientY));
      card.addEventListener("mouseleave", hideTip);
      card.addEventListener("click", () => {{
        cf.region = cf.region === ri ? null : ri;
        if (cf.region !== null) autoZoomBbox(focusRegionBox(ri));
        else autoZoomBbox(cf.country !== null ? cBboxMap.get(P.countries[cf.country].name) : null);
        updateCrossFilter();
      }});
      regGrid.appendChild(card);
    }}

    // 4. Render Bottom-Left: Top 8 Perpetrators (Right-Aligned Bars)
    const gRows = [];
    for (let gi = 0; gi < nG; gi++) {{
      if (g_att[gi] > 0 || cf.group === gi) gRows.push({{ gi, meta: P.groups[gi], k: g_k[gi], w: g_w[gi], att: g_att[gi] }});
    }}
    gRows.sort((a, b) => b.k - a.k || b.att - a.att);
    const topG = gRows.slice(0, 8);
    const gMax = topG.length ? Math.max(topG[0].k, 1) : 1;
    perpList.innerHTML = "";
    topG.forEach(row => {{
      const pct = Math.max(6, (row.k / gMax) * 100);
      const t = Math.pow(row.k / gMax, 0.55);
      const bg = heatColor(0.10 + 0.90 * t);
      const ink = contrastInk(0.10 + 0.90 * t);
      const elR = document.createElement("div");
      const cls = cf.group === row.gi ? " sel" : (cf.group !== null ? " dim" : "");
      elR.className = "perp-row" + cls;
      elR.innerHTML = `<div class="perp-lbl">${{esc(row.meta.short)}}</div><div class="perp-track">${{pct < 38 ? `<span class="perp-val" style="color:${{TH.text2}}">${{fmtInt(row.k)}}</span>` : ""}}<div class="perp-bar" style="width:${{pct.toFixed(1)}}%;background:${{bg}}">${{pct >= 38 ? `<span class="perp-val" style="color:${{ink}}">${{fmtInt(row.k)}}</span>` : ""}}</div></div>`;
      elR.addEventListener("mousemove", (ev) => showTip(`<div class="tip-t">${{esc(row.meta.name)}}</div><div class="tip-g"><span class="tip-k">Killed:</span><span class="tip-v">${{fmtInt(row.k)}}</span><span class="tip-k">Wounded:</span><span class="tip-v">${{fmtInt(row.w)}}</span><span class="tip-k">Attacks:</span><span class="tip-v">${{fmtInt(row.att)}}</span></div>`, ev.clientX, ev.clientY));
      elR.addEventListener("mouseleave", hideTip);
      elR.addEventListener("click", () => {{
        cf.group = cf.group === row.gi ? null : row.gi;
        updateCrossFilter();
      }});
      perpList.appendChild(elR);
    }});

    // 5. Render Bottom-Right: Top 7 Weapons + Circular SVG Icons
    const wRows = [];
    for (let wi = 0; wi < nW; wi++) {{
      if (w_att[wi] > 0 || cf.weapon === wi) wRows.push({{ wi, meta: P.weapons[wi], k: w_k[wi], w: w_w[wi], att: w_att[wi] }});
    }}
    wRows.sort((a, b) => b.k - a.k || b.att - a.att);
    const topW = wRows.slice(0, 7);
    const wMax = topW.length ? Math.max(topW[0].k, 1) : 1;
    wpnList.innerHTML = "";
    topW.forEach(row => {{
      const pct = Math.max(5, (row.k / wMax) * 100);
      const t = Math.pow(row.k / wMax, 0.50);
      const isUnk = /unknown/i.test(row.meta.short);  // "Unknown" weapon is not a severity: neutral cool slate
      const bg = isUnk ? (TH.unk_bar || "#64748B") : heatColor(0.10 + 0.90 * t);
      const ink = isUnk ? "#F8FAFC" : contrastInk(0.10 + 0.90 * t);
      const elR = document.createElement("div");
      const cls = cf.weapon === row.wi ? " sel" : (cf.weapon !== null ? " dim" : "");
      elR.className = "wpn-row" + cls;
      elR.innerHTML = `<div class="wpn-lbl">${{esc(row.meta.short)}}</div><div class="wpn-track"><div class="wpn-bar" style="width:${{pct.toFixed(1)}}%;background:${{bg}}">${{pct >= 34 ? `<span class="wpn-val" style="color:${{ink}}">${{fmtInt(row.k)}}</span>` : ""}}</div>${{pct < 34 ? `<span class="wpn-val" style="color:${{TH.text2}}">${{fmtInt(row.k)}}</span>` : ""}}</div><div class="wpn-badge" style="border-color:${{bg}}">${{weaponSvg(row.meta.name, bg)}}</div>`;
      elR.addEventListener("mousemove", (ev) => showTip(`<div class="tip-t">${{esc(row.meta.name)}}</div><div class="tip-g"><span class="tip-k">Killed:</span><span class="tip-v">${{fmtInt(row.k)}}</span><span class="tip-k">Wounded:</span><span class="tip-v">${{fmtInt(row.w)}}</span><span class="tip-k">Attacks:</span><span class="tip-v">${{fmtInt(row.att)}}</span></div>`, ev.clientX, ev.clientY));
      elR.addEventListener("mouseleave", hideTip);
      elR.addEventListener("click", () => {{
        cf.weapon = cf.weapon === row.wi ? null : row.wi;
        updateCrossFilter();
      }});
      wpnList.appendChild(elR);
    }});

    // 6. Render Bottom-Center: Stacked Success Bars + Crimson Kills Line (All Years 2000-2017)
    renderTimeline(kByY_s1, kByY_s0, kByY_k, kByY_w);

    // 7. Recompute Visible Hotspots on Map
    const SC = P.sp_cells, SP = P.spots;
    const spotSumA = new Int32Array(SP.x.length), spotSumK = new Float64Array(SP.x.length), spotSumW = new Float64Array(SP.x.length);
    for (let i = 0; i < SC.s.length; i++) {{
      if ((cf.year !== null && SC.y[i] !== cf.year) ||
          (cf.weapon !== null && SC.w[i] !== cf.weapon) ||
          (cf.group !== null && SC.g[i] !== cf.group)) continue;
      const si = SC.s[i];
      if ((cf.country !== null && SP.c[si] !== cf.country) ||
          (cf.region !== null && SP.r[si] !== cf.region)) continue;
      spotSumA[si] += SC.a[i];
      spotSumK[si] += SC.k[i];
      spotSumW[si] += SC.wnd[i];
    }}
    visibleSpots = [];
    for (let si = 0; si < SP.x.length; si++) {{
      if (spotSumA[si] > 0) {{
        visibleSpots.push({{ si, x: SP.x[si], y: SP.y[si], c: SP.c[si], lbl: SP.lbl[si], a: spotSumA[si], k: spotSumK[si], w: spotSumW[si], px: 0, py: 0, pr: 2 }});
      }}
    }}
    visibleSpots.sort((a, b) => a.k - b.k || a.a - b.a);
    drawMap();
    xfSync(chips.map(c => c[1]).join(" · "));
  }}

  // Live KPI bridge: region silhouette / country row / hotspot / perpetrator / year / weapon -> exact clauses
  function xfSync(label) {{
    if (!window.AEGIS_XF) return;
    const C = [];
    if (cf.region !== null) C.push({{ dim: "region", in: [P.regions[cf.region]] }});
    if (cf.country !== null) C.push({{ dim: "country", in: [P.countries[cf.country].name] }});
    if (cf.group !== null) C.push({{ dim: "group", in: [P.groups[cf.group].name] }});
    if (cf.year !== null) C.push({{ dim: "year", in: [P.years[cf.year]] }});
    if (cf.weapon !== null) C.push({{ dim: "weapon", in: [P.weapons[cf.weapon].name] }});
    window.AEGIS_XF.sync(C, label || "");
  }}

  function renderTimeline(s1, s0, kills, wnd) {{
    const rect = timeWrap.getBoundingClientRect();
    const W = Math.max(rect.width || 460, 220), H = Math.max(rect.height || 170, 120);
    timeSvg.setAttribute("viewBox", `0 0 ${{W}} ${{H}}`);
    const nY = P.years.length;
    const padL = 40, padR = 40, padT = 8, padB = 40;
    const pw = Math.max(W - padL - padR, 40), ph = Math.max(H - padT - padB, 40);
    const totA = P.years.map((_, i) => s1[i] + s0[i]);
    const maxA = Math.max(...totA, 1);
    const maxK = Math.max(...Array.from(kills), 1);
    const maxKLine = maxK * 1.12;
    const maxABar = maxA * 1.12;

    const colW = pw / Math.max(nY, 1);
    const barW = Math.max(4, Math.min(22, colW * 0.62));
    const ns = "http://www.w3.org/2000/svg";
    timeSvg.innerHTML = "";

    function mk(tag, attrs, parent) {{
      const el = document.createElementNS(ns, tag);
      for (const [k, v] of Object.entries(attrs || {{}})) el.setAttribute(k, v);
      if (parent) parent.appendChild(el);
      return el;
    }}

    // Gradient matching crimson kill height across years
    const defs = mk("defs", {{}}, timeSvg);
    const lg = mk("linearGradient", {{ id: "killLineGrad", x1: "0%", y1: "100%", x2: "0%", y2: "0%" }}, defs);
    mk("stop", {{ offset: "0%", "stop-color": "#fed7cf" }}, lg);
    mk("stop", {{ offset: "45%", "stop-color": "#fb7185" }}, lg);
    mk("stop", {{ offset: "85%", "stop-color": "#e11d48" }}, lg);
    mk("stop", {{ offset: "100%", "stop-color": "#991b1b" }}, lg);

    // Subtle horizontal gridlines + left/right axis ticks
    [0, 0.33, 0.66, 1.0].forEach(f => {{
      const gy = padT + ph * (1 - f);
      mk("line", {{ x1: padL, y1: gy.toFixed(1), x2: W - padR, y2: gy.toFixed(1), stroke: TH.panel_border, "stroke-width": "0.8" }}, timeSvg);
      const tL = mk("text", {{ x: padL - 5, y: (gy + 3.5).toFixed(1), "text-anchor": "end", fill: TH.text3, "font-size": "11" }}, timeSvg);
      tL.textContent = fmtK(maxABar * f);
      const tR = mk("text", {{ x: W - padR + 5, y: (gy + 3.5).toFixed(1), "text-anchor": "start", fill: TH.text3, "font-size": "11" }}, timeSvg);
      tR.textContent = fmtK(maxKLine * f);
    }});

    const pts = [];
    for (let yi = 0; yi < nY; yi++) {{
      const cx = padL + (yi + 0.5) * colW;
      const a1 = s1[yi], a0 = s0[yi], at = a1 + a0;
      const h1 = (a1 / maxABar) * ph, h0 = (a0 / maxABar) * ph;
      const y1 = padT + ph - h1, y0 = y1 - h0;
      const op = cf.year !== null && cf.year !== yi ? "0.26" : "1";

      mk("rect", {{ x: (cx - barW / 2).toFixed(1), y: y1.toFixed(1), width: barW.toFixed(1), height: Math.max(0, h1).toFixed(1), fill: TH.bar_yes, opacity: op, rx: "1" }}, timeSvg);
      if (a0 > 0) {{
        mk("rect", {{ x: (cx - barW / 2).toFixed(1), y: y0.toFixed(1), width: barW.toFixed(1), height: Math.max(0, h0).toFixed(1), fill: TH.bar_no, opacity: op, rx: "1" }}, timeSvg);
      }}
      const ky = padT + ph - (kills[yi] / maxKLine) * ph;
      pts.push([cx, ky]);

      // Rotated vertical year labels ensuring 2000..2017 are 100% explicit and unclipped
      const yrLbl = mk("text", {{
        x: cx.toFixed(1), y: (padT + ph + 7).toFixed(1),
        fill: cf.year === yi ? "#e11d48" : TH.text3,
        "font-size": "11", "font-weight": cf.year === yi ? "800" : "600",
        "text-anchor": "end", transform: `rotate(-90 ${{cx.toFixed(1)}} ${{(padT + ph + 7).toFixed(1)}})`,
      }}, timeSvg);
      yrLbl.textContent = String(P.years[yi]);
    }}

    // Thick Crimson Kills Polyline + Interactive Year Hit Columns
    if (pts.length > 1) {{
      const dLine = pts.map(([x, y], idx) => (idx === 0 ? "M" : "L") + `${{x.toFixed(1)}},${{y.toFixed(1)}}`).join("");
      mk("path", {{ d: dLine, fill: "none", stroke: "rgba(225,29,72,0.28)", "stroke-width": "7", "stroke-linecap": "round", "stroke-linejoin": "round" }}, timeSvg);
      mk("path", {{ d: dLine, fill: "none", stroke: "url(#killLineGrad)", "stroke-width": "3.8", "stroke-linecap": "round", "stroke-linejoin": "round" }}, timeSvg);
    }}
    pts.forEach(([cx, ky], yi) => {{
      mk("circle", {{ cx: cx.toFixed(1), cy: ky.toFixed(1), r: cf.year === yi ? "4.8" : "2.6", fill: "#e11d48", stroke: TH.panel, "stroke-width": "1.2" }}, timeSvg);
      const hit = mk("rect", {{ x: (padL + yi * colW).toFixed(1), y: padT, width: colW.toFixed(1), height: ph + padB, fill: "transparent", style: "cursor:pointer" }}, timeSvg);
      hit.addEventListener("mousemove", (ev) => showTip(`<div class="tip-t">${{P.years[yi]}}</div><div class="tip-g"><span class="tip-k">Terror Attacks:</span><span class="tip-v">${{fmtInt(s1[yi] + s0[yi])}}</span><span class="tip-k">Success Rate:</span><span class="tip-v">${{(s1[yi]+s0[yi]) ? (100*s1[yi]/(s1[yi]+s0[yi])).toFixed(1)+"%" : "n/a"}}</span><span class="tip-k">Killed:</span><span class="tip-v">${{fmtInt(kills[yi])}}</span><span class="tip-k">Wounded:</span><span class="tip-v">${{fmtInt(wnd[yi])}}</span></div>`, ev.clientX, ev.clientY));
      hit.addEventListener("mouseleave", hideTip);
      hit.addEventListener("click", () => {{
        cf.year = cf.year === yi ? null : yi;
        updateCrossFilter();
      }});
    }});
  }}

  // Map Events: Wheel Zoom, Pointer Drag Pan, Click Hotspot Bubble, Autocomplete Jump
  canvas.addEventListener("wheel", (ev) => {{
    ev.preventDefault();
    ev.stopPropagation();
    const r = canvas.getBoundingClientRect();
    const fit = Math.min(r.width / 1000, r.height / 520) || 1;
    const ox = (r.width - 1000 * fit) / 2, oy = (r.height - 520 * fit) / 2;
    const vx = (ev.clientX - r.left - ox) / fit, vy = (ev.clientY - r.top - oy) / fit;
    const factor = ev.deltaY < 0 ? 1.24 : 1 / 1.24;
    const nextSc = Math.max(1.0, Math.min(12.0, mCam.sc * factor));
    const wx = (vx - mCam.tx) / mCam.sc, wy = (vy - mCam.ty) / mCam.sc;
    if (mAnim) {{ cancelAnimationFrame(mAnim); mAnim = null; }}
    mCam = clampMapCam(vx - wx * nextSc, vy - wy * nextSc, nextSc, r.width, r.height);
    drawMap();
  }}, {{ passive: false }});

  let mDrag = null;
  canvas.addEventListener("pointerdown", (ev) => {{
    if (ev.button !== 0) return;
    didDrag = false;
    mDrag = {{ cx: ev.clientX, cy: ev.clientY, tx: mCam.tx, ty: mCam.ty }};
  }});
  window.addEventListener("pointermove", (ev) => {{
    if (!mDrag) return;
    const dx = ev.clientX - mDrag.cx, dy = ev.clientY - mDrag.cy;
    if (!didDrag && Math.hypot(dx, dy) < 4) return;
    didDrag = true;
    canvas.classList.add("dragging");
    const r = canvas.getBoundingClientRect();
    const fit = Math.min(r.width / 1000, r.height / 520) || 1;
    if (mAnim) {{ cancelAnimationFrame(mAnim); mAnim = null; }}
    mCam = clampMapCam(mDrag.tx + dx / fit, mDrag.ty + dy / fit, mCam.sc, r.width, r.height);
    drawMap();
  }});
  window.addEventListener("pointerup", () => {{
    if (mDrag) {{
      mDrag = null;
      canvas.classList.remove("dragging");
      setTimeout(() => {{ didDrag = false; }}, 30);
    }}
  }});

  canvas.addEventListener("mousemove", (ev) => {{
    if (mDrag && didDrag) return;
    const r = canvas.getBoundingClientRect();
    const mx = ev.clientX - r.left, my = ev.clientY - r.top;
    let best = null, bestD = Infinity;
    for (let i = visibleSpots.length - 1; i >= 0; i--) {{
      const s = visibleSpots[i];
      const d = Math.hypot(mx - s.px, my - s.py);
      if (d <= Math.max(s.pr + 3, 6) && d < bestD) {{ best = s; bestD = d; break; }}
    }}
    if (hoveredSpot !== best) {{ hoveredSpot = best; drawMap(); }}
    if (best) {{
      showTip(`<div class="tip-t">${{esc(best.lbl)}}</div><div class="tip-g"><span class="tip-k">Killed:</span><span class="tip-v">${{fmtInt(best.k)}}</span><span class="tip-k">Wounded:</span><span class="tip-v">${{fmtInt(best.w)}}</span><span class="tip-k">Attacks:</span><span class="tip-v">${{fmtInt(best.a)}}</span></div>`, ev.clientX, ev.clientY);
    }} else {{
      hideTip();
    }}
  }});
  canvas.addEventListener("mouseleave", () => {{ if (hoveredSpot) {{ hoveredSpot = null; drawMap(); }} hideTip(); }});
  canvas.addEventListener("click", (ev) => {{
    if (didDrag) return;
    if (hoveredSpot) {{
      const ci = hoveredSpot.c;
      cf.country = cf.country === ci ? null : ci;
      if (cf.country !== null) autoZoomBbox(cBboxMap.get(P.countries[ci].name));
      else autoZoomBbox(null);
      updateCrossFilter();
    }}
  }});

  document.getElementById("mIn").addEventListener("click", () => {{
    const r = canvas.getBoundingClientRect();
    const nx = Math.min(12, mCam.sc * 1.5);
    const wx = (500 - mCam.tx) / mCam.sc, wy = (260 - mCam.ty) / mCam.sc;
    animateMapTo(500 - wx * nx, 260 - wy * nx, nx, 240);
  }});
  document.getElementById("mOut").addEventListener("click", () => {{
    const nx = Math.max(1, mCam.sc / 1.5);
    const wx = (500 - mCam.tx) / mCam.sc, wy = (260 - mCam.ty) / mCam.sc;
    animateMapTo(500 - wx * nx, 260 - wy * nx, nx, 240);
  }});
  document.getElementById("mHome").addEventListener("click", () => {{ mapSearch.value = ""; mapDd.classList.remove("open"); animateMapTo(0, 0, 1.0, 320); }});

  mapSearch.addEventListener("input", () => {{
    const q = mapSearch.value.trim().toLowerCase();
    if (!q) {{ mapDd.classList.remove("open"); return; }}
    const matches = [];
    for (let i = 0; i < P.countries.length; i++) {{
      if (P.countries[i].name.toLowerCase().includes(q) || P.countries[i].iso3.toLowerCase().includes(q)) {{
        matches.push({{ type: "c", ci: i, label: `${{P.countries[i].name}} (${{P.countries[i].iso3}})` }});
      }}
    }}
    for (let i = visibleSpots.length - 1; i >= 0 && matches.length < 10; i--) {{
      if (visibleSpots[i].lbl.toLowerCase().includes(q)) {{
        matches.push({{ type: "s", s: visibleSpots[i], label: visibleSpots[i].lbl }});
      }}
    }}
    if (!matches.length) {{ mapDd.classList.remove("open"); return; }}
    mapDd.innerHTML = "";
    matches.slice(0, 8).forEach(m => {{
      const b = document.createElement("button");
      b.type = "button";
      b.textContent = m.label;
      b.addEventListener("click", () => {{
        mapSearch.value = m.label;
        mapDd.classList.remove("open");
        if (m.type === "c") {{
          cf.country = m.ci;
          autoZoomBbox(cBboxMap.get(P.countries[m.ci].name));
          updateCrossFilter();
        }} else {{
          const s = m.s;
          autoZoomBbox([s.x - 14, s.y - 12, s.x + 14, s.y + 12]);
        }}
      }});
      mapDd.appendChild(b);
    }});
    mapDd.classList.add("open");
  }});
  mapSearch.addEventListener("blur", () => setTimeout(() => mapDd.classList.remove("open"), 180));

  document.querySelectorAll("#ctryMet button").forEach(b => {{
    b.addEventListener("click", () => {{
      ctryMetric = b.dataset.m;
      document.querySelectorAll("#ctryMet button").forEach(x => x.classList.toggle("on", x === b));
      updateCrossFilter();
    }});
  }});

  function resetAll() {{
    cf.country = cf.region = cf.group = cf.year = cf.weapon = null;
    animateMapTo(0, 0, 1.0, 320);
    updateCrossFilter();
  }}
  btnReset.addEventListener("click", resetAll);
  const hdrInfo = document.getElementById("hdrInfo");
  if (hdrInfo) {{
    hdrInfo.addEventListener("mousemove", (ev) => showTip(
      `<div class="tip-t">Regional Command Scope</div>` +
      `<div class="tip-g">` +
      `<span class="tip-k">Data Rule:</span><span class="tip-v">Valid GTD counts only</span>` +
      `<span class="tip-k">Unknowns:</span><span class="tip-v">Never imputed as 0</span>` +
      `<span class="tip-k">Per 100K Basis:</span><span class="tip-v">Mid-period UN/WB pop</span>` +
      `<span class="tip-k">Cross-Filter:</span><span class="tip-v">Click any element</span>` +
      `</div>`, ev.clientX, ev.clientY));
    hdrInfo.addEventListener("mouseleave", hideTip);
  }}
  document.addEventListener("keydown", (ev) => {{ if (ev.key === "Escape") resetAll(); }});

  let rzRaf = null;
  if (window.ResizeObserver) {{
    new ResizeObserver(() => {{
      if (rzRaf) cancelAnimationFrame(rzRaf);
      rzRaf = requestAnimationFrame(() => {{ drawMap(); updateCrossFilter(); }});
    }}).observe(mapStage);
  }}

  updateCrossFilter();
  if (P.focus && P.focus.bbox) {{
    setTimeout(() => autoZoomBbox(P.focus.bbox, 450), 80);
  }}
}})();
</script>
</body>
</html>"""


def render_world_in_terror(ctx: Any, stretch_height: bool = True) -> None:
    """Streamlit wrapper that hydrates cached Command Center payload and mounts the iframe cockpit."""
    import crossfilter

    payload = cached_command_payload(ctx.sel)
    html_doc = crossfilter.instrument(render_world_in_terror_html(payload, mode=ctx.mode, stretch_height=stretch_height))
    st.iframe(
        html_doc,
        width="stretch",
        height="stretch" if stretch_height else "content",
        alt="WORLD IN TERROR Geospatial Command Center",
    )
