import streamlit as st
import pandas as pd
from pathlib import Path

CSV_PATH = Path(__file__).resolve().parents[1] / "output" / "candidates.csv"

st.set_page_config(page_title="Flippa Scout", layout="wide")
st.title("Flippa Scout Dashboard")

if not CSV_PATH.exists():
    st.warning("No candidates.csv found. Run the scout first: `python3 run.py`")
    st.stop()

df = pd.read_csv(CSV_PATH)
df["score"] = pd.to_numeric(df["score"], errors="coerce").fillna(0).astype(int)

# Parse numeric columns
df["price_num"] = df["asking_price_text"].str.replace(r"[$,]", "", regex=True)
df["price_num"] = pd.to_numeric(df["price_num"], errors="coerce")

NUMERIC_COLS = ["profit_per_month", "annual_profit", "payback_period",
                "down_payment_20", "sba_monthly_payment", "cashflow_after_debt"]
for col in NUMERIC_COLS:
    if col in df.columns:
        df[col] = pd.to_numeric(df[col], errors="coerce")

# --- Sidebar filters ---
st.sidebar.header("Filters")

buckets = st.sidebar.multiselect(
    "Bucket",
    options=sorted(df["bucket"].unique()),
    default=[b for b in ["SHORTLIST", "REVIEW"] if b in df["bucket"].unique()],
)

min_score = st.sidebar.slider("Min score", 0, 100, 25)
max_price_text = st.sidebar.text_input("Max asking price ($)", "150000")

try:
    max_price = int(max_price_text.replace(",", "").replace("$", ""))
except ValueError:
    max_price = 150000

min_profit_text = st.sidebar.text_input("Min monthly profit ($)", "0")
try:
    min_profit = int(min_profit_text.replace(",", "").replace("$", ""))
except ValueError:
    min_profit = 0

max_payback_text = st.sidebar.text_input("Max payback period (years)", "")
max_payback = None
if max_payback_text.strip():
    try:
        max_payback = float(max_payback_text.strip())
    except ValueError:
        pass

st.sidebar.divider()
us_only = st.sidebar.toggle("US Only", value=True)
recurring_only = st.sidebar.toggle("Recurring Revenue Only", value=False)

# --- Apply filters ---
mask = (
    (df["bucket"].isin(buckets))
    & (df["score"] >= min_score)
    & ((df["price_num"].isna()) | (df["price_num"] <= max_price))
)

if min_profit > 0 and "profit_per_month" in df.columns:
    mask &= (df["profit_per_month"].fillna(0) >= min_profit)

if max_payback is not None and "payback_period" in df.columns:
    mask &= (df["payback_period"].fillna(999) <= max_payback)

if us_only and "seller_location" in df.columns:
    mask &= df["seller_location"].str.upper().str.contains("UNITED STATES", na=False)

if recurring_only:
    mask &= df["reasons"].str.contains("recurring", case=False, na=False)

filtered = df[mask].sort_values("score", ascending=False)

# --- Summary metrics ---
col1, col2, col3, col4 = st.columns(4)
col1.metric("Total listings", len(df))
col2.metric("Filtered", len(filtered))
col3.metric("Shortlisted", len(df[df["bucket"] == "SHORTLIST"]))
col4.metric("Auto-rejected", len(df[df["bucket"] == "AUTO-REJECT"]))

st.divider()

# --- Display table ---
display_cols = [
    "score", "bucket", "title", "price_num",
    "profit_per_month", "annual_profit", "payback_period",
    "down_payment_20", "sba_monthly_payment", "cashflow_after_debt",
    "url",
]
available_cols = [c for c in display_cols if c in filtered.columns]

st.dataframe(
    filtered[available_cols],
    use_container_width=True,
    height=600,
    column_config={
        "url": st.column_config.LinkColumn("Link"),
        "score": st.column_config.NumberColumn("Score", width="small"),
        "bucket": st.column_config.TextColumn("Bucket", width="small"),
        "price_num": st.column_config.NumberColumn("Price ($)", format="%.0f", width="small"),
        "profit_per_month": st.column_config.NumberColumn("Profit/Mo ($)", format="%.0f", width="small"),
        "annual_profit": st.column_config.NumberColumn("Annual Profit ($)", format="%.0f", width="small"),
        "payback_period": st.column_config.NumberColumn("Payback (yr)", format="%.1f", width="small"),
        "down_payment_20": st.column_config.NumberColumn("20% Down ($)", format="%.0f", width="small"),
        "sba_monthly_payment": st.column_config.NumberColumn("SBA Payment ($)", format="%.0f", width="small"),
        "cashflow_after_debt": st.column_config.NumberColumn("Net Cash Flow ($)", format="%.0f", width="small"),
    },
)

# --- Scoring detail expander ---
if len(filtered) > 0:
    with st.expander("Scoring breakdown"):
        for _, row in filtered.head(20).iterrows():
            st.markdown(f"**{row['title']}** — Score: {row['score']}")
            st.caption(row.get("reasons", ""))
            st.divider()
