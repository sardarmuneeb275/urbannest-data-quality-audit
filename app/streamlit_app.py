"""
UrbanNest Realty - Data Quality Trust Dashboard (Streamlit).

Run locally from the repo root:
    streamlit run app/streamlit_app.py

Sections: Summary | Missing values | Duplicates | Flagged rows.
Data source: the sample files in this repo, or any raw listings CSV uploaded in the sidebar
(it is cleaned and scored in memory; nothing is saved or sent anywhere).
"""
import io
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import dashboard_data as dd  # noqa: E402
import dq_core as dq  # noqa: E402

st.set_page_config(page_title="UrbanNest Data Quality", page_icon="🏠", layout="wide")


@st.cache_data(show_spinner="Loading sample results...")
def get_sample():
    return dd.load_sample(ROOT)


@st.cache_data(show_spinner="Cleaning and scoring your file...")
def get_upload(file_bytes, as_of):
    raw = pd.read_csv(io.BytesIO(file_bytes), dtype=str)
    return dd.process_raw(raw, as_of)


# ------------------------------------------------------------------ sidebar
SAMPLE, UPLOAD = "Sample data (from this repo)", "Upload a raw listings CSV"
with st.sidebar:
    st.header("Data source")
    source = st.radio("Choose the data to audit", [SAMPLE, UPLOAD])
    uploaded, as_of = None, dq.AS_OF_DEFAULT
    if source == UPLOAD:
        uploaded = st.file_uploader("Raw listings CSV", type=["csv"])
        as_of = st.date_input("As-of date (listings dated after this count as future)",
                              value=pd.Timestamp(dq.AS_OF_DEFAULT).date()).isoformat()
        st.caption("Needs the columns: " + ", ".join(dq.KEY_COLS))
    st.divider()
    st.caption("All data in this project is synthetic. No real listings or customers.")

st.title("🏠 UrbanNest Realty: Data Quality Trust Dashboard")

if source == UPLOAD and uploaded is None:
    st.info("Upload a raw listings CSV in the sidebar to audit it, or switch to the sample data.")
    st.stop()

try:
    data = get_upload(uploaded.getvalue(), as_of) if source == UPLOAD else get_sample()
except FileNotFoundError as err:
    st.error(str(err))
    st.stop()
except (ValueError, KeyError, UnicodeDecodeError, pd.errors.ParserError) as err:
    st.error(f"Could not read that file: {err}")
    st.stop()

before, after = data["before"], data["after"]
sb, sa = before["scores"], after["scores"]
st.caption(f"{before['rows']:,} raw rows audited | as-of date {after['as_of']} | "
           f"{'uploaded file' if data['source'] == 'upload' else 'sample data'}")

tab_summary, tab_missing, tab_dups, tab_flagged = st.tabs(
    ["Summary", "Missing values", "Duplicates", "Flagged rows"])

# ------------------------------------------------------------------ 1. summary
with tab_summary:
    label_b, kind_b = dd.trust_status(sb["overall"])
    label_a, kind_a = dd.trust_status(sa["overall"])
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Overall quality score (after)", f"{sa['overall']:.1f} / 100",
              f"{sa['overall'] - sb['overall']:+.1f} vs raw")
    c2.metric("Analysis-ready rows", f"{after['analysis_ready_pct']:.1f}%",
              f"{after['analysis_ready_pct'] - before['analysis_ready_pct']:+.1f} pts vs raw")
    c3.metric("Rows", f"{after['rows']:,}", f"{after['rows'] - before['rows']:+,} duplicates removed",
              delta_color="off")
    c4.metric("Duplicate rows left", after["issues"]["duplicate_rows_surplus"],
              f"{after['issues']['duplicate_rows_surplus'] - before['issues']['duplicate_rows_surplus']:+d} vs raw",
              delta_color="inverse")

    getattr(st, kind_b)(f"Raw data ({sb['overall']:.1f}): {label_b}")
    getattr(st, kind_a)(f"Cleaned data ({sa['overall']:.1f}): {label_a}")

    left, right = st.columns([3, 2])
    with left:
        st.subheader("Scores by dimension")
        fig = dd.fig_scores(before, after)
        st.pyplot(fig)
        dd.close(fig)
    with right:
        st.subheader("Score table")
        st.dataframe(dd.scores_table(data), hide_index=True)
        st.caption("Completeness can dip after cleaning: impossible values become blanks "
                   "because a blank is honest and a wrong price is not.")

    st.subheader("Price distribution")
    view = st.radio("View", ["Before vs after (log scale)", "After cleaning (PKR millions)"], horizontal=True)
    p_before, p_after = dd.price_values(data)
    if view.startswith("Before"):
        fig = dd.fig_price_before_after(p_before, p_after)
        st.pyplot(fig)
        dd.close(fig)
        st.caption("Triangles mark impossible prices (extra or missing zeros). Cleaning blanks them instead of guessing.")
    else:
        cities = sorted(data["clean"]["city"].dropna().unique())
        chosen = st.multiselect("Filter by city (empty = all cities)", cities)
        sub = data["clean"] if not chosen else data["clean"][data["clean"]["city"].isin(chosen)]
        prices = pd.to_numeric(sub["price"], errors="coerce").dropna()
        if len(prices):
            fig = dd.fig_price_after(prices)
            st.pyplot(fig)
            dd.close(fig)
        else:
            st.warning("No prices to show for this selection.")
        st.caption(f"{len(prices):,} listings with a valid price.")

    with st.expander("How the score works, and the cleaning rules"):
        st.markdown(
            "Four dimensions, each 0-100, averaged into the overall score:\n\n"
            "- **Completeness**: filled cells / all cells\n"
            "- **Uniqueness**: distinct property IDs / rows\n"
            "- **Validity**: plausible values (price, area, bedrooms, date) / non-blank values\n"
            "- **Consistency**: values already in the standard format / non-blank values\n\n"
            f"Status colours: **trusted** at {dd.TRUST_GREEN:.0f} or above, **use with care** from {dd.TRUST_AMBER:.0f}, "
            "**not trustworthy** below that.")
        rules = pd.DataFrame(dq.RULES, columns=["ID", "Column", "Problem", "Rule", "If it cannot be met"])
        rules["Affected"] = [data["rule_counts"].get(r, 0) for r in rules["ID"]]
        st.dataframe(rules, hide_index=True)

