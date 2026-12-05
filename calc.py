import pandas as pd

# only these 4 columns are a must, the rest get filled in if missing
NEEDED = ["site_name", "year", "month", "actual_generation_kwh"]

# alberta grid generation intensity, g co2 per kwh (Government of Alberta / NIR 2026), 2025-26 reuse 2024
GRID = {2019: 629, 2020: 578, 2021: 506, 2022: 459, 2023: 420, 2024: 335, 2025: 335, 2026: 335}

# solar isn't zero: panels have lifecycle emissions (IPCC 2014, rooftop median). all 4 sites are rooftop
SOLAR = 41

SUMMER = [6, 7, 8]
WINTER = [12, 1, 2]


def check_columns(df):
    return [c for c in NEEDED if c not in df.columns]


def add_estimate(df):
    # estimate = average of the same month in that site's earlier years
    est = []
    for _, r in df.iterrows():
        past = df[(df["site_name"] == r["site_name"]) & (df["month"] == r["month"]) & (df["year"] < r["year"])]
        est.append(past["kwh"].mean() if len(past) > 0 else None)
    return est


def prepare(raw):
    df = raw.copy()
    df["site_name"] = df["site_name"].astype(str).str.strip()
    df["year"] = pd.to_numeric(df["year"], errors="coerce")
    df["month"] = pd.to_numeric(df["month"], errors="coerce")
    df["kwh"] = pd.to_numeric(df["actual_generation_kwh"], errors="coerce")
    df = df.dropna(subset=["year", "month", "kwh"])
    df["year"] = df["year"].astype(int)
    df["month"] = df["month"].astype(int)
    df["date"] = pd.to_datetime(df["year"].astype(str) + "-" + df["month"].astype(str) + "-01")

    # optional columns
    if "note" not in df.columns:
        df["note"] = ""
    df["note"] = df["note"].fillna("").astype(str)

    if "snow_cover_flag" not in df.columns:
        df["snow_cover_flag"] = 0
    df["snow"] = pd.to_numeric(df["snow_cover_flag"], errors="coerce").fillna(0).astype(int)

    if "grid_g_co2_per_kwh" not in df.columns:
        df["grid_g_co2_per_kwh"] = df["year"].map(GRID)
    df["grid"] = pd.to_numeric(df["grid_g_co2_per_kwh"], errors="coerce")

    if "co2_avoided_kg" not in df.columns:
        df["co2_avoided_kg"] = df["kwh"] * (df["grid"] - SOLAR) / 1000
    df["co2_kg"] = pd.to_numeric(df["co2_avoided_kg"], errors="coerce").fillna(0)
    df["co2_g"] = df["co2_kg"] * 1000   # grams = kWh x (grid - solar) g/kWh

    for c in ["rate_per_kwh", "pool_price_kwh"]:
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors="coerce")

    df = df.sort_values(["site_name", "date"]).reset_index(drop=True)
    df["est"] = add_estimate(df)
    df["off"] = (df["kwh"] - df["est"]).abs()
    return df


def headline(df):
    return {
        "kwh": df["kwh"].sum(),
        "mwh": df["kwh"].sum() / 1000,
        "co2_g": df["co2_g"].sum(),
        "co2_t": df["co2_kg"].sum() / 1000,
        "sites": df["site_name"].nunique(),
        "months": df["date"].nunique(),
    }


def typical_year(df):
    # each month as % of that site's average month (100 = average)
    site_avg = df.groupby("site_name")["kwh"].transform("mean")
    d = df.assign(idx=df["kwh"] / site_avg * 100)
    return d.groupby(["site_name", "month"], as_index=False)["idx"].mean().round(0)


def summer_vs_winter(df):
    t = typical_year(df)
    s = t[t["month"].isin(SUMMER)]["idx"].mean()
    w = t[t["month"].isin(WINTER)]["idx"].mean()
    return s / w if w else None


def yearly(df):
    y = df.groupby(["year", "site_name"], as_index=False).agg(kwh=("kwh", "sum"), co2_kg=("co2_kg", "sum"),
                                                          co2_g=("co2_g", "sum"))
    y["mwh"] = y["kwh"] / 1000
    y["co2_t"] = y["co2_kg"] / 1000
    return y


