"""
dashboard_data.py - everything the Streamlit dashboard needs that is NOT Streamlit.

Keeping loading, scoring and chart-building here (plain pandas + matplotlib) means
it can be tested without launching the app. app/streamlit_app.py only lays things out.
"""
import io
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402

import dq_core as dq  # noqa: E402

# Trust thresholds for the overall score (documented in docs/MONITORING_CHECKLIST.md).
TRUST_GREEN = 98.0   # at or above: trusted
TRUST_AMBER = 90.0   # at or above: use with care; below: do not use for pricing

BEFORE_COLOR, AFTER_COLOR = "#c0504d", "#4f81bd"
DISPLAY_COLS = ["property_id", "city", "price", "area", "bedrooms", "listing_date",
                "agent", "source", "quality_flags"]


def trust_status(score):
    """Return (label, streamlit_message_kind) for an overall score."""
    if score >= TRUST_GREEN:
        return "Trusted: safe to use for pricing and reporting", "success"
    if score >= TRUST_AMBER:
        return "Use with care: fix the flagged issues first", "warning"
    return "Not trustworthy: do not use for pricing decisions", "error"


# ----------------------------------------------------------------------------
# Loading
# ----------------------------------------------------------------------------
def load_sample(root):
    """Read the files written by scripts/clean_data.py."""
    root = Path(root)
    try:
        metrics = json.loads((root / "reports" / "quality_metrics.json").read_text())
        return {
            "source": "sample",
            "raw": dq.read_csv_text(root / "data" / "urbannest_listings_raw.csv"),
            "clean": dq.read_csv_text(root / "data" / "urbannest_listings_clean.csv"),
            "removed": dq.read_csv_text(root / "data" / "removed_duplicates.csv"),
            "before": metrics["before"], "after": metrics["after"],
            "rule_counts": metrics["rule_counts"],
        }
    except FileNotFoundError as err:
        raise FileNotFoundError(
            f"{err.filename} not found. Run `python scripts/generate_data.py` and "
            "`python scripts/clean_data.py` first.") from err


def process_raw(raw, as_of=dq.AS_OF_DEFAULT):
    """Clean an uploaded raw file in memory and score it before and after."""
    clean, removed, counts = dq.clean(raw, as_of)
    clean_txt = dq.read_csv_text(io.StringIO(clean.to_csv(index=False)))
    removed_txt = dq.read_csv_text(io.StringIO(removed.to_csv(index=False)))
    return {
        "source": "upload", "raw": raw, "clean": clean_txt, "removed": removed_txt,
        "before": dq.quality_metrics(raw, as_of), "after": dq.quality_metrics(clean_txt, as_of),
        "rule_counts": counts,
    }


# ----------------------------------------------------------------------------
# Tables
# ----------------------------------------------------------------------------
def scores_table(data):
    keys = ["completeness", "uniqueness", "validity", "consistency", "overall"]
    b, a = data["before"]["scores"], data["after"]["scores"]
    return pd.DataFrame({"Dimension": [k.capitalize() for k in keys],
                         "Before": [b[k] for k in keys], "After": [a[k] for k in keys],
                         "Change": [round(a[k] - b[k], 2) for k in keys]})


def missing_table(data):
    """Blank cells per column, before and after, and why blanks went up or stayed."""
    bb, ab = data["before"]["issues"]["blank_cells"], data["after"]["issues"]["blank_cells"]
    fl = data["rule_counts"]["flag_counts"]
    rows = []
    for c in dq.KEY_COLS:
        invalid = fl.get(f"{c}_invalid", 0) + (fl.get("listing_date_future", 0) if c == "listing_date" else 0)
        rows.append({"Column": c, "Blank before": bb[c], "Blank after": ab[c],
                     "Blank after (%)": round(ab[c] / data["after"]["rows"] * 100, 2),
                     "Truly missing": fl.get(f"{c}_missing", 0),
                     "Blanked as invalid": invalid})
    return pd.DataFrame(rows)


def duplicate_summary(data):
    b, a = data["before"]["issues"], data["after"]["issues"]
    return {"rows_raw": data["before"]["rows"], "rows_clean": data["after"]["rows"],
            "surplus_before": b["duplicate_rows_surplus"], "exact_before": b["exact_duplicate_rows"],
            "near_before": b["duplicate_rows_surplus"] - b["exact_duplicate_rows"],
            "surplus_after": a["duplicate_rows_surplus"],
            "same_address_different_id": data["after"]["watchlist"]["same_address_different_property_id"]}


def duplicated_ids(raw):
    """property_ids that appear more than once in the raw file."""
    counts = raw["property_id"].value_counts()
    return sorted(counts[counts > 1].index.tolist())


def flagged_table(clean):
    """Rows of the clean file that still carry at least one quality flag."""
    flagged = clean[clean["quality_flags"].notna() & (clean["quality_flags"] != "")]
    return flagged[[c for c in DISPLAY_COLS if c in flagged.columns]].reset_index(drop=True)


def flag_counts(flagged):
    s = flagged["quality_flags"].str.split(";").explode()
    return s.value_counts().rename_axis("flag").reset_index(name="rows")


