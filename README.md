# UrbanNest Realty - Data Quality Audit

A reproducible audit of UrbanNest's property-listings data. The sales team reported duplicate listings, blank or badly formatted prices, and area figures that do not match. This repo measures how bad the problems are, so they can be fixed and tracked.

> All data is **synthetic**. No real listings, agents or customers are used.
> **Status:** Task 1 (sample data + profile) and Task 2 (cleaning rules + before/after report) are complete. The Streamlit dashboard (Task 3) comes next.




## Repo layout

```
urbannest-data-quality-audit/
├── data/
│   ├── urbannest_listings_raw.csv   generated messy dataset (2,000 rows)
│   └── known_issues.json            answer key: problems injected, by type
├── notebooks/
│   └── 01_profiling.ipynb           loads the CSV and builds the profile
├── reports/
│   └── profile.md                   manager-friendly profile of the raw data
├── scripts/
│   ├── generate_data.py             creates the dataset (fixed seed)
│   └── check_reproducibility.py     runs the generator twice and compares checksums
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
