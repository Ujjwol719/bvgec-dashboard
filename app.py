import streamlit as st
from style import inject, brand
from utils import upload_box, site_filter, report_buttons, passcode_gate

PUBLIC_URL = "https://bvgec-dashboard-u5muesduaquljpytyhpmmu.streamlit.app"

# app.py is the "router": theme, sidebar and upload run here once,
# then st.navigation shows the page you picked
st.set_page_config(page_title="BVGEC Clean Energy", page_icon="☀️", layout="wide")
inject()
brand()

pages = [
    st.Page("pages/0_Home.py", title="Home", icon=":material/home:", default=True),
    st.Page("pages/1_Production.py", title="Production", icon=":material/solar_power:"),
    st.Page("pages/2_Affordability.py", title="Affordability", icon=":material/payments:"),
    st.Page("pages/3_CO2_Avoided.py", title="CO₂ Saved", icon=":material/eco:"),
    st.Page("pages/4_Prediction.py", title="Check & Forecast", icon=":material/insights:"),
    st.Page("pages/5_Ask_the_Data.py", title="Ask the Data", icon=":material/forum:"),
    st.Page("pages/6_XAI.py", title="XAI: What drives it", icon=":material/psychology:"),
]
nav = st.navigation(pages)

# real data is server-side; visitors need the passcode before any dashboard page runs
passcode_gate()

# data for every page: your uploaded file, or made-up sample data until you upload one
df = upload_box()

# qr code right under the upload box, so phones can open the public dashboard
try:
    from qr_component import render_public_qr
    st.sidebar.markdown("**Open on your phone**")
    render_public_qr(PUBLIC_URL, caption="Scan to open this dashboard", width=150, in_sidebar=True)
except Exception:
    st.sidebar.caption("Dashboard link: " + PUBLIC_URL)   # qrcode not installed: show the link instead

if df is not None:
    df = site_filter(df)
st.session_state.df = df
if df is not None and len(df) > 0:
    report_buttons(df)

# small note on every page while the sample is showing
if st.session_state.get("is_sample"):
    st.info("You're looking at **made-up sample data**, not BVGEC's real numbers. "
            "Upload your CSV in the sidebar under **Your data** to see your own.", icon=":material/info:")

st.sidebar.caption("We don't save your file. It's only used while your session is open.")
nav.run()
