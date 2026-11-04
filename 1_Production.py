import plotly.express as px
import streamlit as st
from utils import start, COLORS
from calc import typical_year, summer_vs_winter

df = start("Production and seasons")
st.write("Solar panels follow the sun. Long, bright summer days make far more electricity "
         "than short, dark winter ones, and snow on the panels can cut a winter month even further.")

sw = summer_vs_winter(df)
c1, c2 = st.columns(2)
c1.metric("Summer vs winter", f"{sw:.1f}×" if sw else "—", help="An average summer month ÷ an average winter month")
c2.metric("Snow months", int(df["snow"].sum()), help="Months when snow covered the panels")

st.subheader("Electricity made each month")
fig = px.line(df, x="date", y="kwh", color="site_name", color_discrete_map=COLORS,
              labels={"date": "", "kwh": "kWh", "site_name": "Site"}, hover_data=["note"])
snow = df[df["snow"] == 1]
if len(snow) > 0:
    fig.add_scatter(x=snow["date"], y=snow["kwh"], mode="markers", name="Snow month",
                    marker=dict(color="red", size=8))
st.plotly_chart(fig)
st.caption("Baymag is much bigger than the others. Pick one site in the sidebar to see it on its own scale.")

st.subheader("A typical year")
t = typical_year(df)
months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
t["month_name"] = t["month"].apply(lambda m: months[m - 1])
fig2 = px.line(t, x="month_name", y="idx", color="site_name", color_discrete_map=COLORS, markers=True,
               category_orders={"month_name": months},
               labels={"month_name": "", "idx": "% of an average month", "site_name": "Site"})
fig2.add_hline(y=100, line_dash="dash", line_color="grey")
st.plotly_chart(fig2)
st.caption("100 = the site's average month. 200 = twice as much.")
