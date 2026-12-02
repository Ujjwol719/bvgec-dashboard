import plotly.express as px
import streamlit as st
from style import page_header, card, cards, how_to_read, style_fig, AMBER, GREEN, SKY
from utils import need_data
from calc import estimate_error, error_by_site, model_check

page_header("Prediction", "How well can we estimate a month?",
            "Our simple estimate for a month is the <b>average of the same month in that site's earlier "
            "years</b>. Knowing what a site should make helps BVGEC spot problems, like snow or a broken "
            "part, and fill gaps in the records.")
df = need_data()

off, pct = estimate_error(df)
if off is None:
    st.info("Not enough history yet: each site needs at least two years of the same month.")
    st.stop()

cards([
    card("Simple estimate is off by", f"{off:,.0f} kWh", "on average, per site per month", AMBER),
    card("That's about", f"{pct:.0f}%", "of a typical month", SKY),
])

st.subheader("Actual vs simple estimate")
e = df.dropna(subset=["est"])
both = e.groupby("date", as_index=False)[["kwh", "est"]].sum()
long = both.melt(id_vars="date", value_vars=["kwh", "est"], var_name="what", value_name="value")
long["what"] = long["what"].map({"kwh": "Actual", "est": "Simple estimate"})
fig = px.line(long, x="date", y="value", color="what", line_dash="what",
              color_discrete_map={"Actual": GREEN, "Simple estimate": "#A9B8AE"},
              labels={"date": "", "value": "kWh", "what": ""})
st.plotly_chart(style_fig(fig))
how_to_read("the green line is what the sites really made, all selected sites added up. The grey dashed "
            "line is the simple estimate. A site's first year has no estimate, because there are no "
            "earlier years to average.")

# only shows when the file has our model's predictions
m = model_check(df)
if m:
    st.subheader("Our model with weather vs the simple estimate")
    cards([
        card("Model is off by", f"{m['model_off']:,.0f} kWh", f"on the same {m['months']} months", GREEN),
        card("Simple estimate is off by", f"{m['est_off']:,.0f} kWh", f"same {m['months']} months, odd months left out", "#A9B8AE"),
        card("Model is better by", f"{m['better_pct']:.1f}%", "lower error is better", AMBER),
    ])
    r = m["rows"].groupby("date", as_index=False)[["kwh", "pred", "est"]].sum()
    lr = r.melt(id_vars="date", value_vars=["kwh", "pred", "est"], var_name="what", value_name="value")
    lr["what"] = lr["what"].map({"kwh": "Actual", "pred": "Model (with weather)", "est": "Simple estimate"})
    fig3 = px.line(lr, x="date", y="value", color="what", markers=True,
                   color_discrete_map={"Actual": GREEN, "Model (with weather)": AMBER, "Simple estimate": "#A9B8AE"},
                   labels={"date": "", "value": "kWh", "what": ""})
    st.plotly_chart(style_fig(fig3))
    how_to_read("the closer the orange line is to the green line, the better the model. Errors are "
                "worked out site by site, then averaged.")

st.subheader("By site")
st.dataframe(error_by_site(e), hide_index=True)
how_to_read("big misses are mostly winter months, likely snow, which a simple average can't see coming. "
            "That's why our model adds weather.")
