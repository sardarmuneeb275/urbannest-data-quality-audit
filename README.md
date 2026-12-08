# UrbanNest Realty - Data Quality Audit and Trust Dashboard

A reproducible audit of UrbanNest's property-listings data. The sales team reported duplicate listings, blank or badly formatted prices, and area figures that do not match. This project measures how bad the problems are, cleans what can be cleaned safely, flags what cannot, and shows the result in a dashboard a manager can read.

> All data is **synthetic**. No real listings, agents or customers are used, and the repo contains no secrets.

| | |
|---|---|
| **Live dashboard** | https://urbannest-data-quality-audit-z3lwdanqxwf7ba2axex2jy.streamlit.app/(docs/DEPLOY.md))_ |
| **Demo recording (3 min)** | https://drive.google.com/file/d/15xWp-jvcySqdXapv5oJu3KI2AEAfWSGS/view?usp=sharing(docs/DEMO_SCRIPT.md))_ |
| **Status** | Task 1 sample data and profile: done. Task 2 cleaning and before/after report: done. Task 3 dashboard and handover: done |

## Result at a glance

| | Raw data | After cleaning |
|---|---|---|
| Overall quality score | 95.4 | **99.5** |
| Rows ready for analysis | 43.2% | **82.7%** |
| Rows | 2,000 | 1,900 (100 repeat listings removed) |
| Validation checks passed | 2 of 12 | **12 of 12** |

329 cleaned rows still carry a flag (blank or impossible values) because cleaning never invents data. They are listed in the dashboard so the sales team can chase them.

## Quick start

```bash
# Python 3.10+; from the repo root
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python scripts/generate_data.py      # Task 1: create the messy sample data (seed 42)
python scripts/clean_data.py         # Task 2: clean it + before/after report
python scripts/validate_data.py      # Task 2: 12 pass/fail checks on the clean file
streamlit run app/streamlit_app.py   # Task 3: open the dashboard in your browser
```

The notebooks need Jupyter, which is kept out of `requirements.txt` so the deployed dashboard stays light:
`pip install -r requirements-notebooks.txt`, then `jupyter notebook notebooks/`.

## Repo layout

```
urbannest-data-quality-audit/
├── app/
│   └── streamlit_app.py                 the dashboard (Summary, Missing values, Duplicates, Flagged rows)
├── data/
│   ├── urbannest_listings_raw.csv       generated messy dataset (2,000 rows)
│   ├── urbannest_listings_clean.csv     cleaned data + quality_flags column
│   ├── removed_duplicates.csv           rows dropped by the duplicate rule
│   └── known_issues.json                answer key: problems injected, by type
├── docs/
│   ├── MONITORING_CHECKLIST.md          what to check every time new data arrives
│   ├── DEMO_SCRIPT.md                   3-minute demo script
│   └── DEPLOY.md                        publish on Streamlit Community Cloud
├── notebooks/
│   ├── 01_profiling.ipynb               first profile of the raw data
│   └── 02_cleaning_and_before_after.ipynb
├── reports/
│   ├── profile.md                       how messy the raw data is
│   ├── rules_table.md                   every cleaning rule, with counts
│   ├── before_after_report.md           before/after comparison for managers
│   ├── quality_metrics.json             numbers the dashboard reads
│   ├── quality_before_after.png
│   └── validation_results.md
├── scripts/
│   ├── generate_data.py                 creates the dataset (fixed seed)
│   ├── check_reproducibility.py         runs the generator twice, compares checksums
│   ├── dq_core.py                       rules, parsers, cleaning and quality metrics
│   ├── clean_data.py                    cleans the data and writes the reports
│   ├── validate_data.py                 12 pass/fail checks on a cleaned file
│   └── dashboard_data.py                data + charts for the dashboard (no Streamlit code)
├── tests/                               test_dq.py, test_dashboard_data.py, test_app_smoke.py
├── .streamlit/config.toml               dashboard theme, usage stats off
├── requirements.txt  requirements-notebooks.txt  LICENSE  README.md
└── SUBMISSION_NOTE*.md                  short notes for each task
```

## How to audit new data (handover guide)

1. Save the new CSV in `data/` with a dated name. It needs these columns: `property_id, address, city, price, area, bedrooms, listing_date, agent, source`.
2. Clean and score it:
   ```bash
   python scripts/clean_data.py --input data/new_listings.csv --as-of 2027-03-31
   ```
   `--as-of` is the date after which a listing counts as "in the future".
3. Check the cleaned file: `python scripts/validate_data.py --as-of 2027-03-31`. All 12 checks should pass.
4. Open the dashboard (`streamlit run app/streamlit_app.py`). The sample data shows by default; to look at a new file without running step 2, choose **Upload a raw listings CSV** in the sidebar. The file is cleaned and scored in memory and is not saved anywhere.
5. Work through [docs/MONITORING_CHECKLIST.md](docs/MONITORING_CHECKLIST.md) and log the result.
6. Send the flagged rows (dashboard download button) to the sales team to fill in.

