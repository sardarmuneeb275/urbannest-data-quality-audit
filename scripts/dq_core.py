"""
dq_core.py - shared rules, parsers, cleaning and quality metrics for the
UrbanNest data quality audit.

Everything the cleaning script (clean_data.py), the validation script
(validate_data.py), the tests and the Task 3 dashboard need lives here, so the
same rule is never written twice.

All functions expect the CSV to be read as text:  pd.read_csv(path, dtype=str)
"""
import re
from datetime import datetime

import numpy as np
import pandas as pd

# ----------------------------------------------------------------------------
# Business rules (change them here and every script follows)
# ----------------------------------------------------------------------------
AS_OF_DEFAULT = "2026-12-04"          # listings dated after this are "future dates"
DATE_MIN = pd.Timestamp("2000-01-01")

PRICE_MIN, PRICE_MAX = 500_000, 150_000_000   # PKR
AREA_MIN, AREA_MAX = 100, 10_000              # square feet
BEDROOMS_MIN, BEDROOMS_MAX = 1, 10

# Unit conversions to square feet. 1 marla = 272.25 sq ft is the common Punjab/
# Islamabad definition; some regions use 225. Change here if UrbanNest differs.
AREA_UNITS = {"": 1.0, "sqft": 1.0, "sft": 1.0, "marla": 272.25, "marlas": 272.25,
              "kanal": 5445.0, "sqm": 10.7639, "sqyd": 9.0}
PRICE_UNITS = {"": 1, "k": 1e3, "lac": 1e5, "lakh": 1e5, "m": 1e6, "mn": 1e6,
               "million": 1e6, "cr": 1e7, "crore": 1e7}
DATE_FORMATS = ["%Y-%m-%d", "%d/%m/%Y", "%d %b %Y", "%m-%d-%Y"]

CANON_SOURCES = ["Zameen", "OLX", "Agency Website", "Walk-in", "Partner Portal"]
SOURCE_MAP = {
    "zameen": "Zameen", "zameen.com": "Zameen",
    "olx": "OLX", "olx.com.pk": "OLX",
    "agency website": "Agency Website", "website": "Agency Website",
    "walk-in": "Walk-in", "walk in": "Walk-in",
    "partner portal": "Partner Portal", "partner-portal": "Partner Portal",
}

KEY_COLS = ["property_id", "address", "city", "price", "area", "bedrooms",
            "listing_date", "agent", "source"]
NUMERIC_COLS = ["price", "area", "bedrooms", "listing_date"]      # validity checked
CONSISTENCY_COLS = ["price", "area", "listing_date", "agent", "source"]


# ----------------------------------------------------------------------------
# Parsers: take one raw text value, return a clean value or NaN/NaT
# ----------------------------------------------------------------------------
def parse_price(x):
    """'PKR 30,100,000' -> 30100000 | '1.25 Cr' -> 12500000 | '12.5M' -> 12500000."""
    if pd.isna(x):
        return np.nan
    s = str(x).strip().lower().replace(",", "")
    s = re.sub(r"^(pkr|rs\.?)\s*", "", s)
    m = re.fullmatch(r"(-?\d*\.?\d+)\s*([a-z]*)", s)
    if not m or m.group(2) not in PRICE_UNITS:
        return np.nan
    return float(m.group(1)) * PRICE_UNITS[m.group(2)]


def parse_area(x):
    """'5.2 marla' -> sq ft | '120 sq m' -> sq ft | plain number is taken as sq ft."""
    if pd.isna(x):
        return np.nan
    s = str(x).strip().lower().replace(",", "")
    m = re.fullmatch(r"(-?\d*\.?\d+)\s*([a-z. ]*)", s)
    if not m:
        return np.nan
    unit = re.sub(r"[^a-z]", "", m.group(2))
    if unit not in AREA_UNITS:
        return np.nan
    return float(m.group(1)) * AREA_UNITS[unit]


def parse_date(x):
    """Try the four formats seen in the data; return a Timestamp or NaT."""
    if pd.isna(x):
        return pd.NaT
    s = str(x).strip()
    for fmt in DATE_FORMATS:
        try:
            return pd.Timestamp(datetime.strptime(s, fmt))
        except ValueError:
            continue
    return pd.NaT


