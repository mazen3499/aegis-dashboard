"""Incidents: 'TACTICAL COMMAND MATRIX' interactive Zero-Scroll cockpit.

Zero external CDNs: unites a 3-stage Curvilinear Alluvial Tactical Flow
(Attack Method -> Weapon System -> Target Sector), a 4-lens Attack x Target
precision heatmap matrix (Incidents, Fatalities, Lethality, Lift x), and a
zero-truncation Incident Records feed with inline Dossier modal and CSV export.
"""
from __future__ import annotations

import json
import re
from typing import Any

import numpy as np
import pandas as pd
import streamlit as st

import core
import skin_ffff
import theme
from components.world_in_terror_view import COUNTRY_META

ATTACK_SPEC: tuple[tuple[str, str, str, str, str, str], ...] = (
    ("Bombing/Explosion", "Bombing/Explosion", "Bombing", "#0EA5E9", "#0284C7", "bomb"),
    ("Armed Assault", "Armed Assault", "Armed Assault", "#38BDF8", "#0EA5E9", "rifle"),
    ("Hostage Taking (Kidnapping)", "Hostage Taking", "Kidnapping", "#A78BFA", "#7C3AED", "kidnap"),
    ("Assassination", "Assassination", "Assassination", "#F43F5E", "#E11D48", "target"),
    ("Facility/Infrastructure Attack", "Facility Attack", "Facility", "#2DD4BF", "#0D9488", "facility"),
    ("Unarmed Assault", "Unarmed Assault", "Unarmed", "#6366F1", "#4F46E5", "unarmed"),
    ("Hostage Taking (Barricade Incident)", "Barricade", "Barricade", "#FB7185", "#E11D48", "barricade"),
    ("Hijacking", "Hijacking", "Hijacking", "#8B5CF6", "#6D28D9", "hijack"),
    ("Unknown", "Unknown", "Unknown", "#64748B", "#64748B", "unknown"),
)

WEAPON_SPEC: tuple[tuple[str, str, str, str], ...] = (
    ("Explosives", "Explosives", "#0EA5E9", "#0284C7"),
    ("Firearms", "Firearms", "#38BDF8", "#0EA5E9"),
    ("Incendiary", "Incendiary", "#2DD4BF", "#0D9488"),
    ("Melee", "Melee", "#818CF8", "#6366F1"),
    ("Chemical", "Chemical", "#F43F5E", "#E11D48"),
    (
        "Vehicle (not to include vehicle-borne explosives, i.e., car or truck bombs)",
        "Vehicle",
        "#14B8A6",
        "#0F766E",
    ),
    ("Sabotage Equipment", "Sabotage", "#A78BFA", "#7C3AED"),
    ("__OTHER__", "Other / Unk", "#64748B", "#64748B"),
)

TARGET_SPEC: tuple[tuple[str, str, str, str, str], ...] = (
    ("Private Citizens & Property", "Civilians", "Civilians", "#F43F5E", "#E11D48"),
    ("Military", "Military", "Military", "#0EA5E9", "#0284C7"),
    ("Police", "Police", "Police", "#38BDF8", "#0EA5E9"),
    ("Government (General)", "Government", "Government", "#A78BFA", "#7C3AED"),
    ("Business", "Business", "Business", "#2DD4BF", "#0D9488"),
    ("Transportation", "Transport", "Transport", "#6366F1", "#4F46E5"),
    ("Religious Figures/Institutions", "Religious", "Religious", "#FB7185", "#E11D48"),
    ("__NGO_TEL__", "NGO / Telecom", "NGO/Tel", "#14B8A6", "#0F766E"),
    ("__OTHER__", "Other / Unk", "Other", "#64748B", "#64748B"),
)

MATRIX_TARGETS: tuple[tuple[str, str, str, int], ...] = (
    ("Private Citizens & Property", "Civilians", "Private Citizens & Property", 0),
    ("Military", "Military", "Military", 1),
    ("Police", "Police", "Police", 2),
    ("Government (General)", "Government", "Government (General)", 3),
    ("Business", "Business", "Business", 4),
    ("Transportation", "Transport", "Transportation", 5),
    ("Religious Figures/Institutions", "Religious", "Religious Figures/Institutions", 6),
    ("NGO", "NGO", "NGO", 7),
    ("Telecommunication", "Telecom", "Telecommunication", 7),
)

_TARGET_SHORT: dict[str, str] = {
    "Private Citizens & Property": "Civilians",
    "Military": "Military",
    "Police": "Police",
    "Government (General)": "Gov.",
    "Government (Diplomatic)": "Diplomatic",
    "Business": "Business",
    "Transportation": "Transport",
    "Religious Figures/Institutions": "Religious",
    "Educational Institution": "Education",
    "Utilities": "Utilities",
    "Terrorists/Non-State Militia": "Militia",
    "Journalists & Media": "Media",
    "Violent Political Party": "Pol. Party",
    "NGO": "NGO",
    "Telecommunication": "Telecom",
    "Airports & Aircraft": "Aviation",
    "Tourists": "Tourists",
    "Food or Water Supply": "Food/Water",
    "Maritime": "Maritime",
    "Abortion Related": "Abortion",
    "Unknown": "Unknown",
    "Other": "Other",
}

_COUNTRY_SHORT: dict[str, str] = {
    "United States": "USA",
    "United Kingdom": "UK",
    "Democratic Republic of the Congo": "DR Congo",
    "Central African Republic": "CAR",
    "United Arab Emirates": "UAE",
    "South Sudan": "S. Sudan",
    "West Bank and Gaza Strip": "Palestine",
    "People's Republic of the Congo": "Congo",
    "Bosnia-Herzegovina": "Bosnia",
    "Russian Federation": "Russia",
    "Dominican Republic": "Dom. Rep.",
    "Papua New Guinea": "PNG",
    "Trinidad and Tobago": "Trinidad",
    "Equatorial Guinea": "Eq. Guinea",
    "Saudi Arabia": "S. Arabia",
    "South Africa": "S. Africa",
    "North Korea": "N. Korea",
    "South Korea": "S. Korea",
    "Ivory Coast": "Cote d'Ivoire",
    "New Zealand": "N. Zealand",
}

_GROUP_SHORT: dict[str, str] = {
    "Islamic State of Iraq and the Levant (ISIL)": "ISIL / ISIS",
    "Communist Party of India - Maoist (CPI-Maoist)": "CPI-Maoist",
    "Communist Party of Nepal- Maoist (CPN-M)": "CPN-Maoist",
    "Tehrik-i-Taliban Pakistan (TTP)": "TTP",
    "New People's Army (NPA)": "NPA",
    "Kurdistan Workers' Party (PKK)": "PKK",
    "Revolutionary Armed Forces of Colombia (FARC)": "FARC",
    "Liberation Tigers of Tamil Eelam (LTTE)": "LTTE",
    "Al-Qaida in the Arabian Peninsula (AQAP)": "AQAP",
    "Al-Qaida in Iraq": "AQ in Iraq",
    "Al-Qaida in the Islamic Maghreb (AQIM)": "AQIM",
    "Lord's Resistance Army (LRA)": "LRA",
    "Houthi extremists (Ansar Allah)": "Houthis",
    "Donetsk People's Republic": "Donetsk PR",
    "Luhansk People's Republic": "Luhansk PR",
    "Sinai Province of the Islamic State": "IS-Sinai",
    "Khorasan Chapter of the Islamic State": "ISIS-K",
    "Tripoli Province of the Islamic State": "IS-Tripoli",
    "Barqa Province of the Islamic State": "IS-Barqa",
    "Al-Nusrah Front": "Al-Nusrah",
    "National Liberation Army of Colombia (ELN)": "ELN",
    "Abu Sayyaf Group (ASG)": "Abu Sayyaf",
    "Bangsamoro Islamic Freedom Movement (BIFM)": "BIFM",
    "Moro Islamic Liberation Front (MILF)": "MILF",
    "Baloch Republican Army (BRA)": "BRA",
    "United Liberation Front of Assam (ULFA)": "ULFA",
    "Hamas (Islamic Resistance Movement)": "Hamas",
    "Shining Path (SL)": "Shining Path",
    "Sudan People's Liberation Movement in Opposition (SPLM-IO)": "SPLM-IO",
    "National Union for the Total Independence of Angola (UNITA)": "UNITA",
    "Riyadus-Salikhin Reconnaissance and Sabotage Battalion of Chechen Martyrs": "Riyadus-Salikhin",
    "Palestinian Extremists": "Pal. Extremists",
    "Algerian Islamic Extremists": "Alg. Extremists",
    "Fulani extremists": "Fulani Extr.",
    "Muslim extremists": "Muslim Extr.",
    "Chechen Rebels": "Chechen Rebels",
    "Unknown": "Unknown",
}

_CITY_SUFFIX_RE = re.compile(
    r"\s+(district|city|municipality|governorate|province|area|region|subdistrict|township)$",
    re.IGNORECASE,
)
_PAREN_ACRO_RE = re.compile(r"\(([A-Za-z0-9\-/]{2,11})\)")

_THEMES: dict[str, dict[str, str]] = {
    "dark": {
        "bg": "#050C18",
        "card": "rgba(10, 22, 42, 0.92)",
        "cockpit": "rgba(10, 22, 42, 0.86)",
        "raised": "#0F213D",
        "raised2": "#162D50",
        "line": "rgba(56, 189, 248, 0.20)",
        "line2": "rgba(56, 189, 248, 0.36)",
        "text": "#F8FAFC",
        "text2": "#CBD5E1",
        "text3": "#94A3B8",
        "red": "#F43F5E",
        "red_tint": "rgba(244, 63, 94, 0.16)",
        "amber": "#2DD4BF",
        "teal": "#2DD4BF",
        "tip_bg": "#0B1A30",
        "tip_border": "#38BDF8",
        "tip_shadow": "0 16px 38px rgba(2, 8, 20, 0.70)",
        "modal_bg": "rgba(5, 12, 24, 0.82)",
        "card_shadow": "0 8px 26px rgba(2, 8, 20, 0.42), inset 0 1px 0 rgba(87, 166, 203, 0.14)",
    },
    "light": {
        "bg": "#F4F5FB",
        "card": "#FFFFFF",
        "cockpit": "#FFFFFF",
        "raised": "#F1F5FA",
        "raised2": "#E2E8F0",
        "line": "rgba(15, 23, 42, 0.13)",
        "line2": "rgba(15, 23, 42, 0.24)",
        "text": "#0F172A",
        "text2": "#334155",
        "text3": "#64748B",
        "red": "#E11D48",
        "red_tint": "#FFE4E6",
        "amber": "#0D9488",
        "teal": "#0D9488",
        "tip_bg": "#0B1A30",
        "tip_border": "#38BDF8",
        "tip_shadow": "0 14px 34px rgba(15, 23, 42, 0.22)",
        "modal_bg": "rgba(15, 23, 42, 0.40)",
        "card_shadow": "0 2px 12px rgba(15, 23, 42, 0.06)",
    },
}
# Dark mode is re-skinned from the single MATTE token source (theme.py): zero neon, matte obsidian.
_THEMES["dark"] = theme.matte_overlay(_THEMES["dark"])

# LUXE material layer for the Incidents cockpit (dark): smoked-glass zones, brushed-metal rims,
# recessed capsule controls, obsidian-steel table header. Crisp 1px metal only, never a coloured glow.
# ffff.jpeg skin for the Incidents cockpit (dark): same glass/rim chrome, condensed type and glows as the Overview.
_TC_FFFF = """
.zone{border-radius:14px !important;background:""" + skin_ffff.GLASS + """ padding-box, """ + skin_ffff.RIM + """ border-box !important;
  box-shadow:0 14px 30px rgba(0,0,0,0.55), inset 0 1px 0 rgba(255,255,255,0.10), inset 0 0 46px rgba(60,110,180,0.08) !important}
.zone:hover{background:""" + skin_ffff.GLASS + """ padding-box, """ + skin_ffff.RIM_HI +""" border-box !important}
.zone::before{left:4% !important;right:auto !important;width:38% !important;background:linear-gradient(90deg, rgba(255,255,255,0), rgba(255,255,255,0.70), rgba(255,255,255,0)) !important}
.zone::after{left:auto !important;top:auto !important;right:-1px !important;bottom:-1px !important;width:140px !important;height:70px !important;border-radius:0 0 14px 0 !important;
  background:radial-gradient(ellipse 70% 60% at 100% 100%, rgba(140,219,255,0.24) 0%, rgba(140,219,255,0) 70%) !important}
.zhdr{background:none !important;border-bottom:0 !important;padding:11px 18px 7px !important}
.ztitle{font-size:20px !important;font-weight:500 !important;letter-spacing:0 !important;gap:10px !important}
.ztitle .mi{width:22px !important;height:22px !important}
.zsub{font-size:12.5px !important;color:#AEBBCD !important}
.col-heads{flex-basis:28px !important;background:linear-gradient(90deg, rgba(100,189,230,0.10), rgba(100,189,230,0.02) 50%, rgba(100,189,230,0.10)) !important;
  border-bottom:1px solid rgba(100,189,230,0.22) !important;padding:0 16px !important}
.ch{font-size:14px !important;font-weight:400 !important;letter-spacing:.06em !important;color:#6BC3EC !important}
.ch .num{font-size:14px !important;color:#7CC4FF !important;font-weight:600 !important}
#alluvialSvg text{font-family:inherit}
#alluvialSvg text[font-weight="750"], #alluvialSvg text[font-weight="800"]{font-size:12.5px;font-weight:500}
#alluvialSvg text[font-weight="600"]{font-size:11.5px;font-weight:300}
.node-card{filter:drop-shadow(0 0 6px rgba(80,150,240,0.10))}
.sankey-foot,.mat-foot{flex-basis:28px !important;font-size:12.5px !important;background:rgba(4,9,19,0.55) !important;color:#AEBBCD !important}
.mat-insight b{color:#6BC3EC !important}
#matrixSvg .mat-cell rect:first-of-type{transition:filter .15s}
#matrixSvg .mat-cell:hover rect:first-of-type{filter:drop-shadow(0 0 8px rgba(80,170,255,0.75))}
#matrixSvg text{font-family:inherit;font-weight:400}
#matrixSvg text.mat-col-hdr{font-size:12.5px;font-weight:300}
#matrixSvg text.mat-row-hdr{font-size:13px;font-weight:300}
#matrixSvg .mat-cell text{font-size:13px;font-weight:500}
.seg{padding:3px !important}
.seg button{font-size:14px !important;padding:4px 13px !important}
.rec-sel,.mini-btn{height:30px !important;min-width:30px !important;border-radius:10px !important;font-size:13px !important}
.pg-txt{font-size:13px !important}
#btnCsv{background:""" + skin_ffff.SEG_ON + """ !important;color:#FFFFFF !important;font-weight:600 !important;
  border:1px solid rgba(125,211,252,0.50) !important;box-shadow:0 0 12px rgba(56,189,248,0.40), inset 0 1px 0 rgba(255,255,255,0.35) !important}
#btnCsv *{color:#FFFFFF !important;fill:#FFFFFF}
table.rec{font-size:12.5px !important}
table.rec thead th{background:linear-gradient(180deg, #0E1F38, #0A1729) !important;color:#6BC3EC !important;font-size:12px !important;font-weight:400 !important;
  letter-spacing:.08em !important;border-bottom:1px solid rgba(100,189,230,0.35) !important;padding:5px 6px 4px !important}
table.rec tbody td{padding:2px 6px !important;font-size:12.5px !important;font-weight:300;line-height:1.2 !important}
table.rec tbody td.dt{font-size:12px !important;color:#AEBBCD !important}
table.rec tbody td.loc{color:#FFFFFF !important;font-weight:400 !important}
table.rec tbody td.tac,table.rec tbody td.grp,.tac-t,.tac-arr{font-size:12.5px !important}
.tac-a{font-size:12px !important;font-weight:500 !important;border-radius:6px !important;padding:1px 6px !important;
  background:linear-gradient(180deg, rgba(56,120,200,0.38), rgba(30,70,130,0.30)) !important;border:1px solid rgba(124,196,255,0.35) !important;color:#E6F1FF !important}
table.rec tbody td.kill{color:#F43F5E !important;font-weight:600 !important}
table.rec tbody td.inj{color:#2DD4BF !important;font-weight:500 !important}
table.rec tbody tr:hover{background:linear-gradient(90deg, rgba(100,189,230,0.16), rgba(100,189,230,0.02)) !important}
@media (max-width: 1100px){ .sf-x{display:none} #recCountSub{display:none} }
@media (max-width: 1500px){
  table.rec, table.rec tbody td, table.rec tbody td.tac, table.rec tbody td.grp, .tac-t, .tac-arr{font-size:11px !important}
  table.rec tbody td.dt, .tac-a, table.rec thead th{font-size:10.5px !important}
  table.rec tbody td{padding:3px 4px !important} .tac-a{padding:1px 4px !important}
  .ztitle{font-size:17px !important} .ch, .ch .num{font-size:12px !important} .seg button{font-size:12.5px !important;padding:3px 9px !important}
}
"""

