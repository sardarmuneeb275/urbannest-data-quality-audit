# Task 3 - Submission note

**What I did**
I built a four-tab Streamlit dashboard (Summary, Missing values, Duplicates, Flagged rows) that shows the quality score before and after cleaning, blank cells by column, duplicate counts, a price distribution chart, and a filterable table of flagged listings. It reads the saved results, or cleans and scores any raw CSV a user uploads, so the agency can reuse it on new data. I also wrote a monitoring checklist, a README with a 12-step test checklist, a 3-minute demo script, and deployment steps for Streamlit Community Cloud.

**Why**
- The scoring and charts live in a separate module (`scripts/dashboard_data.py`) with 9 tests, so the numbers on screen can be checked without launching the app.
- The upload option lets the sales team audit a new batch without running any scripts.
- Flags and a CSV download turn the dashboard into a to-do list for the agents, since cleaning cannot fill in missing prices.

**Links**
- Live dashboard: (https://urbannest-data-quality-audit-z3lwdanqxwf7ba2axex2jy.streamlit.app/)
- Demo recording: (https://drive.google.com/file/d/15xWp-jvcySqdXapv5oJu3KI2AEAfWSGS/view?usp=sharing)

**What was hard / left out**
Deployment depends on a GitHub and Streamlit account, so the link is added after publishing. Thresholds in the monitoring checklist are starting values to agree with UrbanNest.
