# ═══════════════════════════════════════════════════════════════════════
# ONLINE RETAIL ANALYTICS — Customer Segmentation & Revenue Insights
# ═══════════════════════════════════════════════════════════════════════
#
# This script is written to be pasted into a Jupyter notebook, one section
# per cell (split on the "# %% CELL" markers). Every step is commented so
# you can explain WHY, not just WHAT, in an interview.
#
# Dataset: UCI Online Retail II (~1M transactions, 2009-2011)
# ═══════════════════════════════════════════════════════════════════════


# %% CELL 1 — Imports and setup
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import sqlite3
from datetime import datetime

sns.set_style("whitegrid")
plt.rcParams["figure.figsize"] = (10, 5)
pd.set_option("display.max_columns", None)


# %% CELL 2 — Load the data
# The dataset comes as an Excel file with two sheets (2009-2010 and 2010-2011).
# We load both and combine them so we have the full history.
df_1 = pd.read_excel("data/online_retail_II.xlsx", sheet_name="Year 2009-2010")
df_2 = pd.read_excel("data/online_retail_II.xlsx", sheet_name="Year 2010-2011")
df = pd.concat([df_1, df_2], ignore_index=True)

print(f"Total rows loaded: {len(df):,}")
print(df.head())
print(df.info())


# %% CELL 3 — First look at data quality
# Before cleaning, understand what's wrong. This is the part interviewers
# care about most — show that you LOOK before you act.
print("Missing values per column:")
print(df.isnull().sum())
print("\nQuantity stats (note negatives = returns/cancellations):")
print(df["Quantity"].describe())
print("\nPrice stats (note zeros and negatives):")
print(df["Price"].describe())
print(f"\nDuplicate rows: {df.duplicated().sum():,}")


# %% CELL 4 — Clean the data
# Each decision below is defensible. Be ready to justify every one.
df_clean = df.copy()

# 1. Drop rows with no Customer ID — we can't do customer analysis without it.
#    (This is a real trade-off: we lose ~20% of rows. For RFM we need IDs.)
df_clean = df_clean.dropna(subset=["Customer ID"])

# 2. Remove cancelled orders. In this dataset, cancelled invoices start with 'C'.
df_clean = df_clean[~df_clean["Invoice"].astype(str).str.startswith("C")]

# 3. Keep only positive quantities and prices (negatives/zeros are returns or errors).
df_clean = df_clean[(df_clean["Quantity"] > 0) & (df_clean["Price"] > 0)]

# 4. Remove exact duplicate rows.
df_clean = df_clean.drop_duplicates()

# 5. Create a TotalPrice column — the revenue for each line item.
df_clean["TotalPrice"] = df_clean["Quantity"] * df_clean["Price"]

# 6. Make sure the date column is a real datetime.
df_clean["InvoiceDate"] = pd.to_datetime(df_clean["InvoiceDate"])

print(f"Rows before cleaning: {len(df):,}")
print(f"Rows after cleaning:  {len(df_clean):,}")
print(f"Rows removed:         {len(df) - len(df_clean):,} "
      f"({100*(len(df)-len(df_clean))/len(df):.1f}%)")


# %% CELL 5 — Load into SQLite and answer questions with SQL
# Storing in a database shows you can work beyond CSVs. We'll run real
# SQL queries against it — the kind an analytics team would actually write.
conn = sqlite3.connect(":memory:")   # in-memory DB; use a file for persistence
df_clean.to_sql("sales", conn, index=False, if_exists="replace")

# Q1: Monthly revenue trend
q_monthly = """
SELECT
    strftime('%Y-%m', InvoiceDate) AS month,
    ROUND(SUM(TotalPrice), 2)       AS revenue,
    COUNT(DISTINCT Invoice)         AS num_orders
FROM sales
GROUP BY month
ORDER BY month;
"""
monthly_revenue = pd.read_sql(q_monthly, conn)
print("Monthly revenue:")
print(monthly_revenue)

# Q2: Top 10 products by revenue
q_top_products = """
SELECT
    Description,
    ROUND(SUM(TotalPrice), 2) AS revenue,
    SUM(Quantity)             AS units_sold
FROM sales
GROUP BY Description
ORDER BY revenue DESC
LIMIT 10;
"""
top_products = pd.read_sql(q_top_products, conn)
print("\nTop 10 products by revenue:")
print(top_products)

# Q3: Revenue by country (excluding UK to see the rest)
q_country = """
SELECT
    Country,
    ROUND(SUM(TotalPrice), 2)   AS revenue,
    COUNT(DISTINCT [Customer ID]) AS num_customers
FROM sales
WHERE Country != 'United Kingdom'
GROUP BY Country
ORDER BY revenue DESC
LIMIT 10;
"""
top_countries = pd.read_sql(q_country, conn)
print("\nTop 10 countries by revenue (excluding UK):")
print(top_countries)


