import pandas as pd
import streamlit as st
from calc import prepare, check_columns, NEEDED

# empty template people can download and fill in
TEMPLATE = (
    "site_name,year,month,actual_generation_kwh,rate_per_kwh,pool_price_kwh,snow_cover_flag,note\n"
    "RCMUC,2024,7,1500,0.16,0.05,0,example row - replace with your data\n"
)
COLORS = {"Baymag": "#2E7D5B", "I-Place": "#E0A030", "RCMUC": "#3B6EA8", "TBT": "#B5525C"}


@st.cache_data
def ready(raw):
    return prepare(raw)


def start(title):
    st.set_page_config(page_title="BVGEC Clean Energy", page_icon="☀️", layout="wide")
    st.title(title)
    df = get_data()
    return site_filter(df)


def get_data():
    st.sidebar.header("Data")
    # changing this key empties the upload box
    if "up_key" not in st.session_state:
        st.session_state.up_key = 0

    up = st.sidebar.file_uploader("Upload a CSV", type="csv", key="up" + str(st.session_state.up_key))
    if up is not None:
        raw = pd.read_csv(up)
        missing = check_columns(raw)
        if missing:
            st.sidebar.error("This file is missing: " + ", ".join(missing))
        else:
            st.session_state.data = raw
            st.session_state.data_name = up.name

    if "data" in st.session_state:
        st.sidebar.success("Using your file: " + st.session_state.data_name)
        if st.sidebar.button("Remove my file"):
            del st.session_state["data"]
            st.session_state.up_key += 1
            st.rerun()
        st.caption("Showing your uploaded file: " + st.session_state.data_name)

    with st.sidebar.expander("What should my CSV look like?"):
        st.write("Must have: " + ", ".join(NEEDED))
        st.write("Nice to have: rate_per_kwh, pool_price_kwh, snow_cover_flag, note, "
                 "grid_g_co2_per_kwh, co2_avoided_kg")
        st.download_button("Download a template", TEMPLATE, "bvgec_template.csv", "text/csv")

    if "data" not in st.session_state:
        # nothing uploaded yet, so nothing to show
        st.info("Upload a CSV in the sidebar to see the dashboard. "
                "Not sure of the format? Open 'What should my CSV look like?' and download the template.")
        st.stop()

    return ready(st.session_state.data)


def site_filter(df):
    all_sites = sorted(df["site_name"].unique())
    # remember the choice when switching pages, drop sites not in this file
    if "picked" not in st.session_state:
        st.session_state.picked = all_sites
    keep = [s for s in st.session_state.picked if s in all_sites] or all_sites

    picked = st.sidebar.multiselect("Sites", all_sites, default=keep)
    st.session_state.picked = picked
    if not picked:
        st.warning("Pick at least one site in the sidebar.")
        st.stop()
    return df[df["site_name"].isin(picked)]
