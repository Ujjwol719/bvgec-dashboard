import pandas as pd
import plotly.express as px
import streamlit as st
from style import page_header, card, cards, how_to_read, style_fig, add_totals, COLORS, AMBER, GREEN, CORAL
from utils import need_data
from calc import headline, yearly, SOLAR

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

# ---------- why solar saves CO2: grams per kWh for each way of making power ----------
latest = df[df["date"] == df["date"].max()]
grid_now, grid_year = latest["grid"].iloc[0], int(latest["year"].iloc[0])
src = pd.DataFrame({
    "source": ["BVGEC solar (rooftop)", f"Alberta grid ({grid_year})", "Natural gas power plant", "Coal power plant"],
    "g": [SOLAR, grid_now, 490, 820],
})
st.subheader("Why solar saves CO₂: grams of CO₂ per kWh")
st.markdown(f"**Alberta's grid puts out about {grid_now / SOLAR:.0f}× more CO₂ per kWh than BVGEC's solar.** "
            f"Every kWh from a BVGEC roof saves about {grid_now - SOLAR:.0f} g of CO₂.")
fig0 = px.bar(src, x="g", y="source", orientation="h", text="g", color="source",
              color_discrete_map={src["source"][0]: GREEN, src["source"][1]: CORAL,
                                  src["source"][2]: "#A9B8AE", src["source"][3]: "#6E7F75"},
              labels={"g": "grams of CO₂ per kWh", "source": ""})
fig0.update_traces(texttemplate="%{text:.0f} g", textposition="outside")
fig0.update_layout(showlegend=False)
fig0.update_xaxes(range=[0, 950])
fig0.update_yaxes(categoryorder="array", categoryarray=list(src["source"])[::-1])
st.plotly_chart(style_fig(fig0, 320))
how_to_read("shorter is cleaner. Solar isn't zero because making the panels has emissions, counted over "
            "their whole life. Solar, gas and coal are life-cycle values from the IPCC (2014). The grid is "
            "Alberta's average for that year (Government of Alberta).")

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
                "2025 and 2026 reuse the 2024 value. Solar is counted at 41 g per kWh over its life "
                "(IPCC 2014, rooftop panels).")