def filter_flagged(flagged, flags=None, cities=None, text=""):
    out = flagged
    if flags:
        wanted = set(flags)
        out = out[out["quality_flags"].map(lambda s: bool(wanted & set(str(s).split(";"))))]
    if cities:
        out = out[out["city"].isin(cities)]
    if text:
        out = out[out["property_id"].str.contains(text.strip(), case=False, na=False, regex=False)]
    return out.reset_index(drop=True)


def price_values(data):
    before = data["raw"]["price"].map(dq.parse_price).dropna()
    after = pd.to_numeric(data["clean"]["price"], errors="coerce").dropna()
    return before, after


# ----------------------------------------------------------------------------
# Charts (return matplotlib figures; the app displays them)
# ----------------------------------------------------------------------------
def close(fig):
    plt.close(fig)


def fig_scores(before, after):
    keys = ["completeness", "uniqueness", "validity", "consistency", "overall"]
    b = [before["scores"][k] for k in keys]
    a = [after["scores"][k] for k in keys]
    fig, ax = plt.subplots(figsize=(8, 3.8))
    x = np.arange(len(keys))
    ax.bar(x - 0.2, b, 0.4, label="Before", color=BEFORE_COLOR)
    ax.bar(x + 0.2, a, 0.4, label="After", color=AFTER_COLOR)
    for i in x:
        ax.text(i - 0.2, b[i] + 0.2, f"{b[i]:.1f}", ha="center", fontsize=8)
        ax.text(i + 0.2, a[i] + 0.2, f"{a[i]:.1f}", ha="center", fontsize=8)
    ax.set_xticks(x)
    ax.set_xticklabels([k.capitalize() for k in keys])
    ax.set_ylim(max(0, min(b + a) - 5), 102)
    ax.set_ylabel("Score (axis does not start at 0)")
    ax.legend(ncol=2, loc="upper center", bbox_to_anchor=(0.5, -0.1), frameon=False)
    fig.tight_layout()
    return fig


def fig_missing(table):
    fig, ax = plt.subplots(figsize=(8, 4.2))
    y = np.arange(len(table))
    ax.barh(y + 0.2, table["Blank before"], 0.4, label="Before", color=BEFORE_COLOR)
    ax.barh(y - 0.2, table["Blank after"], 0.4, label="After", color=AFTER_COLOR)
    ax.set_yticks(y)
    ax.set_yticklabels(table["Column"])
    ax.invert_yaxis()
    ax.set_xlabel("Blank cells")
    ax.legend(loc="lower right")
    fig.tight_layout()
    return fig


def _money(v, _pos=None):
    if v >= 1e9:
        return f"{v / 1e9:g}B"
    if v >= 1e6:
        return f"{v / 1e6:g}M"
    if v >= 1e3:
        return f"{v / 1e3:g}k"
    return f"{v:g}"


def fig_price_before_after(before, after):
    """Log-scale histograms: the raw file's impossible prices show up far from the main group."""
    bins = np.logspace(3, 10, 36)
    fig, axes = plt.subplots(2, 1, figsize=(8, 5.2), sharex=True)
    outside = int(((before < dq.PRICE_MIN) | (before > dq.PRICE_MAX)).sum())
    for ax, vals, color, title in (
        (axes[0], before, BEFORE_COLOR, f"Before cleaning ({outside} prices outside the valid range)"),
        (axes[1], after, AFTER_COLOR, "After cleaning (impossible prices removed)"),
    ):
        ax.hist(vals, bins=bins, color=color)
        bad = vals[(vals < dq.PRICE_MIN) | (vals > dq.PRICE_MAX)]
        if len(bad):                                   # mark impossible prices so they are easy to spot
            ax.plot(bad, np.full(len(bad), 8), "v", color="black", ms=5)
        ax.axvline(dq.PRICE_MIN, color="grey", ls="--", lw=1)
        ax.axvline(dq.PRICE_MAX, color="grey", ls="--", lw=1)
        ax.set_xscale("log")
        ax.set_ylabel("Listings")
        ax.set_title(title, fontsize=10, loc="left")
    axes[1].xaxis.set_major_formatter(FuncFormatter(_money))
    axes[1].set_xlabel("Price in PKR (log scale; dashed lines = valid range)")
    fig.tight_layout()
    return fig


def fig_price_after(prices):
    """Plain histogram of cleaned prices in PKR millions."""
    fig, ax = plt.subplots(figsize=(8, 3.6))
    vals = prices / 1e6
    ax.hist(vals, bins=30, color=AFTER_COLOR)
    if len(vals):
        ax.axvline(vals.median(), color="black", ls="--", lw=1)
        ax.text(vals.median(), ax.get_ylim()[1] * 0.92, f" median {vals.median():.1f}M", fontsize=9)
    ax.set_xlabel("Price (PKR millions)")
    ax.set_ylabel("Listings")
    fig.tight_layout()
    return fig


def fig_flag_counts(counts):
    fig, ax = plt.subplots(figsize=(8, 3.6))
    ax.barh(counts["flag"], counts["rows"], color="#e0a030")
    ax.invert_yaxis()
    ax.set_xlabel("Rows")
    fig.tight_layout()
    return fig