## The dashboard

| Tab | What a manager sees |
|---|---|
| **Summary** | Overall quality score before and after, a trusted / use with care / not trustworthy message, a score-by-dimension chart, a price distribution chart (before vs after, or after by city), and the rules table |
| **Missing values** | Blank cells per column before and after, split into "truly missing" and "blanked because invalid" |
| **Duplicates** | Repeat rows (exact and near copies), a viewer for any duplicated property, and the removed rows |
| **Flagged rows** | Cleaned listings that still need a person, filterable by flag, city and ID, with a CSV download |

## How quality is scored

Four dimensions from 0 to 100, averaged into the overall score. One function scores both the raw and the clean file, so the comparison is fair.

| Dimension | Meaning |
|---|---|
| Completeness | filled cells / all cells |
| Uniqueness | distinct property IDs / rows |
| Validity | plausible values (price, area, bedrooms, date) / non-blank values |
| Consistency | values already in the standard format / non-blank values |

Status colours: 98 or above is trusted, 90 to 98 is use with care, below 90 is not trustworthy. Completeness can dip slightly after cleaning because impossible values become blanks; a blank is honest and a wrong price is not.

## Cleaning principles

1. **Never guess.** Impossible values become blank and flagged, not "repaired".
2. **Never impute.** Missing prices, areas and bedrooms stay blank, with a flag saying why.
3. **Keep an audit trail.** Removed duplicates are saved; each remaining problem is named in `quality_flags`.
4. **Rules live in one place.** Thresholds and unit conversions are at the top of `scripts/dq_core.py`; the full list is in `reports/rules_table.md`.

## Assumptions to confirm with UrbanNest

- 1 marla = 272.25 sq ft (some regions use 225) and 1 sq m = 10.7639 sq ft.
- `05-06-2026` is read as month-day-year; `05/06/2026` as day-month-year.
- Valid ranges: price PKR 500,000 to 150,000,000, area 100 to 10,000 sq ft, bedrooms 1 to 10.
- Prices written as `1.25 Cr` or `12.5M` carry only the precision of that text (up to about 50,000 PKR).

## Test checklist

A colleague can follow these in order. Each line has an expected result.

| # | Check | How | Expected result |
|---|---|---|---|
| 1 | Install | `pip install -r requirements.txt` | Finishes with no errors |
| 2 | Data is reproducible | `python scripts/check_reproducibility.py` | `PASS: identical output, 2000 rows, seed 42` |
| 3 | Cleaning runs | `python scripts/clean_data.py` | `Cleaned 2,000 rows -> 1,900 rows` and `Overall quality score: 95.4 -> 99.5` |
| 4 | Clean data passes validation | `python scripts/validate_data.py` | `12 of 12 checks passed` |
| 5 | Validation catches the mess | `python scripts/validate_data.py --input data/urbannest_listings_raw.csv --no-report` | Fails; `2 of 12 checks passed` |
| 6 | Unit tests | `python tests/test_dq.py` and `python tests/test_dashboard_data.py` | `6 tests passed` and `9 tests passed` |
| 7 | Dashboard renders | `python tests/test_app_smoke.py`, then `streamlit run app/streamlit_app.py` | Smoke test finishes with no error; four tabs open |
| 8 | Dashboard numbers (sample data) | Look at the Summary, Duplicates and Flagged rows tabs | Score 99.5 with a green message; 100 repeat rows (60 exact, 40 near); 329 flagged rows |
| 9 | Dashboard on raw upload | Sidebar: Upload, choose `data/urbannest_listings_raw.csv` | Same numbers as check 8 |
| 10 | Dashboard on cleaned upload | Upload `data/urbannest_listings_clean.csv` | Score stays 99.5; 0 repeat rows; no errors |
| 11 | Bad file is handled | Upload any CSV missing the required columns | A clear red message, and the app does not crash |
| 12 | No secrets in the repo | `git grep -i -E "password\|token\|api_key"` | No credentials in the results |

## Reproducibility

- Random seed **42** (`SEED` in `scripts/generate_data.py`, using `numpy.random.default_rng`). Re-running always gives 2,000 rows x 9 columns and a byte-identical CSV.
- Layout: 1,900 unique properties plus 100 duplicate rows.
- The injected problems (and their counts) are listed in `data/known_issues.json`, so the audit can be checked against an answer key. Observed counts differ slightly where problems overlap.

Injected problems: exact and near duplicates, missing prices, prices as text (`PKR 1,250,000`, `1.25 Cr`, `12.5M`), price outliers, areas in marla or sq m, impossible areas and bedrooms, four date formats, future and missing dates, inconsistent agent and source spellings, and missing addresses.
