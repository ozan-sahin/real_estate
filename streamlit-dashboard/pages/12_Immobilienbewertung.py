import pandas as pd
import altair as alt
import streamlit as st
import brw
import html
import requests
import re

# =========================================================
# PAGE CONFIG
# =========================================================

st.set_page_config(
    page_title="Immobilienbewertung",
    page_icon="🏠",
    layout="wide",
    initial_sidebar_state="expanded",
)

USE_BORIS_BRW = True
USE_BORIS_IMRW = True

#@st.cache_data(show_spinner=False, ttl=3600)
def lookup_all(query: str):
    geo, boden, immo, boden_err, immo_err = None, [], [], None, None
    try:
        geo = brw.geocode(query)
    except Exception as e:
        return geo, boden, immo, f"Geocoding failed: {e}", immo_err
    if not geo:
        return geo, boden, immo, boden_err, immo_err

    if USE_BORIS_BRW:
        try:
            boden = brw.parse_brw(brw.identify(geo["lat"], geo["lon"], "boden"), geo)
        except Exception as e:
            boden_err = str(e)
            if isinstance(e, requests.ConnectionError):  # same host, don't wait twice
                return geo, boden, immo, boden_err, "Skipped: server not reachable"
    if USE_BORIS_IMRW:
        try:
            immo = brw.parse_immo(brw.identify(geo["lat"], geo["lon"], "immo"))
        except Exception as e:
            immo_err = str(e)
    return geo, boden, immo, boden_err, immo_err
    
GESAMTLEBEN = 80
FAIR_BAND_PCT = 5.0  # asking price within ±5% of value counts as "fair"

INK = "#FFFFFF"        # main text
BLUE = "#E694FF"       # accent (matches primaryColor)
SLATE = "#B8D4E8"      # secondary text
LINE = "#2A6489"       # borders and gridlines
SURFACE = "#08284A"    # card and table background
SURFACE_HEAD = "#0C3560"
GOOD = "#5DE0A6"
BAD = "#FF8A80"
NEUTRAL = "#8FB8D4"

# =========================================================
# STYLING
# =========================================================

