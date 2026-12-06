import pandas as pd
import plotly.express as px
import streamlit as st
from style import page_header, card, cards, how_to_read, style_fig, add_totals, COLORS, AMBER, GREEN, SKY
from utils import TEMPLATE
from calc import headline, yearly, latest_full_year, forecast

page_header(
    "Bow Valley Green Energy Cooperative",
    "Predicting Monthly Solar Generation and CO₂ Savings",
    "BVGEC is a volunteer-run solar co-op with panels on 4 community roofs in Canmore, Exshaw and Calgary.")

# ---------- at a glance: the answer first, for volunteers and the board ----------
data = st.session_state.get("df")
if data is not None and len(data) > 0:
    end = data["date"].max()
    yr = data[data["date"] > end - pd.DateOffset(months=12)]   # last 12 months
    roofs = yr["site_name"].nunique()
    tonnes = yr["co2_kg"].sum() / 1000
    nxt = forecast(data, 12, st.session_state.get("data"))
    st.markdown(f"<div class='hero'><div class='big'>Your {roofs} roof{'s' if roofs != 1 else ''} made "
                f"{yr['kwh'].sum():,.0f} kWh of clean electricity in the last 12 months and saved about "
                f"{tonnes:,.0f} tonnes of CO₂.</div><div class='small'>{yr['date'].min():%B %Y} to {end:%B %Y}"
                f" · compared with Alberta's power grid</div></div>", unsafe_allow_html=True)
    glance = [card("Energy, last 12 months", f"{yr['kwh'].sum():,.0f} kWh", f"{yr['date'].min():%b %Y} – {end:%b %Y}",
                   GREEN),
              card("CO₂ saved, last 12 months", f"{tonnes:,.1f} tonnes", "compared with Alberta's grid", AMBER,
                   tip=f"{yr['co2_g'].sum():,.0f} grams")]
    if len(nxt) > 0:
        glance.append(card("Next 12 months (estimate)", f"{nxt['kwh'].sum():,.0f} kWh", "if the weather is normal", SKY))
    cards(glance)
    st.write("")

# the problem in 3 boxes, shown even before a file is uploaded
p1, p2, p3 = st.columns(3)
p1.markdown("<div class='step'><div class='num'>The problem</div><div class='txt'>BVGEC can't tell ahead of "
            "time how much electricity its roofs will make, or how much CO₂ that saves. So it's hard to "
            "spot a site making less than it should, or to show members and funders the impact.</div></div>",
            unsafe_allow_html=True)
p2.markdown("<div class='step'><div class='num'>What we do</div><div class='txt'>We predict each site's "
            "electricity for every month (kWh), then turn it into CO₂ saved compared with Alberta's power "
            "grid.</div></div>", unsafe_allow_html=True)
p3.markdown("<div class='step'><div class='num'>Why it matters</div><div class='txt'>BVGEC can catch problems "
            "early, plan ahead, and show real numbers on clean energy and CO₂ in its reports to members and "
            "funders.</div></div>", unsafe_allow_html=True)
st.write("")

df = st.session_state.get("df")

# ---------- before a file is uploaded: welcome screen ----------
if df is None:
    st.markdown("<div class='hero'><div class='big'>Welcome! Let's look at some sunshine.</div>"
                "<div class='small'>Upload a CSV with your monthly solar data and every page fills in by itself. "
                "Nothing is saved: your file is only used while this tab is open.</div></div>",
                unsafe_allow_html=True)
    c1, c2, c3 = st.columns(3)
    c1.markdown("<div class='step'><div class='num'>1</div><div class='txt'>Download the template below, "
                "or use your own file with the same columns.</div></div>", unsafe_allow_html=True)
    c2.markdown("<div class='step'><div class='num'>2</div><div class='txt'>Upload it in the sidebar "
                "under <b>Your data</b>.</div></div>", unsafe_allow_html=True)
    c3.markdown("<div class='step'><div class='num'>3</div><div class='txt'>Explore the pages in the "
                "menu: production, price, CO₂ and prediction.</div></div>", unsafe_allow_html=True)
    st.write("")
    st.download_button("Download the CSV template", TEMPLATE, "bvgec_template.csv", "text/csv")
    st.stop()

if len(df) == 0:
    st.warning("Pick at least one site in the sidebar.")
    st.stop()

# ---------- energy now vs next 12 months ----------
last = df["date"].max()
past = df[df["date"] > last - pd.DateOffset(months=12)]
f = forecast(df, 12, st.session_state.get("data"))