def parse_dates(series):
    return pd.to_datetime(pd.Series([parse_date(v) for v in series],
                                    index=series.index, dtype="object"))


def read_csv_text(path):
    """Always read as text so every column is judged by the same parsers."""
    return pd.read_csv(path, dtype=str)


def _bool(s):
    return s.fillna(False).astype(bool)


# ----------------------------------------------------------------------------
# Quality metrics (same function is run on the raw CSV and on the clean CSV)
# ----------------------------------------------------------------------------
def _validity_masks(df, as_of):
    bed = pd.to_numeric(df["bedrooms"], errors="coerce")
    dates = parse_dates(df["listing_date"])
    return {
        "price": df["price"].map(parse_price).between(PRICE_MIN, PRICE_MAX),
        "area": df["area"].map(parse_area).between(AREA_MIN, AREA_MAX),
        "bedrooms": bed.notna() & (bed % 1 == 0) & bed.between(BEDROOMS_MIN, BEDROOMS_MAX),
        "listing_date": dates.notna() & (dates <= pd.Timestamp(as_of)) & (dates >= DATE_MIN),
    }


def _consistency_masks(df):
    num = r"-?\d+(\.\d+)?"
    agent = df["agent"]
    return {
        "price": _bool(df["price"].str.fullmatch(num)),
        "area": _bool(df["area"].str.fullmatch(num)),
        "listing_date": _bool(df["listing_date"].str.fullmatch(r"\d{4}-\d{2}-\d{2}")),
        "agent": _bool(agent == agent.str.strip().str.title()),
        "source": df["source"].isin(CANON_SOURCES),
    }


def quality_metrics(df, as_of=AS_OF_DEFAULT):
    """Score a text-typed listings frame on four dimensions (0-100 each).

    completeness : non-blank cells / all cells
    uniqueness   : distinct property_ids / rows
    validity     : plausible values (price, area, bedrooms, date) / non-blank values
    consistency  : values already in the standard format / non-blank values
    overall      : simple average of the four
    analysis_ready_pct : rows with no blank, no invalid value, no odd format
                         and that are not a surplus duplicate
    """
    n = len(df)
    valid = _validity_masks(df, as_of)
    cons = _consistency_masks(df)

    by_col = {}
    for c in KEY_COLS:
        nn = df[c].notna()
        entry = {"completeness": round(nn.mean() * 100, 2), "validity": None, "consistency": None}
        if c in valid and nn.any():
            entry["validity"] = round(valid[c][nn].mean() * 100, 2)
        if c in cons and nn.any():
            entry["consistency"] = round(cons[c][nn].mean() * 100, 2)
        by_col[c] = entry

    def pooled(masks):
        ok = sum(int(m[df[c].notna()].sum()) for c, m in masks.items())
        tot = sum(int(df[c].notna().sum()) for c in masks)
        return ok / tot * 100 if tot else 100.0

    ids = df["property_id"].dropna()
    scores = {
        "completeness": df[KEY_COLS].notna().to_numpy().mean() * 100,
        "uniqueness": ids.nunique() / len(ids) * 100 if len(ids) else 100.0,
        "validity": pooled(valid),
        "consistency": pooled(cons),
    }
    scores["overall"] = float(np.mean(list(scores.values())))
    scores = {k: round(float(v), 2) for k, v in scores.items()}

    surplus = df.duplicated("property_id") & df["property_id"].notna()
    ready = df[KEY_COLS].notna().all(axis=1) & ~surplus
    for c, m in valid.items():
        ready &= m
    for c, m in cons.items():
        ready &= m

    issues = {
        "rows": n,
        "duplicate_rows_surplus": int(surplus.sum()),
        "exact_duplicate_rows": int(df[KEY_COLS].duplicated().sum()),
        "blank_cells": {c: int(df[c].isna().sum()) for c in KEY_COLS},
        "invalid_values": {c: int((df[c].notna() & ~valid[c]).sum()) for c in valid},
        "non_standard_format": {c: int((df[c].notna() & ~cons[c]).sum()) for c in cons},
    }

    # Watch-list: warnings that are reported but never auto-fixed
    price_p, area_p = df["price"].map(parse_price), df["area"].map(parse_area)
    ok = valid["price"] & valid["area"]
    ppsf = (price_p / area_p).where(ok)
    med = ppsf.groupby(df["city"]).transform("median")
    ratio = ppsf / med
    addr_key = df["address"].str.strip().str.upper() + "|" + df["city"].str.strip().str.title()
    grp = df.assign(_k=addr_key).dropna(subset=["_k"]).groupby("_k")["property_id"].nunique()
    watch = {
        "price_per_sqft_outliers": int(((ratio < 1 / 3) | (ratio > 3)).sum()),
        "same_address_different_property_id": int((grp > 1).sum()),
    }

    return {"as_of": str(as_of), "rows": n, "scores": scores,
            "analysis_ready_pct": round(float(ready.mean() * 100), 2),
            "by_column": by_col, "issues": issues, "watchlist": watch}