st.markdown(
    f"""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600&display=swap');

    html, body, [class*="css"], .stMarkdown, button, input, label {{
        font-family: 'IBM Plex Sans', -apple-system, 'Segoe UI', sans-serif;
    }}
    #MainMenu, footer {{ visibility: hidden; }}
    header[data-testid="stHeader"] {{ background: transparent; }}
    .block-container {{ padding-top: 2rem; padding-bottom: 3rem; max-width: 1280px; }}

    section[data-testid="stSidebar"] .block-container {{ padding-top: 1.5rem; }}
    section[data-testid="stSidebar"] details {{
        border: 1px solid rgba(255,255,255,0.35); border-radius: 8px;
        background: rgba(0,23,43,0.28);
    }}

    .page-title {{
        font-size: 1.75rem; font-weight: 600; color: {INK};
        letter-spacing: -0.01em; margin: 0;
    }}
    .page-sub {{ color: {SLATE}; font-size: 0.95rem; margin: 0.25rem 0 1.5rem 0; }}

    .section-title {{
        font-size: 1.05rem; font-weight: 600; color: {INK};
        margin: 1.75rem 0 0.75rem 0;
    }}

    .card {{
        background: {SURFACE}; border: 1px solid {LINE}; border-radius: 10px;
        padding: 1rem 1.15rem; height: 100%;
    }}
    .card .label {{ color: {SLATE}; font-size: 0.82rem; margin-bottom: 0.35rem; }}
    .card .value {{
        color: {INK}; font-size: 1.55rem; font-weight: 600;
        font-variant-numeric: tabular-nums; letter-spacing: -0.01em;
    }}
    .card .sub {{
        font-size: 0.82rem; margin-top: 0.3rem; color: {SLATE};
        font-variant-numeric: tabular-nums;
    }}
    .card.accent {{ border-left: 4px solid {BLUE}; }}
    .card.good {{ border-left: 4px solid {GOOD}; }}
    .card.bad {{ border-left: 4px solid {BAD}; }}
    .card.neutral {{ border-left: 4px solid {NEUTRAL}; }}
    .tone-good {{ color: {GOOD}; font-weight: 500; }}
    .tone-bad {{ color: {BAD}; font-weight: 500; }}
    .tone-neutral {{ color: {SLATE}; font-weight: 500; }}

    .verdict {{
        border-radius: 10px; padding: 1.1rem 1.35rem; margin-bottom: 1.25rem;
        border: 1px solid; display: flex; justify-content: space-between;
        align-items: center; gap: 1.5rem; flex-wrap: wrap;
    }}
    .verdict.good {{ background: rgba(93,224,166,0.12); border-color: rgba(93,224,166,0.5); }}
    .verdict.bad {{ background: rgba(255,138,128,0.12); border-color: rgba(255,138,128,0.5); }}
    .verdict.neutral {{ background: rgba(255,255,255,0.06); border-color: {LINE}; }}
    .verdict .headline {{ font-size: 1.15rem; font-weight: 600; color: {INK}; }}
    .verdict .detail {{ color: {SLATE}; font-size: 0.9rem; margin-top: 0.2rem; }}
    .verdict .figure {{
        font-size: 1.6rem; font-weight: 600; font-variant-numeric: tabular-nums;
        text-align: right;
    }}
    .verdict.good .figure {{ color: {GOOD}; }}
    .verdict.bad .figure {{ color: {BAD}; }}
    .verdict.neutral .figure {{ color: {SLATE}; }}
    .verdict .figure small {{
        display: block; font-size: 0.8rem; font-weight: 400; color: {SLATE};
    }}

    table.tbl {{
        width: 100%; border-collapse: collapse; background: {SURFACE};
        border: 1px solid {LINE}; border-radius: 10px; overflow: hidden;
        font-size: 0.9rem;
    }}
    table.tbl th {{
        text-align: left; font-weight: 500; color: {SLATE}; background: {SURFACE_HEAD};
        padding: 0.65rem 1rem; border-bottom: 1px solid {LINE}; font-size: 0.82rem;
    }}
    table.tbl th.num, table.tbl td.num {{
        text-align: right; font-variant-numeric: tabular-nums;
    }}
    table.tbl td {{
        padding: 0.6rem 1rem; border-bottom: 1px solid rgba(255,255,255,0.08); color: {INK};
    }}
    table.tbl td.calc {{ color: {SLATE}; font-size: 0.84rem; }}
    table.tbl tr.sub td {{ background: rgba(255,255,255,0.05); font-weight: 500; }}
    table.tbl tr.total td {{
        background: rgba(230,148,255,0.16); font-weight: 600; border-bottom: none;
        border-top: 1px solid {LINE};
    }}
    table.tbl tr:last-child td {{ border-bottom: none; }}

    button[data-baseweb="tab"] {{ font-size: 0.95rem; font-weight: 500; }}
    div[data-baseweb="tab-list"] {{ gap: 0.5rem; border-bottom: 1px solid {LINE}; }}

    .note {{ color: {SLATE}; font-size: 0.82rem; margin-top: 0.75rem; line-height: 1.5; }}
    </style>
    """,
    unsafe_allow_html=True,
)

# =========================================================
# HELPERS
# =========================================================

def brw_label(h) -> str:
    return f'{h["layerName"]} – {h["current_brw"]}'

def imrw_label(it) -> str:
    return f'{pretty_layer(it["layerName"])} – {per_m2(imrw_value(it))}'

def sel_index(key: str, labels: list) -> int:
    """Selected index of a selectbox from session_state, whether it stores an index or the label text."""
    if not labels:
        return 0
    v = st.session_state.get(key, 0)
    if isinstance(v, int):
        return max(0, min(v, len(labels) - 1))
    return labels.index(v) if v in labels else 0
    
def eur(x: float, decimals: int = 0) -> str:
    """German-style currency: €1.234.567"""
    if x < 0:
        return "−" + eur(-x, decimals)
    s = f"{x:,.{decimals}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"€{s}"


def num(x: float, decimals: int = 0) -> str:
    s = f"{x:,.{decimals}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return s


def tone_for(diff_pct: float) -> str:
    """Asking price above value = unfavourable for a buyer."""
    if diff_pct > FAIR_BAND_PCT:
        return "bad"
    if diff_pct < -FAIR_BAND_PCT:
        return "good"
    return "neutral"


def card(label: str, value: str, sub: str = "", style: str = "") -> str:
    sub_html = f'<div class="sub">{sub}</div>' if sub else ""
    return (
        f'<div class="card {style}"><div class="label">{label}</div>'
        f'<div class="value">{value}</div>{sub_html}</div>'
    )


def diff_sub(diff: float, diff_pct: float) -> str:
    tone = tone_for(diff_pct)
    direction = "above value" if diff > 0 else "below value"
    sign = "+" if diff >= 0 else ""
    return (
        f'<span class="tone-{tone}">{sign}{diff_pct:.1f}%</span> '
        f"({eur(diff)} {direction})"
    )