_TC_LUXE = f"""
.zone{{background:{theme.L["glass"]} padding-box, {theme.L["rim_soft"]} border-box !important;border:1px solid transparent !important;
  border-radius:12px !important;box-shadow:0 10px 26px rgba(0,0,0,0.50), inset 0 1px 0 rgba(255,255,255,0.07) !important}}
.zone::before{{content:"";position:absolute;top:0;left:16px;right:16px;height:1px;pointer-events:none;z-index:3;
  background:linear-gradient(90deg, rgba(255,255,255,0), rgba(255,255,255,0.20), rgba(255,255,255,0))}}
.zone::after{{content:"";position:absolute;left:0;top:0;width:110px;height:70px;border-top-left-radius:12px;pointer-events:none;z-index:3;
  background:linear-gradient(135deg, rgba(115,193,229,0.13) 0%, rgba(115,193,229,0) 58%)}}
.zone:hover{{background:{theme.L["glass"]} padding-box, {theme.L["rim_gold"]} border-box !important}}
.zhdr{{background:linear-gradient(180deg, rgba(255,255,255,0.03), rgba(255,255,255,0)) !important;border-bottom:1px solid rgba(148,163,184,0.10) !important;padding:7px 13px 6px !important}}
.ztitle{{font-size:15px !important;font-weight:750 !important;letter-spacing:.005em !important;gap:8px !important;color:#F8FAFC !important}}
.ztitle::before{{display:none !important}}
.zsub{{color:{theme.L["sub"]} !important}}
.col-heads{{background:linear-gradient(180deg, rgba(81,164,203,0.07), rgba(81,164,203,0)) !important;border-bottom:1px solid rgba(148,163,184,0.10) !important}}
.ch{{color:#58AFD7 !important;letter-spacing:.12em !important;font-size:10.5px !important}}
.ch .num{{color:#7DD3FC !important;font-weight:800}}
.sankey-foot,.mat-foot{{background:rgba(6,13,26,0.55) !important;border-top:1px solid rgba(148,163,184,0.10) !important;color:{theme.L["sub"]} !important}}
.sankey-foot b{{color:#D5DEEA !important}}
.ramp-bar{{width:88px !important;height:7px !important;border-radius:4px !important;box-shadow:inset 0 0 0 1px rgba(255,255,255,0.08)}}
.mat-insight b{{color:#73C1E5 !important}}
.rec-sel,.mini-btn{{background:{theme.L["recess"]} !important;border:1px solid rgba(148,163,184,0.22) !important;border-radius:8px !important;
  height:25px !important;box-shadow:{theme.L["recess_shadow"]} !important;color:#D5DEEA !important}}
.mini-btn:hover:not(:disabled),.rec-sel:hover{{border-color:rgba(81,164,203,0.55) !important;color:#A2D9F3 !important}}
#btnCsv{{background:linear-gradient(180deg, rgba(81,164,203,0.24), rgba(81,164,203,0.08)) !important;border-color:rgba(88,175,215,0.62) !important;
  color:#73C1E5 !important;padding:0 9px !important;box-shadow:inset 0 1px 0 rgba(255,255,255,0.10) !important}}
.pg-txt{{color:#B4C2D6 !important}}
.rec-tbl-wrap{{padding-bottom:10px}}
table.rec thead th{{background:#0C1C34 !important;color:#9FB0C6 !important;letter-spacing:.09em !important;font-size:10.5px !important;
  border-bottom:1px solid rgba(81,164,203,0.30) !important;padding:6px 5px 5px !important}}
table.rec tbody tr{{border-bottom:1px solid rgba(148,163,184,0.10) !important}}
table.rec tbody tr:hover{{background:linear-gradient(90deg, rgba(71,108,155,0.22), rgba(71,108,155,0.05)) !important}}
table.rec tbody td{{padding:5px 5px !important}}
table.rec tbody td.kill{{color:#F43F5E !important}}
table.rec tbody td.inj{{color:#63B6DC !important}}
.tac-a{{background:rgba(56,85,122,0.30) !important;border:1px solid rgba(110,146,192,0.26)}}
.tooltip{{background:linear-gradient(160deg, rgba(16,32,56,0.98), rgba(7,15,29,0.99)) padding-box, {theme.L["rim_soft"]} border-box !important;border:1px solid transparent !important}}
.dossier{{background:linear-gradient(160deg, rgba(16,32,56,0.99), rgba(7,15,29,1)) padding-box, {theme.L["rim_gold"]} border-box !important;border:1px solid transparent !important;border-radius:12px !important}}
.dos-hdr{{background:linear-gradient(180deg, rgba(255,255,255,0.04), rgba(255,255,255,0)) !important}}
.empty-state{{background:{theme.L["glass"]} padding-box, {theme.L["rim_soft"]} border-box !important;border:1px solid transparent !important;border-radius:12px !important}}
"""


def _whole_word_trim(text: str, max_len: int) -> str:
    """Trim only on clean word/separator boundaries — never cut mid-word."""
    s = " ".join(text.split()).strip()
    if len(s) <= max_len:
        return s
    words = s.split(" ")
    if len(words[0]) <= max_len:
        acc = words[0]
        for w in words[1:]:
            if len(acc) + 1 + len(w) <= max_len:
                acc = f"{acc} {w}"
            else:
                break
        return acc.rstrip(",-/(")
    for sep in ("-", "/", " "):
        if sep in s:
            head = s.split(sep, 1)[0]
            if 2 <= len(head) <= max_len:
                return head
    return s[:max_len]


def format_group_name(gname: str, max_len: int = 15) -> str:
    """Canonical executive perpetrator display name (zero mid-word truncation)."""
    raw = str(gname).strip() if gname is not None else "Unknown"
    if not raw or raw.lower() == "unknown":
        return "Unknown"
    if raw in _GROUP_SHORT:
        return _GROUP_SHORT[raw]
    if len(raw) <= max_len:
        return raw
    m = _PAREN_ACRO_RE.search(raw)
    if m and len(m.group(1)) <= max_len:
        return m.group(1)
    # Strip trailing parenthetical phrase before whole-word trim
    base = re.sub(r"\s*\([^)]*\)\s*", " ", raw).strip()
    if len(base) <= max_len:
        return base
    return _whole_word_trim(base, max_len)


def format_location_name(city: str, country: str, max_len: int = 19) -> str:
    """Canonical clean location string (e.g. 'New York, USA', 'Iraq (Unspecified)')."""
    c_raw = str(country).strip() if country is not None else "Unknown"
    c_disp = _COUNTRY_SHORT.get(c_raw, c_raw)
    iso3 = COUNTRY_META.get(c_raw, (c_disp[:3].upper(), 0.0, 0.0))[0]

    city_raw = str(city).strip() if city is not None else ""
    if not city_raw or city_raw.lower() in ("unknown", "nan", "none"):
        full = f"{c_disp} (Unspecified)"
        if len(full) <= max_len:
            return full
        short_u = f"{c_disp} (Unsp.)"
        if len(short_u) <= max_len:
            return short_u
        return f"{iso3} (Unspecified)"

    # Strip trailing administrative words ('Dhading district' -> 'Dhading', 'New York City' -> 'New York')
    clean_city = _CITY_SUFFIX_RE.sub("", city_raw).strip() or city_raw
    # Remove trailing parenthetical alias on city if overly long
    if len(clean_city) + 2 + len(c_disp) > max_len and "(" in clean_city:
        clean_city = re.sub(r"\s*\([^)]*\)", "", clean_city).strip() or clean_city

    cand = f"{clean_city}, {c_disp}"
    if len(cand) <= max_len:
        return cand

    cand_iso = f"{clean_city}, {iso3}"
    if len(cand_iso) <= max_len:
        return cand_iso

    city_budget = max(6, max_len - len(iso3) - 2)
    return f"{_whole_word_trim(clean_city, city_budget)}, {iso3}"


def format_tactic_target(attack_raw: str, target_raw: str) -> tuple[str, str]:
    """Return canonical concise (attack_short, target_short) pair."""
    a_lookup = {a[0]: a[2] for a in ATTACK_SPEC}
    a_short = a_lookup.get(attack_raw, "Unknown")
    t_short = _TARGET_SHORT.get(target_raw, _whole_word_trim(target_raw, 10))
    return a_short, t_short


def _filter_by_query(df: pd.DataFrame, query: str) -> pd.DataFrame:
    q = query.strip().lower()
    if not q or df.empty:
        return df
    hit = np.zeros(len(df), dtype=bool)
    for col in ("city", "country_txt", "gname", "provstate", "target1", "attacktype1_txt"):
        hit |= df[col].astype(str).str.lower().str.contains(q, regex=False, na=False).to_numpy()
    if q.isdigit():
        hit |= (df["eventid"].astype(str) == q).to_numpy()
    return df.loc[hit]


def _map_cat_ids(s: pd.Series, mapping: dict[str, int], default: int) -> np.ndarray:
    """Fast O(K) categorical-code lookup avoiding 111k string allocations."""
    if isinstance(s.dtype, pd.CategoricalDtype):
        lut = np.array([mapping.get(str(c), default) for c in s.cat.categories], dtype=np.int16)
        codes = s.cat.codes.to_numpy()
        return np.where(codes >= 0, lut[np.maximum(codes, 0)], default).astype(np.int8)
    return s.astype(str).map(mapping).fillna(default).astype(np.int8).to_numpy()


def _top_group_map(summary_df: pd.DataFrame, key_cols: list[str], g_cats: list[str]) -> dict[Any, str]:
    """Derive deadliest named perpetrator group per key from a pre-aggregated group summary."""
    if summary_df.empty:
        return {}
    agg = (
        summary_df.groupby([*key_cols, "g_code"], observed=True, sort=False)
        .agg(kills=("kills", "sum"), n=("n", "sum"))
        .reset_index()
    )
    agg = agg.sort_values(["kills", "n"], ascending=[False, False], kind="mergesort")
    top = agg.drop_duplicates(subset=key_cols, keep="first")
    out: dict[Any, str] = {}
    if len(key_cols) == 1:
        k0 = key_cols[0]
        for k, gc in zip(top[k0].tolist(), top["g_code"].tolist(), strict=False):
            out[k] = format_group_name(g_cats[gc], max_len=24)
    else:
        for row in top[[*key_cols, "g_code"]].itertuples(index=False):
            out[tuple(row[:-1])] = format_group_name(g_cats[row[-1]], max_len=24)
    return out


