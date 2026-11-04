import plotly.express as px
import streamlit as st
from utils import start, COLORS

df = start("A price that never changes")
st.write("Host buildings pay BVGEC a fixed price for every kWh. Alberta's market price moves every hour. "
         "The market price here is the **wholesale** price power companies pay; homes and businesses "
         "pay delivery and other fees on top.")

if "rate_per_kwh" not in df.columns or "pool_price_kwh" not in df.columns:
    st.warning("This page needs the columns rate_per_kwh and pool_price_kwh in your CSV.")
    st.stop()

rates = df.groupby("site_name")["rate_per_kwh"].median() * 100
market = df.groupby("date", as_index=False)["pool_price_kwh"].first().dropna()
market["cents"] = market["pool_price_kwh"] * 100

c1, c2 = st.columns(2)
c1.metric("BVGEC's price", f"{rates.min():.0f}–{rates.max():.0f}¢ per kWh", help="Fixed at each site, never changed")
c2.metric("Market price range", f"{market['cents'].min():.1f}–{market['cents'].max():.1f}¢ per kWh",
          help="Cheapest to dearest month")

st.subheader("Fixed solar price vs the moving market")
fig = px.line(market, x="date", y="cents", labels={"date": "", "cents": "¢ per kWh"})
fig.update_traces(line_color="grey", name="Market price", showlegend=True)
for site, r in rates.items():
    fig.add_hline(y=r, line_dash="dash", line_color=COLORS.get(site, "black"),
                  annotation_text=site, annotation_position="right")
st.plotly_chart(fig)
st.caption("Grey line: monthly market price. Dashed lines: each site's fixed BVGEC price.")

st.write("When the grey line is **above** a dashed line, the market cost more than BVGEC that month. "
         "BVGEC's real strength is a price that hosts can plan around.")
