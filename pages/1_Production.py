import plotly.express as px
import streamlit as st
from style import page_header, card, cards, how_to_read, style_fig, add_totals, COLORS, AMBER, GREEN, SKY
from utils import need_data
from calc import typical_year, summer_vs_winter

page_header("Production", "Production and seasons",
            "Solar panels follow the sun. Long, bright summer days make far more electricity than short, "
            "dark winter ones, and snow on the panels can cut a winter month even further.")
df = need_data()

months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
t = typical_year(df)
t["month_name"] = t["month"].apply(lambda m: months[m - 1])
sw = summer_vs_winter(df)
peak = t.groupby("month")["idx"].mean().idxmax()

items = [
    card("Summer vs winter", f"{sw:.1f}×" if sw else "—", "An average summer month ÷ an average winter month", AMBER),
    card("Best month", months[peak - 1], "Highest output compared with each site's average", GREEN),
]
if df["snow"].sum() > 0:
    items.append(card("Snow months", f"{int(df['snow'].sum())}", "Months when snow covered the panels", SKY))
cards(items)

st.subheader("Electricity made each year")
yr = df.groupby(["year", "site_name"], as_index=False)["kwh"].sum()
fig0 = px.bar(yr, x="year", y="kwh", color="site_name", color_discrete_map=COLORS,
              labels={"year": "", "kwh": "kWh", "site_name": "Site"}, hover_data={"kwh": ":,.0f"})
fig0.update_xaxes(type="category")
add_totals(fig0, yr, "year", "kwh")
st.plotly_chart(style_fig(fig0, 380))
how_to_read("each bar is one year, split by site, with the total on top. Sites joined at different times "
            "and the newest year may not be finished, so compare full years.")

st.subheader("Electricity made each month")
fig = px.bar(df, x="date", y="kwh", color="site_name", color_discrete_map=COLORS,
             labels={"date": "", "kwh": "kWh", "site_name": "Site"}, hover_data={"kwh": ":,.0f", "note": True})
add_totals(fig, df, "date", "kwh")
snow = df[df["snow"] == 1]
if len(snow) > 0:
    fig.add_scatter(x=snow["date"], y=snow["kwh"], mode="markers", name="Snow month",
                    marker=dict(color="#FFFFFF", size=9, line=dict(color="#E87A6A", width=2)))
st.plotly_chart(style_fig(fig))
how_to_read("each bar is one month, split by site. Baymag is much bigger than the others, so pick one site "
            "in the sidebar to see a small site on its own scale. Hover a bar to see BVGEC's note for that "
            "month. Totals show on top when 24 months or fewer are picked.")

st.subheader("A typical year")
fig2 = px.line(t, x="month_name", y="idx", color="site_name", color_discrete_map=COLORS, markers=True,
               category_orders={"month_name": months},
               labels={"month_name": "", "idx": "% of an average month", "site_name": "Site"})
fig2.add_hline(y=100, line_dash="dash", line_color="#A9B8AE")
st.plotly_chart(style_fig(fig2))
how_to_read("100 is the site's average month, so 200 means twice as much. Every site follows the same "
            "shape: low in winter, highest in early summer.")
