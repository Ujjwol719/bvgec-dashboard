import plotly.express as px
import streamlit as st
from utils import start
from calc import estimate_error, error_by_site

df = start("How well can we estimate a normal month?")
st.write("Our simple estimate for a month is the **average of the same month in that site's earlier years**. "
         "Knowing what a site should make helps BVGEC spot problems, like snow or a broken part, "
         "and fill gaps in the records.")

off, pct = estimate_error(df)
if off is None:
    st.warning("Not enough history yet: each site needs at least two years of the same month.")
    st.stop()

c1, c2 = st.columns(2)
c1.metric("On average, the estimate is off by", f"{off:,.0f} kWh a month")
c2.metric("That's about", f"{pct:.0f}% of a typical month")

st.subheader("Actual vs estimate")
e = df.dropna(subset=["est"])
both = e.groupby("date", as_index=False)[["kwh", "est"]].sum()
long = both.melt(id_vars="date", value_vars=["kwh", "est"], var_name="what", value_name="value")
long["what"] = long["what"].map({"kwh": "Actual", "est": "Estimate"})
fig = px.line(long, x="date", y="value", color="what", line_dash="what",
              color_discrete_map={"Actual": "#2E7D5B", "Estimate": "grey"},
              labels={"date": "", "value": "kWh", "what": ""})
st.plotly_chart(fig)
st.caption("A site's first year has no estimate, because there are no earlier years to average.")

st.subheader("By site")
st.dataframe(error_by_site(e), hide_index=True)
st.caption("Big misses are mostly snow months, which a simple average can't see coming. "
           "That's why our next model will add weather.")