def cards_row(cards: list[str]) -> None:
    cols = st.columns(len(cards))
    for col, html in zip(cols, cards):
        col.markdown(html, unsafe_allow_html=True)


def section(title: str) -> None:
    st.markdown(f'<div class="section-title">{title}</div>', unsafe_allow_html=True)

def parse_number(v):
    """'1.000 €/m²' -> 1000.0, '3000' -> 3000.0, '1.234,50' -> 1234.5; None if no number."""
    m = re.search(r"\d[\d.,]*", str(v))
    if not m:
        return None
    s = m.group(0).rstrip(".,")
    if "," in s:
        s = s.replace(".", "").replace(",", ".")
    elif re.fullmatch(r"\d{1,3}(\.\d{3})+", s):
        s = s.replace(".", "")
    try:
        return float(s)
    except ValueError:
        return None
        
def breakdown_table(rows: list[tuple], headers=("Position", "Calculation", "Amount")) -> None:
    """rows: (label, calc, amount_str, kind) with kind in '', 'sub', 'total'."""
    body = ""
    for label, calc, amount, kind in rows:
        body += (
            f'<tr class="{kind}"><td>{label}</td>'
            f'<td class="calc">{calc}</td><td class="num">{amount}</td></tr>'
        )
    head = (
        f"<tr><th>{headers[0]}</th><th>{headers[1]}</th>"
        f'<th class="num">{headers[2]}</th></tr>'
    )
    st.markdown(f'<table class="tbl">{head}{body}</table>', unsafe_allow_html=True)

def esc(value) -> str:
    return html.escape(str(value))


def spacer(height: str = "0.9rem") -> None:
    st.markdown(f"<div style='height:{height}'></div>", unsafe_allow_html=True)


def subtitle(text: str, size: str = "1rem") -> None:
    st.markdown(
        f"<div style='color:{INK};font-weight:600;font-size:{size};margin:0 0 0.6rem 0'>{esc(text)}</div>",
        unsafe_allow_html=True,
    )
    
def info_table(rows, headers=("Attribute", "Value")) -> None:
    body = "".join(
        f'<tr><td>{esc(k)}</td><td class="num">{esc(v)}</td></tr>' for k, v in rows
    )
    st.markdown(
        f'<table class="tbl"><tr><th>{esc(headers[0])}</th>'
        f'<th class="num">{esc(headers[1])}</th></tr>{body}</table>',
        unsafe_allow_html=True,
    )
    
def pick_row(rows, keywords, skip=()):
    """First (index, key, value) whose field name contains one of the keywords."""
    for i, (k, v) in enumerate(rows):
        if i not in skip and any(w in str(k).lower() for w in keywords):
            return i, k, v
    return None

def imrw_main(rows):
    """Headline Immobilienrichtwert row as (index, field, value); never returns None."""
    rows = list(rows)
    r = pick_row(rows, ["immobilienrichtwert", "imrw", "richtwert", "€/m"])
    if r:
        return r
    return (0, rows[0][0], rows[0][1]) if rows else (0, "Value", "–")

IMRW_WORDS = ["immobilienrichtwert", "imrw", "richtwert"]

def is_imrw(it) -> bool:
    if any(w in str(it["layerName"]).lower() for w in IMRW_WORDS):
        return True
    return any(
        any(w in str(k).lower() for w in IMRW_WORDS) and has_value(v)
        for k, v in it["rows"]
    )
    
def get_field(rows, name):
    """Value of the field whose name equals `name` (case-insensitive), else None."""
    for k, v in rows:
        if str(k).strip().lower() == name.lower():
            return v
    return None
    
def per_m2(v) -> str:
    s = str(v).strip()
    if not has_value(s):
        return "–"
    if "€" in s:
        return s
    try:
        return f"{num(float(s.replace(',', '.')))} €/m²"
    except ValueError:
        return f"{s} €/m²"

def imrw_value(it):
    v = get_field(list(it["rows"]), "IMRW")
    return v if v is not None else imrw_main(it["rows"])[2]

def pretty_layer(name) -> str:
    s = str(name)
    if s.lower().startswith("irw_"):
        s = s[4:]
    return s.replace("_", " ").capitalize()

