"""Look and feel: page styling, clothing illustrations, headers, callouts and chart styling."""
import base64
from pathlib import Path

import streamlit as st

ASSETS = Path(__file__).parent / "assets"

NAVY, INK, MUTED, LINE, PAPER, SAND = "#1f3a5f", "#1d1d1f", "#5f5b55", "#e3ddd3", "#fbfaf7", "#f1ede6"
BLUE, ORANGE, AQUA, YELLOW, GREY = "#257de0", "#f47230", "#00b894", "#f2a600", "#9c9c9c"
TYPE_COLORS = {"a": BLUE, "b": ORANGE, "c": AQUA, "d": YELLOW}
TYPE_NAMES = {"a": "Type a: most common format", "b": "Type b: busiest, smallest baskets",
              "c": "Type c: mid-size format", "d": "Type d: fewer shoppers, biggest baskets"}

CSS = f"""
<style>
html, body, [class*="css"] {{ font-family: "Inter", "Helvetica Neue", Arial, sans-serif; }}
.block-container {{ padding-top: 2.2rem; padding-bottom: 4rem; max-width: 1280px; }}
h1, h2, h3, h4 {{ color: {INK}; letter-spacing: -0.01em; }}
h2 {{ font-size: 1.55rem !important; font-weight: 700 !important; margin-top: 2.4rem !important;
      padding-bottom: .45rem; border-bottom: 2px solid {LINE}; }}
h3 {{ font-size: 1.15rem !important; font-weight: 650 !important; margin-top: 1.6rem !important; }}
p, li {{ font-size: 1rem; line-height: 1.6; color: {INK}; }}
[data-testid="stHeaderActionElements"] {{ display: none; }}
[data-testid="stSidebar"] {{ background: {SAND}; border-right: 1px solid {LINE}; }}
[data-testid="stSidebar"] h1 {{ font-size: 1.35rem !important; }}
.stTabs [data-baseweb="tab-list"] {{ gap: 0; border-bottom: 1px solid {LINE}; }}
.stTabs [data-baseweb="tab"] {{ padding: .7rem 1.4rem; color: {MUTED}; }}
.stTabs [data-baseweb="tab"] p {{ font-size: 1.05rem; font-weight: 650; }}
.stTabs [aria-selected="true"] {{ color: {NAVY}; }}
[data-testid="stMetric"] {{ background: #fff; border: 1px solid {LINE}; border-radius: 6px; padding: .9rem 1rem; }}
[data-testid="stMetricLabel"] p {{ font-size: .85rem; color: {MUTED}; text-transform: uppercase; letter-spacing: .04em; }}
[data-testid="stMetricValue"] {{ font-size: 1.7rem; color: {INK}; }}
.hero {{ display: flex; align-items: center; justify-content: space-between; gap: 2rem;
        background: {SAND}; border: 1px solid {LINE}; border-radius: 8px; padding: 1.4rem 1.8rem; margin: .4rem 0 1.4rem; }}
.hero .eyebrow {{ font-size: .78rem; font-weight: 700; letter-spacing: .12em; text-transform: uppercase; color: {NAVY}; }}
.hero h1 {{ font-size: 2rem; margin: .25rem 0 .4rem; padding: 0; line-height: 1.2; }}
.hero p {{ color: {MUTED}; margin: 0; max-width: 46rem; }}
.hero img, .hero svg {{ flex: 0 0 auto; height: 150px; }}
.hero.compact {{ padding: 1rem 1.6rem; }}
.hero.compact h1 {{ font-size: 1.6rem; }}
.hero.compact svg, .hero.compact img {{ height: 100px; }}
.note {{ border-left: 4px solid {NAVY}; background: #fff; padding: .8rem 1.1rem; border-radius: 0 6px 6px 0;
        margin: .6rem 0 1.2rem; }}
.note.take {{ border-left-color: {ORANGE}; }}
.note .lbl {{ font-size: .75rem; font-weight: 700; letter-spacing: .1em; text-transform: uppercase; color: {MUTED};
             display: block; margin-bottom: .2rem; }}
.note p {{ margin: 0; }}
.howto {{ color: {MUTED}; font-size: .9rem; margin: .2rem 0 1.4rem; }}
.def-grid {{ display: grid; grid-template-columns: 11rem 1fr; gap: .55rem 1.4rem; margin: .4rem 0 1rem; }}
.def-grid .k {{ font-weight: 700; color: {NAVY}; }}
.def-grid .v {{ color: {INK}; }}
</style>
"""


def apply_css():
    st.markdown(CSS, unsafe_allow_html=True)


# ---------------- clothing illustrations (drawn here, no internet needed) ----------------
_SHAPES = {
    "tee": "M30,14 L42,10 Q50,18 58,10 L70,14 L88,30 L77,41 L70,36 L70,96 L30,96 L30,36 L23,41 L12,30 Z",
    "knit": "M30,14 L42,10 Q50,18 58,10 L70,14 L86,74 L76,76 L70,38 L70,96 L30,96 L30,38 L24,76 L14,74 Z",
    "dress": "M39,12 L45,10 Q50,16 55,10 L61,12 L62,38 L80,96 L20,96 L38,38 Z",
    "pants": "M31,16 L69,16 L73,96 L56,96 L50,44 L44,96 L27,96 Z",
    "coat": "M30,14 L42,10 L50,24 L58,10 L70,14 L84,80 L74,82 L70,40 L71,100 L29,100 L30,40 L26,82 L16,80 Z",
}


