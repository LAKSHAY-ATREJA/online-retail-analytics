"""
Online Retail Analytics — Interactive Dashboard
Run with:  streamlit run app.py

Reads the processed CSVs produced by 01_analysis.py (in outputs/) and presents
the revenue trends and customer segments interactively.
"""
import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import os

st.set_page_config(page_title="Retail Analytics", layout="wide")

st.title("Online Retail Analytics")
st.caption("Customer segmentation and revenue insights from ~1M transactions (2009-2011)")

OUTPUTS = "outputs"

# ── Load processed data (with a friendly message if it's missing) ──
@st.cache_data
def load_data():
    rfm = pd.read_csv(os.path.join(OUTPUTS, "rfm_segments.csv"))
    monthly = pd.read_csv(os.path.join(OUTPUTS, "monthly_revenue.csv"))
    seg = pd.read_csv(os.path.join(OUTPUTS, "segment_summary.csv"))
    return rfm, monthly, seg

if not os.path.exists(os.path.join(OUTPUTS, "rfm_segments.csv")):
    st.warning("Run 01_analysis.py first to generate the processed data in outputs/.")
    st.stop()

rfm, monthly, seg = load_data()

# ── Top-line metrics ──
col1, col2, col3, col4 = st.columns(4)
col1.metric("Total Customers", f"{len(rfm):,}")
col2.metric("Total Revenue", f"£{rfm['Monetary'].sum():,.0f}")
col3.metric("Avg Order Value", f"£{rfm['Monetary'].sum()/rfm['Frequency'].sum():,.2f}")
col4.metric("Segments", rfm["Segment"].nunique())

st.divider()

# ── Revenue trend ──
st.subheader("Monthly Revenue Trend")
monthly["month_dt"] = pd.to_datetime(monthly["month"])
fig, ax = plt.subplots(figsize=(11, 4))
ax.plot(monthly["month_dt"], monthly["revenue"], marker="o", color="steelblue")
ax.set_xlabel("Month")
ax.set_ylabel("Revenue (£)")
ax.grid(True, alpha=0.3)
st.pyplot(fig)

st.divider()

# ── Segment explorer ──
st.subheader("Customer Segments")

left, right = st.columns([1, 1])

with left:
    seg_counts = rfm["Segment"].value_counts()
    fig2, ax2 = plt.subplots(figsize=(6, 4))
    seg_counts.plot(kind="barh", ax=ax2, color="teal")
    ax2.set_xlabel("Number of Customers")
    ax2.set_title("Customers per Segment")
    st.pyplot(fig2)

with right:
    seg_sorted = seg.sort_values("total_revenue", ascending=True)
    fig3, ax3 = plt.subplots(figsize=(6, 4))
    ax3.barh(seg_sorted["Segment"], seg_sorted["total_revenue"], color="darkorange")
    ax3.set_xlabel("Revenue (£)")
    ax3.set_title("Revenue per Segment")
    st.pyplot(fig3)

st.divider()

# ── Interactive: drill into a segment ──
st.subheader("Explore a Segment")
chosen = st.selectbox("Select a segment", sorted(rfm["Segment"].unique()))
subset = rfm[rfm["Segment"] == chosen]

c1, c2, c3 = st.columns(3)
c1.metric("Customers", f"{len(subset):,}")
c2.metric("Avg Spend", f"£{subset['Monetary'].mean():,.0f}")
c3.metric("Avg Orders", f"{subset['Frequency'].mean():.1f}")

st.dataframe(
    subset[["Customer ID", "Recency", "Frequency", "Monetary", "RFM_score"]]
    .sort_values("Monetary", ascending=False)
    .head(20),
    use_container_width=True
)

# ── Plain-language takeaways ──
st.divider()
st.subheader("What the business should do")
st.markdown("""
- **Champions** — your best customers. Reward them, ask for referrals, give early access.
- **At Risk** — previously valuable but gone quiet. Target with win-back campaigns now.
- **Loyal Customers** — steady spenders. Upsell and keep them engaged.
- **Lost** — low recency and frequency. Low-cost reactivation only; don't overspend.
""")
