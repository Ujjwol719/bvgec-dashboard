import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from style import page_header, card, cards, how_to_read, style_fig, short, AMBER, GREEN, SKY, CORAL
from calc import forecast, explain_month, explain_sentence
from report import explain_pdf

page_header("XAI · Explainable AI", "What drives our predictions?",
            "XAI means explaining <b>why</b> a model gives the answer it does. We tested each factor by mixing "
            "up its values and seeing how much worse the predictions got. The bigger the drop, the more that "
            "factor matters.")

# ---------- why this month? click a site, a year and a month ----------
SITES = {"Baymag": ("near Exshaw", 291), "I-Place": ("Canmore", 127), "RCMUC": ("Canmore", 11), "TBT": ("Calgary", 26)}
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
st.subheader("Why this month?")
df = st.session_state.get("df")
if df is None or len(df) == 0:
    st.info("Upload a CSV in the sidebar to explain any month at any site.")
else:
    st.caption("Click a site, then a year and a month, to see what pushed that month's number up or down.")
    raw = st.session_state.get("data")
    fut = forecast(df, 12, raw)
    sites = sorted(df["site_name"].unique())
    if st.session_state.get("xai_site") not in sites:
        st.session_state.xai_site = sites[0]
    cols = st.columns(len(sites))
    for c, site in zip(cols, sites):
        town, kw = SITES.get(site, ("", None))
        with c.container(border=True):
            st.markdown(f"**{site}**  \n{town}" + (f" · {kw} kW" if kw else ""))
            chosen = st.session_state.xai_site == site
            if st.button("✓ Selected" if chosen else "Select", key=f"xai_btn_{site}",
                         type="primary" if chosen else "secondary", use_container_width=True):
                st.session_state.xai_site = site
                st.rerun()
    site = st.session_state.xai_site

    past = df[df["site_name"] == site]
    ahead = fut[fut["site_name"] == site] if len(fut) > 0 else fut
    dates = sorted(set(past["date"]) | (set(ahead["date"]) if len(ahead) > 0 else set()))
    last_real = past["date"].max()
    years = sorted({d.year for d in dates})
    year = st.pills("Year", years, default=last_real.year, key=f"xai_year_{site}") or last_real.year
    months = [MONTHS[d.month - 1] for d in dates if d.year == year]
    start = MONTHS[last_real.month - 1] if year == last_real.year else months[-1]
    month = st.pills("Month", months, default=start, key=f"xai_month_{site}_{year}") or start
    when = pd.Timestamp(year=year, month=MONTHS.index(month) + 1, day=1)

    steps, info = explain_month(df, site, when, raw)
    sentence = explain_sentence(site, when, info)
    st.markdown(f"<div class='hero'><div class='small'>{sentence}</div></div>", unsafe_allow_html=True)

    if len(steps) > 1:
        # step chart: grey start, blue = pushed up, red = pulled down, orange = prediction, green = real
        texts = [short(v) if k != "relative" else ("+" if v >= 0 else "−") + short(abs(v)) for _, v, k in steps]
        fig = go.Figure(go.Waterfall(
            x=[s[0] for s in steps], y=[s[1] for s in steps], measure=[s[2] for s in steps],
            text=texts, textposition="outside",
            increasing={"marker": {"color": SKY}}, decreasing={"marker": {"color": CORAL}},
            totals={"marker": {"color": AMBER}}, connector={"line": {"color": "#5B6B62", "dash": "dot"}}))
        top = max(abs(v) for _, v, _ in steps)
        fig.update_layout(showlegend=False, yaxis_title="kWh", margin=dict(l=10, r=10, t=30, b=40))
        fig.update_yaxes(range=[0, top * 1.6])
        st.plotly_chart(style_fig(fig, 380))
        how_to_read("start on the left with a normal month at this site. Blue steps push the number up, red steps "
                    "pull it down. Orange is the prediction; the last bar is what really happened (or the estimate "
                    "for a future month).")
        try:
            pdf = explain_pdf(site, when, steps, sentence)
            st.download_button("📄 Download this explanation (PDF)", pdf, f"BVGEC_why_{site}_{when:%Y_%m}.pdf",
                               "application/pdf", key=f"xai_pdf_{site}_{when:%Y%m}")
        except Exception as e:
            st.warning("Couldn't make the PDF: " + str(e))
    st.divider()

# ---------- what drives the model overall ----------
st.subheader("What drives the model overall")
# shares from our notebook (shuffle test on the 2025 test year), they add up to 100%
with_weather = pd.DataFrame({"factor": ["Sunlight", "Time of year", "Site", "Past production"],
                             "share": [100, 0, 0, 0]})
no_weather = pd.DataFrame({"factor": ["Time of year", "Past production", "Site"],
                           "share": [95, 5, 0]})
colors = {"Sunlight": AMBER, "Time of year": SKY, "Past production": GREEN, "Site": CORAL}

cards([
    card("When we know the weather", "Sunlight ≈ 100%", "explains almost every prediction", AMBER),
    card("When we don't (forecast)", "Time of year 95%", "the calendar is the best clue", SKY),
    card("In one line", "Sun = power", "more sun on the panels, more electricity", GREEN),
])


def bar(d):
    fig = px.bar(d, x="share", y="factor", orientation="h", text="share", color="factor",
                 color_discrete_map=colors, labels={"share": "% of what drives the prediction", "factor": ""})
    fig.update_traces(texttemplate="%{text:.0f}%", textposition="outside")
    fig.update_layout(showlegend=False)
    fig.update_xaxes(range=[0, 130])   # room for the % label
    fig.update_yaxes(categoryorder="total ascending")
    return style_fig(fig, 320)


c1, c2 = st.columns(2)
with c1:
    st.markdown("**Checking a month (we know the sunlight)**")
    st.plotly_chart(bar(with_weather))
with c2:
    st.markdown("**Forecasting next month (no weather yet)**")
    st.plotly_chart(bar(no_weather))
how_to_read("each bar shows how much that factor drives the prediction; each chart adds up to 100%. "
            "Left: our best model, used to check if a site made what it should. Right: our forecast model, "
            "used to plan ahead before the weather is known.")

st.subheader("What each factor means")
st.markdown("""
- **Sunlight**: more sun on the panels means more electricity. Once we know how sunny a month was, that's almost all the model needs.
- **Time of year**: summer days are long and winter days are short. Before the weather is known, the calendar is the best clue.
- **Past production**: what a site made last month and last year helps a little, mostly to fine-tune the forecast.
- **Site**: each site is predicted compared with its own normal month, so a big site and a small site are treated the same way.
""")

st.subheader("What this means for BVGEC")
st.markdown("""
- If a month was **sunny but a site made much less than predicted**, something is likely wrong (snow on the panels, a fault, an outage). That's worth a check.
- For **planning ahead**, expect output to follow the seasons: high in summer, low in winter.
""")
st.caption("Numbers come from our modeling notebook (tested on 2025 data). Small factors under 1% show as 0%.")
