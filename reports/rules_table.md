# Cleaning rules

Every rule is applied in order by `scripts/clean_data.py`. The last column shows how much of the raw file each rule changed.

| ID | Column | Problem found | Rule applied | If the rule cannot be met | Affected |
|---|---|---|---|---|---|
| R01 | all text columns | Extra spaces; blank strings | Trim spaces; treat blank as missing | - | 66 cells |
| R02 | city | Inconsistent capitalisation | Standardise to Title Case | - | 0 cells |
| R03 | agent | Same agent spelled in UPPER, lower, or padded forms | Trim and standardise to Title Case | - | 108 cells |
| R04 | source | Variant spellings (zameen.com, ZAMEEN, olx, Walk In ...) | Map to 5 official sources | Set to missing and flag `source_unknown` | 161 cells |
| R05 | price | Text such as 'PKR 30,100,000', '1.25 Cr', '12.5M' | Convert to a number in PKR (Cr = 10,000,000; M = 1,000,000; Lac = 100,000) | Set to missing and flag `price_invalid` | 218 cells |
| R06 | price | Impossible values (extra or missing zeros) | Keep only PKR 500,000 to 150,000,000 | Set to missing and flag `price_invalid` (never guessed) | 26 cells |
| R07 | area | Mixed units: sq ft, marla, sq m | Convert to square feet (1 marla = 272.25 sq ft; 1 sq m = 10.7639 sq ft) | Set to missing and flag `area_invalid` | 89 cells |
| R08 | area | Impossible values (0, negative, 999999) | Keep only 100 to 10,000 sq ft | Set to missing and flag `area_invalid` | 13 cells |
| R09 | bedrooms | Impossible values (0, -1, 25) | Whole number from 1 to 10 | Set to missing and flag `bedrooms_invalid` | 13 cells |
| R10 | listing_date | Four different date formats | Parse DD/MM/YYYY, DD Mon YYYY, MM-DD-YYYY, YYYY-MM-DD and output YYYY-MM-DD | Set to missing and flag `listing_date_invalid` | 412 cells |
| R11 | listing_date | Dates in the future | Date must not be after the as-of date | Set to missing and flag `listing_date_future` | 21 cells |
| R12 | property_id | Same property listed more than once | Keep one row per property_id: the most complete row (earliest on a tie) | Removed rows saved to `data/removed_duplicates.csv` | 100 rows removed |
| R13 | all columns | Blank values | Not imputed: blanks stay blank and are flagged `<column>_missing` | Needs the source data or the agent | 329 rows flagged |

**Principles**

1. **Never guess.** A wrong price is worse than a blank one, so impossible values become blank and are flagged, not "repaired".
2. **Never impute.** Missing prices, areas and bedrooms stay missing. They need the source data or the agent.
3. **Keep an audit trail.** Removed duplicates are saved, and each remaining problem is named in `quality_flags`.
4. **One place for the rules.** Thresholds and unit conversions live at the top of `scripts/dq_core.py`.
