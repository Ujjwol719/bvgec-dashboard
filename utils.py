import io
from hmac import compare_digest
from pathlib import Path

import pandas as pd
import streamlit as st
from streamlit.errors import StreamlitSecretNotFoundError
from calc import prepare, check_columns, NEEDED
from style import COLORS  # noqa: F401  (pages import COLORS from here too)
from sample_data import make_sample, SAMPLE_NAME

PRIVATE_REAL_CSV = Path("data/streamlit_dashboard_data.csv")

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
    return make_sample()


def get_secret(name, default=None):
    try:
        return st.secrets.get(name, default)
    except StreamlitSecretNotFoundError:
        return default


def parse_secret_csv(secret_csv):
    text = str(secret_csv).strip().lstrip("\ufeff")
    if "\\n" in text and "\n" not in text:
        text = text.replace("\\n", "\n").replace("\\r", "\r")
    raw = pd.read_csv(io.StringIO(text), skipinitialspace=True)
    raw.columns = [str(c).strip().lstrip("\ufeff") for c in raw.columns]
    return raw


def passcode_gate():
    real_data_available = bool(get_secret("public_data_csv")) or PRIVATE_REAL_CSV.exists()
    if not real_data_available:
        return

    expected = get_secret("dashboard_passcode")
    if not expected:
        st.error("The dashboard passcode is not configured.")
        st.stop()

    entered = st.sidebar.text_input("Dashboard passcode", type="password")
    if not entered:
        st.stop()
    if not compare_digest(entered, str(expected)):
        st.sidebar.error("Incorrect passcode.")
        st.stop()


def load_public_raw():
    secret_csv = get_secret("public_data_csv")
    if not secret_csv:
        public_data = get_secret("public_data", {})
        secret_csv = public_data.get("csv") if hasattr(public_data, "get") else None

    if secret_csv:
        try:
            raw = parse_secret_csv(secret_csv)
            missing = check_columns(raw)
            if missing:
                raise ValueError("missing columns: " + ", ".join(missing))
            return raw, "secret", "BVGEC public data"
        except Exception as e:
            st.sidebar.error("Couldn't load the public data secret: " + str(e))

    try:
        raw = pd.read_csv(PRIVATE_REAL_CSV)
        missing = check_columns(raw)
        if missing:
            raise ValueError("missing columns: " + ", ".join(missing))
        return raw, "real", "BVGEC real data"
    except FileNotFoundError:
        pass
    except Exception as e:
        st.sidebar.error("Couldn't load the private real dataset: " + str(e))

    return sample_raw(), "sample", SAMPLE_NAME


def reset_chat_for_data(key):
    if st.session_state.get("chat_data_key") != key:
        for name in ["chat", "rag_key", "rag_ids", "rag_emb", "chat_pdf", "chat_pdf_key"]:
            st.session_state.pop(name, None)
        st.session_state.chat_data_key = key


def upload_box():
    # runs once in app.py, so the upload box sits in the sidebar on every page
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
        raw = st.session_state.user_data
        source = "user"
        name = st.session_state.user_name
        st.sidebar.success("Using: " + name)
        if st.sidebar.button("Remove my file"):
            del st.session_state["user_data"]
            st.session_state.pop("user_name", None)
            st.session_state.up_key += 1
            st.rerun()
    else:
        raw, source, name = load_public_raw()
        if source in ("secret", "real"):
            st.sidebar.success("Using: " + name)
        elif source == "sample":
            st.sidebar.caption("Using: " + name)

    with st.sidebar.expander("What should my CSV look like?"):
        st.write("Must have: " + ", ".join(NEEDED))
        st.write("Nice to have: rate_per_kwh, pool_price_kwh, snow_cover_flag, note, "
                 "grid_g_co2_per_kwh, co2_avoided_kg, predicted_kwh_with_weather, "
                 "forecast_kwh (future months: leave actual_generation_kwh empty)")
        st.download_button("Download a template", TEMPLATE, "bvgec_template.csv", "text/csv")

    if raw is None:
        return None

    st.session_state.data = raw
    st.session_state.data_name = name
    st.session_state.data_source = source
    st.session_state.is_sample = source == "sample"
    data_key = (source, name, pd.util.hash_pandas_object(raw).sum())
    reset_chat_for_data(data_key)

    return ready(raw)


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
        st.info("Upload a CSV in the sidebar to see this page. Not sure of the format? "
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