def prepare_tactical_command_payload(fdf: pd.DataFrame, query: str = "") -> dict[str, Any]:
    """Build compact, JSON-safe, vectorized payload for the Incidents Tactical Command Matrix."""
    q_clean = query.strip()
    work_in = _filter_by_query(fdf, q_clean) if q_clean else fdf
    total = int(len(work_in))

    if total == 0:
        return {
            "empty": True,
            "query": q_clean,
            "total": 0,
            "firstPlace": "",
            "attacks": [],
            "weapons": [],
            "targets": [],
            "awLinks": [],
            "wtLinks": [],
            "chains": [],
            "matrixRows": [],
            "matrixCols": [],
            "matrixCells": [],
            "records": [],
            "liftMinN": 20,
        }

    # O(K) categorical-code mapping (avoids copying full 30-col DataFrame or 111k string maps)
    a_id_map = {spec[0]: idx for idx, spec in enumerate(ATTACK_SPEC)}
    w_id_map = {spec[0]: idx for idx, spec in enumerate(WEAPON_SPEC)}
    t_id_map = {spec[0]: idx for idx, spec in enumerate(TARGET_SPEC)}
    t_id_map["NGO"] = 7
    t_id_map["Telecommunication"] = 7
    m_col_map = {spec[0]: idx for idx, spec in enumerate(MATRIX_TARGETS)}

    a_ids = _map_cat_ids(work_in["attacktype1_txt"], a_id_map, len(ATTACK_SPEC) - 1)
    w_ids = _map_cat_ids(work_in["weaptype1_txt"], w_id_map, len(WEAPON_SPEC) - 1)
    t_ids = _map_cat_ids(work_in["targtype1_txt"], t_id_map, len(TARGET_SPEC) - 1)
    m_cids = _map_cat_ids(work_in["targtype1_txt"], m_col_map, -1)

    # Fast integer unknown-target check via categories
    tgt_s = work_in["targtype1_txt"]
    if isinstance(tgt_s.dtype, pd.CategoricalDtype):
        unk_t_lut = np.array([str(c).strip().lower() == "unknown" for c in tgt_s.cat.categories], dtype=bool)
        t_codes = tgt_s.cat.codes.to_numpy()
        tgt_unk = np.where(t_codes >= 0, unk_t_lut[np.maximum(t_codes, 0)], True)
    else:
        tgt_unk = core.is_unknown(tgt_s).to_numpy()

    k_arr = work_in["nkill_v"].to_numpy(dtype=np.float64)
    w_arr = work_in["nwound_v"].to_numpy(dtype=np.float64)
    k_ok = np.isfinite(k_arr)
    w_ok = np.isfinite(w_arr)
    c_ok = k_ok | w_ok
    k_zero = np.where(k_ok, k_arr, 0.0)
    w_zero = np.where(w_ok, w_arr, 0.0)

    g_col = work_in["gname"]
    if isinstance(g_col.dtype, pd.CategoricalDtype):
        g_codes = g_col.cat.codes.to_numpy()
        g_cats = [str(c) for c in g_col.cat.categories]
    else:
        g_fac, g_uniques = pd.factorize(g_col.astype(str), sort=False)
        g_codes = g_fac
        g_cats = [str(c) for c in g_uniques]

    slim = pd.DataFrame({
        "a": a_ids,
        "w": w_ids,
        "t": t_ids,
        "mc": m_cids,
        "k": k_zero,
        "w_cnt": w_zero,
        "k_ok": k_ok.astype(np.int8),
        "c_ok": c_ok.astype(np.int8),
        "g_code": g_codes,
    })
    named_mask = work_in["group_named"].to_numpy() & (g_codes >= 0)
    named_df = slim.loc[named_mask, ["a", "w", "t", "mc", "k", "g_code"]]
    g_summary = (
        named_df.groupby(["a", "w", "t", "mc", "g_code"], observed=True, sort=False)
        .agg(kills=("k", "sum"), n=("k", "size"))
        .reset_index()
        if not named_df.empty
        else pd.DataFrame(columns=["a", "w", "t", "mc", "g_code", "kills", "n"])
    )
    g_summary_mat = g_summary.loc[(g_summary["a"] < 8) & (g_summary["mc"] >= 0)]

    top_a = _top_group_map(g_summary, ["a"], g_cats)
    top_w = _top_group_map(g_summary, ["w"], g_cats)
    top_t = _top_group_map(g_summary, ["t"], g_cats)
    top_aw = _top_group_map(g_summary, ["a", "w"], g_cats)
    top_wt = _top_group_map(g_summary, ["w", "t"], g_cats)
    top_mc = _top_group_map(g_summary_mat, ["a", "mc"], g_cats)

    # Single-pass 111k -> ~550 row rollup for all flow & matrix aggregations
    rollup = (
        slim.groupby(["a", "w", "t", "mc"], observed=True, sort=False)
        .agg(
            n=("k", "size"),
            kills=("k", "sum"),
            wounds=("w_cnt", "sum"),
            k_ok=("k_ok", "sum"),
            c_ok=("c_ok", "sum"),
        )
        .reset_index()
    )

    def _agg_nodes(key: str, specs: tuple, top_lookup: dict, is_attack: bool = False, is_target: bool = False) -> list[dict]:
        g = rollup.groupby(key, observed=True, sort=False).agg(
            n=("n", "sum"),
            kills=("kills", "sum"),
            wounds=("wounds", "sum"),
            k_ok=("k_ok", "sum"),
            c_ok=("c_ok", "sum"),
        )
        nodes = []
        for idx, spec in enumerate(specs):
            if idx in g.index:
                r = g.loc[idx]
                n = int(r["n"])
                kills = int(round(float(r["kills"])))
                wounds = int(round(float(r["wounds"])))
                k_den = max(int(r["k_ok"]), 1)
                c_den = max(int(r["c_ok"]), 1)
                avg_cas = round((float(r["kills"]) + float(r["wounds"])) / c_den, 2)
                leth = round(float(r["kills"]) / k_den, 2)
            else:
                n, kills, wounds, avg_cas, leth = 0, 0, 0, 0.0, 0.0

            base: dict[str, Any] = {
                "id": idx,
                "raw": spec[0],
                "label": spec[1],
                "n": n,
                "pct": round(100.0 * n / total, 2),
                "kills": kills,
                "wounds": wounds,
                "avg_cas": avg_cas,
                "lethality": leth,
                "top_group": top_lookup.get(idx, "Unattributed") if n > 0 else "—",
            }
            if is_attack:
                base.update({"short": spec[2], "cDark": spec[3], "cLight": spec[4], "icon": spec[5]})
            elif is_target:
                base.update({"short": spec[2], "cDark": spec[3], "cLight": spec[4]})
            else:
                base.update({"cDark": spec[2], "cLight": spec[3]})
            nodes.append(base)
        return nodes

    attacks = _agg_nodes("a", ATTACK_SPEC, top_a, is_attack=True)
    weapons = _agg_nodes("w", WEAPON_SPEC, top_w)
    targets = _agg_nodes("t", TARGET_SPEC, top_t, is_target=True)

    # 3-way chains (a, w, t, n, kills, wounds)
    g3 = rollup.groupby(["a", "w", "t"], observed=True, sort=False).agg(
        n=("n", "sum"), kills=("kills", "sum"), wounds=("wounds", "sum")
    )
    chains = [
        [int(a), int(w), int(t), int(r.n), int(round(r.kills)), int(round(r.wounds))]
        for (a, w, t), r in g3.iterrows()
        if int(r.n) > 0
    ]

    # Pairwise AW and WT links
    g_aw = rollup.groupby(["a", "w"], observed=True, sort=False).agg(
        n=("n", "sum"), kills=("kills", "sum"), wounds=("wounds", "sum"), c_ok=("c_ok", "sum")
    )
    aw_links = []
    for (aid, wid), r in g_aw.iterrows():
        n = int(r["n"])
        if n <= 0:
            continue
        ai, wi = int(aid), int(wid)
        k_sum, w_sum = float(r["kills"]), float(r["wounds"])
        aw_links.append({
            "s": ai,
            "t": wi,
            "n": n,
            "pct_s": round(100.0 * n / max(attacks[ai]["n"], 1), 1),
            "pct_t": round(100.0 * n / max(weapons[wi]["n"], 1), 1),
            "kills": int(round(k_sum)),
            "wounds": int(round(w_sum)),
            "avg_cas": round((k_sum + w_sum) / max(int(r["c_ok"]), 1), 2),
            "top_group": top_aw.get((ai, wi), "Unattributed"),
        })

    g_wt = rollup.groupby(["w", "t"], observed=True, sort=False).agg(
        n=("n", "sum"), kills=("kills", "sum"), wounds=("wounds", "sum"), c_ok=("c_ok", "sum")
    )
    wt_links = []
    for (wid, tid), r in g_wt.iterrows():
        n = int(r["n"])
        if n <= 0:
            continue
        wi, ti = int(wid), int(tid)
        k_sum, w_sum = float(r["kills"]), float(r["wounds"])
        wt_links.append({
            "s": wi,
            "t": ti,
            "n": n,
            "pct_s": round(100.0 * n / max(weapons[wi]["n"], 1), 1),
            "pct_t": round(100.0 * n / max(targets[ti]["n"], 1), 1),
            "kills": int(round(k_sum)),
            "wounds": int(round(w_sum)),
            "avg_cas": round((k_sum + w_sum) / max(int(r["c_ok"]), 1), 2),
            "top_group": top_wt.get((wi, ti), "Unattributed"),
        })

    # Precision 8 x 9 Attack x Target Matrix (true dynamic Lift = Observed / Expected)
    known_at_mask = (a_ids < 8) & (~tgt_unk)
    n_known = int(known_at_mask.sum())
    lift_min_n = 20 if n_known >= 2000 else max(2, min(20, int(n_known * 0.01)))

    row_counts = np.bincount(a_ids[known_at_mask], minlength=8)
    mc_known = m_cids[known_at_mask]
    col_counts = np.bincount(mc_known[mc_known >= 0], minlength=len(MATRIX_TARGETS))

    mat_rollup = rollup.loc[(rollup["a"] < 8) & (rollup["mc"] >= 0)]
    g_mat = mat_rollup.groupby(["a", "mc"], observed=True, sort=False).agg(
        n=("n", "sum"), kills=("kills", "sum"), wounds=("wounds", "sum"), k_ok=("k_ok", "sum")
    )

    matrix_rows = ATTACK_SPEC[:8]
    matrix_cells: list[list[dict[str, Any]]] = []
    for r_idx, (a_raw, _, _, _, _, _) in enumerate(matrix_rows):
        r_tot = int(row_counts[r_idx])
        row_list = []
        for c_idx, (t_raw, _, _, t_node_id) in enumerate(MATRIX_TARGETS):
            c_tot = int(col_counts[c_idx])
            if (r_idx, c_idx) in g_mat.index:
                cell = g_mat.loc[(r_idx, c_idx)]
                cnt = int(cell["n"])
                k_sum = float(cell["kills"])
                w_sum = float(cell["wounds"])
                k_den = int(cell["k_ok"])
                leth = round(k_sum / k_den, 2) if k_den > 0 else 0.0
                exp = (r_tot * c_tot / n_known) if n_known > 0 else 0.0
                lift = round(cnt / exp, 2) if (exp > 0 and cnt > 0) else 0.0
            else:
                cnt, k_sum, w_sum, leth, lift = 0, 0.0, 0.0, 0.0, 0.0

            row_list.append({
                "r": r_idx,
                "c": c_idx,
                "aId": r_idx,
                "tNodeId": t_node_id,
                "aRaw": a_raw,
                "tRaw": t_raw,
                "n": cnt,
                "kills": int(round(k_sum)),
                "wounds": int(round(w_sum)),
                "leth": leth,
                "lift": lift,
                "pct_a": round(100.0 * cnt / max(r_tot, 1), 1),
                "pct_t": round(100.0 * cnt / max(c_tot, 1), 1),
                "top_group": top_mc.get((r_idx, c_idx), "Unattributed") if cnt > 0 else "—",
            })
        matrix_cells.append(row_list)

    # Fast NumPy stratified record selection (~550-750 unique real events)
    eid_arr = work_in["eventid"].to_numpy(dtype=np.int64)
    k_sort_arr = np.where(k_ok, k_arr, -1.0)
    cas_sort_arr = k_zero + w_zero

    # Single argsort for deadliest and recent (O(N log N) in C)
    kill_order = np.lexsort((-eid_arr, -k_sort_arr))
    rec_order = np.argsort(-eid_arr, kind="mergesort")
    if total > 40:
        cas_top = np.argpartition(-cas_sort_arr, 40)[:40]
    else:
        cas_top = np.arange(total, dtype=np.int64)

    by_kill = pd.DataFrame({
        "pos": kill_order,
        "a": a_ids[kill_order],
        "w": w_ids[kill_order],
        "t": t_ids[kill_order],
        "mc": m_cids[kill_order],
    })
    by_rec = pd.DataFrame({
        "pos": rec_order,
        "a": a_ids[rec_order],
        "w": w_ids[rec_order],
        "mc": m_cids[rec_order],
    })

    picks = [
        kill_order[:60],
        cas_top,
        rec_order[:40],
        by_kill.groupby("a", observed=True, sort=False)["pos"].head(12).to_numpy(),
        by_rec.groupby("a", observed=True, sort=False)["pos"].head(5).to_numpy(),
        by_kill.groupby("w", observed=True, sort=False)["pos"].head(12).to_numpy(),
        by_rec.groupby("w", observed=True, sort=False)["pos"].head(5).to_numpy(),
        by_kill.groupby("t", observed=True, sort=False)["pos"].head(12).to_numpy(),
        by_kill.loc[(by_kill["a"] < 8) & (by_kill["mc"] >= 0)].groupby(["a", "mc"], observed=True, sort=False)["pos"].head(6).to_numpy(),
        by_rec.loc[(by_rec["a"] < 8) & (by_rec["mc"] >= 0)].groupby(["a", "mc"], observed=True, sort=False)["pos"].head(3).to_numpy(),
    ]
    sel_pos = np.unique(np.concatenate(picks))
    rec_sub = work_in.iloc[sel_pos].copy()
    rec_sub["_a_id"] = a_ids[sel_pos]
    rec_sub["_w_id"] = w_ids[sel_pos]
    rec_sub["_t_id"] = t_ids[sel_pos]
    rec_sub["_k_sort"] = np.where(k_ok[sel_pos], k_arr[sel_pos], -1.0)
    rec_sub = rec_sub.sort_values(["_k_sort", "eventid"], ascending=[False, False])

    records: list[dict[str, Any]] = []
    cols_needed = [
        "eventid", "iyear", "imonth", "iday", "city", "provstate", "country_txt", "region_txt",
        "latitude", "longitude", "attacktype1_txt", "weaptype1_txt", "weapsubtype1_txt",
        "targtype1_txt", "targsubtype1_txt", "target1", "gname", "natlty1_txt",
        "nkill_v", "nwound_v", "suicide", "success", "claimed", "_a_id", "_w_id", "_t_id",
    ]
    for row in rec_sub[cols_needed].itertuples(index=False):
        (
            eid, yr, mon, day, city, prov, country, region,
            lat, lon, a_raw, w_raw, w_sub, t_raw, t_sub, t_spec,
            gname, nat, k_raw, wnd_raw, suicide, success, claimed, aid, wid, tid,
        ) = row
        day_s = f"{int(day):02d}" if pd.notna(day) and int(day) > 0 else "--"
        mon_s = f"{int(mon):02d}" if pd.notna(mon) and int(mon) > 0 else "--"
        date_s = f"{int(yr)}-{mon_s}-{day_s}"

        c_str = str(country)
        city_str = str(city) if pd.notna(city) else "Unknown"
        prov_str = str(prov) if pd.notna(prov) and str(prov).strip().lower() != "unknown" else "—"
        place_disp = format_location_name(city_str, c_str, max_len=19)
        place_full = f"{'Unknown city' if city_str.strip().lower() in ('unknown', 'nan', '') else city_str}, {c_str}"

        a_str = str(a_raw)
        t_str = str(t_raw)
        a_sh, t_sh = format_tactic_target(a_str, t_str)

        g_full = str(gname)
        g_disp = format_group_name(g_full, max_len=15)

        k_val = None if pd.isna(k_raw) else int(k_raw)
        w_val = None if pd.isna(wnd_raw) else int(wnd_raw)
        lat_v = round(float(lat), 3) if pd.notna(lat) and np.isfinite(lat) else None
        lon_v = round(float(lon), 3) if pd.notna(lon) and np.isfinite(lon) else None

        records.append({
            "id": str(eid),
            "date": date_s,
            "place": place_disp,
            "placeFull": place_full,
            "prov": prov_str,
            "region": str(region),
            "lat": lat_v,
            "lon": lon_v,
            "aId": int(aid),
            "wId": int(wid),
            "tId": int(tid),
            "aRaw": a_str,
            "aShort": a_sh,
            "tRaw": t_str,
            "tShort": t_sh,
            "wRaw": str(w_raw).split(" (")[0],
            "wSub": str(w_sub) if pd.notna(w_sub) else "—",
            "tSub": str(t_sub) if pd.notna(t_sub) else "—",
            "tSpec": str(t_spec) if pd.notna(t_spec) else "—",
            "group": g_disp,
            "groupFull": g_full,
            "nat": str(nat) if pd.notna(nat) else "—",
            "k": k_val,
            "w": w_val,
            "cas": (k_val or 0) + (w_val or 0),
            "suicide": int(suicide == 1) if pd.notna(suicide) else 0,
            "success": int(success == 1) if pd.notna(success) else 0,
            "claimed": int(claimed == 1) if pd.notna(claimed) else -1,
        })

    return {
        "empty": False,
        "query": q_clean,
        "total": total,
        "firstPlace": records[0]["placeFull"] if records else "",
        "liftMinN": lift_min_n,
        "attacks": attacks,
        "weapons": weapons,
        "targets": targets,
        "awLinks": aw_links,
        "wtLinks": wt_links,
        "chains": chains,
        "matrixRows": [{"id": i, "raw": a[0], "short": a[2], "label": a[1]} for i, a in enumerate(matrix_rows)],
        "matrixCols": [{"id": i, "raw": c[0], "short": c[1], "full": c[2], "tNodeId": c[3]} for i, c in enumerate(MATRIX_TARGETS)],
        "matrixCells": matrix_cells,
        "records": records,
        "xf": xf_bucket_clauses(),
    }


