import math
import pandas as pd

# made-up demo data for people who open the app before uploading a csv (e.g. from the qr code).
# NOT bvgec's real numbers: the real file is under an NDA and never goes in the repo.
# same columns as an uploaded csv, so it runs through prepare() like normal data.

SAMPLE_NAME = "sample data (made up)"

# made-up sites: name -> size in kW
SAMPLE_SITES = {"Sample Site A": 120, "Sample Site B": 45, "Sample Site C": 15}

# rough share of a year's sun in each month for a southern alberta roof (jan..dec)
SHAPE = [0.30, 0.55, 0.95, 1.25, 1.55, 1.65, 1.70, 1.50, 1.15, 0.80, 0.40, 0.25]

# made-up wholesale price, $ per kWh, by year
POOL = {2022: 0.16, 2023: 0.13, 2024: 0.06, 2025: 0.05}


def make_sample(start_year=2022, end_year=2025):
    rows = []
    for site, kw in SAMPLE_SITES.items():
        for y in range(start_year, end_year + 1):
            for m in range(1, 13):
                # small repeatable "weather" wiggle, no randomness so every visitor sees the same numbers
                wiggle = 1 + 0.08 * math.sin(y * 7.1 + m * 2.3 + kw)
                kwh = round(kw * 95 * SHAPE[m - 1] * wiggle)
                rows.append({
                    "site_name": site,
                    "year": y,
                    "month": m,
                    "actual_generation_kwh": kwh,
                    "rate_per_kwh": 0.15,
                    "pool_price_kwh": round(POOL.get(y, 0.05) * (1 + 0.15 * math.sin(m)), 4),
                    "snow_cover_flag": 1 if m in (12, 1) and wiggle < 0.95 else 0,
                    # leave note empty: calc.forecast() skips rows that have a note
                    "note": "",
                })
    return pd.DataFrame(rows)
