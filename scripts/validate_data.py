"""
validate_data.py - checks a cleaned listings file against the cleaning rules.

Run from the repo root:
    python scripts/validate_data.py
    python scripts/validate_data.py --input data/urbannest_listings_raw.csv   # raw data should FAIL

Exit code 0 = every check passed, 1 = at least one failed (so it can run in a scheduler or CI).
Writes reports/validation_results.md.
"""
import argparse
import sys
from pathlib import Path

import pandas as pd

import dq_core as dq

ROOT = Path(__file__).resolve().parent.parent


def run_checks(df, as_of):
    """Return a list of (id, description, number_of_failing_rows)."""
    res = []

    def add(cid, desc, bad_mask_or_count):
        n = int(bad_mask_or_count.sum()) if hasattr(bad_mask_or_count, "sum") else int(bad_mask_or_count)
        res.append((cid, desc, n))

    missing_cols = [c for c in dq.KEY_COLS + ["quality_flags"] if c not in df.columns]
    add("V01", "All expected columns exist", len(missing_cols))
    if missing_cols:
        return res
    nn = lambda c: df[c].notna()

    add("V02", "property_id is present and unique", df["property_id"].isna() | df.duplicated("property_id"))
    price = pd.to_numeric(df["price"], errors="coerce")
    add("V03", f"price is a number between {dq.PRICE_MIN:,} and {dq.PRICE_MAX:,} (or blank)",
        nn("price") & ~price.between(dq.PRICE_MIN, dq.PRICE_MAX))
    area = pd.to_numeric(df["area"], errors="coerce")
    add("V04", f"area is a number of sq ft between {dq.AREA_MIN:,} and {dq.AREA_MAX:,} (or blank)",
        nn("area") & ~area.between(dq.AREA_MIN, dq.AREA_MAX))
    bed = pd.to_numeric(df["bedrooms"], errors="coerce")
    add("V05", f"bedrooms is a whole number {dq.BEDROOMS_MIN}-{dq.BEDROOMS_MAX} (or blank)",
        nn("bedrooms") & ~(bed.notna() & (bed % 1 == 0) & bed.between(dq.BEDROOMS_MIN, dq.BEDROOMS_MAX)))
    iso = df["listing_date"].str.fullmatch(r"\d{4}-\d{2}-\d{2}").fillna(False).astype(bool)
    dates = dq.parse_dates(df["listing_date"])
    add("V06", "listing_date is YYYY-MM-DD (or blank)", nn("listing_date") & ~iso)
    add("V07", f"listing_date is not after {as_of}", dates > pd.Timestamp(as_of))
    add("V08", "source is one of the 5 official sources (or blank)", nn("source") & ~df["source"].isin(dq.CANON_SOURCES))
    add("V09", "agent is trimmed and in Title Case", nn("agent") & (df["agent"] != df["agent"].str.strip().str.title()))
    add("V10", "city is trimmed and in Title Case", nn("city") & (df["city"] != df["city"].str.strip().str.title()))
    spaces = sum(int((df[c].notna() & (df[c] != df[c].str.strip())).sum()) for c in dq.KEY_COLS)
    add("V11", "no leading or trailing spaces in any column", spaces)

    flags = df["quality_flags"].fillna("")
    trace = 0
    for col in ["price", "area", "bedrooms", "listing_date"]:
        trace += int((df[col].isna() & ~flags.str.contains(col)).sum())
    add("V12", "every blank price/area/bedrooms/date is explained in quality_flags", trace)
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default=str(ROOT / "data" / "urbannest_listings_clean.csv"))
    ap.add_argument("--as-of", default=dq.AS_OF_DEFAULT)
    ap.add_argument("--reports-dir", default=str(ROOT / "reports"))
    ap.add_argument("--no-report", action="store_true", help="print only, do not write the report file")
    args = ap.parse_args()

    df = dq.read_csv_text(args.input)
    if "quality_flags" not in df.columns:
        df["quality_flags"] = pd.NA            # raw file: no flags exist yet
    results = run_checks(df, args.as_of)

    print(f"Validating {Path(args.input).name}  ({len(df):,} rows)\n")
    lines = ["# Validation results", "", f"File: `{Path(args.input).name}` | rows: {len(df):,} | as-of: {args.as_of}", "",
             "| Check | Description | Failing rows | Result |", "|---|---|---|---|"]
    failed = 0
    for cid, desc, n in results:
        status = "PASS" if n == 0 else "FAIL"
        failed += n > 0
        print(f"{cid}  {status}  {desc}" + (f"   ({n} failing)" if n else ""))
        lines.append(f"| {cid} | {desc} | {n} | {status} |")
    summary = f"{len(results) - failed} of {len(results)} checks passed"
    print(f"\n{summary}")
    lines += ["", f"**{summary}**", ""]
    if not args.no_report:
        Path(args.reports_dir).mkdir(exist_ok=True, parents=True)
        (Path(args.reports_dir) / "validation_results.md").write_text("\n".join(lines))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
