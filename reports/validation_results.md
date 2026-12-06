# Validation results

File: `urbannest_listings_clean.csv` | rows: 1,900 | as-of: 2026-12-04

| Check | Description | Failing rows | Result |
|---|---|---|---|
| V01 | All expected columns exist | 0 | PASS |
| V02 | property_id is present and unique | 0 | PASS |
| V03 | price is a number between 500,000 and 150,000,000 (or blank) | 0 | PASS |
| V04 | area is a number of sq ft between 100 and 10,000 (or blank) | 0 | PASS |
| V05 | bedrooms is a whole number 1-10 (or blank) | 0 | PASS |
| V06 | listing_date is YYYY-MM-DD (or blank) | 0 | PASS |
| V07 | listing_date is not after 2026-12-04 | 0 | PASS |
| V08 | source is one of the 5 official sources (or blank) | 0 | PASS |
| V09 | agent is trimmed and in Title Case | 0 | PASS |
| V10 | city is trimmed and in Title Case | 0 | PASS |
| V11 | no leading or trailing spaces in any column | 0 | PASS |
| V12 | every blank price/area/bedrooms/date is explained in quality_flags | 0 | PASS |

**12 of 12 checks passed**
