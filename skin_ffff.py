"""ffff.jpeg skin, zero-yellow AEGIS blue-metallic edition: the dark-mode visual layer for the shell and Batch 1 cockpits.

Injected after theme.css_block / theme.luxe_block (shell) and appended to the iframe cockpits (frame_css).
Presentation only: every number and widget underneath stays live.

Palette (no yellow / gold / amber anywhere): Electric Cyan #38BDF8, Royal Cobalt #0EA5E9, Platinum #E2E8F0,
Cyber Violet #A78BFA, Clinical Teal #2DD4BF, Alert Crimson #F43F5E on deep obsidian navy.
Fluid layout: every shell size is a clamp() of the viewport so 1280x720, 1366x768 and Windows 125-150 % scaling
fit without truncation; the sidebar globe is a real flex child below the navigation (it can only use the space
left under "Analysis", so it can never sit behind a nav item), and below 680px of height the page scrolls instead
of clipping panels.
Raster assets (globe, KPI medallions, platinum emblem) are built and re-toned by scripts/build_ffff_assets.py.
"""
from __future__ import annotations

import functools
import re

ASSET = "app/static/ffff"
FONT = "'Bahnschrift','DIN Alternate','Barlow Semi Condensed','Roboto Condensed','Arial Narrow','Segoe UI',sans-serif"

CYAN = "#38BDF8"
COBALT = "#0EA5E9"
PLATINUM = "#E2E8F0"
VIOLET = "#A78BFA"
TEAL = "#2DD4BF"
CRIMSON = "#F43F5E"
GREEN = "#4ADE80"
RIM = ("linear-gradient(160deg, rgba(56,189,248,0.45) 0%, rgba(120,160,210,0.22) 18%, rgba(71,108,155,0.20) 55%, "
       "rgba(71,108,155,0.28) 82%, rgba(125,211,252,0.42) 100%)")
RIM_HI = ("linear-gradient(160deg, rgba(186,230,253,0.85) 0%, rgba(56,189,248,0.55) 22%, rgba(71,108,155,0.32) 60%, "
          "rgba(56,189,248,0.55) 100%)")
GLASS = "linear-gradient(165deg, rgba(24,44,78,0.70) 0%, rgba(11,24,46,0.82) 40%, rgba(5,12,26,0.92) 100%)"
SEG_ON = "linear-gradient(180deg, #1EA4EE, #0284C7)"

