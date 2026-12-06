# UrbanNest Realty - Data Quality Audit

A reproducible audit of UrbanNest's property-listings data. The sales team reported duplicate listings, blank or badly formatted prices, and area figures that do not match. This repo measures how bad the problems are, so they can be fixed and tracked.

> All data is **synthetic**. No real listings, agents or customers are used.

**Status:** Task 1 (sample data + profile) and Task 2 (cleaning rules + before/after report) are complete. The Streamlit dashboard (Task 3) comes next.

## Repo layout

```
urbannest-data-quality-audit/
├── data/
│   ├── urbannest_listings_raw.csv   generated messy dataset (2,000 rows)
│   ├── known_issues.json            answer key: problems injected, by type
│   ├── urbannest_listings_clean.csv cleaned data with a quality_flags column (Task 2)
│   └── removed_duplicates.csv       rows dropped by the duplicate rule (Task 2)
├── notebooks/
│   ├── 01_profiling.ipynb           loads the CSV and builds the profile
│   └── 02_cleaning_and_before_after.ipynb   shows the rules and before/after results (Task 2)
├── reports/
│   ├── profile.md                   manager-friendly profile of the raw data
│   ├── rules_table.md               every cleaning rule with counts (Task 2)
│   ├── before_after_report.md       before/after comparison for managers (Task 2)
│   ├── quality_before_after.png     chart used in the report
│   ├── quality_metrics.json         numbers for the Task 3 dashboard
│   └── validation_results.md        pass/fail of the 12 validation checks
├── scripts/
│   ├── generate_data.py             creates the dataset (fixed seed)
│   ├── check_reproducibility.py     runs the generator twice and compares checksums
│   ├── dq_core.py                   rules, parsers, cleaning and quality metrics (Task 2)
│   ├── clean_data.py                cleans the data and writes the reports (Task 2)
│   └── validate_data.py             12 pass/fail checks on a cleaned file (Task 2)
├── tests/
│   └── test_dq.py                   unit tests for the rules (Task 2)
├── LICENSE
├── SUBMISSION_NOTE.md
├── requirements.txt
└── README.md
```

## How to run

```bash
# 1. set up (Python 3.10+)
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# 2. generate the dataset (same output every time)
python scripts/generate_data.py

# 3. (optional) prove reproducibility
python scripts/check_reproducibility.py

# 4. profile it
jupyter notebook notebooks/01_profiling.ipynb          # Run All
```

Running the notebook rewrites `reports/profile.md`. In Google Colab, upload the repo, run the script cell with `!python scripts/generate_data.py`, then open the notebook.

## Reproducibility

- Random seed: **42** (set as `SEED` in `scripts/generate_data.py`, uses `numpy.random.default_rng`).
- Re-running always gives **2,000 rows x 9 columns** and a byte-identical CSV (verified by checksum).
- Layout: 1,900 unique properties + 100 duplicate rows.

## Columns

`property_id, address, city, price, area, bedrooms, listing_date, agent, source`
Prices are in PKR. Clean `area` values are in square feet.

## Deliberate quality problems

| Problem | Where | Injected |
|---|---|---|
| Exact duplicate rows | all columns | 60 |
| Near duplicates (same id, other source / upper-case address) | property_id | 40 |
| Missing price | price | 120 |
| Price as text ("PKR 1,250,000", "1.25 Cr", "12.5M") | price | 220 |
| Price outliers (extra / missing zeros) | price | 25 |
| Area as text with units (marla, sq m) | area | 90 |
| Impossible area (0, negative, 999999) / missing | area | 12 / 60 |
| Missing or implausible bedrooms (0, 25, -1) | bedrooms | 40 / 12 |
| Mixed date formats (4 styles) | listing_date | 400 |
| Future dates / missing dates | listing_date | 20 / 25 |
| Agent case and spacing / missing | agent | 150 / 30 |
| Source spelling variants | source | 180 |
| Missing address | address | 15 |

Observed counts in `reports/profile.md` differ slightly where problems overlap (for example a missing price that was also chosen for a text format).

## Test checklist (Task 1)

- [ ] `python scripts/generate_data.py` prints `Wrote 2000 rows x 9 columns`
- [ ] Running it twice gives the same file (compare checksums)
- [ ] Notebook runs top to bottom with no errors
- [ ] `reports/profile.md` shows row count, column types, missing values per column and duplicate count

---

# Task 2: Cleaning rules and before/after quality report

## Run it

```bash
python scripts/clean_data.py       # clean + before/after report
python scripts/validate_data.py    # 12 checks on the cleaned file (exit code 1 if any fail)
python tests/test_dq.py            # unit tests for the rules
jupyter notebook notebooks/02_cleaning_and_before_after.ipynb
```

To check **new data**, point the same scripts at it:

```bash
python scripts/clean_data.py --input path/to/new_listings.csv --as-of 2027-03-31
python scripts/validate_data.py --input data/urbannest_listings_clean.csv --as-of 2027-03-31
```

## Result on the sample data

| | Before | After |
|---|---|---|
| Overall quality score | 95.4 | 99.5 |
| Analysis-ready rows | 43.2% | 82.7% |
| Rows | 2,000 | 1,900 |
| Validation checks passed | 2 of 12 | 12 of 12 |

Full detail: `reports/before_after_report.md`. Every rule and how many cells it changed: `reports/rules_table.md`.

## How quality is scored

Four dimensions, each 0-100, averaged into one overall score. The same function scores the raw and the clean CSV.

| Dimension | Meaning |
|---|---|
| Completeness | filled cells / all cells |
| Uniqueness | distinct property_ids / rows |
| Validity | plausible values (price, area, bedrooms, date) / non-blank values |
| Consistency | values already in the standard format / non-blank values |

## Cleaning principles

1. **Never guess.** Impossible values become blank and flagged, not "repaired".
2. **Never impute.** Missing prices, areas and bedrooms stay blank. The `quality_flags` column says why.
3. **Keep an audit trail.** Removed duplicates are saved in `data/removed_duplicates.csv`.
4. **Rules live in one place.** Thresholds and unit conversions are at the top of `scripts/dq_core.py`.

## Test checklist (Task 2)

- [ ] `python scripts/clean_data.py` prints 2,000 rows -> 1,900 rows and the score before/after
- [ ] `python scripts/validate_data.py` shows 12 of 12 checks passed
- [ ] `python scripts/validate_data.py --input data/urbannest_listings_raw.csv` fails (proves the checks catch the mess)
- [ ] `python tests/test_dq.py` shows 6 tests passed
- [ ] `reports/rules_table.md` and `reports/before_after_report.md` open and match the numbers above
