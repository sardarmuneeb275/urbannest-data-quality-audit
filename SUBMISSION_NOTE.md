# Task 1 - Submission note

**What I did**
1. Created the repo with `data/`, `notebooks/` and `reports/` folders.
2. Wrote `scripts/generate_data.py`, which builds 2,000 synthetic listings with seed 42 and injects known problems (duplicates, missing and text prices, mixed date formats, unit-mixed areas, outliers, inconsistent agent/source names). It also saves an answer key, `data/known_issues.json`.
3. Built `notebooks/01_profiling.ipynb` to compute shape, dtypes, missing values, duplicates, summary statistics, format problems and outliers, and to save `reports/profile.md`.
4. Documented how to run everything in the README.

**Why**
- A fixed seed makes the dataset reproducible, so before/after numbers in Tasks 2 and 3 are comparable.
- Injecting problems in known amounts gives an answer key to check that the audit finds them.
- Profiling the raw data first records the baseline (98.3% complete, 100 duplicates, 128 missing prices, 412 non-standard dates) that the cleaning rules must improve.