def xf_bucket_clauses() -> dict[str, list[dict[str, Any]]]:
    """Exact dataset clause for every Sankey node id (mirrors the ``_map_cat_ids`` bucketing above)."""
    a_named = [s[0] for s in ATTACK_SPEC[:-1]]
    w_named = [s[0] for s in WEAPON_SPEC if s[0] != "__OTHER__"]
    t_named = [s[0] for s in TARGET_SPEC if not s[0].startswith("__")]
    ngo_tel = ["NGO", "Telecommunication"]
    attacks = [{"dim": "attack", "in": [raw]} for raw in a_named] + [{"dim": "attack", "not_in": a_named}]
    weapons = [{"dim": "weapon", "in": [raw]} for raw in w_named] + [{"dim": "weapon", "not_in": w_named}]
    targets = [{"dim": "target", "in": [raw]} for raw in t_named]
    targets += [{"dim": "target", "in": ngo_tel}, {"dim": "target", "not_in": t_named + ngo_tel}]
    return {"a": attacks, "w": weapons, "t": targets}


@st.cache_data(show_spinner=False, max_entries=64)
def cached_tactical_command_payload(sel: core.Selection, query: str = "") -> dict[str, Any]:
    """Cached wrapper keyed by global Selection and search query."""
    import ui

    return prepare_tactical_command_payload(ui.selected(sel), query=query)


