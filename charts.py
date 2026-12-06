import re
import pandas as pd
import plotly.express as px
from calc import yearly, forecast, model_check, typical_year, SOLAR
from style import style_fig, add_totals, COLORS, AMBER, GREEN, CORAL

# the chatbot uses this to pick a chart that matches the question.
# simple keyword matching: reliable, and the numbers always come from code, not the AI

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def has(q, words):
    return any(w in q for w in words)


def find_sites(q, df):
    found = []
    for s in df["site_name"].unique():
        name = s.lower()
        if name in q or name.replace("-", "") in q.replace("-", ""):
            found.append(s)
    return found


def by_site(fig_df, sites):
    return fig_df[fig_df["site_name"].isin(sites)] if sites else fig_df


def tidy(fig, height=360):
    # title is shown above the chart as text, so it can't sit on the legend.
    # flat month labels with room at the bottom so they don't get cut off
    style_fig(fig, height)
    fig.update_xaxes(tickangle=0)
    fig.update_layout(margin=dict(l=10, r=10, t=40, b=40))
    return fig


def stacked(d, x, y, ylabel):
    # keep months in time order (plotly would order them by the first site otherwise)
    order = list(d.sort_values("date")[x].unique()) if "date" in d.columns else sorted(d[x].unique())
    fig = px.bar(d, x=x, y=y, color="site_name", color_discrete_map=COLORS, category_orders={x: order},
                 labels={x: "", y: ylabel, "site_name": "Site"}, hover_data={y: ":,.0f"})
    add_totals(fig, d, x, y)
    if "date" not in d.columns:
        fig.update_xaxes(type="category")
    # spec = the plain data behind the chart, so the PDF can redraw it with matplotlib
    spec = {"kind": "stacked", "data": d[[x, "site_name", y]].copy(), "x": x, "y": y, "color": "site_name",
            "order": order, "ylabel": ylabel}
    return tidy(fig), spec


