# Task 2 - Submission note

**What I did**
1. Wrote `scripts/dq_core.py` with 13 cleaning rules: converting prices ("PKR 30,100,000", "1.25 Cr", "12.5M") and areas (marla, sq m) to standard units, unifying four date formats, standardising agent and source names, removing impossible values, and keeping one row per property.
2. Wrote `scripts/clean_data.py` to apply the rules and produce a rules table, a before/after report, a chart and a metrics file. Wrote `scripts/validate_data.py` (12 pass/fail checks) and `tests/test_dq.py` (6 tests).
3. Scored the data on completeness, uniqueness, validity and consistency, using one function for both raw and clean files. The overall score went from 95.4 to 99.5, and analysis-ready rows went from 43.2% to 82.7%. The raw file passes 2 of 12 validation checks and the clean file passes all 12.

**Why**
- Impossible values (for example a price with extra zeros) are blanked and flagged, never guessed. A wrong price in a pricing decision is worse than a blank one.
- Missing values are not imputed. They need the source data or the agent, so they are flagged in `quality_flags` for the sales team.
- Completeness dips slightly (98.3 -> 97.9) because impossible values become blanks. This is intended and explained in the report.

**Assumptions to confirm with the client**
- 1 marla = 272.25 sq ft (some regions use 225).
- `05-06-2026` is read as MM-DD-YYYY, and `05/06/2026` as DD/MM/YYYY.
- Valid ranges: price PKR 500,000 to 150,000,000; area 100 to 10,000 sq ft; bedrooms 1 to 10.
