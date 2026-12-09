import pandas as pd
import streamlit as st
from calc import prepare, check_columns, NEEDED
from style import COLORS  # noqa: F401  (pages import COLORS from here too)
from sample_data import make_sample, SAMPLE_NAME

# empty template people can download and fill in
TEMPLATE = (
    "site_name,year,month,actual_generation_kwh,rate_per_kwh,pool_price_kwh,snow_cover_flag,note\n"
    "RCMUC,2024,7,1500,0.16,0.05,0,example row - replace with your data\n"
)


# no cache here: the file is small, and a cache kept showing old co2 numbers
# after calc.py changed
def ready(raw):
    return prepare(raw)


@st.cache_data
def sample_raw():
    # made-up demo data, built once per server (see sample_data.py)
    return make_sample()


def upload_box():
    # runs once in app.py, so the upload box sits in the sidebar on every page.
    # an uploaded file lives in session_state.user_data; until there is one we show made-up sample data.
    # session_state.data is always the raw file the pages use (yours or the sample).
    st.sidebar.markdown("**Your data**")
    # changing this key empties the upload box
    if "up_key" not in st.session_state:
        st.session_state.up_key = 0

    up = st.sidebar.file_uploader("Upload a CSV", type="csv", key="up" + str(st.session_state.up_key),
                                  label_visibility="collapsed")
    if up is not None:
        try:
            raw = pd.read_csv(up)
        except Exception as e:
            raw = None
            st.sidebar.error("Couldn't read this file: " + str(e))
        if raw is not None:
            missing = check_columns(raw)
            if missing:
                st.sidebar.error("This file is missing: " + ", ".join(missing))
            else:
                st.session_state.user_data = raw
                st.session_state.user_name = up.name

    if "user_data" in st.session_state:
        st.sidebar.success("Using: " + st.session_state.user_name)
        if st.sidebar.button("Remove my file"):
            del st.session_state["user_data"]
            st.session_state.pop("user_name", None)
            st.session_state.up_key += 1
            st.rerun()

    with st.sidebar.expander("What should my CSV look like?"):
        st.write("Must have: " + ", ".join(NEEDED))
        st.write("Nice to have: rate_per_kwh, pool_price_kwh, snow_cover_flag, note, "
                 "grid_g_co2_per_kwh, co2_avoided_kg, predicted_kwh_with_weather, "
                 "forecast_kwh (future months: leave actual_generation_kwh empty)")
        st.download_button("Download a template", TEMPLATE, "bvgec_template.csv", "text/csv")

    # pick the active data: your file, or the sample
    if "user_data" in st.session_state:
        st.session_state.data = st.session_state.user_data
        st.session_state.data_name = st.session_state.user_name
        st.session_state.is_sample = False
    else:
        st.session_state.data = sample_raw()
        st.session_state.data_name = SAMPLE_NAME
        st.session_state.is_sample = True

    # switched between sample and your file: start a fresh chat so old answers don't mix in
    if st.session_state.get("last_data_name") != st.session_state.data_name:
        st.session_state.last_data_name = st.session_state.data_name
        st.session_state.chat = []

    try:
        return ready(st.session_state.data)
    except Exception as e:
        st.sidebar.error("Couldn't prepare this data: " + str(e))
        return None


def site_filter(df):
    all_sites = sorted(df["site_name"].unique())
    # remember the choice when switching pages, drop sites not in this file
    if "picked" not in st.session_state:
        st.session_state.picked = all_sites
    keep = [s for s in st.session_state.picked if s in all_sites] or all_sites

    picked = st.sidebar.multiselect("Sites", all_sites, default=keep)
    st.session_state.picked = picked
    return df[df["site_name"].isin(picked)]


def need_data():
    # pages call this: give back the filtered data, or stop with a friendly note
    df = st.session_state.get("df")
    if df is None:
        st.info("Couldn't load any data. Upload a CSV in the sidebar to see this page. Not sure of the format? "
                "Open 'What should my CSV look like?' and download the template.")
        st.stop()
    if len(df) == 0:
        st.warning("Pick at least one site in the sidebar.")
        st.stop()
    return df


@st.cache_data(show_spinner="Making your PDF report...")
def make_pdf(df, raw):
    from report import build_pdf
    return build_pdf(df, raw)


def chat_pdf_bytes(df):
    # rebuild the chat pdf only when the chat changes (charts take a second to draw)
    chat = st.session_state.get("chat") or []
    key = (st.session_state.get("data_name"), tuple(m["text"] for m in chat))
    if st.session_state.get("chat_pdf_key") != key:
        from report import chat_pdf
        st.session_state.chat_pdf = chat_pdf(chat, df)
        st.session_state.chat_pdf_key = key
    return st.session_state.chat_pdf


def chat_pdf_button(df, where=st, key="chat_pdf"):
    # download the chat as a pdf (questions, answers, charts, facts)
    chat = st.session_state.get("chat") or []
    if not any(m["role"] == "assistant" for m in chat):
        where.caption("📄 Chat report: ask a question in **Ask the Data** first.")
        return
    try:
        pdf = chat_pdf_bytes(df)
    except Exception as e:
        where.warning("Couldn't make the chat PDF: " + str(e))
        return
    where.download_button("📄 Chat report (PDF)", pdf, f"BVGEC_chat_{df['date'].max():%Y_%m}.pdf", "application/pdf",
                          key=key, help="Every question you asked, the answers, the charts and the facts behind them")


def report_buttons(df):
    # sidebar on every page, so nobody has to scroll to find them
    st.sidebar.markdown("**Reports**")
    chat_pdf_button(df, st.sidebar, key="chat_pdf_side")
    try:
        pdf = make_pdf(df, st.session_state.get("data"))
        st.sidebar.download_button("📊 Summary report (PDF)", pdf, f"BVGEC_summary_{df['date'].max():%Y_%m}.pdf",
                                   "application/pdf", key="summary_pdf_side",
                                   help="Key numbers and charts: energy, next 12 months, CO₂ saved, price, accuracy")
    except Exception as e:
        st.sidebar.warning("Couldn't make the summary PDF: " + str(e))
