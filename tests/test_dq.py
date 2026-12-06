"""
Small tests for the cleaning rules. Run from the repo root with either:
    python tests/test_dq.py
    pytest tests
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import dq_core as dq  # noqa: E402


def test_price_parsing():
    assert dq.parse_price("PKR 30,100,000") == 30_100_000
    assert dq.parse_price("1.25 Cr") == 12_500_000
    assert dq.parse_price("12.5M") == 12_500_000
    assert dq.parse_price("9500000.0") == 9_500_000
    assert np.isnan(dq.parse_price("call for price"))
    assert np.isnan(dq.parse_price(np.nan))


def test_area_parsing():
    assert dq.parse_area("5 marla") == 1361.25
    assert round(dq.parse_area("100 sq m")) == 1076
    assert dq.parse_area("1800") == 1800
    assert dq.parse_area("-250") == -250          # parsed, then rejected by the range rule
    assert np.isnan(dq.parse_area("big"))


def test_date_parsing():
    assert dq.parse_date("2026-03-05") == pd.Timestamp("2026-03-05")
    assert dq.parse_date("25/12/2026") == pd.Timestamp("2026-12-25")
    assert dq.parse_date("05 Mar 2026") == pd.Timestamp("2026-03-05")
    assert dq.parse_date("03-25-2026") == pd.Timestamp("2026-03-25")
    assert pd.isna(dq.parse_date("2026-02-30"))
    assert pd.isna(dq.parse_date("not a date"))


def _tiny():
    return pd.DataFrame({
        "property_id": ["A", "A", "B", "C"],
        "address": ["House 1", "HOUSE 1", None, "House 3"],
        "city": ["lahore", "Lahore", "Karachi", "Peshawar"],
        "price": ["1.25 Cr", "12500000", "PKR 900", None],
        "area": ["5 marla", "1361", "999999", "2000"],
        "bedrooms": ["3", "3", "0", "4"],
        "listing_date": ["05 Mar 2026", "2026-03-05", "2030-01-01", "bad"],
        "agent": ["  ayesha khan ", "Ayesha Khan", "BILAL AHMED", None],
        "source": ["zameen.com", "Zameen", "Walk In", "mystery"],
    })


def test_clean_rules_end_to_end():
    out, removed, counts = dq.clean(_tiny(), "2026-12-04")
    assert len(out) == 3 and len(removed) == 1                 # duplicate A removed
    a = out[out.property_id == "A"].iloc[0]
    assert a["price"] == 12_500_000 and a["area"] in (1361, 1362)
    assert a["agent"] == "Ayesha Khan" and a["source"] == "Zameen" and a["city"] == "Lahore"
    b = out[out.property_id == "B"].iloc[0]
    assert pd.isna(b["price"]) and "price_invalid" in b["quality_flags"]       # PKR 900 too low
    assert pd.isna(b["area"]) and "area_invalid" in b["quality_flags"]         # 999999
    assert pd.isna(b["bedrooms"]) and "bedrooms_invalid" in b["quality_flags"]
    assert pd.isna(b["listing_date"]) and "listing_date_future" in b["quality_flags"]
    c = out[out.property_id == "C"].iloc[0]
    assert pd.isna(c["source"]) and "source_unknown" in c["quality_flags"]
    assert "listing_date_invalid" in c["quality_flags"] and "price_missing" in c["quality_flags"]


def test_clean_output_scores_perfect_on_uniqueness_validity_consistency():
    out, _, _ = dq.clean(_tiny(), "2026-12-04")
    m = dq.quality_metrics(out.astype(str).replace({"<NA>": np.nan, "nan": np.nan, "None": np.nan}), "2026-12-04")
    assert m["scores"]["uniqueness"] == 100 and m["scores"]["validity"] == 100
    assert m["scores"]["consistency"] == 100


def test_missing_columns_raise():
    try:
        dq.clean(pd.DataFrame({"price": ["1"]}))
    except ValueError:
        return
    raise AssertionError("expected ValueError")


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for t in tests:
        t()
        print("PASS", t.__name__)
    print(f"\n{len(tests)} tests passed")
