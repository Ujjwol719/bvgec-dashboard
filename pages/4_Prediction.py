import pandas as pd
import plotly.express as px
import streamlit as st
from style import page_header, card, cards, how_to_read, style_fig, add_totals, short, AMBER, GREEN, SKY, CORAL, COLORS
from utils import need_data
from calc import error_by_site, model_check, forecast
from report import month_pdf

page_header("Check & Forecast", "Check any month, and see what's coming",
            "We predict how much electricity each site should make every month. Comparing that with what "
            "really happened shows how far BVGEC can trust it, and helps spot problems like snow on the "
            "panels or a broken part.")
df = need_data()

# ---------- check a month: click a site, a year and a month ----------
SITES = {"Baymag": ("near Exshaw", 291), "I-Place": ("Canmore", 127), "RCMUC": ("Canmore", 11), "TBT": ("Calgary", 26)}
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
fut = forecast(df, 12, st.session_state.get("data"))

st.subheader("Check any month")
st.caption("Click a site, then a year and a month. Past months show real vs predicted; future months show our estimate.")

sites = sorted(df["site_name"].unique())
if st.session_state.get("pick_site") not in sites:
    st.session_state.pick_site = sites[0]
cols = st.columns(len(sites))
for c, site in zip(cols, sites):
    town, kw = SITES.get(site, ("", None))
    with c.container(border=True):
        st.markdown(f"**{site}**  \n{town}" + (f" · {kw} kW" if kw else ""))
        chosen = st.session_state.pick_site == site
        if st.button("✓ Selected" if chosen else "Select", key=f"site_{site}", type="primary" if chosen else "secondary",
                     use_container_width=True):
            st.session_state.pick_site = site
            st.rerun()
site = st.session_state.pick_site

# months we can show for this site: real ones + the next 12 estimated ones
past = df[df["site_name"] == site]
ahead = fut[fut["site_name"] == site] if len(fut) > 0 else fut
dates = sorted(set(past["date"]) | (set(ahead["date"]) if len(ahead) > 0 else set()))
years = sorted({d.year for d in dates})
# start on the latest real month, not a future one
last_real = past["date"].max()
year = st.pills("Year", years, default=last_real.year, key=f"year_{site}") or last_real.year
months = [MONTHS[d.month - 1] for d in dates if d.year == year]
start = MONTHS[last_real.month - 1] if year == last_real.year else months[-1]
month = st.pills("Month", months, default=start, key=f"month_{site}_{year}") or start
pick = pd.Timestamp(year=year, month=MONTHS.index(month) + 1, day=1)

row = past[past["date"] == pick]
if len(row) > 0:
    r = row.iloc[0]
    real = r["kwh"]
    pred, plabel = None, ""
    if "predicted_kwh_with_weather" in past.columns and pd.notna(r.get("predicted_kwh_with_weather")):
        pred, plabel = r["predicted_kwh_with_weather"], "our model"
    elif pd.notna(r["est"]):
        pred, plabel = r["est"], "same month in earlier years"
    co2 = r["co2_g"]
    if pred is None:
        verdict, vcolor, vsub = "No prediction", SKY, "this site needs an earlier year of the same month first"
    else:
        diff = (real - pred) / pred * 100
        if diff >= 10:
            verdict, vcolor = "Better than expected 🌞", GREEN
        elif diff >= -10:
            verdict, vcolor = "On track ✅", GREEN
        elif diff >= -25:
            verdict, vcolor = "A bit low", AMBER
        else:
            verdict, vcolor = "Much lower ⚠️", CORAL
        # plain words: "8% less than predicted" instead of "-8% vs predicted"
        vsub = f"{abs(diff):.0f}% {'more' if diff >= 0 else 'less'} than predicted"
        if -10 <= diff < 10:
            vsub += " · within our normal range (±10%)"
        elif diff < -25:
            vsub += " · worth checking (snow, shade or a fault?)"
    facts = [("Predicted", f"{pred:,.0f} kWh" if pred is not None else "—", f"by {plabel}" if plabel else "", AMBER),
             ("Real", f"{real:,.0f} kWh", f"{site}, {pick:%B %Y}", GREEN),
             ("Verdict", verdict, vsub, vcolor),
             ("CO₂ saved", f"{co2:,.0f} g", "vs Alberta's grid", SKY)]
    note = r["note"]
    if note:
        st.info(f"BVGEC's note for this month: {note}")
else:
    r = ahead[ahead["date"] == pick].iloc[0]
    facts = [("Estimate", f"{r['kwh']:,.0f} kWh", f"{site}, {pick:%B %Y}", SKY),
             ("Real", "Not yet", "this month hasn't happened", AMBER),
             ("Based on", r["source"], "assumes normal weather", GREEN),
             ("CO₂ it should save", f"{r['co2_g']:,.0f} g", "estimate, vs Alberta's grid", SKY)]
    note = ""
cards([card(label, value, sub, color) for label, value, sub, color in facts])

# same month in other years, so the pick has context
same = past[past["month"] == pick.month][["year", "kwh"]].assign(what="Real")
if len(row) == 0:
    same = pd.concat([same, pd.DataFrame({"year": [year], "kwh": [r["kwh"]], "what": ["Estimate"]})])
same["picked"] = same["year"] == year
same["bar"] = same.apply(lambda x: "This month" if x["picked"] else x["what"], axis=1)
fig0 = px.bar(same, x="year", y="kwh", color="bar", text=[short(v) for v in same["kwh"]],
              color_discrete_map={"Real": "#5B6B62", "This month": AMBER, "Estimate": AMBER},
              labels={"year": "", "kwh": "kWh", "bar": ""})
fig0.update_traces(textposition="outside")
fig0.update_xaxes(type="category")
fig0.update_yaxes(range=[0, same["kwh"].max() * 1.2])
st.markdown(f"**{month} at {site}, every year**")
st.plotly_chart(style_fig(fig0, 300))
how_to_read("the orange bar is the month you picked; grey bars are the same month in other years. "
            "'On track' means within 10% of the prediction. 'Much lower' (more than 25% below) is worth a check.")

# one-page pdf of this month
try:
    pdf = month_pdf(site, pick, [(a, b, c) for a, b, c, _ in facts], same, note)
    st.download_button("📄 Download this month (PDF)", pdf, f"BVGEC_{site}_{pick:%Y_%m}.pdf", "application/pdf",
                       key=f"month_pdf_{site}_{pick:%Y%m}")
except Exception as e:
    st.warning("Couldn't make the PDF: " + str(e))
st.divider()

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
