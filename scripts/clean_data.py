"""
clean_data.py - cleans the UrbanNest listings and writes the before/after report.

Run from the repo root:
    python scripts/clean_data.py
or on new data:
    python scripts/clean_data.py --input path/to/new_listings.csv --as-of 2027-03-31

Outputs
    data/urbannest_listings_clean.csv    cleaned data (+ quality_flags column)
    data/removed_duplicates.csv          rows dropped by the duplicate rule (audit trail)
    reports/rules_table.md               every rule, with how many cells/rows it touched
    reports/before_after_report.md       manager-friendly before/after comparison
    reports/quality_metrics.json         numbers used by the Task 3 dashboard
    reports/quality_before_after.png     chart (if matplotlib is installed)
"""
import argparse
import json
from pathlib import Path

import dq_core as dq

ROOT = Path(__file__).resolve().parent.parent


def md_table(header, rows):
    out = ["| " + " | ".join(header) + " |", "|" + "|".join(["---"] * len(header)) + "|"]
    out += ["| " + " | ".join(str(v) for v in r) + " |" for r in rows]
    return "\n".join(out)


def rule_count(rule_id, counts):
    key_map = {"R01": "R01", "R02": "R02", "R03": "R03", "R04": "R04", "R05": "R05",
               "R06": "R06", "R07": "R07", "R08": "R08", "R09": "R09", "R10": "R10",
               "R11": "R11", "R12": "R12", "R13": "R13"}
    return counts[key_map[rule_id]]


def write_rules_table(path, counts):
    unit = {"R12": "rows removed", "R13": "rows flagged"}
    rows = []
    for rid, col, problem, rule, fail in dq.RULES:
        n = rule_count(rid, counts)
        rows.append((rid, col, problem, rule, fail, f"{n:,} {unit.get(rid, 'cells')}"))
    text = ("# Cleaning rules\n\n"
            "Every rule is applied in order by `scripts/clean_data.py`. The last column shows how much "
            "of the raw file each rule changed.\n\n"
            + md_table(["ID", "Column", "Problem found", "Rule applied", "If the rule cannot be met", "Affected"], rows)
            + "\n\n**Principles**\n\n"
              "1. **Never guess.** A wrong price is worse than a blank one, so impossible values become blank and are flagged, not \"repaired\".\n"
              "2. **Never impute.** Missing prices, areas and bedrooms stay missing. They need the source data or the agent.\n"
              "3. **Keep an audit trail.** Removed duplicates are saved, and each remaining problem is named in `quality_flags`.\n"
              "4. **One place for the rules.** Thresholds and unit conversions live at the top of `scripts/dq_core.py`.\n")
    path.write_text(text)


def make_chart(path, before, after):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        return False
    labels = ["Completeness", "Uniqueness", "Validity", "Consistency", "Overall"]
    keys = ["completeness", "uniqueness", "validity", "consistency", "overall"]
    b = [before["scores"][k] for k in keys]
    a = [after["scores"][k] for k in keys]
    fig, ax = plt.subplots(figsize=(8, 4.2))
    x = range(len(labels))
    ax.bar([i - 0.2 for i in x], b, 0.4, label="Before", color="#c0504d")
    ax.bar([i + 0.2 for i in x], a, 0.4, label="After", color="#4f81bd")
    for i in x:
        ax.text(i - 0.2, b[i] + 0.3, f"{b[i]:.1f}", ha="center", fontsize=8)
        ax.text(i + 0.2, a[i] + 0.3, f"{a[i]:.1f}", ha="center", fontsize=8)
    ax.set_xticks(list(x))
    ax.set_xticklabels(labels)
    ax.set_ylim(min(b + a) - 5, 102)
    ax.set_ylabel("Score (axis does not start at 0)")
    ax.set_title("UrbanNest listings: data quality before vs after cleaning")
    ax.legend(ncol=2, loc="upper center", bbox_to_anchor=(0.5, -0.08), frameon=False)
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)
    return True