def _garment(kind, x, color, scale=1.0):
    hanger = (f'<path d="M50,0 q0,-6 5,-6 q5,0 5,5" fill="none" stroke="#8a8378" stroke-width="2"/>'
              f'<path d="M50,0 L50,4 L26,14 M50,4 L74,14" fill="none" stroke="#8a8378" stroke-width="2"/>')
    seam = ""
    if kind == "coat":
        seam = '<path d="M50,24 L50,100" stroke="#00000033" stroke-width="1.5"/>'
    if kind == "knit":
        seam = '<path d="M30,88 L70,88" stroke="#00000026" stroke-width="3"/>'
    return (f'<g transform="translate({x},18) scale({scale})">{hanger}'
            f'<path d="{_SHAPES[kind]}" fill="{color}" stroke="#00000022" stroke-width="1"/>{seam}</g>')


def rail_svg(items, width=420, height=150):
    """items: list of (kind, color). Draws garments hanging on a clothing rail."""
    step = (width - 40) / max(len(items), 1)
    g = "".join(_garment(k, 20 + i * step + (step - 100) / 2, c) for i, (k, c) in enumerate(items))
    return (f'<svg viewBox="0 0 {width} {height}" xmlns="http://www.w3.org/2000/svg" role="img" '
            f'aria-label="Clothing on a rail">'
            f'<line x1="6" y1="12" x2="{width - 6}" y2="12" stroke="#8a8378" stroke-width="4" stroke-linecap="round"/>'
            f'{g}</svg>')


PAGE_ART = {
    "home": [("tee", "#d9d3c7"), ("knit", NAVY), ("dress", "#c96f4a"), ("pants", "#3f5e47"), ("tee", "#ece8df")],
    "define": [("coat", "#6b7f99"), ("tee", "#ece8df"), ("pants", NAVY)],
    "measure": [("knit", "#c9b48a"), ("tee", "#d0dde9"), ("knit", "#7a3b3b")],
    "analyze": [("dress", "#3f5e47"), ("tee", "#f0e3cf"), ("coat", "#2d2d2d")],
    "improve": [("tee", "#e8c06a"), ("pants", "#5c6f84"), ("knit", "#ece8df")],
    "control": [("pants", "#2d2d2d"), ("tee", "#ffffff"), ("coat", "#9a6b4b")],
}


def _art(page):
    """Use a real photo from assets/<page>.jpg|png if present, else the drawn illustration."""
    for ext in ("jpg", "jpeg", "png", "webp"):
        p = ASSETS / f"{page}.{ext}"
        if p.exists():
            b64 = base64.b64encode(p.read_bytes()).decode()
            return f'<img src="data:image/{ext};base64,{b64}" style="border-radius:6px;object-fit:cover;width:260px" alt="">'
    return rail_svg(PAGE_ART[page], width=60 + 110 * len(PAGE_ART[page]))


def hero(page, eyebrow, title, subtitle, compact=False):
    cls = "hero compact" if compact else "hero"
    st.markdown(f'<div class="{cls}"><div><div class="eyebrow">{eyebrow}</div><h1>{title}</h1>'
                f'<p>{subtitle}</p></div>{_art(page)}</div>', unsafe_allow_html=True)


def note(text, label="In plain words", kind=""):
    st.markdown(f'<div class="note {kind}"><span class="lbl">{label}</span><p>{text}</p></div>',
                unsafe_allow_html=True)


def takeaway(text):
    note(text, "Key takeaway", "take")


def howto(text):
    st.markdown(f'<div class="howto"><b>How to read this:</b> {text}</div>', unsafe_allow_html=True)


def definitions(pairs):
    rows = "".join(f'<div class="k">{k}</div><div class="v">{v}</div>' for k, v in pairs)
    st.markdown(f'<div class="def-grid">{rows}</div>', unsafe_allow_html=True)


def style(fig, title=None, legend_title=None, height=400):
    """Common chart styling: plain fonts, light grid, legend always shown above the plot."""
    for tr in fig.data:
        if tr.name in (None, ""):
            tr.name = "Value"
        tr.showlegend = True
    fig.update_layout(
        title=dict(text=title, x=0, xanchor="left", font=dict(size=16, color=INK)) if title else None,
        font=dict(family="Inter, Helvetica Neue, Arial, sans-serif", size=13, color=INK),
        paper_bgcolor="#ffffff", plot_bgcolor="#ffffff", height=height,
        margin=dict(l=10, r=20, t=100 if title else 50, b=10),
        legend=dict(orientation="h", yanchor="bottom", y=1.01, xanchor="left", x=0,
                    title=dict(text=legend_title + ":" if legend_title else "", side="left"), bgcolor="rgba(0,0,0,0)"),
        hoverlabel=dict(bgcolor="#ffffff", font_size=13),
    )
    fig.update_xaxes(showgrid=False, linecolor=LINE, ticks="outside", tickcolor=LINE)
    fig.update_yaxes(gridcolor="#efebe4", zerolinecolor=LINE)
    return fig


FEATURE_NAMES = {
    "StoreMeanSales": "Store's usual sales level", "Promo": "Promotion day", "DayOfWeek": "Day of week",
    "StorePromoRatio": "Store's usual promo response", "Day": "Day of month", "CompetitionDistance": "Competitor distance",
    "StoreMeanCustomers": "Store's usual footfall", "StoreType": "Store type", "CompetitionOpenMonths": "Months since competitor opened",
    "Assortment": "Assortment", "Month": "Month", "WeekOfYear": "Week of year", "Year": "Year",
    "SchoolHoliday": "School holiday", "StateHoliday": "State holiday", "Promo2": "Joined Promo2",
    "Promo2Active": "Promo2 month",
}