def verdict_banner(value: float, label: str) -> None:
    diff = ask_price - value
    pct = diff / value * 100 if value > 0 else 0
    tone = tone_for(pct)
    if tone == "bad":
        headline = "Asking price is above the estimated value"
    elif tone == "good":
        headline = "Asking price is below the estimated value"
    else:
        headline = f"Asking price is within ±{FAIR_BAND_PCT:.0f}% of the estimated value"
    sign = "+" if diff >= 0 else ""
    st.markdown(
        f"""
        <div class="verdict {tone}">
            <div>
                <div class="headline">{headline}</div>
                <div class="detail">Asking price {eur(ask_price)} compared with {label} {eur(value)}</div>
            </div>
            <div class="figure">{sign}{pct:.1f}%<small>{eur(diff)}</small></div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    
def has_value(v) -> bool:
    return str(v).strip().lower() not in ("", "-", "–", "none", "nan", "n/a", "null")

# =========================================================
# SIDEBAR – ALL INPUTS
# =========================================================

with st.sidebar:
    st.markdown(f"<div class='page-title' style='font-size:1.2rem'>Inputs</div>", unsafe_allow_html=True)
    st.markdown("<div class='page-sub' style='margin-bottom:1rem'>Adjust the assumptions; results update instantly.</div>", unsafe_allow_html=True)

    with st.expander("Property", expanded=True):
        
        # ----
        address = st.text_input("Address or ZIP code",
                        placeholder="e.g. Bataverstraße 10, 41462 Neuss or 40213")
        ask_price = st.number_input(
            "Asking price (€)", min_value=0.0, value=595000.0, step=5000.0, format="%.0f"
        )
        herstellungsjahr = st.number_input(
            "Year built", min_value=1800, max_value=pd.Timestamp.now().year,
            value=2005, step=1,
        )
        a, b = st.columns(2)
        wohnflaeche = a.number_input("Living area (m²)", min_value=0.0, value=198.0, step=5.0)
        garage_flaeche = b.number_input("Garage (m²)", min_value=0.0, value=0.0, step=5.0)
        a, b = st.columns(2)
        grundstueck = a.number_input("Plot (m²)", min_value=0.0, value=420.0, step=10.0)

    # ---- lookup only on button click ----
    if st.button("Look up values", disabled=not address.strip()):
        with st.spinner("Looking up values…"):
            st.session_state["lookup"] = (address.strip(), lookup_all(address.strip()))
        st.session_state.pop("rw_sig", None)

    saved_address, result = st.session_state.get("lookup", (None, None))
    looked_up = result is not None and saved_address == address.strip()
    loc_geo, loc_boden, loc_immo, loc_boden_err, loc_immo_err = (
        result if looked_up else (None, [], [], None, None)
    )
    loc_error = loc_boden_err if loc_geo is None else None

    brw_hits = [h for h in loc_boden if has_value(h["current_brw"])]
    imrw_hits = [it for it in loc_immo if is_imrw(it)]

    # ---- fill the inputs when the address (or selected zone/layer) changes ----
    st.session_state.setdefault("brw_input", 860.0)
    st.session_state.setdefault("imrw_input", 3400.0)

    z_idx = sel_index("brw_zone", [brw_label(h) for h in brw_hits])
    l_idx = sel_index("imrw_layer", [imrw_label(it) for it in imrw_hits])
    sig = (address.strip(), z_idx, l_idx)

    if address.strip() and loc_geo is not None and st.session_state.get("rw_sig") != sig:
        if brw_hits:
            v = parse_number(brw_hits[z_idx]["current_brw"])
            if v is not None:
                st.session_state["brw_input"] = v
        if imrw_hits:
            v = parse_number(imrw_value(imrw_hits[l_idx]))
            if v is not None:
                st.session_state["imrw_input"] = v
        st.session_state["rw_sig"] = sig

    with st.expander("Guideline values (Richtwerte)", expanded=True):
        brw_input = st.number_input(
            "Land guideline value – Bodenrichtwert, BRW (€/m²)",
            min_value=0.0, step=10.0, format="%.0f", key="brw_input",
            help="Official guideline price per m² of land. Filled from the address; you can overwrite it.",
        )
        imrw_input = st.number_input(
            "Property guideline value – Immobilienrichtwert, IMRW (€/m²)",
            min_value=0.0, step=50.0, format="%.0f", key="imrw_input",
            help="Official guideline price per m² of living area for a standard property. Filled from the address; you can overwrite it.",
        )

    bodenwert_m2 = brw_input

    with st.expander("Sachwert assumptions"):
        nhk_haus = st.number_input("NHK house (€/m²)", value=865.0, step=10.0)
        nhk_garage = st.number_input("NHK garage (€/m²)", value=365.0, step=10.0)
        baupreisindex = st.number_input("Construction price index", value=1.896, step=0.001, format="%.3f")
        sachwertfaktor = st.number_input("Sachwertfaktor", min_value=0.0, value=1.00, step=0.01, format="%.2f")

    age = pd.Timestamp.now().year - int(herstellungsjahr)
    restnutzungsdauer_default = max(1, GESAMTLEBEN - age)

    with st.expander("Ertragswert assumptions"):
        monatliche_miete = st.number_input("Net cold rent (€/month)", min_value=0.0, value=1200.0, step=50.0)
        bewirtschaftungskosten = st.number_input("Operating costs (€/year)", min_value=0.0, value=2000.0, step=100.0)
        liegenschaftszins = st.number_input("Liegenschaftszinssatz (%)", min_value=0.1, value=3.5, step=0.1)
        restnutzungsdauer = st.number_input(
            "Remaining useful life (years)", min_value=1,
            value=int(restnutzungsdauer_default), step=1,
        )

    with st.expander("Vergleichswert assumptions"):
        # push the IMRW into all three comparables whenever the IMRW changes
        if st.session_state.get("vw_imrw_seen") != imrw_input:
            for i in range(3):
                st.session_state[f"vw_{i}"] = imrw_input
            st.session_state["vw_imrw_seen"] = imrw_input

        vergleich = []
        for i in range(3):
            a, b = st.columns([3, 2])
            p = a.number_input(
                f"Comparable {i + 1} (€/m²)", min_value=0.0, step=50.0,
                format="%.0f", key=f"vw_{i}",
            )
            adj = b.number_input("Adj. (%)", value=0.0, step=1.0, key=f"vwa_{i}")
            vergleich.append((p, adj))

# =========================================================
# CALCULATIONS
# =========================================================

alterswertminderung = min(age / GESAMTLEBEN, 1.0)
bodenwert = bodenwert_m2 * grundstueck

# Sachwert
hk_haus = nhk_haus * wohnflaeche
aktuelle_hk_haus = hk_haus * baupreisindex
sachwert_haus = aktuelle_hk_haus * (1 - alterswertminderung)

hk_garage = nhk_garage * garage_flaeche
aktuelle_hk_garage = hk_garage * baupreisindex
sachwert_garage = aktuelle_hk_garage * (1 - alterswertminderung)

vorlaeufiger_sachwert = bodenwert + sachwert_haus + sachwert_garage
soll_sachwert = vorlaeufiger_sachwert * sachwertfaktor
sachwert_m2 = soll_sachwert / wohnflaeche if wohnflaeche > 0 else 0
sachwert_diff = ask_price - soll_sachwert
sachwert_diff_pct = sachwert_diff / soll_sachwert * 100 if soll_sachwert > 0 else 0

# Ertragswert
jahresmiete = monatliche_miete * 12
reinertrag = jahresmiete - bewirtschaftungskosten


def ertragswert_at(zins_pct: float):
    z = zins_pct / 100
    bw_verz = bodenwert * z
    gebaeude_rein = reinertrag - bw_verz
    faktor = (1 - (1 + z) ** -restnutzungsdauer) / z
    return bw_verz, gebaeude_rein, faktor, gebaeude_rein * faktor, bodenwert + gebaeude_rein * faktor


(bodenwertverzinsung, gebaeudereinertrag, barwertfaktor,
 gebaeudeertragswert, ertragswert) = ertragswert_at(liegenschaftszins)
ertragswert_m2 = ertragswert / wohnflaeche if wohnflaeche > 0 else 0
ertragswert_diff = ask_price - ertragswert
ertragswert_diff_pct = ertragswert_diff / ertragswert * 100 if ertragswert > 0 else 0

# Vergleichswert
vergleichswerte = [p * (1 + adj / 100) if p > 0 else 0 for p, adj in vergleich]
gueltige = [x for x in vergleichswerte if x > 0]
durchschnitt_vergleich = sum(gueltige) / len(gueltige) if gueltige else 0
vergleichswert = durchschnitt_vergleich * wohnflaeche
vergleich_diff = ask_price - vergleichswert
vergleich_diff_pct = vergleich_diff / vergleichswert * 100 if vergleichswert > 0 else 0

methods = {
    "Sachwert": soll_sachwert,
    "Ertragswert": ertragswert,
    "Vergleichswert": vergleichswert,
}

# =========================================================
# HEADER
# =========================================================

st.markdown('<h1 class="page-title">Property valuation</h1>', unsafe_allow_html=True)
st.markdown(
    '<p class="page-sub">Simplified ImmoWertV analysis using the Sachwert, Ertragswert '
    "and Vergleichswert methods</p>",
    unsafe_allow_html=True,
)

# ----
if address.strip():

    if loc_error:
        st.error(f"Lookup failed: {loc_error}")
    elif loc_geo is None:
        st.warning("Address not found.")
    else:
        if loc_geo["zip_only"]:
            st.info(
                "ZIP only: using the centre of the postcode area, so zones may not "
                "match your plot. A street address is more accurate."
            )

        col_b, col_i = st.columns(2, gap="large")

        # ---------------- Bodenrichtwert ----------------
        with col_b:
            subtitle("Bodenrichtwert")
            if not brw_hits:
                st.warning("No Bodenrichtwert found at this point.")
            else:
                idx = 0
                if len(brw_hits) > 1:
                    idx = st.selectbox(
                        "Zone", range(len(brw_hits)), key="brw_zone",
                        format_func=lambda i: brw_label(brw_hits[i]),
                    )
                h = brw_hits[idx]
                cards_row([
                    card("Current BRW", esc(h["current_brw"]), style="accent"),
                    card("Tax reference BRW", esc(h["tax_brw"])),
                ])
                spacer()
                #info_table([
                 #   ("Reference date", h["reference_date"]),
                  #  ("Land category", h["land_category"]),
                   # ("Development status", h["development_status"]),
                    #("Reference depth", h["reference_depth"]),
                #])
                st.markdown(
                    f'<div class="note">Location: {esc(h["location"])}</div>',
                    unsafe_allow_html=True,
                )
                with st.expander("Raw BORIS attributes"):
                    st.json(h["raw"])

        # ---------------- Immobilienrichtwerte ----------------
        with col_i:
            subtitle("Immobilienrichtwerte")
            if loc_immo_err:
                st.error(f"Immobilienrichtwerte lookup failed: {loc_immo_err}")
            elif not imrw_hits:
                st.warning("No Immobilienrichtwert found at this point.")
            else:
                def imrw_value(it):
                    v = get_field(list(it["rows"]), "IMRW")
                    return v if v is not None else imrw_main(it["rows"])[2]

                jdx = 0
                if len(imrw_hits) > 1:
                    jdx = st.selectbox(
                        "Layer", range(len(imrw_hits)), key="imrw_layer",
                        format_func=lambda i: imrw_label(imrw_hits[i]),
                    )
                item = imrw_hits[jdx]
                rows = list(item["rows"])

                name_irw = get_field(rows, "NAME_IRW")
                ortst = get_field(rows, "ORTST")

                cards_row([
                    card("IMRW", esc(per_m2(imrw_value(item))), style="accent"),
                    card("NAME_IRW", esc(name_irw) if name_irw is not None else "–"),
                ])
                spacer()
                #info_table([
                #    ("ORTST", ortst if ortst is not None else "–"),
                #    ("Layer name", pretty_layer(item["layerName"])),
                #])
                with st.expander("All Immobilienrichtwert attributes"):
                    st.json(dict(rows))
# ----

tab_overview, tab_sach, tab_ertrag, tab_vergleich = st.tabs(
    ["Overview", "Sachwertverfahren", "Ertragswertverfahren", "Vergleichswertverfahren"]
)

# =========================================================
# OVERVIEW
# =========================================================

with tab_overview:
    included = st.multiselect(
        "Methods included in the blended value",
        options=list(methods.keys()),
        default=list(methods.keys()),
    )
    included_values = [methods[m] for m in included if methods[m] > 0]
    blended = sum(included_values) / len(included_values) if included_values else 0

    if blended > 0:
        verdict_banner(blended, "blended value")
    else:
        st.info("Select at least one method with a positive value to see the comparison.")

    cards_row([
        card("Asking price", eur(ask_price),
             f"{eur(ask_price / wohnflaeche)}/m²" if wohnflaeche > 0 else "", "accent"),
        card("Sachwert", eur(soll_sachwert), diff_sub(sachwert_diff, sachwert_diff_pct),
             tone_for(sachwert_diff_pct)),
        card("Ertragswert", eur(ertragswert), diff_sub(ertragswert_diff, ertragswert_diff_pct),
             tone_for(ertragswert_diff_pct)),
        card("Vergleichswert", eur(vergleichswert), diff_sub(vergleich_diff, vergleich_diff_pct),
             tone_for(vergleich_diff_pct)),
    ])

    section("Valuation methods compared with asking price")

    chart_df = pd.DataFrame(
        [{"Method": k, "Value": v, "Type": "Valuation"} for k, v in methods.items() if v > 0]
    )
    if not chart_df.empty:
        base = alt.Chart(chart_df).encode(
            y=alt.Y("Method:N", sort=list(methods.keys()), title=None,
                    axis=alt.Axis(labelFontSize=13, labelColor=INK, ticks=False, domain=False)),
        )
        bars = base.mark_bar(size=26, color=BLUE, cornerRadiusEnd=3).encode(
            x=alt.X("Value:Q", title=None, axis=alt.Axis(format=",.0f", grid=True, gridColor="#E8ECF1", domain=False, labelColor=SLATE)),
            tooltip=[alt.Tooltip("Method:N"), alt.Tooltip("Value:Q", format=",.0f", title="Value (€)")],
        )
        labels = base.mark_text(align="left", dx=6, color=INK, fontSize=12).encode(
            x="Value:Q",
            text=alt.Text("Value:Q", format=",.0f"),
        )
        rule = alt.Chart(pd.DataFrame({"Ask": [ask_price]})).mark_rule(
            color=BAD, strokeDash=[6, 4], strokeWidth=2
        ).encode(x="Ask:Q")
        rule_label = alt.Chart(pd.DataFrame({"Ask": [ask_price], "t": ["Asking price"]})).mark_text(
            align="left", dx=5, dy=-6, baseline="bottom", color=BAD, fontSize=12, fontWeight=600
        ).encode(x="Ask:Q", y=alt.value(0), text="t:N")

        chart = (
            (bars + labels + rule + rule_label)
            .properties(height=170)
            .configure_view(strokeWidth=0)
            .configure(background="#0083B8")
        )
        st.altair_chart(chart, width="stretch")

    section("Summary")
    summary_rows = []
    for name, val in methods.items():
        d = ask_price - val
        p = d / val * 100 if val > 0 else 0
        per_m2 = f"{eur(val / wohnflaeche)}/m²" if wohnflaeche > 0 else "–"
        summary_rows.append((name, per_m2, eur(val) + f" &nbsp;<span class='tone-{tone_for(p)}'>({p:+.1f}%)</span>", ""))
    if blended > 0:
        bd = ask_price - blended
        bp = bd / blended * 100
        summary_rows.append((
            "Blended value", f"{len(included_values)} method(s), equal weight",
            eur(blended) + f" &nbsp;<span class='tone-{tone_for(bp)}'>({bp:+.1f}%)</span>", "total",
        ))
    breakdown_table(summary_rows, headers=("Method", "Per m² living area", "Value (difference to asking price)"))
    st.markdown(
        f'<div class="note">Difference = asking price relative to value. A positive figure means '
        f"the asking price is higher than the estimate. Values within ±{FAIR_BAND_PCT:.0f}% are "
        f"treated as fair. This is a simplified model and not a formal appraisal (Verkehrswertgutachten).</div>",
        unsafe_allow_html=True,
    )

# =========================================================
# SACHWERT
# =========================================================

with tab_sach:
    verdict_banner(soll_sachwert, "Sachwert")

    cards_row([
        card("Building age", f"{age} years", f"Year built {int(herstellungsjahr)}"),
        card("Depreciation", f"{alterswertminderung:.1%}", f"Linear over {GESAMTLEBEN} years"),
        card("Remaining useful life", f"{max(0, GESAMTLEBEN - age)} years"),
        card("Provisional Sachwert", "Land + house + garage", eur(vorlaeufiger_sachwert), "sub"),
        card("Sachwert", f"× Sachwertfaktor {sachwertfaktor:.2f}", eur(soll_sachwert), ""),
        
    ])

    section("Breakdown")
    breakdown_table([
        ("Land value", f"{num(bodenwert_m2)} €/m² × {num(grundstueck)} m²", eur(bodenwert), ""),
        ("House – replacement cost",
         f"{num(nhk_haus)} €/m² × {num(wohnflaeche)} m² × {baupreisindex:.3f}", eur(aktuelle_hk_haus), ""),
        ("House – after depreciation", f"− {alterswertminderung:.1%}", eur(sachwert_haus), "sub"),
        ("Garage – replacement cost",
         f"{num(nhk_garage)} €/m² × {num(garage_flaeche)} m² × {baupreisindex:.3f}", eur(aktuelle_hk_garage), ""),
        ("Garage – after depreciation", f"− {alterswertminderung:.1%}", eur(sachwert_garage), "sub"),
        ("Provisional Sachwert", "Land + house + garage", eur(vorlaeufiger_sachwert), "sub"),
        ("Sachwert", f"Provisional Sachwert × Sachwertfaktor {sachwertfaktor:.2f}", eur(soll_sachwert), "total"),
    ])

# =========================================================
# ERTRAGSWERT
# =========================================================

with tab_ertrag:
    verdict_banner(ertragswert, "Ertragswert")

    cards_row([
        card("Annual rent", eur(jahresmiete), f"{eur(monatliche_miete)} per month"),
        card("Net income (Reinertrag)", eur(reinertrag), "After operating costs"),
        card("Building income value", eur(gebaeudeertragswert), f"Annuity factor {barwertfaktor:.3f}"),
        card("Ertragswert per m²", eur(ertragswert_m2), "Living area basis"),
    ])

    section("Breakdown")
    breakdown_table([
        ("Annual rental income", f"{eur(monatliche_miete)} × 12", eur(jahresmiete), ""),
        ("Operating costs", "Per year", eur(-bewirtschaftungskosten), ""),
        ("Net income (Reinertrag)", "", eur(reinertrag), "sub"),
        ("Interest on land value", f"{eur(bodenwert)} × {liegenschaftszins:.2f}%", eur(-bodenwertverzinsung), ""),
        ("Building net income", "", eur(gebaeudereinertrag), "sub"),
        ("Annuity factor", f"{restnutzungsdauer} years at {liegenschaftszins:.2f}%", f"{barwertfaktor:.3f}", ""),
        ("Building income value", "Building net income × factor", eur(gebaeudeertragswert), ""),
        ("Land value", "", eur(bodenwert), ""),
        ("Ertragswert", "Building income value + land value", eur(ertragswert), "total"),
    ])

    section("Sensitivity to the Liegenschaftszinssatz")
    steps = [liegenschaftszins + d for d in (-1.0, -0.5, 0.0, 0.5, 1.0)]
    sens_rows = []
    for z in steps:
        if z <= 0:
            continue
        v = ertragswert_at(z)[4]
        d = ask_price - v
        p = d / v * 100 if v > 0 else 0
        marker = " (current)" if abs(z - liegenschaftszins) < 1e-9 else ""
        sens_rows.append((
            f"{z:.2f}%{marker}", eur(v),
            f"<span class='tone-{tone_for(p)}'>{p:+.1f}%</span>",
            "sub" if marker else "",
        ))
    breakdown_table(sens_rows, headers=("Interest rate", "Ertragswert", "Asking price vs value"))
    st.markdown(
        '<div class="note">The Ertragswert reacts strongly to the interest rate and the remaining '
        "useful life. Check both against the local Gutachterausschuss data.</div>",
        unsafe_allow_html=True,
    )

# =========================================================
# VERGLEICHSWERT
# =========================================================

with tab_vergleich:
    if vergleichswert > 0:
        verdict_banner(vergleichswert, "Vergleichswert")
    else:
        st.info("Enter at least one comparable price per m² in the sidebar.")

    cards_row([
        card("Average adjusted price", f"{eur(durchschnitt_vergleich)}/m²", f"{len(gueltige)} comparable(s)"),
        card("Living area", f"{num(wohnflaeche)} m²"),
        card("Vergleichswert", eur(vergleichswert), diff_sub(vergleich_diff, vergleich_diff_pct),
             tone_for(vergleich_diff_pct) if vergleichswert > 0 else ""),
    ])

    section("Comparable properties")
    rows = []
    for i, ((p, adj), adjusted) in enumerate(zip(vergleich, vergleichswerte)):
        if p > 0:
            rows.append((f"Comparable {i + 1}", f"{eur(p)}/m² {adj:+.1f}%", f"{eur(adjusted)}/m²", ""))
    rows.append(("Average", "Mean of adjusted prices", f"{eur(durchschnitt_vergleich)}/m²", "sub"))
    rows.append(("Vergleichswert", f"{eur(durchschnitt_vergleich)}/m² × {num(wohnflaeche)} m²", eur(vergleichswert), "total"))
    breakdown_table(rows, headers=("Property", "Transaction price and adjustment", "Adjusted value"))
    st.markdown(
        '<div class="note">Use actual transaction prices. Adjustments account for differences in '
        "location, condition, size and year of construction relative to the property being valued.</div>",
        unsafe_allow_html=True,
    )