_SHELL = r"""
:root{--ff:@@FONT@@;--side-w:clamp(196px, 12.5vw, 240px);--pad-t:clamp(6px, 1.1vh, 14px);--pad-b:4px;
  --head:clamp(52px, 7.6vh, 84px);--kpi:clamp(70px, 9.6vh, 110px);--gap:clamp(8px, 1.1vh, 14px);--foot:16px;--body-min:500px;
  --ctl:clamp(36px, 5vh, 50px)}
@@SIDEW@@
/* ---------- typography: condensed DIN family across the shell ---------- */
.stApp, .stApp button, .stApp input, .stApp textarea, .stApp label, .stApp p, .stApp div, .stApp li,
.stApp span:not([data-testid="stIconMaterial"]):not(.ms){font-family:var(--ff) !important}

/* ---------- canvas: deep obsidian blue atmosphere, halftone world behind the header ---------- */
html, body{background:#040A14 !important}
.stApp{background:
   radial-gradient(ellipse 60% 42% at 46% -8%, rgba(13,34,64,0.95) 0%, rgba(9,24,47,0.55) 45%, rgba(4,10,20,0) 75%),
   radial-gradient(ellipse 40% 30% at 92% 4%, rgba(14,165,233,0.10) 0%, rgba(14,165,233,0) 70%),
   linear-gradient(180deg, #09182F 0%, #060F1F 38%, #040A14 100%) !important;background-attachment:fixed !important}
[data-testid="stMain"]::before{content:"";position:fixed;left:calc(var(--side-w) + 8vw);top:-40px;width:min(1180px,62vw);height:clamp(180px, 28vh, 300px);
  pointer-events:none;z-index:0;opacity:.55;background:url(@@ASSET@@/hdr_map.png) no-repeat 40% 18%/100% auto;
  -webkit-mask-image:linear-gradient(90deg, transparent 0%, #000 22%, #000 62%, transparent 92%), linear-gradient(180deg, #000 30%, transparent 72%);
  -webkit-mask-composite:source-in;mask-image:linear-gradient(90deg, transparent 0%, #000 22%, #000 62%, transparent 92%), linear-gradient(180deg, #000 30%, transparent 72%);
  mask-composite:intersect}
[data-testid="stMain"]::after{content:"";position:fixed;left:calc(var(--side-w) + 46%);top:-30px;width:2px;height:clamp(110px, 16vh, 170px);pointer-events:none;z-index:0;
  transform:rotate(38deg);transform-origin:top;background:linear-gradient(180deg, rgba(186,230,253,0) 0%, rgba(186,230,253,.95) 55%, rgba(186,230,253,0) 100%);
  box-shadow:0 0 14px 2px rgba(56,189,248,.55)}
[data-testid="stMainBlockContainer"]{position:relative;z-index:1}

/* ---------- sidebar: flex column (brand + 7 nav items on top, re-toned globe in the space left below) ---------- */
section[data-testid="stSidebar"]{background:
   url(@@ASSET@@/side_sheen.png) no-repeat 0 0/100% auto,
   linear-gradient(180deg, #0A172E 0%, #07111F 46%, #050B16 100%) !important;
  border-right:1px solid rgba(56,189,248,.22) !important;border-image:none !important;
  box-shadow:inset -1px 0 0 rgba(255,255,255,.03), 1px 0 0 rgba(0,0,0,.6), 6px 0 28px rgba(0,0,0,.55)}
section[data-testid="stSidebar"]::after{display:none !important;content:none !important}
[data-testid="stSidebarContent"]{display:flex !important;flex-direction:column !important;height:100% !important;overflow:hidden !important}
[data-testid="stSidebarHeader"]{flex:0 0 auto !important}
[data-testid="stSidebarUserContent"]{flex:1 1 auto !important;min-height:0 !important;display:flex !important;flex-direction:column !important;
  padding:clamp(4px, 1vh, 14px) 12px 0 !important;overflow:hidden !important}
[data-testid="stSidebarUserContent"] > div{flex:1 1 auto !important;min-height:0 !important;display:flex !important;flex-direction:column !important}
[data-testid="stSidebarUserContent"] > div > [data-testid="stVerticalBlock"]{flex:1 1 auto !important;min-height:0 !important;gap:clamp(4px, .9vh, 10px) !important}
/* Globe: flex-fills ALL remaining height directly under "Analysis" (tight ~16px gap), edge-to-edge across the rail */
[data-testid="stSidebar"] [data-testid="stElementContainer"]:has(.side-globe){flex:1 1 auto !important;min-height:110px !important;display:flex !important;
  flex-direction:column !important;overflow:visible !important;margin:8px 0 0 !important;position:relative !important;
  width:100% !important;max-width:none !important;align-self:stretch !important}
[data-testid="stSidebar"] [data-testid="stElementContainer"]:has(.side-globe) > [data-testid="stHtml"]{flex:1 1 auto !important;width:100% !important;display:flex !important;
  flex-direction:column !important;min-height:0 !important}
.side-globe{position:absolute;inset:0 -22px 0 -22px;pointer-events:none;z-index:0;opacity:.96;
  background:url(@@ASSET@@/globe.png) no-repeat center top/cover;
  -webkit-mask-image:linear-gradient(to bottom, transparent 0, #000 18px, #000 100%);mask-image:linear-gradient(to bottom, transparent 0, #000 18px, #000 100%)}
.brand{border-bottom:0 !important;padding:clamp(2px, .6vh, 6px) 0 2px !important;margin:0 0 clamp(4px, 1.4vh, 16px) !important;position:relative}
.brand::before{content:"";position:absolute;left:50%;top:clamp(40px, 4.2vw, 64px);width:130px;height:24px;transform:translateX(-50%);pointer-events:none;
  background:radial-gradient(ellipse 50% 50% at 50% 50%, rgba(56,189,248,.30) 0%, rgba(56,189,248,0) 70%)}
.brand::after{display:none !important}
.brand .aegis-logo{height:clamp(48px, 4.5vw, 72px) !important;max-width:clamp(66px, 6.4vw, 104px) !important;width:auto !important;position:relative}
.brand-name{font-size:clamp(17px, 1.45vw, 26px) !important;font-weight:600 !important;letter-spacing:.14em !important;margin:clamp(3px, .5vh, 7px) 0 0 .14em !important;
  line-height:1 !important;background:none !important;color:#F8FAFC !important;-webkit-text-fill-color:#F8FAFC !important}
.brand-sub{color:#94A3B8 !important;font-size:clamp(10.5px, .78vw, 13px) !important;font-weight:300 !important;white-space:nowrap !important;line-height:1.2 !important;margin-top:4px !important}
div.st-key-side_toggle{opacity:.55} div.st-key-side_toggle:hover{opacity:1}
div.st-key-nav [data-testid="stRadioGroup"]{gap:clamp(2px, .5vh, 6px) !important}
div.st-key-nav label[data-testid="stRadioOption"]{width:100% !important;box-sizing:border-box;min-height:clamp(30px, 3.8vh, 42px) !important;padding:0 12px !important;
  border-radius:9px !important;gap:clamp(10px, .9vw, 14px) !important;color:#E2E8F0 !important;
  border:1px solid transparent !important;border-left:3px solid transparent !important;position:relative}
div.st-key-nav label[data-testid="stRadioOption"] p{font-size:clamp(13.5px, 1.05vw, 17px) !important;font-weight:330 !important;letter-spacing:.005em}
div.st-key-nav label[data-testid="stRadioOption"]::before{font-size:clamp(19px, 1.35vw, 23px) !important;width:clamp(19px, 1.35vw, 23px) !important;height:clamp(19px, 1.35vw, 23px) !important;
  color:#CBD5E1 !important;font-variation-settings:'FILL' 1,'wght' 500,'GRAD' 0,'opsz' 24 !important}
div.st-key-nav label[data-testid="stRadioOption"]:hover{background:linear-gradient(90deg, rgba(56,189,248,.12), rgba(56,189,248,.03)) !important;
  border-color:rgba(56,189,248,.18) !important;border-left-color:rgba(56,189,248,.35) !important}
div.st-key-nav label[data-testid="stRadioOption"]:has(input:checked){
  background:linear-gradient(90deg, rgba(14,165,233,0.28) 0%, rgba(56,189,248,0.08) 100%) !important;
  border:1px solid rgba(56,189,248,0.58) !important;border-left:3px solid #38BDF8 !important;color:#FFFFFF !important;
  box-shadow:0 0 16px rgba(56,189,248,.22), 0 6px 16px rgba(0,0,0,.40), inset 0 1px 0 rgba(255,255,255,.12) !important}
div.st-key-nav label[data-testid="stRadioOption"]:has(input:checked) p{font-weight:500 !important;color:#FFFFFF !important}
div.st-key-nav label[data-testid="stRadioOption"]:has(input:checked)::before{color:#38BDF8 !important}

/* ---------- header: tapered electric-cyan rule, fluid title, tracked subtitle (always visible) ---------- */
.ttl-wrap{padding-left:clamp(14px, 1.3vw, 24px) !important;gap:clamp(3px, .5vh, 7px) !important;min-width:0}
.ttl-wrap::before{left:0 !important;top:-2px !important;bottom:-2px !important;width:2px !important;
  background:linear-gradient(180deg, rgba(56,189,248,0) 0%, #7DD3FC 25%, #38BDF8 70%, rgba(56,189,248,0) 100%) !important;
  box-shadow:0 0 10px 1px rgba(56,189,248,.60)}
.ttl{font-size:clamp(18px, 1.55vw, 24px) !important;font-weight:500 !important;letter-spacing:0 !important;line-height:1.05 !important;color:#F8FAFC !important;white-space:nowrap}
.ttl .acc{background:none !important;color:#38BDF8 !important;-webkit-text-fill-color:#38BDF8 !important}
.stApp .sub{display:block !important;font-size:clamp(9.5px, .72vw, 12px) !important;font-weight:400 !important;letter-spacing:.24em !important;color:#7D94B2 !important;
  white-space:nowrap !important;overflow:visible !important}
div.st-key-hdr [data-testid="stHorizontalBlock"]{gap:clamp(8px, .8vw, 14px) !important}
@media (min-width: 1180px){
  div.st-key-hdr [data-testid="stColumn"]:first-child{min-width:clamp(250px, 24vw, 420px) !important}
  div.st-key-hdr [data-testid="stColumn"]:nth-child(2){flex:0 1 clamp(262px, 20.5vw, 360px) !important;min-width:240px !important}
}
div.st-key-q [data-testid="stTextInputRootElement"], div.st-key-hdr [data-testid="stPopoverButton"], div.st-key-pop_date [data-testid="stPopoverButton"],
div.st-key-hdr_reset button{
  height:var(--ctl) !important;min-height:var(--ctl) !important;border-radius:clamp(11px, 1vw, 16px) !important;
  background:linear-gradient(180deg, rgba(20,36,62,.80), rgba(7,14,28,.90)) padding-box, @@RIM@@ border-box !important;
  border:1px solid transparent !important;box-shadow:0 8px 20px rgba(0,0,0,.45), inset 0 1px 0 rgba(255,255,255,.08) !important}
div.st-key-q [data-testid="stTextInputRootElement"]:hover, div.st-key-hdr [data-testid="stPopoverButton"]:hover{
  background:linear-gradient(180deg, rgba(24,46,80,.88), rgba(9,18,34,.94)) padding-box, @@RIM_HI@@ border-box !important}
div.st-key-q [data-testid="stTextInputRootElement"]::before{font-size:clamp(18px, 1.3vw, 23px) !important;width:clamp(18px, 1.3vw, 23px) !important;
  height:clamp(18px, 1.3vw, 23px) !important;left:clamp(10px, .9vw, 16px) !important;color:#E2E8F0 !important}
div.st-key-q input{font-size:clamp(12px, .85vw, 15px) !important;padding-left:clamp(34px, 2.6vw, 48px) !important}
div.st-key-hdr [data-testid="stPopoverButton"] p{font-size:clamp(12.5px, .9vw, 16px) !important;font-weight:400 !important;color:#FFFFFF !important;white-space:nowrap !important}
div.st-key-hdr [data-testid="stPopoverButton"] span[data-testid="stIconMaterial"]{font-size:clamp(18px, 1.25vw, 23px) !important;color:#E2E8F0 !important}
div.st-key-hdr [data-testid="stPopoverButton"]{padding:0 clamp(9px, .9vw, 18px) !important}
div.st-key-pop_gov [data-testid="stPopoverButton"], div.st-key-pop_gear [data-testid="stPopoverButton"]{width:var(--ctl) !important;padding:0 !important;border-radius:50% !important}
div.st-key-pop_gov [data-testid="stPopoverButton"] span[data-testid="stIconMaterial"], div.st-key-pop_gear [data-testid="stPopoverButton"] span[data-testid="stIconMaterial"]{color:#38BDF8 !important}

/* ---------- KPI cards: smoked glass, cyan-steel rims, per-card specular bevel, re-toned medallions ---------- */
.kpis{gap:clamp(10px, 1vw, 18px) !important}
.kpi{display:grid !important;grid-template-columns:auto minmax(0, 1fr) auto;grid-template-rows:minmax(0, 1fr) auto auto auto minmax(0, 1fr);align-content:stretch;align-items:center;
  gap:0 clamp(8px, .8vw, 16px) !important;border-radius:clamp(10px, .8vw, 14px) !important;padding:0 clamp(10px, 1vw, 18px) !important;
  border:1px solid transparent !important;background:@@GLASS@@ padding-box, @@RIM@@ border-box !important;
  box-shadow:0 14px 30px rgba(0,0,0,.55), inset 0 1px 0 rgba(255,255,255,.08), inset 0 0 34px rgba(56,120,200,.10) !important}
.kpi::before{top:0 !important;left:8% !important;right:30% !important;height:1px !important}
.kpi.kpi-inc::before{background:linear-gradient(90deg, rgba(56,189,248,0), rgba(56,189,248,.95), rgba(56,189,248,0)) !important}
.kpi.kpi-grp::before{background:linear-gradient(90deg, rgba(167,139,250,0), rgba(167,139,250,.95), rgba(167,139,250,0)) !important}
.kpi.kpi-cas::before{background:linear-gradient(90deg, rgba(45,212,191,0), rgba(45,212,191,.95), rgba(45,212,191,0)) !important}
.kpi.kpi-fat::before{background:linear-gradient(90deg, rgba(244,63,94,0), rgba(244,63,94,.95), rgba(244,63,94,0)) !important}
.kpi.kpi-inc{box-shadow:0 14px 30px rgba(0,0,0,.55), inset 0 1px 0 rgba(255,255,255,.08), inset 40px 0 50px -30px rgba(56,189,248,.16) !important}
.kpi.kpi-grp{box-shadow:0 14px 30px rgba(0,0,0,.55), inset 0 1px 0 rgba(255,255,255,.08), inset 40px 0 50px -30px rgba(167,139,250,.16) !important}
.kpi.kpi-cas{background:@@GLASS@@ padding-box, @@RIM@@ border-box !important;
  box-shadow:0 14px 30px rgba(0,0,0,.55), inset 0 1px 0 rgba(255,255,255,.08), inset 40px 0 50px -30px rgba(45,212,191,.16) !important}
.kpi.kpi-fat{box-shadow:0 14px 30px rgba(0,0,0,.55), inset 0 1px 0 rgba(255,255,255,.08), inset 40px 0 50px -30px rgba(244,63,94,.16) !important}
.kpi::after{content:"" !important;position:absolute !important;right:-1px !important;bottom:-1px !important;left:auto !important;top:auto !important;width:90px !important;height:46px !important;
  border-radius:0 0 14px 0 !important;pointer-events:none;background:radial-gradient(ellipse 70% 60% at 100% 100%, rgba(125,211,252,.24) 0%, rgba(125,211,252,0) 70%) !important}
.kpi-i.medal{grid-column:1;grid-row:1 / -1;align-self:center;width:clamp(36px, 3.4vw, 70px) !important;height:clamp(36px, 3.4vw, 70px) !important;box-shadow:none !important;border-radius:0 !important}
.kpi-i.medal img{width:100% !important;height:100% !important}
.kpi-i.medal.inc img{content:url(@@ASSET@@/kpi_inc.png)} .kpi-i.medal.grp img{content:url(@@ASSET@@/kpi_grp.png)}
.kpi-i.medal.cas img{content:url(@@ASSET@@/kpi_cas.png)} .kpi-i.medal.fat img{content:url(@@ASSET@@/kpi_fat.png)}
.kpi-b{display:contents !important}
.kpi-v{grid-column:2;grid-row:2;font-size:clamp(20px, 1.85vw, 30px) !important;font-weight:500 !important;letter-spacing:0 !important;color:#FFFFFF !important;line-height:1.05 !important}
.kpi-l{grid-column:2;grid-row:3;font-size:clamp(10.5px, .78vw, 14px) !important;font-weight:300 !important;color:#CBD5E1 !important;margin-top:2px !important;
  overflow:visible !important;text-overflow:clip !important;white-space:nowrap !important}
.kpi-d{grid-column:3;grid-row:2 / span 2;gap:clamp(2px, .4vh, 6px) !important}
.kpi-pill{font-size:clamp(11px, .8vw, 15px) !important;font-weight:500 !important} .kpi-pill.down{color:@@GREEN@@ !important} .kpi-pill.up{color:#FB7185 !important}
.dl-c{font-size:clamp(9.5px, .66vw, 12.5px) !important;color:#94A3B8 !important;font-weight:300 !important}
.kpi-split{grid-column:2 / span 2;grid-row:4;margin-top:clamp(2px, .4vh, 6px) !important;gap:3px !important;min-width:0}
.kpi-sbar{height:3px !important;background:rgba(255,255,255,.08) !important;box-shadow:none !important}
.kpi-sbar i.f{background:linear-gradient(90deg,#BE123C,#F43F5E) !important} .kpi-sbar i.w{background:linear-gradient(90deg,#14B8A6,#2DD4BF) !important}
.kpi-stxt{font-size:clamp(10px, .7vw, 12.5px) !important;color:#CBD5E1 !important;font-weight:300 !important;overflow:visible !important;text-overflow:clip !important}
.kpi-stxt .sf b{color:#F43F5E !important;font-weight:500 !important} .kpi-stxt .sw b{color:#2DD4BF !important;font-weight:500 !important}
.kpi-stxt .w-long{display:inline !important} .kpi-stxt .w-short{display:none !important}

/* ---------- native panels & popovers share the same glass ---------- */
div[class*="st-key-p_"]:not(.st-key-p_overview_cmd):not(.st-key-p_tactical_cmd){border-radius:14px !important;
  background:@@GLASS@@ padding-box, @@RIM@@ border-box !important;box-shadow:0 14px 30px rgba(0,0,0,.55), inset 0 1px 0 rgba(255,255,255,.08) !important}
[data-testid="stPopoverBody"]{border-radius:14px !important;background:linear-gradient(165deg, rgba(20,36,62,.97), rgba(6,12,24,.985)) padding-box, @@RIM@@ border-box !important}
button[data-testid^="stBaseButton-primary"]{background:@@SEG_ON@@ !important;border:1px solid rgba(125,211,252,.50) !important}
[data-testid="stSlider"] [role="slider"]{background:@@SEG_ON@@ !important;border:1px solid rgba(125,211,252,.6) !important}
.foot{color:#7D8EA8 !important;font-size:clamp(9.5px, .6vw, 11px) !important}

/* ---------- short screens (Windows 125-150 % scaling): scroll instead of clipping panels ---------- */
@media (min-width: 1180px) and (max-height: 679px){
  [data-testid="stMain"]{overflow-y:auto !important}
  [data-testid="stMainBlockContainer"]{height:auto !important;min-height:100vh !important;overflow:visible !important}
  [data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"]{height:auto !important}
  div.st-key-body{height:var(--body-min) !important}
}
"""

