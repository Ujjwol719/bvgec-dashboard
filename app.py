import plotly.express as px
import streamlit as st
from utils import start, COLORS
from calc import headline, yearly

df = start("Clean energy from community roofs")

st.write(
    "Bow Valley Green Energy Cooperative is a volunteer-run solar co-op in Alberta. "
    "It puts solar panels on community buildings in Canmore, Exshaw and Calgary, "
    "and each building pays a fixed price for the electricity it uses."
)

h = headline(df)
c1, c2, c3, c4 = st.columns(4)
c1.metric("Clean energy made", f"{h['kwh']:,.0f} kWh")
c2.metric("CO₂ avoided", f"{h['co2_g']:,.0f} g", help=f"That's {h['co2_t']:,.1f} tonnes (1 tonne = 1,000,000 g)")
c3.metric("Solar sites", h["sites"])
c4.metric("Months tracked", h["months"])
st.caption("CO₂ avoided (g) = electricity made (kWh) × grams of CO₂ Alberta's grid released per kWh that year.")

st.subheader("Clean energy made each year")
y = yearly(df)
fig = px.bar(y, x="year", y="kwh", color="site_name", color_discrete_map=COLORS,
             labels={"year": "Year", "kwh": "kWh", "site_name": "Site"})
fig.update_xaxes(type="category")
st.plotly_chart(fig)
st.caption("Sites joined at different times, so early years are smaller.")

st.subheader("What's inside")
st.write(
    "- **Production**: how much each site makes, and why summer beats winter\n"
    "- **Affordability**: BVGEC's fixed price next to Alberta's market price\n"
    "- **CO₂ avoided**: the pollution these roofs kept out of the air\n"
    "- **Prediction**: how well we can estimate a normal month"
)
