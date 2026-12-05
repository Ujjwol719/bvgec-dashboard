import pandas as pd
from calc import headline, yearly, model_check, forecast

MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September",
          "October", "November", "December"]

# small models so it runs on streamlit community cloud (flan-t5-large is too big there)
EMBED_MODEL = "all-MiniLM-L6-v2"
LLM_MODEL = "google/flan-t5-base"


def build_docs(df, raw=None):
    # turn the uploaded table into short text "documents" the bot can search.
    # we do the maths here, so the model only has to read numbers, not calculate them.
    docs = {}
    h = headline(df)
    start, end = df["date"].min(), df["date"].max()

    docs["about"] = (
        "Bow Valley Green Energy Cooperative (BVGEC) is a volunteer-run solar co-op in Alberta. "
        "It puts solar panels on community buildings and each building pays a fixed price for the power. "
        "This dashboard predicts monthly solar generation and the CO2 it saves compared with Alberta's grid. "
        "It also supports SDG 7, affordable and clean energy. "
        "CO2 saved (grams) = kWh x (Alberta grid grams per kWh - 41 grams for solar). "
        "41 g/kWh is the IPCC 2014 lifecycle value for rooftop solar; all 4 BVGEC sites are rooftop. "
        "Grid factors from the Government of Alberta: 459 g/kWh in 2022, 420 in 2023, 335 in 2024, "
        "and 2025-2026 reuse 335. "
        "The simple estimate for a month is the average of the same month in that site's earlier years."
    )

    docs["overall"] = (
        f"In total, the uploaded file has {h['sites']} sites and {h['months']} months, "
        f"from {start:%B %Y} to {end:%B %Y}. "
        f"Total clean energy made: {h['kwh']:,.0f} kWh. "
        f"Total CO2 saved vs the grid: {h['co2_g']:,.0f} grams, which is {h['co2_t']:,.1f} tonnes. "
        f"Sites: {', '.join(sorted(df['site_name'].unique()))}."
    )

    y = yearly(df)
    for yr, g in y.groupby("year"):
        parts = [f"{r.site_name} {r.kwh:,.0f} kWh ({r.co2_g:,.0f} g CO2)" for r in g.itertuples()]
        docs[f"year_{yr}"] = (
            f"In {yr}, all sites together made {g["kwh"].sum():,.0f} kWh and saved "
            f"{g['co2_g'].sum():,.0f} grams of CO2 ({g['co2_g'].sum() / 1e6:,.1f} tonnes). "
            f"By site in {yr}: " + "; ".join(parts) + "."
        )

    for site, g in df.groupby("site_name"):
        by_month = g.groupby("month")["kwh"].mean()
        best, worst = int(by_month.idxmax()), int(by_month.idxmin())
        text = (
            f"{site} has {len(g)} months of data, from {g['date'].min():%B %Y} to {g['date'].max():%B %Y}. "
            f"{site} made {g['kwh'].sum():,.0f} kWh in total and saved {g['co2_g'].sum():,.0f} grams of CO2. "
            f"An average month at {site} is {g['kwh'].mean():,.0f} kWh. "
            f"{site}'s best month on average is {MONTHS[best - 1]} ({by_month.max():,.0f} kWh) "
            f"and its lowest is {MONTHS[worst - 1]} ({by_month.min():,.0f} kWh)."
        )
        if "rate_per_kwh" in g.columns and g["rate_per_kwh"].notna().any():
            text += f" {site}'s fixed BVGEC price is {g['rate_per_kwh'].median() * 100:.0f} cents per kWh."
        docs[f"site_{site}"] = text

        # one document per site per year with every month, for "how much in July 2024" questions
        for yr, gy in g.groupby("year"):
            months = "; ".join(f"{MONTHS[int(r.month) - 1]} {r.kwh:,.0f} kWh" for r in gy.itertuples())
            docs[f"{site}_{yr}"] = f"{site} monthly production in {yr} (kWh made each month in {yr} at {site}): {months}."

    noted = df[df["note"] != ""]
    if len(noted) > 0:
        items = "; ".join(f"{r.site_name} {r.date:%B %Y}: {r.note}" for r in noted.itertuples())
        docs["notes"] = f"Months BVGEC noted as unusual: {items}."

    if "pool_price_kwh" in df.columns and df["pool_price_kwh"].notna().any():
        m = df.groupby("date")["pool_price_kwh"].first().dropna() * 100
        per_year = "; ".join(f"{yr}: {v:.1f} cents" for yr, v in m.groupby(m.index.year).mean().items())
        docs["prices"] = (
            f"Alberta's wholesale market price (AESO) ranged from {m.min():.1f} to {m.max():.1f} cents per kWh "
            f"by month. Average by year: {per_year}. BVGEC's price stays fixed at each site."
        )

    mc = model_check(df)
    if mc:
        docs["model"] = (
            f"Our model with weather was off by {mc['model_off']:,.0f} kWh a month on average, "
            f"and the simple estimate by {mc['est_off']:,.0f} kWh, on the same {mc['months']} months. "
            f"So the model is {mc['better_pct']:.1f}% better than the simple estimate. "
            f"The goal was at least 10% better."
        )
    # future: estimate for the next 12 months, so questions like "how much will we make next year" work
    f = forecast(df, 12, raw)
    if len(f) > 0:
        start, end = f["date"].min(), f["date"].max()
        how = " and ".join(sorted(f["source"].unique())).lower()
        note = (f"This is an estimate (prediction), not a measured value, based on the {how}, "
                f"assuming normal weather and no new sites.")
        parts = [f"{r.site_name} {r.kwh:,.0f} kWh" for r in f.groupby("site_name", as_index=False)["kwh"].sum().itertuples()]
        docs["future"] = (
            f"Future prediction for the next 12 months, {start:%B %Y} to {end:%B %Y}: all sites together "
            f"are expected to generate about {f['kwh'].sum():,.0f} kWh of energy and save about "
            f"{f['co2_g'].sum():,.0f} grams of CO2 ({f['co2_g'].sum() / 1e6:,.1f} tonnes) compared with "
            f"Alberta's grid. By site: " + "; ".join(parts) + ". " + note
        )
        for yr, g in f.groupby("year"):
            months = "; ".join(f"{MONTHS[int(m) - 1]} {v:,.0f} kWh" for m, v in g.groupby("month")["kwh"].sum().items())
            docs[f"future_{yr}"] = (
                f"Predicted energy generation in {yr} (future estimate for the months of {yr} after the data ends): "
                f"all sites are expected to make about {g['kwh'].sum():,.0f} kWh and save about "
                f"{g['co2_g'].sum():,.0f} grams of CO2. Expected each month in {yr}: {months}. " + note
            )
        for site, g in f.groupby("site_name"):
            months = "; ".join(f"{r.date:%B %Y} {r.kwh:,.0f} kWh" for r in g.itertuples())
            docs[f"future_{site}"] = (
                f"Predicted future generation at {site} for the next 12 months: about {g['kwh'].sum():,.0f} kWh "
                f"in total. Expected each month at {site}: {months}. " + note
            )
    return docs


def make_prompt(query, context):
    # same idea as the sample notebook, plus: only answer from the context
    return (
        "You are a helpful assistant for a solar energy co-op. Use ONLY the context below to answer. "
        "If the answer is not in the context, say you don't know. Keep numbers exactly as written.\n\n"
        f"Context:\n{context}\n\n"
        f"Question: {query}\n\n"
        "Answer:"
    )
