# Monitoring checklist: what to check every time new listings arrive

Use this every time the sales team adds a new batch of listings. It takes about 10 minutes. The thresholds are **starting values**: adjust them with UrbanNest after the first few runs.

## A. Before you run anything

| # | Check | What "good" looks like | If not |
|---|---|---|---|
| 1 | Save the new file in `data/` with a dated name (for example `listings_2027-03-31.csv`). Never overwrite the old one. | Old files are still there | Restore from backup |
| 2 | The file has all 9 columns: `property_id, address, city, price, area, bedrooms, listing_date, agent, source` | Dashboard accepts the file | Ask the sender for the missing column; the script stops with a clear message |
| 3 | Row count is within about 20% of the last batch | Similar size | Ask whether a source was left out or pasted twice |

## B. Run the audit

```bash
python scripts/clean_data.py --input data/listings_2027-03-31.csv --as-of 2027-03-31
python scripts/validate_data.py --as-of 2027-03-31
streamlit run app/streamlit_app.py        # or upload the raw file in the dashboard sidebar
```

## C. Read the results

| # | Check | Suggested threshold | If it fails |
|---|---|---|---|
| 4 | `validate_data.py` | **12 of 12 checks pass** | Do not use the data. Read the failing check and fix the cause |
| 5 | Overall quality score (dashboard, Summary tab) | **98 or above = trusted**, 90 to 98 = use with care, below 90 = do not use for pricing | Send the flagged rows to the sales team (step 10) |
| 6 | Analysis-ready rows | Not more than 5 points lower than the last run | Find which dimension dropped (Summary chart) |
| 7 | Repeat listings (Duplicates tab) | Under 5% of rows | Ask which source is sending duplicates |
| 8 | Missing + invalid prices (Missing values tab) | Under 10% of rows | Pause pricing reports until prices are chased |
| 9 | New formats the cleaner could not read: in `reports/rules_table.md`, rules R05, R07 and R10 should not touch unusually many cells, and the "Blanked as invalid" column should stay small | Similar to the last run | A new price, area or date style has appeared. Add a parser in `scripts/dq_core.py` and a test in `tests/test_dq.py` |
| 10 | Flagged rows (Flagged rows tab) | Download the CSV and send it to the listing agents to fill in or confirm | Keep the list until each row is resolved |
| 11 | Watch-list: addresses under more than one `property_id` | Small and stable | Check by hand whether they are the same property |

## D. Record it

Copy this row into a log (a shared sheet is fine) after every run:

| Date | File | Rows | Overall score | Analysis-ready % | Repeat rows | Price blank % | Decision (use / care / stop) | Checked by |
|---|---|---|---|---|---|---|---|---|
| | | | | | | | | |

## E. Every quarter

- Do the price range (PKR 500,000 to 150,000,000), area range (100 to 10,000 sq ft) and bedroom range (1 to 10) still fit the market? Edit the constants at the top of `scripts/dq_core.py` if not.
- Confirm the unit assumptions with the agency: 1 marla = 272.25 sq ft; `05-06-2026` read as month-day-year.
- Run `python tests/test_dq.py` and `python tests/test_dashboard_data.py` after any rule change.