# ----------------------------------------------------------------------------
# Cleaning
# ----------------------------------------------------------------------------
RULES = [
    # id, column, problem, rule, action when the rule cannot be met
    ("R01", "all text columns", "Extra spaces; blank strings", "Trim spaces; treat blank as missing", "-"),
    ("R02", "city", "Inconsistent capitalisation", "Standardise to Title Case", "-"),
    ("R03", "agent", "Same agent spelled in UPPER, lower, or padded forms", "Trim and standardise to Title Case", "-"),
    ("R04", "source", "Variant spellings (zameen.com, ZAMEEN, olx, Walk In ...)", "Map to 5 official sources", "Set to missing and flag `source_unknown`"),
    ("R05", "price", "Text such as 'PKR 30,100,000', '1.25 Cr', '12.5M'", "Convert to a number in PKR (Cr = 10,000,000; M = 1,000,000; Lac = 100,000)", "Set to missing and flag `price_invalid`"),
    ("R06", "price", "Impossible values (extra or missing zeros)", f"Keep only PKR {PRICE_MIN:,} to {PRICE_MAX:,}", "Set to missing and flag `price_invalid` (never guessed)"),
    ("R07", "area", "Mixed units: sq ft, marla, sq m", "Convert to square feet (1 marla = 272.25 sq ft; 1 sq m = 10.7639 sq ft)", "Set to missing and flag `area_invalid`"),
    ("R08", "area", "Impossible values (0, negative, 999999)", f"Keep only {AREA_MIN:,} to {AREA_MAX:,} sq ft", "Set to missing and flag `area_invalid`"),
    ("R09", "bedrooms", "Impossible values (0, -1, 25)", f"Whole number from {BEDROOMS_MIN} to {BEDROOMS_MAX}", "Set to missing and flag `bedrooms_invalid`"),
    ("R10", "listing_date", "Four different date formats", "Parse DD/MM/YYYY, DD Mon YYYY, MM-DD-YYYY, YYYY-MM-DD and output YYYY-MM-DD", "Set to missing and flag `listing_date_invalid`"),
    ("R11", "listing_date", "Dates in the future", "Date must not be after the as-of date", "Set to missing and flag `listing_date_future`"),
    ("R12", "property_id", "Same property listed more than once", "Keep one row per property_id: the most complete row (earliest on a tie)", "Removed rows saved to `data/removed_duplicates.csv`"),
    ("R13", "all columns", "Blank values", "Not imputed: blanks stay blank and are flagged `<column>_missing`", "Needs the source data or the agent"),
]


