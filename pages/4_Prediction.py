import plotly.express as px
import streamlit as st
from style import page_header, card, cards, how_to_read, style_fig, add_totals, short, AMBER, GREEN, SKY, COLORS
from utils import need_data
from calc import error_by_site, model_check, forecast

page_header("Prediction", "How close are our predictions?",
            "We predict how much electricity each site should make every month. Comparing that with what "
            "really happened shows how far BVGEC can trust it, and helps spot problems like snow on the "
            "panels or a broken part.")
df = need_data()

# use our model's predictions if the file has them, otherwise the simple same-month estimate
m = model_check(df)
if m:
    rows, label = m["rows"], "Our prediction"
    off, better = m["model_off"], m["better_pct"]
else:
    rows = df.dropna(subset=["est"]).assign(pred=lambda d: d["est"])
    label, better = "Simple estimate", None
    off = (rows["kwh"] - rows["pred"]).abs().mean() if len(rows) > 0 else None

if off is None:
    st.info("Not enough history yet: each site needs at least two years of the same month.")
else:
    pct = off / rows["kwh"].mean() * 100
    items = [
        card("Off by", f"{off:,.0f} kWh", "per site per month, on average", AMBER),
        card("That's about", f"{pct:.0f}%", "of a typical month", SKY),
    ]
    if better is not None:
        items.append(card("Better than a simple guess by", f"{better:.0f}%", "our goal was 10%", GREEN))
    cards(items)

    st.subheader("Real vs predicted, each month")
    r = rows.groupby("date", as_index=False)[["kwh", "pred"]].sum()
    lr = r.melt(id_vars="date", value_vars=["kwh", "pred"], var_name="what", value_name="value")
    lr["what"] = lr["what"].map({"kwh": "Real", "pred": label})
    show_text = len(r) <= 12   # labels only fit when there aren't too many months
    fig = px.bar(lr, x="date", y="value", color="what", barmode="group",
                 text=[short(v) for v in lr["value"]] if show_text else None,
                 color_discrete_map={"Real": GREEN, label: AMBER},
                 labels={"date": "", "value": "kWh (all selected sites)", "what": ""},
                 hover_data={"value": ":,.0f"})
    if show_text:
        fig.update_traces(textposition="outside")
    st.plotly_chart(style_fig(fig))
    how_to_read(f"for each month, the green bar is what the roofs really made and the orange bar is "
                f"{label.lower()}. The closer the two bars, the better. Big gaps are mostly winter months, "
                f"when snow can cover the panels.")

    with st.expander("More detail: how close it is at each site"):
        st.dataframe(error_by_site(df.dropna(subset=["est"])), hide_index=True)
        st.caption("This table uses the simple estimate (average of the same month in earlier years).")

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
