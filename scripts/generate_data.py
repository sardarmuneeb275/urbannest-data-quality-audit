"""
generate_data.py - builds the UrbanNest sample listings dataset.

All data is synthetic. No real listings, agents or customers are used.

Run from the repo root:
    python scripts/generate_data.py

The random seed is fixed (SEED = 42), so every run produces the exact same
file: 2,000 rows, with the same problems in the same places.

Output:
    data/urbannest_listings_raw.csv     the messy dataset (what the agency sees)
    data/known_issues.json              how many problems were injected, by type
                                        (the "answer key" used to check the audit)
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

SEED = 42
N_UNIQUE = 1900          # distinct properties
N_DUPLICATES = 100       # extra duplicate rows -> 2,000 rows in total
OUT_DIR = Path(__file__).resolve().parent.parent / "data"

rng = np.random.default_rng(SEED)

# ---------------------------------------------------------------- reference data
CITIES = {
    # city: (price per sq ft in PKR, [areas/neighbourhoods])
    "Islamabad": (14500, ["F-7", "G-11", "E-11", "DHA Phase 2", "Bahria Enclave"]),
    "Rawalpindi": (9500, ["Satellite Town", "Bahria Town", "Chaklala Scheme 3", "Saddar", "Gulraiz"]),
    "Lahore": (12000, ["DHA Phase 5", "Johar Town", "Gulberg", "Model Town", "Bahria Town"]),
    "Karachi": (11000, ["Clifton", "DHA Phase 6", "Gulshan-e-Iqbal", "North Nazimabad", "Bahria Town"]),
    "Peshawar": (7500, ["Hayatabad", "University Town", "Regi Model Town", "Cantt", "Gulbahar"]),
}
CITY_NAMES = list(CITIES)
CITY_WEIGHTS = [0.25, 0.22, 0.23, 0.18, 0.12]

AGENTS = ["Ayesha Khan", "Bilal Ahmed", "Hamza Malik", "Sana Tariq", "Usman Raza",
          "Fatima Noor", "Zain Abbas", "Hira Aslam", "Omar Farooq", "Mehwish Ali"]
SOURCES = ["Zameen", "OLX", "Agency Website", "Walk-in", "Partner Portal"]
SOURCE_WEIGHTS = [0.40, 0.20, 0.20, 0.10, 0.10]

START, END = pd.Timestamp("2026-01-01"), pd.Timestamp("2026-12-04")
STREETS = ["Street", "Road", "Avenue", "Lane"]


def pick(idx_or_none, n):
    """Return n distinct random row positions."""
    return rng.choice(n, size=idx_or_none, replace=False)


# ---------------------------------------------------------------- clean base data
n = N_UNIQUE
city = rng.choice(CITY_NAMES, size=n, p=CITY_WEIGHTS)
area_sqft = np.round(rng.lognormal(mean=7.1, sigma=0.45, size=n)).clip(400, 6000)
bedrooms = np.clip(np.round(area_sqft / 650 + rng.normal(0, 0.7, n)), 1, 7).astype(int)
rate = np.array([CITIES[c][0] for c in city])
price = np.round(area_sqft * rate * rng.normal(1.0, 0.12, n), -4)   # PKR, rounded to 10k
days = rng.integers(0, (END - START).days + 1, size=n)
listing_date = START + pd.to_timedelta(days, unit="D")

addresses = []
for c in city:
    hood = rng.choice(CITIES[c][1])
    addresses.append(f"House {rng.integers(1, 400)}, Street {rng.integers(1, 60)}, {hood}")

df = pd.DataFrame({
    "property_id": [f"UN-{i:05d}" for i in range(1, n + 1)],
    "address": addresses,
    "city": city,
    "price": price,
    "area": area_sqft,
    "bedrooms": bedrooms,
    "listing_date": listing_date,
    "agent": rng.choice(AGENTS, size=n),
    "source": rng.choice(SOURCES, size=n, p=SOURCE_WEIGHTS),
})

issues = {}

# ---------------------------------------------------------------- inject problems
# Columns that will hold mixed types are converted to object first.
df["price"] = df["price"].astype(object)
df["area"] = df["area"].astype(object)
df["bedrooms"] = df["bedrooms"].astype(object)

# 1. Price: wrong magnitude outliers (data-entry slips) - done before text formats
out_hi = pick(15, n)
out_lo = pick(10, n)
for i in out_hi:
    df.at[i, "price"] = float(df.at[i, "price"]) * 100      # extra zeros
for i in out_lo:
    if i not in out_hi:
        df.at[i, "price"] = round(float(df.at[i, "price"]) / 1000, 1)  # missing zeros
issues["price_outliers_injected"] = 25

# 2. Price: mixed formats ("PKR 12,500,000", "1.25 Cr", "12.5M")
fmt_idx = pick(220, n)
for k, i in enumerate(fmt_idx):
    v = df.at[i, "price"]
    if isinstance(v, str):
        continue
    v = float(v)
    style = k % 3
    if style == 0:
        df.at[i, "price"] = f"PKR {v:,.0f}"
    elif style == 1:
        df.at[i, "price"] = f"{v / 1e7:.2f} Cr"
    else:
        df.at[i, "price"] = f"{v / 1e6:.1f}M"
issues["price_text_formats_injected"] = 220

# 3. Price: missing
miss_price = pick(120, n)
df.loc[miss_price, "price"] = np.nan
issues["price_missing_injected"] = 120

# 4. Area: unit mix (marla / sq m as text), impossible values, missing
unit_idx = pick(90, n)
for k, i in enumerate(unit_idx):
    a = float(df.at[i, "area"])
    if k % 2 == 0:
        df.at[i, "area"] = f"{a / 272.25:.1f} marla"      # 1 marla = 272.25 sq ft
    else:
        df.at[i, "area"] = f"{a * 0.092903:.0f} sq m"
issues["area_text_units_injected"] = 90
bad_area = pick(12, n)
for k, i in enumerate(bad_area):
    df.at[i, "area"] = [0, -250, 999999][k % 3]
issues["area_impossible_injected"] = 12
df.loc[pick(60, n), "area"] = np.nan
issues["area_missing_injected"] = 60

# 5. Bedrooms: missing and implausible values
df.loc[pick(40, n), "bedrooms"] = np.nan
for k, i in enumerate(pick(12, n)):
    df.at[i, "bedrooms"] = [0, 25, -1][k % 3]
issues["bedrooms_missing_injected"] = 40
issues["bedrooms_implausible_injected"] = 12

# 6. Listing date: mixed formats, missing, and future dates
df["listing_date"] = df["listing_date"].dt.strftime("%Y-%m-%d").astype(object)
for k, i in enumerate(pick(400, n)):
    d = pd.Timestamp(df.at[i, "listing_date"])
    df.at[i, "listing_date"] = [d.strftime("%d/%m/%Y"), d.strftime("%d %b %Y"),
                                d.strftime("%m-%d-%Y")][k % 3]
issues["date_non_iso_formats_injected"] = 400
for i in pick(20, n):
    df.at[i, "listing_date"] = "2027-%02d-%02d" % (rng.integers(1, 13), rng.integers(1, 29))
issues["date_future_injected"] = 20
df.loc[pick(25, n), "listing_date"] = np.nan
issues["date_missing_injected"] = 25

# 7. Agent: inconsistent case / spacing, missing
for i in pick(150, n):
    name = df.at[i, "agent"]
    df.at[i, "agent"] = rng.choice([name.upper(), name.lower(), f"  {name} "])
df.loc[pick(30, n), "agent"] = np.nan
issues["agent_inconsistent_injected"] = 150
issues["agent_missing_injected"] = 30

# 8. Source: spelling variants
variants = {"Zameen": ["zameen.com", "ZAMEEN", "Zameen "], "OLX": ["olx", "OLX.com.pk"],
            "Agency Website": ["agency website", "Website"], "Walk-in": ["walk in", "Walk In"],
            "Partner Portal": ["partner portal", "Partner-Portal"]}
for i in pick(180, n):
    s = df.at[i, "source"]
    df.at[i, "source"] = rng.choice(variants[s])
issues["source_variants_injected"] = 180

# 9. Address: missing
df.loc[pick(15, n), "address"] = np.nan
issues["address_missing_injected"] = 15

# 10. Duplicates: same property listed again (exact copies + near copies)
dup_src = rng.choice(n, size=N_DUPLICATES, replace=False)
dups = df.iloc[dup_src].copy()
exact, near = dups.iloc[:60], dups.iloc[60:].copy()
near["source"] = rng.choice(SOURCES, size=len(near))               # re-listed on another portal
near["address"] = near["address"].map(lambda a: a.upper() if isinstance(a, str) else a)
df = pd.concat([df, exact, near], ignore_index=True)
issues["duplicate_exact_rows_injected"] = 60
issues["duplicate_near_rows_injected"] = 40

# ---------------------------------------------------------------- shuffle + save
df = df.sample(frac=1, random_state=SEED).reset_index(drop=True)
OUT_DIR.mkdir(exist_ok=True)
df.to_csv(OUT_DIR / "urbannest_listings_raw.csv", index=False)

issues["seed"] = SEED
issues["total_rows"] = len(df)
issues["note"] = ("Counts are injected events. Overlaps (e.g. a missing price that was also "
                  "a text format) mean observed counts can differ slightly.")
(OUT_DIR / "known_issues.json").write_text(json.dumps(issues, indent=2))

print(f"Wrote {len(df)} rows x {df.shape[1]} columns to {OUT_DIR / 'urbannest_listings_raw.csv'}")
print(f"Seed: {SEED}")
