import plotly.express as px
import streamlit as st
from style import page_header, card, cards, how_to_read, style_fig, add_totals, AMBER, GREEN, SKY, COLORS
from utils import need_data
from calc import estimate_error, error_by_site, model_check, forecast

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

# ---------- the future: next 3, 6 or 12 months ----------
st.subheader("What's coming: the next few months")
n = st.select_slider("How far ahead?", options=[3, 6, 12], value=12, format_func=lambda x: f"{x} months")
f = forecast(df, n, st.session_state.get("data"))
if len(f) == 0:
    st.info("Not enough history to estimate future months for the selected sites.")
else:
    start, end = f["date"].min(), f["date"].max()
    how = ", ".join(sorted(f["source"].unique()))
    cards([
        card("Expected clean energy", f"{f['kwh'].sum():,.0f} kWh", f"{start:%b %Y} to {end:%b %Y}", AMBER),
        card("Expected CO₂ saved vs grid", f"{f['co2_g'].sum():,.0f} g",
             f"kWh × ({f['grid'].iloc[-1]:.0f} − 41) g", GREEN, tip=f"That's {f['co2_g'].sum() / 1e6:,.1f} tonnes"),
        card("Based on", how, f"{f['site_name'].nunique()} sites still reporting", SKY),
    ])
    fig4 = px.bar(f, x="date", y="kwh", color="site_name", color_discrete_map=COLORS,
                  labels={"date": "", "kwh": "Expected kWh", "site_name": "Site"},
                  hover_data={"kwh": ":,.0f", "co2_g": ":,.0f", "source": True})
    add_totals(fig4, f, "date", "kwh")
    st.plotly_chart(style_fig(fig4))
    how_to_read("these are <b>estimates, not measured values</b>. Each month is the average of the same month "
                "in earlier years (months BVGEC noted as odd are left out), unless your file has a "
                "<b>forecast_kwh</b> column from our model. It assumes normal weather and no new sites. "
                "Sites that stopped reporting are left out. Future CO₂ uses the latest grid value.")

    t = f.groupby("site_name", as_index=False).agg(kwh=("kwh", "sum"), co2_g=("co2_g", "sum"))
    t.columns = ["Site", "Expected kWh", "Expected CO₂ saved (g)"]
    st.dataframe(t.round(0), hide_index=True)