_COLLAPSED = ".side-globe{display:none !important}"
_CSS_COMMENT_RE = re.compile(r"/\*.*?\*/", re.S)
_CSS_WS_RE = re.compile(r"\s+")


def _fill(css: str) -> str:
    for k, v in {"FONT": FONT, "ASSET": ASSET, "RIM_HI": RIM_HI, "RIM": RIM, "GLASS": GLASS, "GREEN": GREEN, "SEG_ON": SEG_ON}.items():
        css = css.replace(f"@@{k}@@", v)
    return _CSS_WS_RE.sub(" ", _CSS_COMMENT_RE.sub("", css)).strip()


@functools.lru_cache(maxsize=4)
def shell_block(side_collapsed: bool = False) -> str:
    """Third <style> block for the dark shell (sidebar, header, KPI cards, controls)."""
    css = _SHELL.replace("@@SIDEW@@", ":root{--side-w:64px}" if side_collapsed else "")
    return f"<style>{_fill(css)}{_COLLAPSED if side_collapsed else ''}</style>"


def side_globe_html() -> str:
    """Sidebar globe as a real layout element (flex child under the nav): it can only occupy the free space below it."""
    return '<div class="side-globe" role="presentation" aria-hidden="true"></div>'


_FRAME = r"""
  html,body,button,input,select,textarea,table{font-family:@@FONT@@ !important}
  .panel{border-radius:14px !important;background:@@GLASS@@ padding-box, @@RIM@@ border-box !important;border:1px solid transparent !important;
    box-shadow:0 14px 30px rgba(0,0,0,0.55), 0 3px 14px -4px rgba(56,189,248,0.22), inset 0 1px 0 rgba(255,255,255,0.10), inset 0 -1px 0 rgba(125,211,252,0.20), inset 0 0 46px rgba(56,120,200,0.08) !important}
  .panel:hover{background:@@GLASS@@ padding-box, @@RIM_HI@@ border-box !important}
  .panel::before{content:"" !important;position:absolute !important;top:0 !important;left:4% !important;right:auto !important;width:38% !important;height:1px !important;z-index:3 !important;
    pointer-events:none;background:linear-gradient(90deg, rgba(255,255,255,0), rgba(255,255,255,0.70), rgba(255,255,255,0)) !important}
  .panel::after{content:"" !important;position:absolute !important;left:auto !important;top:auto !important;right:-1px !important;bottom:-1px !important;width:140px !important;height:70px !important;
    border-radius:0 0 14px 0 !important;z-index:3 !important;pointer-events:none;
    background:radial-gradient(ellipse 70% 60% at 100% 100%, rgba(125,211,252,0.22) 0%, rgba(125,211,252,0) 70%) !important}
  .phdr{border-bottom:0 !important;background:none !important;padding:clamp(6px, 1.4vh, 12px) clamp(10px, 1.4vw, 18px) clamp(3px, .6vh, 6px) !important}
  .pttl{font-size:clamp(14px, 1.6vw, 20px) !important;font-weight:500 !important;letter-spacing:0 !important;color:#FFFFFF !important;gap:clamp(6px, .8vw, 10px) !important}
  .pttl .mi{width:clamp(16px, 1.7vw, 22px) !important;height:clamp(16px, 1.7vw, 22px) !important}
  .psub{font-size:clamp(10.5px, 1.05vw, 12.5px) !important;color:#94A3B8 !important;font-weight:300 !important}
  .seg{background:rgba(6,12,24,0.80) !important;border:1px solid rgba(125,160,210,0.26) !important;border-radius:999px !important;padding:2px !important;
    box-shadow:inset 0 1px 2px rgba(0,0,0,0.6) !important}
  .seg button{font-size:clamp(11px, 1.2vw, 15px) !important;font-weight:350 !important;padding:clamp(2px, .5vh, 5px) clamp(8px, 1vw, 15px) !important;border-radius:999px !important;color:#E2E8F0 !important}
  .seg button.on, .seg.blue button.on, #segBar button.on{background:@@SEG_ON@@ !important;color:#FFFFFF !important;font-weight:500 !important;
    border:1px solid rgba(125,211,252,0.50) !important;box-shadow:0 0 12px rgba(56,189,248,0.40), inset 0 1px 0 rgba(255,255,255,0.35) !important}
  .tip{border-radius:12px !important}
"""