# %% CELL 6 — Visualise the revenue trend
monthly_revenue["month_dt"] = pd.to_datetime(monthly_revenue["month"])
fig, ax = plt.subplots()
ax.plot(monthly_revenue["month_dt"], monthly_revenue["revenue"], marker="o")
ax.set_title("Monthly Revenue Over Time")
ax.set_xlabel("Month")
ax.set_ylabel("Revenue (£)")
plt.xticks(rotation=45)
plt.tight_layout()
plt.savefig("outputs/monthly_revenue.png", dpi=120)
plt.show()


# %% CELL 7 — Shopping patterns: which day and hour?
# Business-relevant: when should marketing send emails / run promos?
df_clean["DayOfWeek"] = df_clean["InvoiceDate"].dt.day_name()
df_clean["Hour"] = df_clean["InvoiceDate"].dt.hour

day_order = ["Monday", "Tuesday", "Wednesday", "Thursday",
             "Friday", "Saturday", "Sunday"]
revenue_by_day = (df_clean.groupby("DayOfWeek")["TotalPrice"]
                  .sum().reindex(day_order))

fig, ax = plt.subplots()
revenue_by_day.plot(kind="bar", ax=ax, color="steelblue")
ax.set_title("Revenue by Day of Week")
ax.set_ylabel("Revenue (£)")
plt.tight_layout()
plt.savefig("outputs/revenue_by_day.png", dpi=120)
plt.show()


# %% CELL 8 — RFM SEGMENTATION (the centrepiece)
# RFM = Recency, Frequency, Monetary. A classic, widely-used technique for
# segmenting customers by behaviour. Each customer gets scored on three axes:
#   Recency   — days since their last purchase (lower = better)
#   Frequency — number of distinct orders (higher = better)
#   Monetary  — total spend (higher = better)

# Set a "snapshot date" — one day after the last transaction in the data.
# We measure recency relative to this fixed point.
snapshot_date = df_clean["InvoiceDate"].max() + pd.Timedelta(days=1)

rfm = df_clean.groupby("Customer ID").agg(
    Recency=("InvoiceDate", lambda x: (snapshot_date - x.max()).days),
    Frequency=("Invoice", "nunique"),
    Monetary=("TotalPrice", "sum")
).reset_index()

print("RFM table sample:")
print(rfm.head())
print(rfm.describe())


# %% CELL 9 — Score each customer 1-4 on each dimension using quartiles
# We split each metric into 4 buckets. For Recency, LOWER is better, so we
# reverse the scoring. For Frequency and Monetary, HIGHER is better.
rfm["R_score"] = pd.qcut(rfm["Recency"], 4, labels=[4, 3, 2, 1]).astype(int)
rfm["F_score"] = pd.qcut(rfm["Frequency"].rank(method="first"),
                         4, labels=[1, 2, 3, 4]).astype(int)
rfm["M_score"] = pd.qcut(rfm["Monetary"], 4, labels=[1, 2, 3, 4]).astype(int)

rfm["RFM_score"] = rfm["R_score"] + rfm["F_score"] + rfm["M_score"]


# %% CELL 10 — Turn scores into human-readable segments
# A simple, defensible mapping from the combined score to named segments.
def segment(row):
    r, f, m = row["R_score"], row["F_score"], row["M_score"]
    if r >= 3 and f >= 3 and m >= 3:
        return "Champions"
    if r >= 3 and f >= 2:
        return "Loyal Customers"
    if r >= 3 and f <= 2:
        return "New / Promising"
    if r == 2 and f >= 2:
        return "Needs Attention"
    if r <= 2 and f >= 3 and m >= 3:
        return "At Risk"          # were valuable, haven't bought recently
    if r == 1 and f <= 2:
        return "Lost"
    return "Others"

rfm["Segment"] = rfm.apply(segment, axis=1)

seg_summary = (rfm.groupby("Segment")
               .agg(num_customers=("Customer ID", "count"),
                    avg_recency=("Recency", "mean"),
                    avg_frequency=("Frequency", "mean"),
                    avg_monetary=("Monetary", "mean"),
                    total_revenue=("Monetary", "sum"))
               .sort_values("total_revenue", ascending=False)
               .round(1))
print("Segment summary:")
print(seg_summary)


# %% CELL 11 — Visualise the segments
fig, ax = plt.subplots()
seg_counts = rfm["Segment"].value_counts()
seg_counts.plot(kind="barh", ax=ax, color="teal")
ax.set_title("Customer Count by Segment")
ax.set_xlabel("Number of Customers")
plt.tight_layout()
plt.savefig("outputs/segments.png", dpi=120)
plt.show()

# Revenue contribution by segment — often the most striking chart.
fig, ax = plt.subplots()
seg_rev = seg_summary["total_revenue"].sort_values()
seg_rev.plot(kind="barh", ax=ax, color="darkorange")
ax.set_title("Total Revenue by Segment")
ax.set_xlabel("Revenue (£)")
plt.tight_layout()
plt.savefig("outputs/segment_revenue.png", dpi=120)
plt.show()


# %% CELL 12 — Save processed outputs for the dashboard
rfm.to_csv("outputs/rfm_segments.csv", index=False)
monthly_revenue.to_csv("outputs/monthly_revenue.csv", index=False)
seg_summary.to_csv("outputs/segment_summary.csv")
print("Saved processed data to outputs/ — ready for the dashboard.")

conn.close()
