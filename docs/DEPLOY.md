# Publish the dashboard on Streamlit Community Cloud (free, no card)

You need the repo on GitHub and a free GitHub account. The repo must be **public** (or you must give Streamlit access to it).

1. **Push your latest code to GitHub.** `requirements.txt` must be in the repo root, and `data/` and `reports/` must be committed (the app reads them).
2. Go to **share.streamlit.io** and click **Continue with GitHub**. Authorise Streamlit when GitHub asks.
3. Click **Create app**, then **Deploy a public app from GitHub**.
4. Fill in:
   - **Repository:** `sardarmuneeb275/urbannest-data-quality-audit`
   - **Branch:** `main`
   - **Main file path:** `app/streamlit_app.py`
5. Click **Advanced settings** and choose **Python 3.12**. Leave Secrets empty: this project needs none.
6. Click **Deploy**. The first build takes a few minutes while it installs the packages.
7. Copy the address (it looks like `https://your-app-name.streamlit.app`).
8. **Test it** in a private/incognito window: all four tabs should load, and the sidebar upload should accept `data/urbannest_listings_raw.csv`.
9. Paste the link into the README under "Live dashboard", then commit and push:
   ```
   git add README.md
   git commit -m "Add live dashboard link"
   git push
   ```

## If something fails

| Problem | Fix |
|---|---|
| `ModuleNotFoundError` in the logs | `requirements.txt` is missing a package or is not in the repo root. Fix it, push, then click **Reboot app** |
| `FileNotFoundError: ... urbannest_listings_raw.csv` | The data files were not committed. Run `git add data reports`, commit and push |
| "This app has gone to sleep" | Free apps sleep after inactivity. Click **Yes, get this app back up** and wait a minute |
| Build keeps failing | Choose a different Python version in Advanced settings (3.11 or 3.12), then reboot |
| You cannot get it deployed | The brief allows a screen recording instead. Record the demo from `streamlit run app/streamlit_app.py` and link it in the README |