def write_report(path, before, after, counts, chart_ok, input_name):
    sb, sa = before["scores"], after["scores"]
    names = [("completeness", "Completeness", "Share of cells that are filled in"),
             ("uniqueness", "Uniqueness", "Share of rows that are not repeat listings"),
             ("validity", "Validity", "Share of values that are plausible (price, area, bedrooms, date)"),
             ("consistency", "Consistency", "Share of values already in the standard format"),
             ("overall", "**Overall score**", "Average of the four dimensions")]
    dim_rows = [(label, desc, f"{sb[k]:.2f}", f"{sa[k]:.2f}", f"{sa[k] - sb[k]:+.2f}") for k, label, desc in names]

    col_rows = []
    for c in dq.KEY_COLS:
        b, a = before["by_column"][c], after["by_column"][c]
        f = lambda v: "-" if v is None else f"{v:.1f}"
        col_rows.append((c, f(b["completeness"]), f(a["completeness"]), f(b["validity"]), f(a["validity"]),
                         f(b["consistency"]), f(a["consistency"])))

    ib, ia = before["issues"], after["issues"]
    blank_rows = [(c, ib["blank_cells"][c], ia["blank_cells"][c]) for c in dq.KEY_COLS
                  if ib["blank_cells"][c] or ia["blank_cells"][c]]
    fl = counts["flag_counts"]
    todo = [(k, v) for k, v in fl.items() if v]

    lines = [
        "# UrbanNest Realty - Before / After Data Quality Report", "",
        f"_Input: `{input_name}` | as-of date: {before['as_of']} | produced by `scripts/clean_data.py`_", "",
        "## Headline", "",
        f"- **Overall quality score: {sb['overall']:.1f} -> {sa['overall']:.1f}** (out of 100)",
        f"- **Analysis-ready rows: {before['analysis_ready_pct']:.1f}% -> {after['analysis_ready_pct']:.1f}%** "
        "(a row is ready when nothing is blank, invalid or oddly formatted, and it is not a repeat listing)",
        f"- **Rows: {counts['rows_in']:,} -> {counts['rows_out']:,}** "
        f"({counts['R12']} repeat listings removed, {counts['exact_duplicates_in_raw']} of them exact copies)",
        f"- **{ib['non_standard_format']['price']} prices, {ib['non_standard_format']['area']} areas and "
        f"{ib['non_standard_format']['listing_date']} dates** were rewritten into one standard format",
        f"- **{sum(ib['invalid_values'].values())} impossible values** were blanked and flagged instead of being guessed", "",
    ]
    if chart_ok:
        lines += ["![Before vs after](quality_before_after.png)", ""]
    lines += ["## Scores by dimension", "",
              md_table(["Dimension", "What it measures", "Before", "After", "Change"], dim_rows), "",
              "Completeness can drop slightly after cleaning. That is intended: impossible values (for example a price with "
              "extra zeros) become blank, and a blank is honest where a wrong number is not.", "",
              "## Scores by column (%)", "",
              md_table(["Column", "Complete before", "Complete after", "Valid before", "Valid after",
                        "Standard format before", "Standard format after"], col_rows), "",
              "## What cleaning changed", "",
              "See `reports/rules_table.md` for every rule. Cells touched per rule:", "",
              md_table(["Rule", "Column", "Affected"],
                       [(r[0], r[1], f"{rule_count(r[0], counts):,}") for r in dq.RULES]), "",
              "## What still needs a human", "",
              "Cleaning cannot invent missing facts. These items remain blank and are flagged in the `quality_flags` column "
              "so the sales team can chase them:", "",
              md_table(["Flag", "Rows"], todo), "",
              f"Blank cells before vs after: " + ", ".join(f"{c} {b}->{a}" for c, b, a in blank_rows) + ".", "",
              "Watch-list (reported, never auto-changed): "
              f"{after['watchlist']['same_address_different_property_id']} addresses appear under more than one "
              f"property_id; {after['watchlist']['price_per_sqft_outliers']} listings have a price per sq ft far from "
              "their city median.", "",
              "## Assumptions and limits", "",
              "- 1 marla = 272.25 sq ft and 1 sq m = 10.7639 sq ft. If UrbanNest uses a different marla, change `AREA_UNITS` in `dq_core.py`.",
              "- Prices written as '1.25 Cr' or '12.5M' carry only the precision of that text, so they can differ from the original by up to about 50,000 PKR.",
              "- `05-06-2026` style dates are read as MM-DD-YYYY, `05/06/2026` as DD/MM/YYYY. Confirm with the agency.",
              "- Price range, area range and bedroom range are business assumptions listed in `dq_core.py`.",
              "- Scores come from one function (`quality_metrics`) run on the raw and the clean CSV, so before and after are comparable.", "",
              "## How to rerun", "",
              "```bash\npython scripts/clean_data.py\npython scripts/validate_data.py\n```", ""]
    path.write_text("\n".join(lines))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--input", default=str(ROOT / "data" / "urbannest_listings_raw.csv"))
    ap.add_argument("--out-dir", default=str(ROOT / "data"))
    ap.add_argument("--reports-dir", default=str(ROOT / "reports"))
    ap.add_argument("--as-of", default=dq.AS_OF_DEFAULT)
    args = ap.parse_args()

    out_dir, rep_dir = Path(args.out_dir), Path(args.reports_dir)
    out_dir.mkdir(exist_ok=True, parents=True)
    rep_dir.mkdir(exist_ok=True, parents=True)

    raw = dq.read_csv_text(args.input)
    clean_df, removed, counts = dq.clean(raw, args.as_of)

    clean_path = out_dir / "urbannest_listings_clean.csv"
    clean_df.to_csv(clean_path, index=False)
    removed.to_csv(out_dir / "removed_duplicates.csv", index=False)

    # Score both files with the same function, both read back as text
    before = dq.quality_metrics(raw, args.as_of)
    after = dq.quality_metrics(dq.read_csv_text(clean_path), args.as_of)

    (rep_dir / "quality_metrics.json").write_text(json.dumps(
        {"before": before, "after": after, "rule_counts": counts}, indent=2))
    write_rules_table(rep_dir / "rules_table.md", counts)
    chart_ok = make_chart(rep_dir / "quality_before_after.png", before, after)
    write_report(rep_dir / "before_after_report.md", before, after, counts, chart_ok, Path(args.input).name)

    print(f"Cleaned {counts['rows_in']:,} rows -> {counts['rows_out']:,} rows")
    print(f"Overall quality score: {before['scores']['overall']:.1f} -> {after['scores']['overall']:.1f}")
    print(f"Analysis-ready rows : {before['analysis_ready_pct']:.1f}% -> {after['analysis_ready_pct']:.1f}%")
    print(f"Wrote {clean_path}")


if __name__ == "__main__":
    main()