def chart_for(question, df, raw=None):
    # gives back (figure, caption, title, spec) or None if no chart fits
    q = question.lower()
    sites = find_sites(q, df)
    years = [int(y) for y in re.findall(r"20\d\d", q)]

    # 1. future / forecast
    if has(q, ["next", "future", "will ", "forecast", "expect", "coming", "upcoming"]) or \
            (years and max(years) > df["year"].max()):
        f = by_site(forecast(df, 12, raw), sites)
        if len(f) == 0:
            return None
        f = f.assign(month=f["date"].dt.strftime("%b %y"))
        fig, spec = stacked(f, "month", "kwh", "Expected kWh")
        return fig, "Estimate, not measured: same month in past years, assuming normal weather.", \
            "Estimate for the next 12 months", spec

    # 2. how accurate is the model
    if has(q, ["accura", "how close", "real vs", "actual vs", "error", "off by", "model", "prediction"]):
        m = model_check(df)
        if m:
            rows, label = m["rows"], "Our prediction"
        else:
            rows, label = df.dropna(subset=["est"]).assign(pred=lambda d: d["est"]), "Simple estimate"
        rows = by_site(rows, sites)
        if len(rows) == 0:
            return None
        r = rows.groupby("date", as_index=False)[["kwh", "pred"]].sum().tail(12)
        r["month"] = r["date"].dt.strftime("%b %y")
        lr = r.melt(id_vars="month", value_vars=["kwh", "pred"], var_name="what", value_name="value")
        lr["what"] = lr["what"].map({"kwh": "Real", "pred": label})
        fig = px.bar(lr, x="month", y="value", color="what", barmode="group", category_orders={"month": list(r["month"])},
                     color_discrete_map={"Real": GREEN, label: AMBER}, labels={"month": "", "value": "kWh", "what": ""})
        spec = {"kind": "group", "data": lr, "x": "month", "y": "value", "color": "what", "order": list(r["month"]),
                "colors": {"Real": GREEN, label: AMBER}, "ylabel": "kWh"}
        return tidy(fig), "Green = what the roofs really made, orange = " + label.lower() + ".", "Real vs predicted", spec

    # 3. price / affordability
    if has(q, ["price", "cost", "afford", "market", "cheap", "expensive", "cent", "pay"]):
        if "rate_per_kwh" not in df.columns or "pool_price_kwh" not in df.columns:
            return None
        yb = df.groupby("year", as_index=False)["rate_per_kwh"].mean()
        yb["cents"], yb["what"] = yb["rate_per_kwh"] * 100, "BVGEC (fixed)"
        m = df.groupby("date", as_index=False)["pool_price_kwh"].first().dropna()
        m["year"], m["cents"] = m["date"].dt.year, m["pool_price_kwh"] * 100
        ym = m.groupby("year", as_index=False)["cents"].mean()
        ym["what"] = "Market (average)"
        both = pd.concat([yb[["year", "cents", "what"]], ym])
        fig = px.bar(both, x="year", y="cents", color="what", barmode="group",
                     text=[f"{v:.1f}¢" for v in both["cents"]],
                     color_discrete_map={"BVGEC (fixed)": AMBER, "Market (average)": CORAL},
                     labels={"year": "", "cents": "¢ per kWh", "what": ""})
        fig.update_traces(textposition="outside")
        fig.update_xaxes(type="category")
        fig.update_yaxes(range=[0, both["cents"].max() * 1.2])
        spec = {"kind": "group", "data": both, "x": "year", "y": "cents", "color": "what",
                "order": sorted(both["year"].unique()), "ylabel": "¢ per kWh", "fmt": "{:.1f}¢",
                "colors": {"BVGEC (fixed)": AMBER, "Market (average)": CORAL}}
        return tidy(fig), "Market = Alberta wholesale price; real bills add delivery fees.", \
            "BVGEC's price vs the market", spec

    # 4. CO2
    if has(q, ["co2", "co₂", "carbon", "emission", "saved", "save", "avoid", "climate", "pollut"]):
        if has(q, ["grid", "gas", "coal", "per kwh", "compare", "vs", "dirty", "clean"]):
            g = df.loc[df["date"] == df["date"].max(), "grid"].iloc[0]
            src = pd.DataFrame({"source": ["BVGEC solar", "Alberta grid", "Natural gas", "Coal"], "g": [SOLAR, g, 490, 820]})
            fig = px.bar(src, x="g", y="source", orientation="h", text="g",
                         color="source", color_discrete_map={"BVGEC solar": GREEN, "Alberta grid": CORAL,
                                                             "Natural gas": "#A9B8AE", "Coal": "#6E7F75"},
                         labels={"g": "g CO₂ per kWh", "source": ""})
            fig.update_traces(texttemplate="%{text:.0f} g", textposition="outside")
            fig.update_layout(showlegend=False)
            fig.update_xaxes(range=[0, 950])
            fig.update_yaxes(categoryorder="array", categoryarray=list(src["source"])[::-1])
            spec = {"kind": "hbar", "names": list(src["source"]), "values": list(src["g"]), "fmt": "{:.0f} g",
                    "colors": [GREEN, CORAL, "#A9B8AE", "#6E7F75"], "ylabel": "g CO₂ per kWh"}
            return tidy(fig, 320), "Solar, gas and coal: IPCC 2014 life-cycle values. Grid: Government of Alberta.", \
                "Grams of CO₂ per kWh", spec
        d = by_site(df, sites)
        if years:
            d = d[d["year"].isin(years)]
            if len(d) == 0:
                return None
            d = d.groupby(["date", "site_name"], as_index=False)["co2_g"].sum()
            d["month"] = d["date"].dt.strftime("%b %y")
            fig, spec = stacked(d, "month", "co2_g", "Grams of CO₂ saved")
            return fig, "CO₂ saved = kWh × (Alberta grid − 41 g solar).", "CO₂ saved each month", spec
        y = by_site(yearly(df), sites)
        fig, spec = stacked(y, "year", "co2_g", "Grams of CO₂ saved")
        return fig, "CO₂ saved = kWh × (Alberta grid − 41 g solar).", "CO₂ saved each year", spec

    # 5. seasons / best month
    if not years and has(q, ["season", "summer", "winter", "best month", "worst month", "lowest", "highest",
                             "typical", "which month"]):
        d = by_site(df, sites).groupby(["month", "site_name"], as_index=False)["kwh"].mean()
        d["month_name"] = d["month"].apply(lambda m: MONTHS[m - 1])
        fig = px.bar(d, x="month_name", y="kwh", color="site_name", color_discrete_map=COLORS,
                     category_orders={"month_name": MONTHS},
                     labels={"month_name": "", "kwh": "Average kWh", "site_name": "Site"})
        spec = {"kind": "stacked", "data": d[["month_name", "site_name", "kwh"]], "x": "month_name", "y": "kwh",
                "color": "site_name", "order": MONTHS, "ylabel": "Average kWh"}
        return tidy(fig), "Average of every year in the file, for each calendar month.", \
            "An average month at each site", spec

    # 6. a specific year
    if years:
        d = by_site(df, sites)
        d = d[d["year"].isin(years)]
        if len(d) == 0:
            return None
        d = d.assign(month=d["date"].dt.strftime("%b %y"))
        fig, spec = stacked(d, "month", "kwh", "kWh")
        return fig, "Real kWh from BVGEC's meters.", "Electricity made each month", spec

    # 7. production in general, or a site
    if sites or has(q, ["kwh", "energy", "electric", "power", "produc", "generat", "made", "make", "total"]):
        y = by_site(yearly(df), sites)
        fig, spec = stacked(y, "year", "kwh", "kWh")
        return fig, "Real kWh from BVGEC's meters.", "Electricity made each year", spec

    return None