# ------------------------------------------------------------------ 2. missing values
with tab_missing:
    st.subheader("Blank cells by column")
    table = dd.missing_table(data)
    fig = dd.fig_missing(table)
    st.pyplot(fig)
    dd.close(fig)
    st.dataframe(table, hide_index=True)
    st.info("Blank cells are **not filled in** (no guessing). 'Truly missing' were blank in the raw file; "
            "'Blanked as invalid' were impossible values (for example a price with extra zeros or a future date) "
            "that cleaning turned into blanks and flagged. Both need the source data or the agent.")

# ------------------------------------------------------------------ 3. duplicates
with tab_dups:
    ds = dd.duplicate_summary(data)
    st.subheader("Duplicate listings")
    d1, d2, d3, d4 = st.columns(4)
    d1.metric("Repeat rows in raw file", ds["surplus_before"])
    d2.metric("Exact copies", ds["exact_before"])
    d3.metric("Near copies (same ID, small differences)", ds["near_before"])
    d4.metric("Repeat rows after cleaning", ds["surplus_after"], delta_color="inverse")
    st.caption(f"Rule R12 keeps one row per property_id (the most complete one). {ds['rows_raw']:,} rows became "
               f"{ds['rows_clean']:,}. Watch-list: {ds['same_address_different_id']} addresses appear under more than "
               "one property_id; these are reported but not merged automatically.")

    st.subheader("Inspect one duplicated property")
    ids = dd.duplicated_ids(data["raw"])
    if ids:
        pick = st.selectbox("property_id", ids)
        st.markdown("**In the raw file**")
        st.dataframe(data["raw"][data["raw"]["property_id"] == pick], hide_index=True)
        st.markdown("**Kept in the cleaned file**")
        st.dataframe(data["clean"][data["clean"]["property_id"] == pick][dd.DISPLAY_COLS], hide_index=True)
    else:
        st.success("No duplicated property IDs in the raw file.")

    with st.expander(f"All {len(data['removed'])} removed rows (audit trail)"):
        st.dataframe(data["removed"], hide_index=True)

# ------------------------------------------------------------------ 4. flagged rows
with tab_flagged:
    flagged = dd.flagged_table(data["clean"])
    st.subheader("Listings that still need attention")
    st.caption(f"{len(flagged):,} of {after['rows']:,} cleaned rows carry at least one flag "
               f"({len(flagged) / max(after['rows'], 1) * 100:.1f}%). Cleaning never invents values, so these "
               "need a person to check the source.")
    if flagged.empty:
        st.success("No flagged rows. Every cleaned listing is complete and valid.")
    else:
        counts = dd.flag_counts(flagged)
        fig = dd.fig_flag_counts(counts)
        st.pyplot(fig)
        dd.close(fig)

        f1, f2, f3 = st.columns(3)
        flag_pick = f1.multiselect("Flag type", counts["flag"].tolist())
        city_pick = f2.multiselect("City", sorted(flagged["city"].dropna().unique()))
        text = f3.text_input("Search property_id", "")
        shown = dd.filter_flagged(flagged, flag_pick, city_pick, text)
        st.write(f"Showing {len(shown):,} rows")
        st.dataframe(shown, hide_index=True)
        st.download_button("Download these rows as CSV", shown.to_csv(index=False).encode("utf-8"),
                           file_name="flagged_listings.csv", mime="text/csv")