def estimate_error(df):
    e = df.dropna(subset=["est"])
    if len(e) == 0:
        return None, None
    off = e["off"].mean()
    return off, off / e["kwh"].mean() * 100


def error_by_site(df):
    rows = []
    for s, g in df.dropna(subset=["est"]).groupby("site_name"):
        off = g["off"].mean()
        rows.append({"Site": s, "Months estimated": len(g),
                     "Off by (kWh a month)": round(off),
                     "% of a typical month": round(off / g["kwh"].mean() * 100)})
    return pd.DataFrame(rows)


def latest_full_year(df):
    # newest year where the file has all 12 months (for the home page card)
    counts = df.groupby("year")["month"].nunique()
    full = counts[counts == 12]
    if len(full) == 0:
        return None
    y = int(full.index.max())
    d = df[df["year"] == y]
    return {"year": y, "kwh": d["kwh"].sum(), "co2_g": d["co2_g"].sum(), "co2_t": d["co2_kg"].sum() / 1000}


def forecast(df, n=12, raw=None):
    # future months after the last month in the file.
    # if the uploaded csv has a forecast_kwh column (from our notebook model) we use that,
    # otherwise the same-month average of earlier clean years (assumes normal weather)
    last = df["date"].max()
    future = [last + pd.DateOffset(months=i) for i in range(1, n + 1)]

    # only sites still reporting in the last 3 months (I-Place stopped, so no forecast for it)
    recent = df[df["date"] > last - pd.DateOffset(months=3)]
    sites = sorted(recent["site_name"].unique())

    # model forecasts from the csv, if any
    model = {}
    if raw is not None and "forecast_kwh" in raw.columns:
        r = raw.copy()
        r["site_name"] = r["site_name"].astype(str).str.strip()
        r["year"] = pd.to_numeric(r["year"], errors="coerce")
        r["month"] = pd.to_numeric(r["month"], errors="coerce")
        r["forecast_kwh"] = pd.to_numeric(r["forecast_kwh"], errors="coerce")
        r = r.dropna(subset=["year", "month", "forecast_kwh"])
        for x in r.itertuples():
            model[(x.site_name, int(x.year), int(x.month))] = x.forecast_kwh

    clean = df[df["note"] == ""]
    latest_grid = GRID[max(GRID)]
    rows = []
    for s in sites:
        for d in future:
            key = (s, d.year, d.month)
            if key in model:
                kwh, how = model[key], "Model (from your file)"
            else:
                past = clean[(clean["site_name"] == s) & (clean["month"] == d.month)]
                if len(past) == 0:
                    continue
                kwh, how = past["kwh"].mean(), "Same-month average"
            grid = GRID.get(d.year, latest_grid)
            rows.append({"site_name": s, "date": d, "year": d.year, "month": d.month, "kwh": kwh,
                         "grid": grid, "co2_g": kwh * (grid - SOLAR), "source": how})
    return pd.DataFrame(rows)


def model_check(df, col="predicted_kwh_with_weather"):
    # only if the file has model predictions: compare model and simple estimate on the same months
    if col not in df.columns:
        return None
    d = df.copy()
    d["pred"] = pd.to_numeric(d[col], errors="coerce")
    # fair check: the simple estimate here leaves out months BVGEC noted as odd
    # (partial, fuse problem, estimated), same as in our notebook
    clean = d[d["note"] == ""]
    est = []
    for _, r in d.iterrows():
        past = clean[(clean["site_name"] == r["site_name"]) & (clean["month"] == r["month"]) & (clean["year"] < r["year"])]
        est.append(past["kwh"].mean() if len(past) > 0 else None)
    d["est"] = pd.to_numeric(pd.Series(est, index=d.index), errors="coerce")
    d = d.dropna(subset=["pred", "est"])
    if len(d) == 0:
        return None
    model_off = (d["kwh"] - d["pred"]).abs().mean()
    est_off = (d["kwh"] - d["est"]).abs().mean()
    return {"months": len(d), "model_off": model_off, "est_off": est_off,
            "better_pct": (est_off - model_off) / est_off * 100, "rows": d}