_B2 = r"""
  html,body,button,input,select,textarea,table{font-family:@@FONT@@ !important}
  @@CARDS@@{border-radius:14px !important;border:1px solid transparent !important;
    background:linear-gradient(90deg, rgba(255,255,255,0) 3%, rgba(255,255,255,0.62) 18%, rgba(255,255,255,0) 44%) top left / 100% 1px no-repeat padding-box,
      @@GLASS@@ padding-box, @@RIM@@ border-box !important;
    box-shadow:0 14px 30px rgba(0,0,0,0.55), 0 3px 14px -4px rgba(56,189,248,0.20), inset 0 1px 0 rgba(255,255,255,0.08),
      inset 0 -1px 0 rgba(125,211,252,0.16), inset 0 0 46px rgba(56,120,200,0.08) !important}
  @@CARDS_HOVER@@{background:linear-gradient(90deg, rgba(255,255,255,0) 3%, rgba(255,255,255,0.62) 18%, rgba(255,255,255,0) 44%) top left / 100% 1px no-repeat padding-box,
      @@GLASS@@ padding-box, @@RIM_HI@@ border-box !important}
  @@HEADERS@@{background:none !important;border-bottom-color:transparent !important}
  @@TITLES@@{font-size:clamp(13.5px, 1.32vw, 19px) !important;font-weight:500 !important;letter-spacing:0 !important;color:#FFFFFF !important;
    display:inline-flex !important;align-items:center !important;gap:clamp(6px, .6vw, 9px) !important;text-transform:none}
  @@TITLES_BEFORE@@{display:none !important;content:none !important}
  .mi{display:inline-block;flex:none;width:clamp(15px, 1.4vw, 21px);height:clamp(15px, 1.4vw, 21px);filter:drop-shadow(0 0 4px rgba(56,189,248,0.45))}
  @@SUBS@@{color:#94A3B8 !important;font-weight:300 !important}
  .seg{background:rgba(6,12,24,0.80) !important;border:1px solid rgba(125,160,210,0.26) !important;border-radius:999px !important;padding:2px !important;
    box-shadow:inset 0 1px 2px rgba(0,0,0,0.6) !important}
  .seg button{border-radius:999px !important;color:#E2E8F0 !important;font-weight:400 !important}
  .seg button.on{background:@@SEG_ON@@ !important;color:#FFFFFF !important;font-weight:500 !important;
    box-shadow:0 0 12px rgba(56,189,248,0.40), inset 0 0 0 1px rgba(125,211,252,0.50), inset 0 1px 0 rgba(255,255,255,0.35) !important}
"""


def batch2_css(cards: str, headers: str, titles: str, subs: str = "", extra: str = "") -> str:
    """Batch 1 obsidian-glass panel kit for the Pages 3-7 cockpits (dark only), keyed on each cockpit's own class names.

    The specular top catch is a 1px background layer (no pseudo-elements), so cockpits that already use ::before/::after keep them.
    """
    def each(sel: str, suffix: str) -> str:
        return ",".join(f"{s.strip()}{suffix}" for s in sel.split(",") if s.strip())
    css = (_B2.replace("@@CARDS_HOVER@@", each(cards, ":hover")).replace("@@CARDS@@", cards)
           .replace("@@HEADERS@@", headers).replace("@@TITLES_BEFORE@@", each(titles, "::before")).replace("@@TITLES@@", titles)
           .replace("@@SUBS@@", subs or "._no_sub"))
    return _fill(css + extra)


@functools.lru_cache(maxsize=1)
def frame_css() -> str:
    """Panel chrome + typography for iframe cockpits (dark mode)."""
    return _fill(_FRAME)
