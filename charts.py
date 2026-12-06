import re
import pandas as pd
import plotly.express as px
from calc import yearly, forecast, model_check, typical_year, SOLAR
from style import style_fig, add_totals, COLORS, AMBER, GREEN, SKY, CORAL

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


def stacked(d, x, y, ylabel, title):
    fig = px.bar(d, x=x, y=y, color="site_name", color_discrete_map=COLORS, title=title,
                 labels={x: "", y: ylabel, "site_name": "Site"}, hover_data={y: ":,.0f"})
    add_totals(fig, d, x, y)
    return style_fig(fig, 360)


def chart_for(question, df, raw=None):
    # gives back (figure, caption) or None if no chart fits
    q = question.lower()
    sites = find_sites(q, df)
    years = [int(y) for y in re.findall(r"20\d\d", q)]

    # 1. future / forecast
    if has(q, ["next", "future", "will ", "forecast", "expect", "coming", "upcoming"]) or \
            (years and max(years) > df["year"].max()):
        f = by_site(forecast(df, 12, raw), sites)
        if len(f) == 0:
            return None
        f = f.assign(month=f["date"].dt.strftime("%b %Y"))
        fig = stacked(f, "month", "kwh", "Expected kWh", "Estimate for the next 12 months")
        return fig, "Estimate, not measured: same month in past years, assuming normal weather."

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
        lr = r.melt(id_vars="date", value_vars=["kwh", "pred"], var_name="what", value_name="value")
        lr["what"] = lr["what"].map({"kwh": "Real", "pred": label})
        fig = px.bar(lr, x="date", y="value", color="what", barmode="group", title="Real vs predicted",
                     color_discrete_map={"Real": GREEN, label: AMBER}, labels={"date": "", "value": "kWh", "what": ""})
        return style_fig(fig, 360), "Green = what the roofs really made, orange = " + label.lower() + "."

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
        fig = px.bar(both, x="year", y="cents", color="what", barmode="group", title="BVGEC's price vs the market",
                     text=[f"{v:.1f}¢" for v in both["cents"]],
                     color_discrete_map={"BVGEC (fixed)": AMBER, "Market (average)": CORAL},
                     labels={"year": "", "cents": "¢ per kWh", "what": ""})
        fig.update_traces(textposition="outside")
        fig.update_xaxes(type="category")
        return style_fig(fig, 360), "Market = Alberta wholesale price; real bills add delivery fees."

    # 4. CO2
    if has(q, ["co2", "co₂", "carbon", "emission", "saved", "save", "avoid", "climate", "pollut"]):
        if has(q, ["grid", "gas", "coal", "per kwh", "compare", "vs", "dirty", "clean"]):
            g = df.loc[df["date"] == df["date"].max(), "grid"].iloc[0]
            src = pd.DataFrame({"source": ["BVGEC solar", "Alberta grid", "Natural gas", "Coal"], "g": [SOLAR, g, 490, 820]})
            fig = px.bar(src, x="g", y="source", orientation="h", text="g", title="Grams of CO₂ per kWh",
                         color="source", color_discrete_map={"BVGEC solar": GREEN, "Alberta grid": CORAL,
                                                             "Natural gas": "#A9B8AE", "Coal": "#6E7F75"},
                         labels={"g": "g CO₂ per kWh", "source": ""})
            fig.update_layout(showlegend=False)
            fig.update_yaxes(categoryorder="array", categoryarray=list(src["source"])[::-1])
            return style_fig(fig, 320), "Solar, gas and coal: IPCC 2014 life-cycle values. Grid: Government of Alberta."
        d = by_site(df, sites)
        if years:
            d = d[d["year"].isin(years)]
            if len(d) == 0:
                return None
            d = d.groupby(["date", "site_name"], as_index=False)["co2_g"].sum()
            d["month"] = d["date"].dt.strftime("%b %Y")
            return stacked(d, "month", "co2_g", "Grams of CO₂ saved", "CO₂ saved each month"), \
                "CO₂ saved = kWh × (Alberta grid − 41 g solar)."
        y = by_site(yearly(df), sites)
        return stacked(y, "year", "co2_g", "Grams of CO₂ saved", "CO₂ saved each year"), \
            "CO₂ saved = kWh × (Alberta grid − 41 g solar)."

    # 5. seasons / best month
    if not years and has(q, ["season", "summer", "winter", "best month", "worst month", "lowest", "highest",
                             "typical", "which month"]):
        d = by_site(df, sites).groupby(["month", "site_name"], as_index=False)["kwh"].mean()
        d["month_name"] = d["month"].apply(lambda m: MONTHS[m - 1])
        fig = px.bar(d, x="month_name", y="kwh", color="site_name", color_discrete_map=COLORS,
                     category_orders={"month_name": MONTHS}, title="An average month at each site",
                     labels={"month_name": "", "kwh": "Average kWh", "site_name": "Site"})
        return style_fig(fig, 360), "Average of every year in the file, for each calendar month."

    # 6. a specific year
    if years:
        d = by_site(df, sites)
        d = d[d["year"].isin(years)]
        if len(d) == 0:
            return None
        d = d.assign(month=d["date"].dt.strftime("%b %Y"))
        return stacked(d, "month", "kwh", "kWh", "Electricity made each month"), "Real kWh from BVGEC's meters."

    # 7. production in general, or a site
    if sites or has(q, ["kwh", "energy", "electric", "power", "produc", "generat", "made", "make", "total"]):
        y = by_site(yearly(df), sites)
        return stacked(y, "year", "kwh", "kWh", "Electricity made each year"), "Real kWh from BVGEC's meters."

    return None
