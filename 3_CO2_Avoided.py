import plotly.express as px
import streamlit as st
from utils import start, COLORS
from calc import headline, yearly

df = start("Pollution kept out of the air")
st.write("Every kWh made on a BVGEC roof is a kWh that didn't have to come from Alberta's grid, "
         "which still burns a lot of natural gas.")

h = headline(df)
st.metric("CO₂ avoided", f"{h['co2_t']:,.0f} tonnes")

c1, c2 = st.columns(2)
with c1:
    st.subheader("CO₂ avoided each year")
    y = yearly(df)
    fig = px.bar(y, x="year", y="co2_t", color="site_name", color_discrete_map=COLORS,
                 labels={"year": "Year", "co2_t": "Tonnes of CO₂", "site_name": "Site"})
    fig.update_xaxes(type="category")
    st.plotly_chart(fig)

with c2:
    st.subheader("Cheaper isn't the same as clean")
    g = df.groupby("year", as_index=False)["grid"].first().dropna()
    fig2 = px.bar(g, x="year", y="grid", text="grid", labels={"year": "Year", "grid": "g CO₂ per kWh"})
    fig2.update_traces(marker_color="grey", name="Alberta's grid")
    fig2.update_xaxes(type="category")
    st.plotly_chart(fig2)
    st.caption("Grams of CO₂ per kWh from Alberta's grid. BVGEC solar makes about 0 while running. "
               "2025 reuses the 2024 value. Source: Government of Alberta.")
