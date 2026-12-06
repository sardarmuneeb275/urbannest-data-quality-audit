# UrbanNest Realty - Before / After Data Quality Report

_Input: `urbannest_listings_raw.csv` | as-of date: 2026-12-04 | produced by `scripts/clean_data.py`_

## Headline

- **Overall quality score: 95.4 -> 99.5** (out of 100)
- **Analysis-ready rows: 43.2% -> 82.7%** (a row is ready when nothing is blank, invalid or oddly formatted, and it is not a repeat listing)
- **Rows: 2,000 -> 1,900** (100 repeat listings removed, 60 of them exact copies)
- **218 prices, 89 areas and 412 dates** were rewritten into one standard format
- **73 impossible values** were blanked and flagged instead of being guessed

![Before vs after](quality_before_after.png)

## Scores by dimension

| Dimension | What it measures | Before | After | Change |
|---|---|---|---|---|
| Completeness | Share of cells that are filled in | 98.28 | 97.91 | -0.37 |
| Uniqueness | Share of rows that are not repeat listings | 95.00 | 100.00 | +5.00 |
| Validity | Share of values that are plausible (price, area, bedrooms, date) | 99.06 | 100.00 | +0.94 |
| Consistency | Share of values already in the standard format | 89.19 | 100.00 | +10.81 |
| **Overall score** | Average of the four dimensions | 95.38 | 99.48 | +4.10 |

Completeness can drop slightly after cleaning. That is intended: impossible values (for example a price with extra zeros) become blank, and a blank is honest where a wrong number is not.

## Scores by column (%)

| Column | Complete before | Complete after | Valid before | Valid after | Standard format before | Standard format after |
|---|---|---|---|---|---|---|
| property_id | 100.0 | 100.0 | - | - | - | - |
| address | 99.2 | 99.2 | - | - | - | - |
| city | 100.0 | 100.0 | - | - | - | - |
| price | 93.6 | 92.4 | 98.6 | 100.0 | 88.3 | 100.0 |
| area | 96.8 | 96.2 | 99.3 | 100.0 | 95.4 | 100.0 |
| bedrooms | 98.0 | 97.3 | 99.3 | 100.0 | - | - |
| listing_date | 98.7 | 97.6 | 98.9 | 100.0 | 79.1 | 100.0 |
| agent | 98.3 | 98.4 | - | - | 92.3 | 100.0 |
| source | 100.0 | 100.0 | - | - | 90.8 | 100.0 |

## What cleaning changed

See `reports/rules_table.md` for every rule. Cells touched per rule:

| Rule | Column | Affected |
|---|---|---|
| R01 | all text columns | 66 |
| R02 | city | 0 |
| R03 | agent | 108 |
| R04 | source | 161 |
| R05 | price | 218 |
| R06 | price | 26 |
| R07 | area | 89 |
| R08 | area | 13 |
| R09 | bedrooms | 13 |
| R10 | listing_date | 412 |
| R11 | listing_date | 21 |
| R12 | property_id | 100 |
| R13 | all columns | 329 |

## What still needs a human

Cleaning cannot invent missing facts. These items remain blank and are flagged in the `quality_flags` column so the sales team can chase them:

| Flag | Rows |
|---|---|
| address_missing | 15 |
| price_missing | 120 |
| area_missing | 60 |
| bedrooms_missing | 40 |
| listing_date_missing | 25 |
| agent_missing | 30 |
| price_invalid | 24 |
| area_invalid | 12 |
| bedrooms_invalid | 12 |
| listing_date_future | 20 |

Blank cells before vs after: address 16->15, price 128->144, area 65->72, bedrooms 41->52, listing_date 26->45, agent 33->30.

Watch-list (reported, never auto-changed): 4 addresses appear under more than one property_id; 0 listings have a price per sq ft far from their city median.

## Assumptions and limits

- 1 marla = 272.25 sq ft and 1 sq m = 10.7639 sq ft. If UrbanNest uses a different marla, change `AREA_UNITS` in `dq_core.py`.
- Prices written as '1.25 Cr' or '12.5M' carry only the precision of that text, so they can differ from the original by up to about 50,000 PKR.
- `05-06-2026` style dates are read as MM-DD-YYYY, `05/06/2026` as DD/MM/YYYY. Confirm with the agency.
- Price range, area range and bedroom range are business assumptions listed in `dq_core.py`.
- Scores come from one function (`quality_metrics`) run on the raw and the clean CSV, so before and after are comparable.

## How to rerun

```bash
python scripts/clean_data.py
python scripts/validate_data.py
```