st.subheader("How much energy BVGEC makes: now and next 12 months")
items = [card("Last 12 months (real)", f"{past['kwh'].sum():,.0f} kWh",
              f"{past['date'].min():%b %Y} to {last:%b %Y}", GREEN)]
if len(f) > 0:
    items.append(card("Next 12 months (estimate)", f"{f['kwh'].sum():,.0f} kWh",
                      f"{f['date'].min():%b %Y} to {f['date'].max():%b %Y}", SKY))
    items.append(card("CO₂ saved next 12 months", f"{f['co2_g'].sum():,.0f} g", "estimate, compared with Alberta's grid",
                      AMBER, tip=f"That's {f['co2_g'].sum() / 1e6:,.1f} tonnes"))
cards(items)

pm = past.groupby("date", as_index=False)["kwh"].sum()
pm["what"] = "Real"
both = pm
if len(f) > 0:
    fm = f.groupby("date", as_index=False)["kwh"].sum()
    fm["what"] = "Estimate"
    both = pd.concat([pm, fm])
fig0 = px.bar(both, x="date", y="kwh", color="what", color_discrete_map={"Real": GREEN, "Estimate": SKY},
              labels={"date": "", "kwh": "kWh (all selected sites)", "what": ""},
              hover_data={"kwh": ":,.0f"})
add_totals(fig0, both, "date", "kwh")
st.plotly_chart(style_fig(fig0, 380))
how_to_read("green bars are what the roofs really made. Blue bars are our estimate for the next 12 months, "
            "based on past years and normal weather. Sites that stopped reporting aren't in the estimate. "
            "More detail is on the <b>Prediction</b> page.")

# ---------- key finding: clean energy impact ----------
h = headline(df)
lf = latest_full_year(df)
st.subheader("Clean energy impact")
items = [
    card("Clean energy made", f"{h['kwh']:,.0f} kWh",
         f"{h['sites']} sites · {h['months']} months in this file", AMBER),
    card("CO₂ saved vs grid", f"{h['co2_g']:,.0f} g", "kWh × (Alberta grid − 41 g solar) per kWh",
         GREEN, tip=f"That's {h['co2_t']:,.1f} tonnes (1 tonne = 1,000,000 g)"),
]
if lf:
    items.append(card(f"CO₂ saved in {lf['year']}", f"{lf['co2_g']:,.0f} g",
                      f"Latest full year · {lf['kwh']:,.0f} kWh", SKY,
                      tip=f"That's {lf['co2_t']:,.1f} tonnes"))
cards(items)

y = yearly(df)
fig = px.bar(y, x="year", y="co2_g", color="site_name", color_discrete_map=COLORS,
             labels={"year": "", "co2_g": "Grams of CO₂ saved", "site_name": "Site"},
             hover_data={"kwh": ":,.0f", "co2_g": ":,.0f"})
fig.update_xaxes(type="category")
add_totals(fig, y, "year", "co2_g")
st.plotly_chart(style_fig(fig, 380))
how_to_read("each bar is one year, split by site. Taller means more CO₂ kept out of the air. "
            "Sites joined at different times, so early years are smaller.")

# ---------- what's on each page ----------
st.subheader("Explore the dashboard")
c1, c2 = st.columns(2)
with c1:
    st.page_link("pages/1_Production.py", label="Production", icon=":material/solar_power:")
    st.caption("How much each site makes every month, and why summer beats winter.")
    st.page_link("pages/3_CO2_Avoided.py", label="CO₂ Saved", icon=":material/eco:")
    st.caption("Grams of CO₂ kept out of the air each year, next to the kWh made.")
with c2:
    st.page_link("pages/2_Affordability.py", label="Affordability", icon=":material/payments:")
    st.caption("BVGEC's fixed price next to Alberta's changing market price.")
    st.page_link("pages/4_Prediction.py", label="Prediction", icon=":material/insights:")
    st.caption("What each site should make in a normal month, to spot snow or faults early.")
st.page_link("pages/5_Ask_the_Data.py", label="Ask the Data", icon=":material/forum:")
st.caption("Chat with your data: ask a question in plain words and get an answer built from your file.")
st.page_link("pages/6_XAI.py", label="XAI: What drives it", icon=":material/psychology:")
st.caption("What drives our predictions (mostly sunlight), explained in plain words.")
