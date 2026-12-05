import pandas as pd
import plotly.express as px
import streamlit as st
from style import page_header, card, cards, how_to_read, style_fig, COLORS, AMBER, CORAL, GREEN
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
bvgec = df["rate_per_kwh"].mean() * 100   # average fixed price across the selected sites
market = df.groupby("date", as_index=False)["pool_price_kwh"].first().dropna()
market["cents"] = market["pool_price_kwh"] * 100
cheaper = (market["cents"] > bvgec).sum()

cards([
    card("BVGEC's fixed price", f"{bvgec:.1f}¢", f"per kWh, average of sites ({rates.min():.0f}–{rates.max():.0f}¢), never changes", AMBER),
    card("Market average", f"{market['cents'].mean():.1f}¢", "per kWh, Alberta wholesale, all months in the file", CORAL),
    card("BVGEC was cheaper in", f"{cheaper} of {len(market)} months", "months when the market cost more", GREEN),
])

st.subheader("BVGEC's price vs the market, each year")
yb = df.groupby("year", as_index=False)["rate_per_kwh"].mean()
yb["cents"], yb["what"] = yb["rate_per_kwh"] * 100, "BVGEC (fixed)"
market["year"] = market["date"].dt.year
ym = market.groupby("year", as_index=False)["cents"].mean()
ym["what"] = "Market (average)"
both = pd.concat([yb[["year", "cents", "what"]], ym])
fig = px.bar(both, x="year", y="cents", color="what", barmode="group", text=[f"{v:.1f}¢" for v in both["cents"]],
             color_discrete_map={"BVGEC (fixed)": AMBER, "Market (average)": CORAL},
             labels={"year": "", "cents": "¢ per kWh", "what": ""})
fig.update_traces(textposition="outside")
fig.update_xaxes(type="category")
fig.update_yaxes(range=[0, both["cents"].max() * 1.2])
st.plotly_chart(style_fig(fig))
how_to_read("for each year, the amber bar is BVGEC's fixed price and the red bar is Alberta's average market "
            "price. The market is the <b>wholesale</b> price, so real bills add delivery fees on top, which "
            "makes the market look cheaper here than it really is for a host building.")

st.write("BVGEC isn't always the cheapest, but its price never moves. Host buildings know exactly what "
         "they'll pay, while the market can jump from month to month.")
