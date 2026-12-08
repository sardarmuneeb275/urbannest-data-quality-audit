"""
Tests for the dashboard's data layer (no Streamlit needed).
    python tests/test_dashboard_data.py      or      pytest tests
"""
import io
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import dashboard_data as dd  # noqa: E402
import dq_core as dq  # noqa: E402


def test_sample_matches_task2_report():
    data = dd.load_sample(ROOT)
    saved = json.loads((ROOT / "reports" / "quality_metrics.json").read_text())
    assert data["after"]["scores"] == saved["after"]["scores"]
    assert data["before"]["rows"] == 2000 and data["after"]["rows"] == 1900


def test_uploading_the_raw_file_gives_the_same_scores_as_the_saved_report():
    sample = dd.load_sample(ROOT)
    up = dd.process_raw(dq.read_csv_text(ROOT / "data" / "urbannest_listings_raw.csv"))
    assert up["before"]["scores"] == sample["before"]["scores"]
    assert up["after"]["scores"] == sample["after"]["scores"]


def test_uploading_the_cleaned_file_changes_nothing():
    clean = dq.read_csv_text(ROOT / "data" / "urbannest_listings_clean.csv")
    up = dd.process_raw(clean)
    assert up["rule_counts"]["rows_in"] == up["rule_counts"]["rows_out"] == 1900
    assert up["after"]["scores"] == up["before"]["scores"]
    assert up["after"]["issues"]["duplicate_rows_surplus"] == 0


def test_bad_uploads_raise_clear_errors():
    try:
        dd.process_raw(pd.DataFrame({"a": ["1"]}))
    except ValueError as err:
        assert "missing required columns" in str(err)
        return
    raise AssertionError("expected ValueError")


def test_trust_status_thresholds():
    assert dd.trust_status(99.5)[1] == "success"
    assert dd.trust_status(95.4)[1] == "warning"
    assert dd.trust_status(80)[1] == "error"


def test_missing_table_adds_up():
    data = dd.load_sample(ROOT)
    t = dd.missing_table(data).set_index("Column")
    for col in ["price", "area", "bedrooms", "listing_date"]:
        assert t.loc[col, "Truly missing"] + t.loc[col, "Blanked as invalid"] == t.loc[col, "Blank after"]


def test_duplicate_summary():
    ds = dd.duplicate_summary(dd.load_sample(ROOT))
    assert ds["surplus_before"] == 100 and ds["exact_before"] == 60 and ds["near_before"] == 40
    assert ds["surplus_after"] == 0


def test_flagged_table_and_filters():
    data = dd.load_sample(ROOT)
    flagged = dd.flagged_table(data["clean"])
    assert len(flagged) == data["rule_counts"]["R13"] == 329
    only = dd.filter_flagged(flagged, flags=["price_missing"])
    assert len(only) == 120 and only["quality_flags"].str.contains("price_missing").all()
    both = dd.filter_flagged(flagged, flags=["price_missing"], cities=["Lahore"])
    assert (both["city"] == "Lahore").all() and len(both) < len(only)
    assert len(dd.filter_flagged(flagged, text="UN-00001")) <= 1


def test_all_charts_build():
    data = dd.load_sample(ROOT)
    before, after = dd.price_values(data)
    flagged = dd.flagged_table(data["clean"])
    figs = [dd.fig_scores(data["before"], data["after"]), dd.fig_missing(dd.missing_table(data)),
            dd.fig_price_before_after(before, after), dd.fig_price_after(after),
            dd.fig_flag_counts(dd.flag_counts(flagged))]
    for f in figs:
        buf = io.BytesIO()
        f.savefig(buf, format="png")
        assert buf.tell() > 1000
        dd.close(f)


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for t in tests:
        t()
        print("PASS", t.__name__)
    print(f"\n{len(tests)} tests passed")