_HTML_SHELL = r"""<!DOCTYPE html>
<html lang="en" data-theme="__THEME__">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width,initial-scale=1"/>
<style>
*,*::before,*::after{box-sizing:border-box;margin:0;padding:0}
:root{
  --font:'Instrument Sans','Segoe UI Variable','Segoe UI',system-ui,-apple-system,sans-serif;
  --mono:'JetBrains Mono','Cascadia Code','Consolas',monospace;
  --bg:__BG__;
  --card:__CARD__;
  --cockpit:__COCKPIT__;
  --raised:__RAISED__;
  --raised2:__RAISED2__;
  --line:__LINE__;
  --line2:__LINE2__;
  --text:__TEXT__;
  --text2:__TEXT2__;
  --text3:__TEXT3__;
  --red:__RED__;
  --red-tint:__RED_TINT__;
  --amber:__AMBER__;
  --teal:__TEAL__;
  --tip-bg:__TIP_BG__;
  --tip-border:__TIP_BORDER__;
  --tip-shadow:__TIP_SHADOW__;
  --modal-bg:__MODAL_BG__;
  --shadow:__CARD_SHADOW__;
  --gap:8px;
}
html,body{height:100%;width:100%;overflow:hidden;background:transparent;color:var(--text);font-family:var(--font);-webkit-font-smoothing:antialiased}

/* 2-Zone Zero-Scroll 53% / 47% Tactical Bento Cockpit */
.cockpit{
  height:100%;width:100%;
  display:grid;
  grid-template-columns:minmax(0,53fr) minmax(0,47fr);
  gap:var(--gap);
  overflow:hidden;
  position:relative;
}
.zone{
  background:var(--cockpit);
  border:1px solid var(--line);
  border-radius:10px;
  display:flex;flex-direction:column;
  min-height:0;min-width:0;
  overflow:hidden;
  box-shadow:var(--shadow);
  
  position:relative;
  transition:border-color .18s ease;
}
.zone:hover{border-color:rgba(87, 166, 203,.42)}
.right-stack{
  display:grid;
  grid-template-rows:minmax(0,53fr) minmax(0,47fr);
  gap:var(--gap);
  min-height:0;min-width:0;
  overflow:hidden;
}

/* Card Header */
.zhdr{
  flex:0 0 auto;
  display:flex;align-items:center;justify-content:space-between;gap:8px;
  padding:6px 11px 5px;
  border-bottom:1px solid var(--line);
  background:var(--card);
}
.ztitle-wrap{display:flex;align-items:baseline;gap:7px;min-width:0}
.ztitle{font-size:13.5px;font-weight:800;letter-spacing:.02em;white-space:nowrap;color:var(--text);display:inline-flex;align-items:center;gap:7px}
.ztitle::before{content:"";display:inline-block;width:3px;height:13px;border-radius:2px;background:var(--amber);flex:none}
.zsub{font-size:11px;color:var(--text3);white-space:nowrap;font-variant-numeric:tabular-nums}
.zctrls{display:flex;align-items:center;gap:5px;flex:0 0 auto}

/* Cross-Filter Chip */
.xchip{
  display:none;align-items:center;gap:5px;
  padding:2px 8px;border-radius:99px;
  background:var(--red-tint);border:1px solid rgba(239,59,79,.42);
  color:var(--red);font-size:11px;font-weight:750;
  cursor:pointer;white-space:nowrap;
}
.xchip.show{display:inline-flex}
.xchip:hover{filter:brightness(1.12)}
.qbadge{
  display:none;align-items:center;gap:4px;
  padding:2px 7px;border-radius:99px;
  background:var(--raised2);border:1px solid var(--line2);
  color:var(--text2);font-size:11px;font-weight:700;white-space:nowrap;
}
.qbadge.show{display:inline-flex}

/* Metric Toggle Segmented Pill */
.seg{display:inline-flex;background:var(--raised);border:1px solid var(--line);border-radius:7px;padding:2px;gap:2px}
.seg button{
  border:0;background:transparent;color:var(--text2);
  font-family:var(--font);font-size:11px;font-weight:650;
  padding:2px 7px;border-radius:5px;cursor:pointer;white-space:nowrap;
  transition:background .14s,color .14s;
}
.seg button:hover{color:var(--text)}
.seg button.on{background:rgba(87,166,203,0.14);color:#B7DBEB;box-shadow:inset 0 0 0 1px rgba(87,166,203,0.42)}
html[data-theme="light"] .seg button.on{background:linear-gradient(135deg,#3290BB,#21769D);color:#FFFFFF}

/* Left Hero Alluvial */
.col-heads{
  flex:0 0 23px;
  display:grid;grid-template-columns:1fr 1fr 1fr;
  padding:0 12px;align-items:center;
  border-bottom:1px dashed var(--line);
}
.ch{font-size:11px;font-weight:800;letter-spacing:.05em;text-transform:uppercase;color:var(--text3);display:flex;align-items:center;gap:5px;white-space:nowrap}
.ch.mid{justify-content:center}
.ch.rt{justify-content:flex-end}
.ch .num{color:var(--amber);font-family:var(--mono);font-size:11px}
.sankey-wrap{flex:1;min-height:0;position:relative;overflow:hidden}
#alluvialSvg{display:block;width:100%;height:100%}
.ribbon{transition:opacity .14s ease;cursor:pointer}
.node-g{cursor:pointer;transition:opacity .14s ease}
.node-card{transition:stroke-opacity .14s}
.sankey-foot{
  flex:0 0 23px;display:flex;align-items:center;justify-content:space-between;gap:8px;
  padding:0 11px;border-top:1px solid var(--line);background:var(--card);
  font-size:11px;color:var(--text3);
}
.sankey-foot b{color:var(--text2)}
.sankey-foot span{white-space:nowrap}

/* Top-Right Precision Matrix */
.mat-body{flex:1;min-height:0;display:flex;flex-direction:column;padding:2px 6px 2px;overflow:hidden}
.mat-svg-wrap{flex:1;min-height:0;position:relative;overflow:hidden}
#matrixSvg{display:block;width:100%;height:100%}
.mat-cell{cursor:pointer;transition:opacity .12s}
.mat-foot{
  flex:0 0 24px;display:flex;align-items:center;justify-content:space-between;gap:8px;
  padding:0 10px;border-top:1px solid var(--line);background:var(--card);
  font-size:11px;color:var(--text3);
}
.ramp-wrap{display:flex;align-items:center;gap:5px;flex:0 0 auto;white-space:nowrap}
.ramp-bar{width:56px;height:6px;border-radius:3px}
.mat-insight{color:var(--text2);font-weight:600;white-space:nowrap;overflow:hidden;text-align:right}
.mat-insight b{color:var(--amber)}
html[data-theme="light"] .mat-insight b{color:#057FB8}

/* Bottom-Right Zero-Truncation Incident Records Feed */
.rec-ctrl{display:flex;align-items:center;gap:4px;flex:0 0 auto}
.rec-sel{
  height:23px;border-radius:6px;border:1px solid var(--line);
  background:var(--raised);color:var(--text);font-family:var(--font);
  font-size:11px;font-weight:650;padding:0 5px;outline:none;cursor:pointer;
}
.mini-btn{
  height:23px;min-width:23px;padding:0 6px;border-radius:6px;
  border:1px solid var(--line);background:var(--raised);color:var(--text2);
  font-family:var(--font);font-size:11px;font-weight:750;cursor:pointer;
  display:inline-flex;align-items:center;justify-content:center;
}
.mini-btn:hover:not(:disabled){color:var(--text);border-color:var(--line2)}
.mini-btn:disabled{opacity:.36;cursor:default}
.pg-txt{font-size:11px;color:var(--text3);font-variant-numeric:tabular-nums;min-width:34px;text-align:center;white-space:nowrap}
.rec-tbl-wrap{flex:1;min-height:0;overflow-y:auto;overflow-x:hidden}
.rec-tbl-wrap::-webkit-scrollbar{width:5px}
.rec-tbl-wrap::-webkit-scrollbar-thumb{background:var(--line2);border-radius:3px}
table.rec{width:100%;border-collapse:collapse;table-layout:fixed;font-size:11px}
table.rec thead th{
  position:sticky;top:0;z-index:2;
  background:var(--raised);color:var(--text3);
  font-size:11px;font-weight:800;letter-spacing:.03em;text-transform:uppercase;
  text-align:left;padding:4px 4px;border-bottom:1px solid var(--line);
  white-space:nowrap;
}
table.rec thead th.num,table.rec tbody td.num{text-align:right;font-variant-numeric:tabular-nums}
table.rec tbody tr{border-bottom:1px solid var(--line);cursor:pointer;transition:background .1s}
table.rec tbody tr:hover{background:var(--raised)}
table.rec tbody td{
  padding:4px 4px;white-space:nowrap;overflow:hidden;text-overflow:clip;
  color:var(--text2);line-height:1.15;
}
table.rec tbody td.dt{font-family:var(--mono);font-size:11px;color:var(--text3);letter-spacing:-.03em}
table.rec tbody td.loc{color:var(--text);font-weight:650}
table.rec tbody td.tac{color:var(--text2);font-size:11px}
table.rec tbody td.grp{color:var(--text2);font-size:11px}
table.rec tbody td.kill{color:var(--red);font-weight:800;font-variant-numeric:tabular-nums}
table.rec tbody td.inj{color:var(--amber);font-weight:700;font-variant-numeric:tabular-nums}
.tac-a{display:inline-block;padding:1px 4px;border-radius:4px;font-size:11px;font-weight:750;background:var(--raised2);color:var(--text)}
.tac-arr{color:var(--text3);margin:0 2px;font-size:11px}
.tac-t{color:var(--text2);font-weight:600;font-size:11px}

/* Floating Tooltip */
.tooltip{
  position:fixed;z-index:80;pointer-events:none;display:none;
  min-width:215px;max-width:295px;
  background:var(--tip-bg);border:1px solid var(--tip-border);
  border-radius:10px;padding:9px 12px;box-shadow:var(--tip-shadow);
  font-variant-numeric:tabular-nums;
}
.tip-head{
  font-size:13px;font-weight:800;color:var(--text);line-height:1.25;
  margin-bottom:5px;padding-bottom:5px;border-bottom:1px solid var(--line);
  display:flex;align-items:center;gap:6px;
}
.tip-dot{width:8px;height:8px;border-radius:50%;flex:0 0 8px}
.tip-grid{display:grid;grid-template-columns:1fr auto;gap:3px 12px;font-size:12px}
.tip-k{color:var(--text3);font-weight:500}
.tip-v{color:var(--text);font-weight:750;font-variant-numeric:tabular-nums;text-align:right}
.tip-v.red{color:var(--red)}
.tip-v.amber{color:var(--amber)}
.tip-v.teal{color:var(--teal)}
.tip-hint{margin-top:5px;padding-top:4px;border-top:1px dashed var(--line);font-size:11px;color:var(--text3)}

/* Inline Incident Dossier Modal */
.dossier-bg{
  position:absolute;inset:0;z-index:60;
  background:var(--modal-bg);
  display:none;align-items:center;justify-content:center;padding:16px;
}
.dossier-bg.open{display:flex}
.dossier{
  width:min(540px,96%);background:var(--card);border:1px solid var(--line2);
  border-radius:10px;box-shadow:var(--tip-shadow);overflow:hidden;
}
.dos-hdr{display:flex;align-items:center;justify-content:space-between;padding:11px 15px;background:var(--raised);border-bottom:1px solid var(--line)}
.dos-tag{font-family:var(--mono);font-size:11px;font-weight:750;color:var(--red);letter-spacing:.05em;text-transform:uppercase}
.dos-title{font-size:14.5px;font-weight:800;margin-top:2px;color:var(--text)}
.dos-close{width:26px;height:26px;border-radius:7px;border:1px solid var(--line);background:transparent;color:var(--text2);cursor:pointer;font-size:16px;display:grid;place-items:center}
.dos-close:hover{background:var(--raised2);color:var(--text)}
.dos-body{padding:13px 15px;display:flex;flex-direction:column;gap:11px}
.dos-kpis{display:grid;grid-template-columns:repeat(3,1fr);gap:8px}
.dos-kpi{background:var(--raised);border:1px solid var(--line);border-radius:9px;padding:7px 10px}
.dos-kpi-l{font-size:11px;color:var(--text3);text-transform:uppercase;letter-spacing:.04em;font-weight:750}
.dos-kpi-v{font-size:17px;font-weight:800;margin-top:2px;font-variant-numeric:tabular-nums}
.dos-grid{display:grid;grid-template-columns:1fr 1fr;gap:7px 14px;font-size:11.5px}
.dos-item{border-bottom:1px dashed var(--line);padding-bottom:5px}
.dos-item span{display:block;font-size:11px;color:var(--text3);text-transform:uppercase;letter-spacing:.04em;font-weight:750}
.dos-item b{display:block;color:var(--text);margin-top:2px;font-weight:650;word-break:break-word}
.dos-badges{display:flex;gap:6px;flex-wrap:wrap}
.dos-badge{font-size:11px;font-weight:700;padding:3px 8px;border-radius:99px;background:var(--raised);border:1px solid var(--line2);color:var(--text2)}
.dos-badge.warn{background:var(--red-tint);border-color:rgba(239,59,79,.42);color:var(--red)}

/* Empty State */
.empty-state{
  height:100%;width:100%;display:flex;flex-direction:column;
  align-items:center;justify-content:center;gap:6px;
  background:var(--cockpit);border:1px solid var(--line);border-radius:10px;
  color:var(--text2);text-align:center;padding:24px;
}
.empty-state h3{font-size:15px;color:var(--text);font-weight:800}
.empty-state p{font-size:12px;color:var(--text3);max-width:400px}

@media (max-width:1180px){
  table.rec{font-size:11px}
  table.rec tbody td{padding:3.5px 3.5px}
  .seg button{font-size:11px;padding:2px 5.5px}
  .zhdr{padding:5px 9px 4px}
}
@media (max-height:660px){
  .col-heads{flex-basis:21px}
  .sankey-foot,.mat-foot{flex-basis:22px;font-size:11px}
  table.rec tbody td{padding:3.5px 4px}
}
__LUXE__
</style>
</head>
<body>
<div id="mount" style="height:100%;width:100%"></div>
<div class="tooltip" id="tip"></div>

<script>
(() => {
  const DATA = __DATA_JSON__;
  const THEME = "__THEME__";
  const NS = "http://www.w3.org/2000/svg";
  const mount = document.getElementById("mount");

  if (DATA.empty) {
    const qNote = DATA.query ? ` matching "${DATA.query}"` : "";
    mount.innerHTML = `<div class="empty-state"><h3>No matching incidents</h3><p>No GTD records${qNote} match the active selection. Widen the year range or clear a filter via Filters in the top bar.</p></div>`;
    return;
  }

  const fmtInt = v => v == null ? "–" : Math.round(v).toLocaleString("en-US");
  const fmtK = v => {
    if (v == null || v === 0) return "0";
    if (v >= 10000) return (v / 1000).toFixed(1) + "k";
    if (v >= 1000) return (v / 1000).toFixed(2).replace(/\.?0+$/, "") + "k";
    return String(Math.round(v));
  };
  const esc = s => String(s ?? "").replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;");

  mount.innerHTML = `
    <section class="cockpit" id="tacticalCockpit">
      <div class="zone" id="zoneFlow">
        <div class="zhdr">
          <div class="ztitle-wrap">
            <span class="ztitle">__IC_FLOW__Tactical Flow Architecture</span>
            <span class="zsub" id="flowSub">${fmtInt(DATA.total)} incidents</span>
          </div>
          <div class="zctrls">
            <span class="qbadge ${DATA.query ? "show" : ""}" id="qBadge">Search: ${esc(DATA.query)}</span>
            <span class="xchip" id="flowChip" title="Clear cross-filter (Esc)"><span id="flowChipTxt"></span> · Clear ✕</span>
          </div>
        </div>
        <div class="col-heads">
          <div class="ch"><span class="num">01</span> Attack Method</div>
          <div class="ch mid"><span class="num">02</span> Weapon System</div>
          <div class="ch rt"><span class="num">03</span> Target Sector</div>
        </div>
        <div class="sankey-wrap" id="sankeyWrap">
          <svg id="alluvialSvg" xmlns="http://www.w3.org/2000/svg"></svg>
        </div>
        <div class="sankey-foot">
          <span><b>Hover</b> to trace<span class="sf-x"> 3-stage chain</span> · <b>Click</b> to <span class="sf-x">cross-</span>filter</span>
          <span id="flowStatRight"></span>
        </div>
      </div>

      <div class="right-stack">
        <div class="zone" id="zoneMatrix">
          <div class="zhdr">
            <div class="ztitle-wrap">
              <span class="ztitle">__IC_MATRIX__Attack × Target</span>
            </div>
            <div class="zctrls">
              <div class="seg" id="matModeSeg" role="tablist">
                <button class="on" data-mode="incidents">Incidents</button>
                <button data-mode="fatalities">Fatalities</button>
                <button data-mode="lethality">Lethality</button>
                <button data-mode="lift">Lift ×</button>
              </div>
            </div>
          </div>
          <div class="mat-body">
            <div class="mat-svg-wrap" id="matWrap">
              <svg id="matrixSvg" xmlns="http://www.w3.org/2000/svg"></svg>
            </div>
          </div>
          <div class="mat-foot">
            <div class="ramp-wrap">
              <span id="rampMin">0</span>
              <div class="ramp-bar" id="rampBar"></div>
              <span id="rampMax">0</span>
            </div>
            <div class="mat-insight" id="matInsight"></div>
          </div>
        </div>

        <div class="zone" id="zoneRecords">
          <div class="zhdr">
            <div class="ztitle-wrap">
              <span class="ztitle">__IC_TABLE__Incident Records</span>
              <span class="zsub" id="recCountSub">${fmtInt(DATA.total)}</span>
            </div>
            <div class="rec-ctrl">
              <select class="rec-sel" id="selSort" aria-label="Sort incident records">
                <option value="deadliest">Deadliest</option>
                <option value="casualties">Casualties</option>
                <option value="recent">Recent</option>
              </select>
              <button class="mini-btn" id="btnPrev" title="Previous page">‹</button>
              <span class="pg-txt" id="pgTxt">1 / 1</span>
              <button class="mini-btn" id="btnNext" title="Next page">›</button>
              <button class="mini-btn" id="btnCsv" title="Export active records to CSV">CSV</button>
            </div>
          </div>
          <div class="rec-tbl-wrap" id="recWrap">
            <table class="rec" id="recTable">
              <thead>
                <tr>
                  <th style="width:15.0%">Date</th>
                  <th style="width:24.0%">Location</th>
                  <th style="width:28.0%">Tactic → Target</th>
                  <th style="width:18.0%">Perpetrator</th>
                  <th class="num" style="width:7.5%">Kill</th>
                  <th class="num" style="width:7.5%">Inj</th>
                </tr>
              </thead>
              <tbody id="recBody"></tbody>
            </table>
          </div>
        </div>
      </div>

      <div class="dossier-bg" id="dossierBg">
        <div class="dossier" role="dialog" aria-modal="true" aria-labelledby="dosTitle">
          <div class="dos-hdr">
            <div>
              <div class="dos-tag" id="dosId">GTD EVENT</div>
              <div class="dos-title" id="dosTitle">Incident Dossier</div>
            </div>
            <button class="dos-close" id="dosClose" title="Close dossier (Esc)">×</button>
          </div>
          <div class="dos-body" id="dosBody"></div>
        </div>
      </div>
    </section>
  `;

  // Populate top-chain summary in footer
  const topA = [...DATA.attacks].sort((a, b) => b.n - a.n)[0];
  const topW = [...DATA.weapons].sort((a, b) => b.n - a.n)[0];
  const topT = [...DATA.targets].sort((a, b) => b.n - a.n)[0];
  if (topA && topW && topT) {
    document.getElementById("flowStatRight").textContent =
      `${topA.pct.toFixed(1)}% ${topA.short} → ${topW.pct.toFixed(1)}% ${topW.label} → ${topT.pct.toFixed(1)}% ${topT.short}`;
  }

  const state = {
    matMode: "incidents",
    filter: { aId: null, wId: null, tId: null, tRaw: null },
    hover: null,
    sort: "deadliest",
    page: 1,
    pageSize: 8,
  };

  function tacticalIconPath(kind) {
    switch (kind) {
      case "bomb":      return "M12 2l2.1 4.8L19 5.5l-2.3 4.6L21 13l-5 1.3L17.2 19l-4.5-2.5L9.5 21l-.9-5.1L3.5 16l2.8-4.4L3 7.5l5 .6z";
      case "rifle":     return "M12 3v18M3 12h18M12 7a5 5 0 1 0 0 10 5 5 0 1 0 0-10z";
      case "kidnap":    return "M7 11V7a5 5 0 0 1 10 0v4M5 11h14v9H5z";
      case "target":    return "M12 2a10 10 0 1 0 0 20 10 10 0 1 0 0-20zm0 5a5 5 0 1 0 0 10 5 5 0 1 0 0-10zm0 3.5a1.5 1.5 0 1 1 0 3 1.5 1.5 0 1 1 0-3z";
      case "facility":  return "M3 21V9l6 4V9l6 4V5h6v16H3z";
      case "unarmed":   return "M12 3l7 3v6c0 4.5-3 7.8-7 9-4-1.2-7-4.5-7-9V6l7-3z";
      case "barricade": return "M3 7h18v4H3zM3 14h18v4H3zM7 4v16M17 4v16";
      case "hijack":    return "M21 16v-2l-8-5V3.5a1.5 1.5 0 0 0-3 0V9l-8 5v2l8-2.5V19l-2 1.5V22l3.5-1 3.5 1v-1.5L13 19v-5.5l8 2.5z";
      default:          return "M9.5 9a2.5 2.5 0 1 1 3.8 2.1c-.9.5-1.3 1.1-1.3 2.2M12 17.5h.01";
    }
  }

  function el(tag, attrs = {}, parent = null) {
    const n = document.createElementNS(NS, tag);
    for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, String(v));
    if (parent) parent.appendChild(n);
    return n;
  }

  const isDark = THEME === "dark";
  const nodeColor = item => (isDark ? item.cDark : item.cLight);

  function activeCriteria() {
    if (state.hover) return state.hover;
    const f = state.filter;
    if (f.aId !== null && f.tId !== null) return { type: "cell", aId: f.aId, tId: f.tId };
    if (f.aId !== null && f.wId !== null) return { type: "aw", s: f.aId, t: f.wId };
    if (f.wId !== null && f.tId !== null) return { type: "wt", s: f.wId, t: f.tId };
    if (f.aId !== null) return { type: "a", id: f.aId };
    if (f.wId !== null) return { type: "w", id: f.wId };
    if (f.tId !== null) return { type: "t", id: f.tId };
    return null;
  }

  function computeHighlightSets(crit) {
    if (!crit) return null;
    const aSet = new Set(), wSet = new Set(), tSet = new Set();
    const awSet = new Set(), wtSet = new Set();
    for (const [a, w, t, n] of DATA.chains) {
      if (n <= 0) continue;
      let ok = false;
      if (crit.type === "a") ok = (a === crit.id);
      else if (crit.type === "w") ok = (w === crit.id);
      else if (crit.type === "t") ok = (t === crit.id);
      else if (crit.type === "aw") ok = (a === crit.s && w === crit.t);
      else if (crit.type === "wt") ok = (w === crit.s && t === crit.t);
      else if (crit.type === "cell") ok = (a === crit.aId && t === crit.tId);
      if (ok) {
        aSet.add(a); wSet.add(w); tSet.add(t);
        awSet.add(a + "_" + w); wtSet.add(w + "_" + t);
      }
    }
    return { aSet, wSet, tSet, awSet, wtSet };
  }

  function layoutColumn(nodes, totalH, topPad, gap, minH) {
    const active = nodes.filter(d => d.n > 0);
    const list = active.length ? active : nodes;
    const usable = Math.max(110, totalH - topPad * 2 - gap * Math.max(list.length - 1, 0));
    const effMin = Math.min(minH, usable / Math.max(list.length, 1));
    const surplus = Math.max(0, usable - effMin * list.length);
    const sumN = list.reduce((acc, d) => acc + Math.max(d.n, 0), 0) || 1;
    let y = topPad;
    const byId = new Map();
    const placed = list.map(d => {
      const h = effMin + surplus * (d.n / sumN);
      const out = { ...d, y, h, cy: y + h / 2 };
      y += h + gap;
      byId.set(d.id, out);
      return out;
    });
    return { placed, byId };
  }

  function renderAlluvial() {
    const wrap = document.getElementById("sankeyWrap");
    const svg = document.getElementById("alluvialSvg");
    const W = wrap.clientWidth;
    const H = wrap.clientHeight;
    if (W < 60 || H < 60) return;

    svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
    svg.innerHTML = "";
    const defs = el("defs", {}, svg);


    const padX = 8;
    const spineW = 5;
    // Balanced 53% container column geometry: crisp >=11px labels + tight graceful Bezier ribbons
    const col1W = Math.min(220, Math.max(176, W * 0.335));
    const col2W = Math.min(138, Math.max(108, W * 0.195));
    const col3W = Math.min(186, Math.max(146, W * 0.275));

    const x1 = padX;
    const x1Right = x1 + col1W;
    const x3 = W - padX - col3W;
    const x2 = Math.round(x1Right + (x3 - x1Right - col2W) * 0.5);
    const x2Right = x2 + col2W;

    const minH = H < 430 ? 21 : H < 520 ? 24 : 27;
    const gap = H < 430 ? 4 : 5.5;
    const topPad = 7;

    const C1 = layoutColumn(DATA.attacks, H, topPad, gap, minH);
    const C2 = layoutColumn(DATA.weapons, H, topPad, gap + 1, minH + 2);
    const C3 = layoutColumn(DATA.targets, H, topPad, gap, minH);

    const awSorted = [...DATA.awLinks].sort((a, b) => a.s - b.s || a.t - b.t);
    const wtSorted = [...DATA.wtLinks].sort((a, b) => a.s - b.s || a.t - b.t);

    const l1Out = new Map(), l2In = new Map(), l2Out = new Map(), l3In = new Map();
    const gRibs = el("g", { id: "gRibbons" }, svg);
    const gNodes = el("g", { id: "gNodes" }, svg);

    function drawRibbon(xA, yA, hA, xB, yB, hB, cA, cB, gradId, attrs, tipData, onClick) {
      const lg = el("linearGradient", { id: gradId, x1: "0%", y1: "0%", x2: "100%", y2: "0%" }, defs);
      el("stop", { offset: "0%", "stop-color": cA }, lg);
      el("stop", { offset: "100%", "stop-color": cB }, lg);

      const mx = (xA + xB) * 0.5;
      const hAVis = Math.max(hA, 1.25);
      const hBVis = Math.max(hB, 1.25);
      const d = [
        `M ${xA.toFixed(1)},${yA.toFixed(1)}`,
        `C ${mx.toFixed(1)},${yA.toFixed(1)} ${mx.toFixed(1)},${yB.toFixed(1)} ${xB.toFixed(1)},${yB.toFixed(1)}`,
        `L ${xB.toFixed(1)},${(yB + hBVis).toFixed(1)}`,
        `C ${mx.toFixed(1)},${(yB + hBVis).toFixed(1)} ${mx.toFixed(1)},${(yA + hAVis).toFixed(1)} ${xA.toFixed(1)},${(yA + hAVis).toFixed(1)}`,
        "Z",
      ].join(" ");

      const p = el("path", {
        d, fill: `url(#${gradId})`, class: "ribbon",
        "data-stage": attrs.stage, "data-key": attrs.key,
        "data-s": attrs.s, "data-t": attrs.t,
      }, gRibs);
      p.addEventListener("mouseenter", ev => {
        state.hover = { type: attrs.stage, s: attrs.s, t: attrs.t };
        applyVisualSync();
        showTooltip(ev, tipData);
      });
      p.addEventListener("mousemove", moveTooltip);
      p.addEventListener("mouseleave", () => {
        state.hover = null;
        applyVisualSync();
        hideTooltip();
      });
      p.addEventListener("click", onClick);
    }

    awSorted.forEach((lk, idx) => {
      const sNode = C1.byId.get(lk.s), tNode = C2.byId.get(lk.t);
      if (!sNode || !tNode) return;
      const hA = sNode.h * (lk.n / Math.max(sNode.n, 1));
      const hB = tNode.h * (lk.n / Math.max(tNode.n, 1));
      const yA = sNode.y + (l1Out.get(lk.s) || 0);
      const yB = tNode.y + (l2In.get(lk.t) || 0);
      l1Out.set(lk.s, (l1Out.get(lk.s) || 0) + hA);
      l2In.set(lk.t, (l2In.get(lk.t) || 0) + hB);
      if (DATA.total > 5000 && lk.n < 8 && hA < 0.35) return;
      drawRibbon(
        x1Right, yA, hA, x2, yB, hB,
        nodeColor(sNode), nodeColor(tNode), `gaw_${idx}`,
        { stage: "aw", key: `${lk.s}_${lk.t}`, s: lk.s, t: lk.t },
        {
          color: nodeColor(sNode),
          title: `${sNode.label} → ${tNode.label}`,
          rows: [
            ["Incidents", fmtInt(lk.n), ""],
            [`% of ${sNode.short}`, `${lk.pct_s}%`, "teal"],
            [`% of ${tNode.label}`, `${lk.pct_t}%`, ""],
            ["Fatalities", fmtInt(lk.kills), "red"],
            ["Wounded", fmtInt(lk.wounds), "amber"],
            ["Avg Casualties/Inc", String(lk.avg_cas), ""],
            ["Deadliest Group", lk.top_group, ""],
          ],
          hint: "Click ribbon to cross-filter Attack + Weapon",
        },
        () => toggleFilter({ aId: lk.s, wId: lk.t, tId: null, tRaw: null })
      );
    });

    wtSorted.forEach((lk, idx) => {
      const sNode = C2.byId.get(lk.s), tNode = C3.byId.get(lk.t);
      if (!sNode || !tNode) return;
      const hA = sNode.h * (lk.n / Math.max(sNode.n, 1));
      const hB = tNode.h * (lk.n / Math.max(tNode.n, 1));
      const yA = sNode.y + (l2Out.get(lk.s) || 0);
      const yB = tNode.y + (l3In.get(lk.t) || 0);
      l2Out.set(lk.s, (l2Out.get(lk.s) || 0) + hA);
      l3In.set(lk.t, (l3In.get(lk.t) || 0) + hB);
      if (DATA.total > 5000 && lk.n < 12 && hA < 0.35) return;
      drawRibbon(
        x2Right, yA, hA, x3, yB, hB,
        nodeColor(sNode), nodeColor(tNode), `gwt_${idx}`,
        { stage: "wt", key: `${lk.s}_${lk.t}`, s: lk.s, t: lk.t },
        {
          color: nodeColor(sNode),
          title: `${sNode.label} → ${tNode.label}`,
          rows: [
            ["Incidents", fmtInt(lk.n), ""],
            [`% of ${sNode.label}`, `${lk.pct_s}%`, "teal"],
            [`% of ${tNode.short}`, `${lk.pct_t}%`, ""],
            ["Fatalities", fmtInt(lk.kills), "red"],
            ["Wounded", fmtInt(lk.wounds), "amber"],
            ["Avg Casualties/Inc", String(lk.avg_cas), ""],
            ["Deadliest Group", lk.top_group, ""],
          ],
          hint: "Click ribbon to cross-filter Weapon + Target",
        },
        () => toggleFilter({ aId: null, wId: lk.s, tId: lk.t, tRaw: null })
      );
    });

    const cardFill = isDark ? "#0B1A30" : "#FFFFFF";
    const cardStroke = isDark ? "rgba(110,146,192,.26)" : "rgba(15,23,42,.12)";
    const textMain = isDark ? "#F1F5F9" : "#0F172A";
    const textSub = isDark ? "#94A3B8" : "#64748B";
    const trackFill = isDark ? "rgba(255,255,255,.06)" : "rgba(15,23,42,.06)";

    // Column 1: Attack Method Cards
    const maxA = Math.max(...C1.placed.map(d => d.n), 1);
    C1.placed.forEach(d => {
      const col = nodeColor(d);
      const g = el("g", { class: "node-g", "data-col": "a", "data-id": d.id }, gNodes);
      const isUnk = d.raw === "Unknown";
      el("rect", {
        x: x1, y: d.y, width: col1W - spineW - 2, height: d.h, rx: 6,
        fill: cardFill, stroke: cardStroke, "stroke-width": 1,
        "stroke-dasharray": isUnk ? "3,2" : "none", class: "node-card",
      }, g);
      el("rect", { x: x1Right - spineW, y: d.y, width: spineW, height: d.h, rx: 2, fill: col }, g);

      const iconR = d.h >= 34 ? 9.5 : 8;
      const iconCx = x1 + 13;
      const iconCy = d.cy - (d.h >= 38 ? 2 : 0);
      el("circle", { cx: iconCx, cy: iconCy, r: iconR, fill: col, "fill-opacity": isDark ? 0.18 : 0.14, stroke: col, "stroke-width": 1.1 }, g);
      const iScale = iconR / 15.5;
      const ig = el("g", { transform: `translate(${(iconCx - 12 * iScale).toFixed(1)},${(iconCy - 12 * iScale).toFixed(1)}) scale(${iScale.toFixed(3)})` }, g);
      el("path", { d: tacticalIconPath(d.icon), fill: "none", stroke: col, "stroke-width": 2.1, "stroke-linecap": "round", "stroke-linejoin": "round" }, ig);

      const txtX = x1 + 26;
      const rightTxtX = x1Right - spineW - 6;
      const compact = d.h < 36;
      const lblText = (d.label === "Bombing/Explosion" && col1W < 205) ? "Bombing / Expl."
        : (d.label === "Unarmed Assault" && col1W < 185) ? "Unarmed"
        : d.label;

      const lbl = el("text", {
        x: txtX, y: compact ? d.cy + 3.6 : d.cy - 2.5,
        fill: textMain, "font-size": 11, "font-weight": 750,
      }, g);
      lbl.textContent = lblText;

      const cnt = el("text", {
        x: rightTxtX, y: compact ? d.cy + 3.6 : d.cy - 2.5,
        "text-anchor": "end", fill: col, "font-size": 11, "font-weight": 800,
        "font-variant-numeric": "tabular-nums",
      }, g);
      cnt.textContent = fmtInt(d.n);

      if (!compact) {
        const pctEl = el("text", { x: txtX, y: d.cy + 11.2, fill: textSub, "font-size": 11, "font-weight": 600 }, g);
        pctEl.textContent = `${d.pct.toFixed(1)}% · ${fmtInt(d.kills)} killed`;
      }

      const barW = Math.max(20, col1W - spineW - 33);
      const barY = d.y + d.h - 4;
      el("rect", { x: txtX, y: barY, width: barW, height: 2, rx: 1, fill: trackFill }, g);
      el("rect", { x: txtX, y: barY, width: Math.max(3, barW * (d.n / maxA)), height: 2, rx: 1, fill: col, "fill-opacity": 0.9 }, g);

      bindNodeEvents(g, "a", d, col);
    });

    // Column 2: Weapon System Center Pills
    C2.placed.forEach(d => {
      const col = nodeColor(d);
      const g = el("g", { class: "node-g", "data-col": "w", "data-id": d.id }, gNodes);
      el("rect", { x: x2, y: d.y, width: col2W, height: d.h, rx: 6, fill: cardFill, stroke: cardStroke, "stroke-width": 1, class: "node-card" }, g);
      el("rect", { x: x2, y: d.y, width: 4, height: d.h, rx: 2, fill: col }, g);
      el("rect", { x: x2Right - 4, y: d.y, width: 4, height: d.h, rx: 2, fill: col }, g);

      const compact = d.h < 36;
      const cx = x2 + col2W / 2;
      const t1 = el("text", {
        x: cx, y: compact ? d.cy + 3.6 : d.cy - 2.5,
        "text-anchor": "middle", fill: textMain, "font-size": 11, "font-weight": 750,
      }, g);
      t1.textContent = compact ? `${d.label} · ${fmtK(d.n)}` : d.label;

      if (!compact) {
        const t2 = el("text", {
          x: cx, y: d.cy + 11.2, "text-anchor": "middle", fill: col, "font-size": 11, "font-weight": 800,
        }, g);
        t2.textContent = col2W < 126 ? `${fmtK(d.n)} (${d.pct.toFixed(0)}%)` : `${fmtInt(d.n)} (${d.pct.toFixed(1)}%)`;
      }
      bindNodeEvents(g, "w", d, col);
    });

    // Column 3: Target Sector Right Cards
    const maxT = Math.max(...C3.placed.map(d => d.n), 1);
    C3.placed.forEach(d => {
      const col = nodeColor(d);
      const g = el("g", { class: "node-g", "data-col": "t", "data-id": d.id }, gNodes);
      el("rect", {
        x: x3 + spineW + 2, y: d.y, width: col3W - spineW - 2, height: d.h, rx: 6,
        fill: cardFill, stroke: cardStroke, "stroke-width": 1, class: "node-card",
      }, g);
      el("rect", { x: x3, y: d.y, width: spineW, height: d.h, rx: 2, fill: col }, g);

      const txtX = x3 + spineW + 8;
      const rightTxtX = x3 + col3W - 6;
      const compact = d.h < 36;
      const t1 = el("text", {
        x: txtX, y: compact ? d.cy + 3.6 : d.cy - 2.5,
        fill: textMain, "font-size": 11, "font-weight": 750,
      }, g);
      t1.textContent = (d.label === "NGO / Telecom" && col3W < 160) ? "NGO / Tel." : d.label;

      const cnt = el("text", {
        x: rightTxtX, y: compact ? d.cy + 3.6 : d.cy - 2.5,
        "text-anchor": "end", fill: col, "font-size": 11, "font-weight": 800,
      }, g);
      cnt.textContent = fmtInt(d.n);

      if (!compact) {
        const t2 = el("text", { x: txtX, y: d.cy + 11.2, fill: textSub, "font-size": 11, "font-weight": 600 }, g);
        t2.textContent = `${d.pct.toFixed(1)}% · ${fmtInt(d.kills)} killed`;
      }

      const barW = Math.max(20, col3W - spineW - 15);
      const barY = d.y + d.h - 4;
      el("rect", { x: txtX, y: barY, width: barW, height: 2, rx: 1, fill: trackFill }, g);
      el("rect", { x: txtX, y: barY, width: Math.max(3, barW * (d.n / maxT)), height: 2, rx: 1, fill: col, "fill-opacity": 0.9 }, g);

      bindNodeEvents(g, "t", d, col);
    });

    applyVisualSync();
  }

  function bindNodeEvents(g, colType, d, col) {
    const roleName = colType === "a" ? "Attack Method" : colType === "w" ? "Weapon System" : "Target Sector";
    g.addEventListener("mouseenter", ev => {
      state.hover = { type: colType, id: d.id };
      applyVisualSync();
      showTooltip(ev, {
        color: col,
        title: `${d.label} (${roleName})`,
        rows: [
          ["Incidents", `${fmtInt(d.n)} (${d.pct.toFixed(1)}%)`, ""],
          ["Fatalities", fmtInt(d.kills), "red"],
          ["Wounded", fmtInt(d.wounds), "amber"],
          ["Avg Casualties/Inc", String(d.avg_cas), "teal"],
          ["Lethality (Kills/Inc)", String(d.lethality), ""],
          ["Deadliest Group", d.top_group, ""],
        ],
        hint: "Click to cross-filter Matrix & Incident Records",
      });
    });
    g.addEventListener("mousemove", moveTooltip);
    g.addEventListener("mouseleave", () => {
      state.hover = null;
      applyVisualSync();
      hideTooltip();
    });
    g.addEventListener("click", () => {
      if (colType === "a") {
        const same = state.filter.aId === d.id && state.filter.wId === null && state.filter.tId === null;
        toggleFilter({ aId: same ? null : d.id, wId: null, tId: null, tRaw: null });
      } else if (colType === "w") {
        const same = state.filter.wId === d.id && state.filter.aId === null && state.filter.tId === null;
        toggleFilter({ aId: null, wId: same ? null : d.id, tId: null, tRaw: null });
      } else {
        const same = state.filter.tId === d.id && state.filter.aId === null && state.filter.wId === null;
        toggleFilter({ aId: null, wId: null, tId: same ? null : d.id, tRaw: null });
      }
    });
  }

  function lerpHex(a, b, t) {
    const pa = parseInt(a.slice(1), 16), pb = parseInt(b.slice(1), 16);
    const r = Math.round(((pa >> 16) & 255) * (1 - t) + ((pb >> 16) & 255) * t);
    const g = Math.round(((pa >> 8) & 255) * (1 - t) + ((pb >> 8) & 255) * t);
    const bl = Math.round((pa & 255) * (1 - t) + (pb & 255) * t);
    return `rgb(${r},${g},${bl})`;
  }

  // Matte sequential ramps (no rainbow): Obsidian -> Steel Blue -> AEGIS Cyan for volume,
  // Obsidian -> Alert Crimson for fatalities / lethality, Obsidian -> Cyber Violet for lift.
  const RAMPS = {
    dark: {
      volume: ["#0B182C", "#0A2A4A", "#0369A1", "#0EA5E9", "#38BDF8"],
      lethal: ["#0B182C", "#2E1328", "#6B1530", "#BE123C", "#F43F5E"],
      lift: ["#0B182C", "#251F4A", "#4C3796", "#7C5BE6", "#A78BFA"],
    },
    light: {
      volume: ["#F4F6FB", "#BAE6FD", "#38BDF8", "#0284C7", "#075985"],
      lethal: ["#F4F6FB", "#FECDD3", "#FB7185", "#E11D48", "#9F1239"],
      lift: ["#F4F6FB", "#DDD6FE", "#A78BFA", "#7C3AED", "#5B21B6"],
    },
  };
  function rampStops(mode) {
    const set = RAMPS[isDark ? "dark" : "light"];
    return mode === "incidents" ? set.volume : mode === "lift" ? set.lift : set.lethal;
  }
  function rampColor(norm, mode) {
    const stops = rampStops(mode);
    const x = Math.max(0, Math.min(1, norm)) * (stops.length - 1);
    const i = Math.min(stops.length - 2, Math.floor(x));
    return lerpHex(stops[i], stops[i + 1], x - i);
  }

  const liftFloor = DATA.liftMinN || 20;
  const lethFloor = DATA.total >= 500 ? 5 : 1;

  function matrixValue(cell, mode) {
    if (mode === "incidents") return cell.n;
    if (mode === "fatalities") return cell.kills;
    if (mode === "lethality") return cell.n >= lethFloor ? cell.leth : 0;
    return cell.n >= liftFloor ? cell.lift : 0;
  }

  function formatMatrixCell(cell, mode) {
    if (cell.n === 0) return "·";
    if (mode === "incidents") return fmtK(cell.n);
    if (mode === "fatalities") return cell.kills === 0 ? "0" : fmtK(cell.kills);
    if (mode === "lethality") return cell.n < lethFloor ? "·" : cell.leth.toFixed(1);
    return cell.n < liftFloor ? "·" : `${cell.lift.toFixed(1)}×`;
  }

  function renderMatrix() {
    const wrap = document.getElementById("matWrap");
    const svg = document.getElementById("matrixSvg");
    const W = wrap.clientWidth;
    const H = wrap.clientHeight;
    if (W < 60 || H < 60) return;

    svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
    svg.innerHTML = "";
    const mode = state.matMode;
    const rows = DATA.matrixRows;
    const cols = DATA.matrixCols;
    const flat = DATA.matrixCells.flat();
    const vals = flat.map(c => matrixValue(c, mode));
    const maxVal = Math.max(...vals, 1e-6);

    const bar = document.getElementById("rampBar");
    bar.style.background = `linear-gradient(90deg,${rampStops(mode).join(",")})`;
    document.getElementById("rampMin").textContent = mode === "lift" ? "0×" : "0";
    document.getElementById("rampMax").textContent =
      mode === "incidents" || mode === "fatalities" ? fmtK(maxVal)
      : mode === "lethality" ? maxVal.toFixed(1) : `${maxVal.toFixed(1)}×`;

    const ranked = [...flat]
      .map(c => ({ c, v: matrixValue(c, mode) }))
      .filter(x => x.v > 0)
      .sort((a, b) => b.v - a.v);
    const modeTag = { incidents: "Top", fatalities: "Top", lethality: "Peak", lift: "Lift" }[mode];
    const topItems = ranked.slice(0, W < 530 ? 2 : 2).map(({ c }) => {
      const rN = rows[c.r].short === "Armed Assault" ? "Assault" : rows[c.r].short;
      const cN = cols[c.c].short === "Government" ? "Gov." : cols[c.c].short;
      const valStr = mode === "lethality" ? `${c.leth.toFixed(1)}/inc` : formatMatrixCell(c, mode);
      return `<b>${rN} → ${cN} (${valStr})</b>`;
    });
    const insightEl = document.getElementById("matInsight");
    insightEl.innerHTML = topItems.length ? `${modeTag}: ${topItems.join(" · ")}` : "No cells above threshold";
    // Guarantee zero footer overflow even on extra-narrow splits
    if (insightEl.scrollWidth > insightEl.clientWidth + 1 && topItems.length > 1) {
      insightEl.innerHTML = `${modeTag}: ${topItems[0]}`;
    }

    // Row-label gutter sized from the rendered label width (skins may enlarge the label font), never clipping the longest label
    const labProbe = el("text", { class: "mat-row-hdr", "font-size": 11, "font-weight": 700 }, svg);
    let maxLab = 0;
    rows.forEach(r => { labProbe.textContent = r.short; maxLab = Math.max(maxLab, labProbe.getComputedTextLength()); });
    labProbe.remove();
    const leftW = Math.max(Math.min(96, Math.max(82, W * 0.185)), Math.ceil(maxLab) + 12);
    const rightPad = 24;
    const topH = 24;
    const gridW = W - leftW - rightPad;
    const gridH = H - topH - 4;
    const cellW = gridW / cols.length;
    const cellH = gridH / rows.length;
    const pad = 2.5;
    if (isDark) {
      const sd = el("defs", {}, svg);
      const sg = el("linearGradient", { id: "cellSheen", x1: 0, y1: 0, x2: 0, y2: 1 }, sd);
      el("stop", { offset: 0, "stop-color": "#FFFFFF", "stop-opacity": 0.13 }, sg);
      el("stop", { offset: 0.55, "stop-color": "#FFFFFF", "stop-opacity": 0 }, sg);
    }

    const textMain = isDark ? "#E2E8F0" : "#1E293B";
    const textDim = isDark ? "#94A3B8" : "#475569";

    // Horizontal, centred, unclipped column headers (compact abbreviations only when a cell is too narrow)
    const ABBR = { Government: "Gov.", Transport: "Transp.", Religious: "Relig.", Business: "Biz", Civilians: "Civil.", Military: "Mil.", Telecom: "Telco" };
    const hdrFs = cellW < 58 ? 10 : 10.5;
    cols.forEach((c, ci) => {
      const cx = leftW + ci * cellW + cellW / 2;
      let label = c.short;
      if (label.length * hdrFs * 0.6 > cellW - 6) label = ABBR[label] || (label.slice(0, Math.max(3, Math.floor((cellW - 6) / (hdrFs * 0.6)) - 1)) + ".");
      const t = el("text", {
        x: cx, y: topH - 8, "text-anchor": "middle",
        fill: textDim, "font-size": hdrFs, "font-weight": 700, "letter-spacing": "0.02em",
        class: "mat-col-hdr", "data-c": ci, "data-tnode": c.tNodeId,
      }, svg);
      t.textContent = label;
      if (label !== c.short) el("title", {}, t).textContent = c.full || c.short;
    });

    rows.forEach((r, ri) => {
      const ry = topH + ri * cellH;
      const rl = el("text", {
        x: leftW - 6, y: ry + cellH * 0.5 + 3.6,
        "text-anchor": "end", fill: textDim, "font-size": 11, "font-weight": 700,
        class: "mat-row-hdr", "data-r": ri,
      }, svg);
      rl.textContent = r.short;

      DATA.matrixCells[ri].forEach((cell, ci) => {
        const cx = leftW + ci * cellW;
        const rawV = matrixValue(cell, mode);
        const norm = rawV <= 0 ? 0
          : (mode === "incidents" || mode === "fatalities" ? Math.pow(rawV / maxVal, 0.45) : Math.pow(rawV / maxVal, 0.72));
        const fill = rawV <= 0 ? (isDark ? "#0A1322" : "#F1F5F9") : rampColor(norm, mode);
        const isStrong = norm > 0.52;
        // Light cyan top of the volume ramp takes dark ink; every other strong cell takes white ink (both >= 4.5:1)
        const txtCol = rawV <= 0 ? (isDark ? "#475569" : "#CBD5E1")
          : (isDark && mode === "incidents" && norm > 0.80 ? "#06121F"
            : isDark && mode === "lift" && norm > 0.86 ? "#0D0A1F"
            : isStrong ? "#FFFFFF" : textMain);

        const cg = el("g", {
          class: "mat-cell", "data-r": ri, "data-c": ci,
          "data-aid": cell.aId, "data-tnode": cell.tNodeId, "data-traw": cell.tRaw,
        }, svg);
        el("rect", {
          x: cx + pad / 2, y: ry + pad / 2,
          width: Math.max(4, cellW - pad), height: Math.max(4, cellH - pad),
          rx: 5, fill, stroke: isDark ? "rgba(255,255,255,.06)" : "rgba(15,23,42,.05)", "stroke-width": 1,
        }, cg);
        if (isDark && rawV > 0) el("rect", {
          x: cx + pad / 2, y: ry + pad / 2, width: Math.max(4, cellW - pad), height: Math.max(4, cellH - pad),
          rx: 5, fill: "url(#cellSheen)", "pointer-events": "none",
        }, cg);

        const lbl = el("text", {
          x: cx + cellW / 2, y: ry + cellH / 2 + 3.6,
          "text-anchor": "middle", fill: txtCol,
          "font-size": 11,
          "font-weight": norm > 0.42 ? 800 : 650,
          "font-variant-numeric": "tabular-nums",
        }, cg);
        lbl.textContent = formatMatrixCell(cell, mode);

        cg.addEventListener("mouseenter", ev => {
          state.hover = { type: "cell", aId: cell.aId, tId: cell.tNodeId, r: ri, c: ci };
          applyVisualSync();
          showTooltip(ev, {
            color: nodeColor(DATA.attacks[cell.aId]),
            title: `${r.label} → ${cols[ci].full}`,
            rows: [
              ["Incidents", `${fmtInt(cell.n)} (${cell.pct_a}% of attack)`, ""],
              ["Target Share", `${cell.pct_t}% of target`, ""],
              ["Fatalities", fmtInt(cell.kills), "red"],
              ["Wounded", fmtInt(cell.wounds), "amber"],
              ["Lethality (Avg)", `${cell.leth.toFixed(2)} killed/inc`, "teal"],
              ["Lift (Over-Rep)", cell.n >= liftFloor ? `${cell.lift.toFixed(2)}× expected` : `n < ${liftFloor}`, "amber"],
              ["Deadliest Group", cell.top_group, ""],
            ],
            hint: "Click cell to filter Incident Records to this intersection",
          });
        });
        cg.addEventListener("mousemove", moveTooltip);
        cg.addEventListener("mouseleave", () => {
          state.hover = null;
          applyVisualSync();
          hideTooltip();
        });
        cg.addEventListener("click", () => {
          const same = state.filter.aId === cell.aId && state.filter.tRaw === cell.tRaw;
          toggleFilter(
            same ? { aId: null, wId: null, tId: null, tRaw: null }
                 : { aId: cell.aId, wId: null, tId: cell.tNodeId, tRaw: cell.tRaw }
          );
        });
      });
    });

    applyVisualSync();
  }

  function applyVisualSync() {
    const crit = activeCriteria();
    const hl = computeHighlightSets(crit);
    const baseRibOp = isDark ? 0.34 : 0.30;

    document.querySelectorAll("#alluvialSvg .ribbon").forEach(p => {
      const stg = p.getAttribute("data-stage");
      const key = p.getAttribute("data-key");
      if (!hl) {
        p.style.opacity = String(baseRibOp);
        p.removeAttribute("filter");
      } else {
        const hit = stg === "aw" ? hl.awSet.has(key) : hl.wtSet.has(key);
        p.style.opacity = hit ? "0.88" : "0.06";
        p.removeAttribute("filter");
      }
    });

    document.querySelectorAll("#alluvialSvg .node-g").forEach(g => {
      const col = g.getAttribute("data-col");
      const id = Number(g.getAttribute("data-id"));
      if (!hl) g.style.opacity = "1";
      else {
        const hit = col === "a" ? hl.aSet.has(id) : col === "w" ? hl.wSet.has(id) : hl.tSet.has(id);
        g.style.opacity = hit ? "1" : "0.24";
      }
    });

    const activeCol = isDark ? "#F8FAFC" : "#0F172A";
    const dimCol = isDark ? "#8A96AE" : "#475569";
    document.querySelectorAll("#matrixSvg .mat-cell").forEach(cg => {
      const aId = Number(cg.getAttribute("data-aid"));
      const tNode = Number(cg.getAttribute("data-tnode"));
      const tRaw = cg.getAttribute("data-traw");
      const r = Number(cg.getAttribute("data-r"));
      const c = Number(cg.getAttribute("data-c"));
      const rect = cg.querySelector("rect");
      let hit = true;
      if (crit) {
        if (crit.type === "cell") {
          hit = crit.r != null ? (r === crit.r && c === crit.c)
            : (aId === crit.aId && (state.filter.tRaw ? tRaw === state.filter.tRaw : tNode === crit.tId));
        } else if (crit.type === "a") hit = (aId === crit.id);
        else if (crit.type === "t") hit = (tNode === crit.id);
        else if (crit.type === "aw") hit = (aId === crit.s);
        else if (crit.type === "wt") hit = (tNode === crit.t);
        else if (crit.type === "w") hit = hl ? (hl.aSet.has(aId) && hl.tSet.has(tNode)) : true;
      }
      cg.style.opacity = hit ? "1" : "0.25";
      rect.setAttribute("stroke", crit && hit ? (isDark ? "#FFFFFF" : "#0F172A") : (isDark ? "rgba(255,255,255,.04)" : "rgba(15,23,42,.05)"));
      rect.setAttribute("stroke-width", crit && hit ? "1.6" : "1");
    });

    document.querySelectorAll("#matrixSvg .mat-row-hdr").forEach(t => {
      const r = Number(t.getAttribute("data-r"));
      const hot = crit && ((crit.type === "cell" && (crit.r === r || crit.aId === r)) || (crit.type === "a" && crit.id === r));
      t.setAttribute("fill", hot ? activeCol : dimCol);
    });
    document.querySelectorAll("#matrixSvg .mat-col-hdr").forEach(t => {
      const c = Number(t.getAttribute("data-c"));
      const tn = Number(t.getAttribute("data-tnode"));
      const hot = crit && ((crit.type === "cell" && (crit.c === c || crit.tId === tn)) || (crit.type === "t" && crit.id === tn));
      t.setAttribute("fill", hot ? activeCol : dimCol);
    });
  }

  function activeTotalCount() {
    const f = state.filter;
    if (f.aId === null && f.wId === null && f.tId === null) return DATA.total;
    if (f.aId !== null && f.tRaw) {
      const c = DATA.matrixCells[f.aId]?.find(x => x.tRaw === f.tRaw);
      if (c) return c.n;
    }
    let sum = 0;
    for (const [a, w, t, n] of DATA.chains) {
      if (f.aId !== null && a !== f.aId) continue;
      if (f.wId !== null && w !== f.wId) continue;
      if (f.tId !== null && t !== f.tId) continue;
      sum += n;
    }
    return sum;
  }

  function getFilteredRecords() {
    const f = state.filter;
    const list = DATA.records.filter(r => {
      if (f.aId !== null && r.aId !== f.aId) return false;
      if (f.wId !== null && r.wId !== f.wId) return false;
      if (f.tId !== null && r.tId !== f.tId) return false;
      if (f.tRaw && r.tRaw !== f.tRaw) return false;
      return true;
    });
    if (state.sort === "deadliest") list.sort((a, b) => (b.k ?? -1) - (a.k ?? -1) || b.id.localeCompare(a.id));
    else if (state.sort === "casualties") list.sort((a, b) => b.cas - a.cas || b.id.localeCompare(a.id));
    else list.sort((a, b) => b.id.localeCompare(a.id));
    return list;
  }

  function renderRecords() {
    const list = getFilteredRecords();
    const totalFull = activeTotalCount();
    const wrapH = document.getElementById("recWrap").clientHeight || 220;
    state.pageSize = Math.max(6, Math.min(12, Math.floor((wrapH - 24) / 24)));
    const pages = Math.max(1, Math.ceil(list.length / state.pageSize));
    state.page = Math.min(Math.max(1, state.page), pages);
    const start = (state.page - 1) * state.pageSize;
    const slice = list.slice(start, start + state.pageSize);

    document.getElementById("recCountSub").textContent = fmtInt(totalFull);
    document.getElementById("pgTxt").textContent = `${state.page} / ${pages}`;
    document.getElementById("btnPrev").disabled = state.page <= 1;
    document.getElementById("btnNext").disabled = state.page >= pages;

    const tbody = document.getElementById("recBody");
    if (!slice.length) {
      tbody.innerHTML = `<tr><td colspan="6" style="text-align:center;padding:22px;color:var(--text3)">No incident records match this cross-filter.</td></tr>`;
      return;
    }
    tbody.innerHTML = slice.map(r => `
      <tr data-eid="${esc(r.id)}">
        <td class="dt" title="${esc(r.date)}">${esc(r.date)}</td>
        <td class="loc" title="${esc(r.placeFull)} (${esc(r.prov)})">${esc(r.place)}</td>
        <td class="tac" title="${esc(r.aRaw)} → ${esc(r.tRaw)}"><span class="tac-a">${esc(r.aShort)}</span><span class="tac-arr">→</span><span class="tac-t">${esc(r.tShort)}</span></td>
        <td class="grp" title="${esc(r.groupFull)}">${esc(r.group)}</td>
        <td class="num kill">${fmtInt(r.k)}</td>
        <td class="num inj">${fmtInt(r.w)}</td>
      </tr>
    `).join("");

    tbody.querySelectorAll("tr[data-eid]").forEach(tr => {
      tr.addEventListener("click", () => {
        const rec = DATA.records.find(x => x.id === tr.getAttribute("data-eid"));
        if (rec) openDossier(rec);
      });
    });
  }

  function openDossier(r) {
    document.getElementById("dosId").textContent = `GTD EVENT #${r.id} · ${r.date}`;
    document.getElementById("dosTitle").textContent = `${r.placeFull} (${r.region})`;
    const badges = [];
    if (r.suicide) badges.push(`<span class="dos-badge warn">Suicide Attack</span>`);
    badges.push(`<span class="dos-badge">${r.success ? "Attack Succeeded" : "Attack Unsuccessful"}</span>`);
    if (r.claimed === 1) badges.push(`<span class="dos-badge">Claimed Responsibility</span>`);
    if (r.lat != null && r.lon != null) badges.push(`<span class="dos-badge">${r.lat.toFixed(2)}°, ${r.lon.toFixed(2)}°</span>`);

    document.getElementById("dosBody").innerHTML = `
      <div class="dos-kpis">
        <div class="dos-kpi"><div class="dos-kpi-l">Fatalities</div><div class="dos-kpi-v" style="color:var(--red)">${fmtInt(r.k)}</div></div>
        <div class="dos-kpi"><div class="dos-kpi-l">Injured</div><div class="dos-kpi-v" style="color:var(--amber)">${fmtInt(r.w)}</div></div>
        <div class="dos-kpi"><div class="dos-kpi-l">Total Casualties</div><div class="dos-kpi-v">${fmtInt(r.cas)}</div></div>
      </div>
      <div class="dos-grid">
        <div class="dos-item"><span>Attack Method</span><b>${esc(r.aRaw)}</b></div>
        <div class="dos-item"><span>Perpetrator Group</span><b>${esc(r.groupFull)}</b></div>
        <div class="dos-item"><span>Weapon System</span><b>${esc(r.wRaw)} · ${esc(r.wSub)}</b></div>
        <div class="dos-item"><span>Target Sector</span><b>${esc(r.tRaw)} · ${esc(r.tSub)}</b></div>
        <div class="dos-item"><span>Specific Target</span><b>${esc(r.tSpec)}</b></div>
        <div class="dos-item"><span>Province / Nationality</span><b>${esc(r.prov)} · ${esc(r.nat)}</b></div>
      </div>
      <div class="dos-badges">${badges.join("")}</div>
    `;
    document.getElementById("dossierBg").classList.add("open");
  }

  function toggleFilter(next) {
    state.filter = next;
    state.page = 1;
    const parts = [];
    if (next.aId !== null) parts.push(DATA.attacks[next.aId].short);
    if (next.wId !== null) parts.push(DATA.weapons[next.wId].label);
    if (next.tRaw) parts.push(DATA.matrixCols.find(c => c.raw === next.tRaw)?.short || next.tRaw);
    else if (next.tId !== null) parts.push(DATA.targets[next.tId].short);

    document.getElementById("flowChipTxt").textContent = parts.join(" · ");
    document.getElementById("flowChip").classList.toggle("show", parts.length > 0);
    applyVisualSync();
    renderRecords();
    xfSync(parts.join(" · "));
  }

  // Live KPI bridge: Sankey node / ribbon / matrix cell -> exact dataset clauses for the Top 4 KPI cards
  function xfSync(label) {
    if (!window.AEGIS_XF || !DATA.xf) return;
    const f = state.filter, C = [];
    if (f.aId !== null && DATA.xf.a[f.aId]) C.push(DATA.xf.a[f.aId]);
    if (f.wId !== null && DATA.xf.w[f.wId]) C.push(DATA.xf.w[f.wId]);
    if (f.tRaw) C.push({ dim: "target", in: [f.tRaw] });
    else if (f.tId !== null && DATA.xf.t[f.tId]) C.push(DATA.xf.t[f.tId]);
    window.AEGIS_XF.sync(C, label || "");
  }

  const tipEl = document.getElementById("tip");
  function showTooltip(ev, data) {
    tipEl.innerHTML = `
      <div class="tip-head"><span class="tip-dot" style="background:${data.color}"></span><span>${esc(data.title)}</span></div>
      <div class="tip-grid">
        ${data.rows.map(([k, v, cls]) => `<div class="tip-k">${esc(k)}</div><div class="tip-v ${cls}">${esc(v)}</div>`).join("")}
      </div>
      ${data.hint ? `<div class="tip-hint">${esc(data.hint)}</div>` : ""}
    `;
    tipEl.style.display = "block";
    moveTooltip(ev);
  }
  function moveTooltip(ev) {
    const pad = 12;
    const tw = tipEl.offsetWidth || 220;
    const th = tipEl.offsetHeight || 145;
    let x = ev.clientX + pad;
    let y = ev.clientY + pad;
    if (x + tw > window.innerWidth - 8) x = ev.clientX - tw - pad;
    if (y + th > window.innerHeight - 8) y = ev.clientY - th - pad;
    tipEl.style.left = Math.max(6, x) + "px";
    tipEl.style.top = Math.max(6, y) + "px";
  }
  function hideTooltip() { tipEl.style.display = "none"; }

  document.getElementById("matModeSeg").querySelectorAll("button").forEach(btn => {
    btn.addEventListener("click", () => {
      document.getElementById("matModeSeg").querySelectorAll("button").forEach(b => b.classList.remove("on"));
      btn.classList.add("on");
      state.matMode = btn.getAttribute("data-mode");
      renderMatrix();
    });
  });
  document.getElementById("selSort").addEventListener("change", e => {
    state.sort = e.target.value; state.page = 1; renderRecords();
  });
  document.getElementById("btnPrev").addEventListener("click", () => { state.page--; renderRecords(); });
  document.getElementById("btnNext").addEventListener("click", () => { state.page++; renderRecords(); });
  document.getElementById("btnCsv").addEventListener("click", () => {
    const rows = getFilteredRecords();
    const cols = ["id", "date", "placeFull", "aRaw", "wRaw", "tRaw", "groupFull", "k", "w"];
    const csv = [cols.join(","), ...rows.map(r => cols.map(c => `"${String(r[c] ?? "").replace(/"/g, '""')}"`).join(","))].join("\n");
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([csv], { type: "text/csv;charset=utf-8" }));
    a.download = "gtd_incidents_filtered.csv";
    a.click();
  });
  document.getElementById("flowChip").addEventListener("click", () => toggleFilter({ aId: null, wId: null, tId: null, tRaw: null }));
  document.getElementById("dosClose").addEventListener("click", () => document.getElementById("dossierBg").classList.remove("open"));
  document.getElementById("dossierBg").addEventListener("click", e => { if (e.target.id === "dossierBg") e.currentTarget.classList.remove("open"); });
  window.addEventListener("keydown", e => {
    if (e.key === "Escape") {
      const dos = document.getElementById("dossierBg");
      if (dos.classList.contains("open")) dos.classList.remove("open");
      else if (state.filter.aId !== null || state.filter.wId !== null || state.filter.tId !== null) {
        toggleFilter({ aId: null, wId: null, tId: null, tRaw: null });
      }
    }
  });

  renderRecords();
  const ro = new ResizeObserver(() => {
    renderAlluvial();
    renderMatrix();
    renderRecords();
  });
  ro.observe(document.getElementById("sankeyWrap"));
  ro.observe(document.getElementById("matWrap"));
  ro.observe(document.getElementById("recWrap"));
  requestAnimationFrame(() => { renderAlluvial(); renderMatrix(); renderRecords(); });
})();
</script>
</body>
</html>"""


