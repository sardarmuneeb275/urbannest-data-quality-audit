# 3-minute demo script

Record with Loom (loom.com, free) or OBS Studio. Show your screen with the dashboard open, and speak at an easy pace. Total target: **3:00**.

**Before recording:** run `streamlit run app/streamlit_app.py` (or open your public link), close other tabs, and zoom the browser to about 110%.

| Time | Show on screen | Say (in your own words) |
|---|---|---|
| 0:00 - 0:20 | Dashboard, Summary tab | "This is the UrbanNest data quality dashboard. UrbanNest's sales team did not trust their listings because of duplicates, bad prices and mismatched areas, so I audited a synthetic sample of 2,000 listings." |
| 0:20 - 1:00 | Score cards, the red and green status messages, the score chart | "The raw data scores 95.4 out of 100. After cleaning it scores 99.5. The big change is consistency, from 89 to 100, and uniqueness, from 95 to 100. Only 43% of raw rows were ready to analyse; after cleaning it is 83%." |
| 1:00 - 1:30 | Price distribution, switch to "After cleaning" and pick one city | "The triangles are impossible prices, like a price with extra zeros. Cleaning blanks them instead of guessing. Here is the cleaned price spread for one city." |
| 1:30 - 1:55 | Missing values tab | "Blanks are not filled in. Prices went from 128 blank to 144, because 24 impossible prices were blanked on purpose. A blank is honest; a wrong price is not." |
| 1:55 - 2:20 | Duplicates tab, pick one property | "There were 100 repeat rows: 60 exact copies and 40 near copies. Here is one property in the raw file, and the single row we kept." |
| 2:20 - 2:45 | Flagged rows tab, filter on `price_missing`, click download | "329 rows still need a person to check them. Each row says why. The sales team can filter and download this list." |
| 2:45 - 3:00 | Sidebar, Upload option | "To use it on new data, upload a raw CSV here, or follow the README and the monitoring checklist. Thank you." |

**Tips**
- Do one practice run and time it. If you are over 3:00, drop the city filter step.
- Say the numbers shown on your screen. If you regenerate the data, update the numbers in this script.
- After recording, paste the link into the README under "Demo recording", and set the video to "anyone with the link can view".