def direct_answer(question, df, raw=None):
    # for the key number questions the code writes the answer itself, so the small AI model
    # can't pick the wrong fact (it once gave TBT's total for "all sites, next 12 months")
    q = question.lower()
    sites = find_sites(q, df)
    who = " and ".join(sites) if sites else "all BVGEC sites"
    years = [int(y) for y in re.findall(r"20\d\d", q)]

    # next 12 months / future
    if has(q, ["next", "future", "will ", "forecast", "expect", "coming", "upcoming"]) or \
            (years and max(years) > df["year"].max()):
        f = by_site(forecast(df, 12, raw), sites)
        if len(f) == 0:
            return None
        if years and max(years) > df["year"].max():
            f = f[f["year"].isin(years)]
            if len(f) == 0:
                return None
            span = f"the months of {', '.join(str(y) for y in years)} we can estimate ({f['date'].min():%b %Y} – {f['date'].max():%b %Y})"
        else:
            span = f"the next 12 months ({f['date'].min():%b %Y} – {f['date'].max():%b %Y})"
        return (f"{who[0].upper() + who[1:]} should make about {f['kwh'].sum():,.0f} kWh in {span}, "
                f"saving about {f['co2_g'].sum() / 1e6:,.1f} tonnes of CO₂ compared with Alberta's grid. "
                f"This is an estimate, assuming normal weather.")

    d = by_site(df, sites)
    if years:
        d = d[d["year"].isin(years)]
    if len(d) == 0:
        return None
    when = f"in {', '.join(str(y) for y in years)}" if years else \
        f"from {d['date'].min():%b %Y} to {d['date'].max():%b %Y}"

    # CO2 saved
    if has(q, ["co2", "co₂", "carbon", "emission", "saved", "save", "avoid"]) and \
            not has(q, ["grid", "gas", "coal", "per kwh", "vs", "compare"]):
        return (f"{who[0].upper() + who[1:]} saved about {d['co2_g'].sum() / 1e6:,.1f} tonnes of CO₂ "
                f"({d['co2_g'].sum():,.0f} g) {when}, compared with Alberta's grid.")

    # total energy (only for 'how much / total' questions, not a single month)
    month_words = ["january", "february", "march", "april", "may ", "june", "july", "august", "september",
                   "october", "november", "december", " jan ", " feb ", " mar ", " apr ", " jun ", " jul ",
                   " aug ", " sep ", " oct ", " nov ", " dec "]
    if has(q, ["how much", "total", "made", "make", "produc", "generat"]) and not has(q + " ", month_words) \
            and has(q, ["kwh", "energy", "electric", "power", "produc", "generat", "made", "make"]):
        return f"{who[0].upper() + who[1:]} made {d['kwh'].sum():,.0f} kWh {when}."
    return None
