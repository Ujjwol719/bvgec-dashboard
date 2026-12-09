import io
from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st
from style import page_header, card, cards, how_to_read, style_fig, add_totals, AMBER, GREEN, SKY
from utils import TEMPLATE
from calc import forecast
from qr_component import render_public_qr

# Replace with your live hosted analysis or dashboard URL
PUBLIC_ANALYSIS_URL = "https://bvgec-dashboard-u5muesduaquljpytyhpmmu.streamlit.app"

# Optional default dataset in your repo so QR / public visitors see data immediately
DEFAULT_PUBLIC_CSV = Path("data/bvgec_public_sample.csv")

# Alberta grid emission factor fallback (~0.5 kg CO2 / kWh if co2_kg is not precomputed)
KG_CO2_PER_KWH = 0.5


def load_public_fallback_df() -> pd.DataFrame | None:
    """Load a default dataset so public visitors don't hit a blank upload wall."""
    try:
        if DEFAULT_PUBLIC_CSV.exists():
            fallback = pd.read_csv(DEFAULT_PUBLIC_CSV)
        elif TEMPLATE:
            fallback = pd.read_csv(io.StringIO(TEMPLATE))
        else:
            return None

        if fallback.empty or "date" not in fallback.columns or "kwh" not in fallback.columns:
            return None

        fallback["date"] = pd.to_datetime(fallback["date"], errors="coerce")
        fallback["kwh"] = pd.to_numeric(fallback["kwh"], errors="coerce")
        fallback = fallback.dropna(subset=["date", "kwh"])

        if "co2_kg" not in fallback.columns:
            fallback["co2_kg"] = fallback["kwh"] * KG_CO2_PER_KWH
        if "co2_g" not in fallback.columns:
            fallback["co2_g"] = fallback["co2_kg"] * 1000

        return fallback
    except Exception:
        return None


# the problem in one short line, under the title
page_header(
    "Bow Valley Green Energy Cooperative",
    "Predicting Monthly Solar Generation and CO₂ Savings",
    "Solar output changes every month, so it's hard to know ahead of time how much electricity the roofs "
    "will make, or how much CO₂ that avoids. This dashboard shows both, and estimates the months ahead.",
)

df = st.session_state.get("df")
using_public_default = False

# ---------- automatic public view when no file is uploaded yet ----------
if df is None:
    df = load_public_fallback_df()
    if df is not None and len(df) > 0:
        using_public_default = True
        st.session_state["df"] = df
        st.info(
            "Viewing public sample solar data. Upload a CSV in the sidebar anytime to load custom data."
        )
    else:
        st.markdown(
            "<div class='hero'><div class='big'>Welcome! Let's look at some sunshine.</div>"
            "<div class='small'>Upload a CSV with your monthly solar data and every page fills in by itself. "
            "We don't save your file: it's only used while your session is open.</div></div>",
            unsafe_allow_html=True,
        )
        c1, c2, c3 = st.columns(3)
        c1.markdown(
            "<div class='step'><div class='num'>1</div><div class='txt'>Download the template below, "
            "or use your own file with the same columns.</div></div>",
            unsafe_allow_html=True,
        )
        c2.markdown(
            "<div class='step'><div class='num'>2</div><div class='txt'>Upload it in the sidebar "
            "under <b>Your data</b>.</div></div>",
            unsafe_allow_html=True,
        )
        c3.markdown(
            "<div class='step'><div class='num'>3</div><div class='txt'>Explore the pages in the "
            "menu: production, price, CO₂ and prediction.</div></div>",
            unsafe_allow_html=True,
        )
        st.write("")
        st.download_button("Download the CSV template", TEMPLATE, "bvgec_template.csv", "text/csv")
        st.divider()
        st.subheader("Public Visitor Access")
        st.write("Scan the QR code to open the public analysis directly on a phone.")
        render_public_qr(
            url=PUBLIC_ANALYSIS_URL,
            caption="Scan to view public analysis",
            width=190,
            in_sidebar=False,
        )
        st.stop()

if len(df) == 0:
    st.warning("Pick at least one site in the sidebar.")
    st.stop()

# ---------- at a glance: the answer first, for volunteers and the board ----------
end = df["date"].max()
yr = df[df["date"] > end - pd.DateOffset(months=12)]   # last 12 months
tonnes = yr["co2_kg"].sum() / 1000
nxt = forecast(df, 12, st.session_state.get("data"))
# note: the next 12 months is the same-month average of past years (future sunlight isn't known yet)

st.markdown(
    f"<div class='hero'><div class='big'>BVGEC's roofs made "
    f"{yr['kwh'].sum():,.0f} kWh of clean electricity in the last 12 months and saved about "
    f"{tonnes:,.0f} tonnes of CO₂.</div><div class='small'>{yr['date'].min():%B %Y} to {end:%B %Y}"
    f" · compared with Alberta's power grid</div></div>",
    unsafe_allow_html=True,
)
glance = [
    card(
        "Energy, last 12 months",
        f"{yr['kwh'].sum():,.0f} kWh",
        f"{yr['date'].min():%b %Y} – {end:%b %Y}",
        GREEN,
    ),
    card(
        "CO₂ saved, last 12 months",
        f"{tonnes:,.1f} tonnes",
        "compared with Alberta's grid",
        AMBER,
        tip=f"{yr['co2_g'].sum():,.0f} grams",
    ),
]
if len(nxt) > 0:
    glance.append(
        card(
            "Next 12 months (estimate)",
            f"{nxt['kwh'].sum():,.0f} kWh",
            "same month in past years, normal weather",
            SKY,
        )
    )
cards(glance)

# ---------- one chart: month by month, real then estimate ----------
st.subheader("Month by month")
pm = yr.groupby("date", as_index=False)["kwh"].sum()
pm["what"] = "Real"
both = pm
if len(nxt) > 0:
    fm = nxt.groupby("date", as_index=False)["kwh"].sum()
    fm["what"] = "Estimate"
    both = pd.concat([pm, fm])
fig = px.bar(
    both,
    x="date",
    y="kwh",
    color="what",
    color_discrete_map={"Real": GREEN, "Estimate": SKY},
    labels={"date": "", "kwh": "kWh (all selected sites)", "what": ""},
    hover_data={"kwh": ":,.0f"},
)
add_totals(fig, both, "date", "kwh")
st.plotly_chart(style_fig(fig, 380))
how_to_read(
    "green = what BVGEC's roofs really made. Blue = our estimate for the next 12 months, "
    "if the weather is normal."
)

# ---------- where to go next ----------
st.subheader("Explore")
c1, c2, c3 = st.columns(3)
c1.page_link("pages/1_Production.py", label="Production", icon=":material/solar_power:")
c1.page_link("pages/2_Affordability.py", label="Affordability", icon=":material/payments:")
c2.page_link("pages/3_CO2_Avoided.py", label="CO₂ Saved", icon=":material/eco:")
c2.page_link("pages/4_Prediction.py", label="Check & Forecast", icon=":material/insights:")
c3.page_link("pages/5_Ask_the_Data.py", label="Ask the Data", icon=":material/forum:")
c3.page_link("pages/6_XAI.py", label="XAI: What drives it", icon=":material/psychology:")

# ---------- public QR code ----------
st.divider()
st.subheader("Public Visitor Access")
st.write("Scan the QR code to open the public analysis directly on a phone.")
render_public_qr(
    url=PUBLIC_ANALYSIS_URL,
    caption="Scan to view public analysis",
    width=190,
    in_sidebar=False,
)
