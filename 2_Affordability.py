import plotly.express as px
import streamlit as st
from style import page_header, card, cards, how_to_read, style_fig, COLORS, AMBER, CORAL
from utils import need_data

page_header("Affordability", "A price that never changes",
            "Host buildings pay BVGEC a fixed price for every kWh. Alberta's market price moves every hour. "
            "The market price here is the <b>wholesale</b> price power companies pay; homes and businesses "
            "pay delivery and other fees on top.")
df = need_data()

if "rate_per_kwh" not in df.columns or "pool_price_kwh" not in df.columns:
    st.info("This page needs two extra columns in your CSV: rate_per_kwh (BVGEC's price) and "
            "pool_price_kwh (Alberta's market price, in $ per kWh). Add them and upload again.")
    st.stop()

rates = df.groupby("site_name")["rate_per_kwh"].median() * 100
market = df.groupby("date", as_index=False)["pool_price_kwh"].first().dropna()
market["cents"] = market["pool_price_kwh"] * 100

cards([
    card("BVGEC's price", f"{rates.min():.0f}–{rates.max():.0f}¢", "per kWh, fixed at each site, never changed", AMBER),
    card("Market price range", f"{market['cents'].min():.1f}–{market['cents'].max():.1f}¢",
         "per kWh, cheapest to dearest month", CORAL),
])

st.subheader("Fixed solar price vs the moving market")
fig = px.line(market, x="date", y="cents", labels={"date": "", "cents": "¢ per kWh"})
fig.update_traces(line_color="#A9B8AE", line_width=3, name="Market price", showlegend=True)
for site, r in rates.items():
    fig.add_hline(y=r, line_dash="dash", line_color=COLORS.get(site, AMBER),
                  annotation_text=site, annotation_position="right")
st.plotly_chart(style_fig(fig))
how_to_read("the grey line is Alberta's monthly market price. Each dashed line is one site's fixed BVGEC "
            "price. When the grey line is above a dashed line, the market cost more than BVGEC that month.")

st.write("BVGEC isn't always the cheapest, but it's always the same. That's a price hosts can plan around.")
