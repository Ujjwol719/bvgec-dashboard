import streamlit as st
from style import inject, brand
from utils import upload_box, site_filter, report_buttons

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

# data for every page (None until a file is uploaded)
df = upload_box()
if df is not None:
    df = site_filter(df)
st.session_state.df = df
if df is not None and len(df) > 0:
    report_buttons(df)

st.sidebar.caption("We don't save your file. It's only used while your session is open.")
nav.run()