def render_tactical_command_html(payload: dict[str, Any], mode: str = "dark") -> str:
    """Serialize payload into the self-contained zero-CDN HTML document."""
    tk = _THEMES["light"] if mode == "light" else _THEMES["dark"]
    data_json = json.dumps(payload, separators=(",", ":"), allow_nan=False).replace("</", "<\\/")
    replacements = {
        "__THEME__": "light" if mode == "light" else "dark",
        "__BG__": tk["bg"],
        "__CARD__": tk["card"],
        "__COCKPIT__": tk["cockpit"],
        "__RAISED__": tk["raised"],
        "__RAISED2__": tk["raised2"],
        "__LINE__": tk["line"],
        "__LINE2__": tk["line2"],
        "__TEXT__": tk["text"],
        "__TEXT2__": tk["text2"],
        "__TEXT3__": tk["text3"],
        "__RED__": tk["red"],
        "__RED_TINT__": tk["red_tint"],
        "__AMBER__": tk["amber"],
        "__TEAL__": tk["teal"],
        "__TIP_BG__": tk["tip_bg"],
        "__TIP_BORDER__": tk["tip_border"],
        "__TIP_SHADOW__": tk["tip_shadow"],
        "__MODAL_BG__": tk["modal_bg"],
        "__CARD_SHADOW__": tk["card_shadow"],
        "__LUXE__": (theme.luxe_frame_css(mode) + _TC_LUXE + skin_ffff.frame_css() + _TC_FFFF) if mode != "light" else theme.luxe_frame_css("light"),
        "__IC_FLOW__": theme.micro_icon("flow"),
        "__IC_MATRIX__": theme.micro_icon("matrix"),
        "__IC_TABLE__": theme.micro_icon("table"),
        "__DATA_JSON__": data_json,
    }
    html_doc = _HTML_SHELL
    for k, v in replacements.items():
        html_doc = html_doc.replace(k, v)
    return html_doc


def render_tactical_command(ctx: Any, *, query: str = "", stretch_height: bool = True) -> dict[str, Any]:
    """Streamlit wrapper rendering the Incidents Tactical Command Matrix."""
    import crossfilter

    payload = cached_tactical_command_payload(ctx.sel, query=query)
    html_doc = crossfilter.instrument(render_tactical_command_html(payload, mode=ctx.mode))
    st.iframe(
        html_doc,
        width="stretch",
        height="stretch" if stretch_height else "content",
        alt="Incidents Tactical Command Matrix",
    )
    return payload
