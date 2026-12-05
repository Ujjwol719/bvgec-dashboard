import plotly.express as px
import streamlit as st
from style import page_header, card, cards, how_to_read, style_fig, add_totals, COLORS, AMBER, GREEN
from utils import need_data
from calc import headline, yearly

page_header("CO₂ saved", "Solar vs Alberta's grid",
            "Every kWh made on a BVGEC roof is a kWh that didn't have to come from Alberta's grid, "
            "which still burns a lot of natural gas. Solar isn't zero either (making panels has emissions), "
            "so we count the difference.")
df = need_data()

h = headline(df)
cards([
    card("Clean energy made", f"{h['kwh']:,.0f} kWh", "All selected sites and months", AMBER),
    card("CO₂ saved vs grid", f"{h['co2_g']:,.0f} g", "Example: 1,000 kWh × (335 − 41) g = 294,000 g",
         GREEN, tip=f"That's {h['co2_t']:,.1f} tonnes (1 tonne = 1,000,000 g)"),
])

c1, c2 = st.columns([3, 2])
with c1:
    st.subheader("CO₂ saved each year")
    y = yearly(df)
    fig = px.bar(y, x="year", y="co2_g", color="site_name", color_discrete_map=COLORS,
                 labels={"year": "", "co2_g": "Grams of CO₂", "site_name": "Site"},
                 hover_data={"kwh": ":,.0f", "co2_g": ":,.0f"})
    fig.update_xaxes(type="category")
    add_totals(fig, y, "year", "co2_g")
    st.plotly_chart(style_fig(fig))
    how_to_read("each bar is one year, split by site. Hover a bar to see the kWh behind it.")

with c2:
    st.subheader("Alberta's grid is getting cleaner")
    g = df.groupby("year", as_index=False)["grid"].first().dropna()
    fig2 = px.bar(g, x="year", y="grid", text="grid", labels={"year": "", "grid": "g CO₂ per kWh"})
    fig2.update_traces(marker_color="#A9B8AE", textposition="outside")
    fig2.update_xaxes(type="category")
    st.plotly_chart(style_fig(fig2))
    how_to_read("grams of CO₂ Alberta's grid released per kWh (Government of Alberta). "
                "2025 reuses the 2024 value. Solar is counted at 41 g per kWh over its life "
                "(IPCC 2014, rooftop panels).")