def clean(raw, as_of=AS_OF_DEFAULT):
    """Apply rules R01-R13. Returns (clean_df, removed_duplicates_df, counts)."""
    missing = [c for c in KEY_COLS if c not in raw.columns]
    if missing:
        raise ValueError(f"Input is missing required columns: {missing}")
    as_of = pd.Timestamp(as_of)
    df = raw.copy()
    counts = {}
    counts["rows_in"] = len(df)
    counts["exact_duplicates_in_raw"] = int(raw[KEY_COLS].duplicated().sum())

    # R01 trim + blank -> missing
    changed = 0
    for c in KEY_COLS:
        t = df[c].str.strip()
        t = t.mask(t == "")
        changed += int((df[c].notna() & (df[c].fillna("") != t.fillna(""))).sum())
        df[c] = t
    counts["R01"] = changed

    flags = {}
    for c in ["address", "city", "price", "area", "bedrooms", "listing_date", "agent", "source"]:
        flags[f"{c}_missing"] = df[c].isna()

    # R02 city, R03 agent
    new = df["city"].str.title()
    counts["R02"] = int((df["city"].notna() & (df["city"] != new)).sum())
    df["city"] = new
    new = df["agent"].str.title()
    counts["R03"] = int((df["agent"].notna() & (df["agent"] != new)).sum())
    df["agent"] = new

    # R04 source
    mapped = df["source"].str.lower().map(SOURCE_MAP)
    unknown = df["source"].notna() & mapped.isna()
    counts["R04"] = int((mapped.notna() & (mapped != df["source"])).sum())
    counts["R04_unknown"] = int(unknown.sum())
    flags["source_unknown"] = unknown
    df["source"] = mapped

    # R05 + R06 price
    p_raw = df["price"]
    p = p_raw.map(parse_price)
    already_num = pd.to_numeric(p_raw, errors="coerce").notna()
    counts["R05"] = int((p_raw.notna() & ~already_num & p.notna()).sum())
    unreadable = p_raw.notna() & p.isna()
    oor = p.notna() & ((p < PRICE_MIN) | (p > PRICE_MAX))
    counts["R06"] = int(oor.sum() + unreadable.sum())
    flags["price_invalid"] = unreadable | oor
    df["price"] = p.where(~oor).round(0).astype("Int64")

    # R07 + R08 area
    a_raw = df["area"]
    a = a_raw.map(parse_area)
    already_num = pd.to_numeric(a_raw, errors="coerce").notna()
    counts["R07"] = int((a_raw.notna() & ~already_num & a.notna()).sum())
    unreadable = a_raw.notna() & a.isna()
    oor = a.notna() & ((a < AREA_MIN) | (a > AREA_MAX))
    counts["R08"] = int(oor.sum() + unreadable.sum())
    flags["area_invalid"] = unreadable | oor
    df["area"] = a.where(~oor).round(0).astype("Int64")

    # R09 bedrooms
    b = pd.to_numeric(df["bedrooms"], errors="coerce")
    ok = b.notna() & (b % 1 == 0) & b.between(BEDROOMS_MIN, BEDROOMS_MAX)
    bad = df["bedrooms"].notna() & ~ok
    counts["R09"] = int(bad.sum())
    flags["bedrooms_invalid"] = bad
    df["bedrooms"] = b.where(ok).astype("Int64")

    # R10 + R11 dates
    d_raw = df["listing_date"]
    d = parse_dates(d_raw)
    is_iso = _bool(d_raw.str.fullmatch(r"\d{4}-\d{2}-\d{2}"))
    counts["R10"] = int((d_raw.notna() & ~is_iso & d.notna()).sum())
    unreadable = d_raw.notna() & (d.isna() | (d < DATE_MIN))
    future = d.notna() & (d > as_of)
    counts["R10_unreadable"] = int(unreadable.sum())
    counts["R11"] = int(future.sum())
    flags["listing_date_invalid"] = unreadable
    flags["listing_date_future"] = future
    df["listing_date"] = d.where(~future & ~unreadable).dt.strftime("%Y-%m-%d")

    # R12 duplicates: keep the most complete row per property_id
    flag_df = pd.DataFrame(flags, index=df.index)
    score = df[["address", "price", "area", "bedrooms", "listing_date", "agent"]].notna().sum(axis=1)
    order = score.sort_values(ascending=False, kind="stable").index
    ordered = df.loc[order]
    dup = ordered.duplicated("property_id") & ordered["property_id"].notna()
    removed = ordered[dup].sort_index()
    keep_idx = ordered.index[~dup]
    counts["R12"] = int(dup.sum())
    out = df.loc[keep_idx].sort_index()
    flag_df = flag_df.loc[out.index]

    # R13 flags (blank stays blank; every problem is traceable)
    out["quality_flags"] = flag_df.apply(lambda r: ";".join(r.index[r.to_numpy()]), axis=1)
    counts["R13"] = int((out["quality_flags"] != "").sum())
    counts["rows_out"] = len(out)
    counts["flag_counts"] = {k: int(v.sum()) for k, v in flag_df.items()}
    return out.reset_index(drop=True), removed.reset_index(drop=True), counts
