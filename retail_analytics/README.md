# Online Retail Analytics — Customer Segmentation & Revenue Insights

End-to-end data analysis of approximately 1 million transactions from a UK
online retailer (2009–2011). Covers data cleaning, SQL querying, exploratory
analysis, and RFM customer segmentation, with an interactive Streamlit
dashboard layered on top.

## What this project does

- Cleans a messy real-world transactional dataset (cancelled orders, missing
  customer IDs, negative quantities, duplicate rows)
- Stores the cleaned data in SQLite and answers business questions with SQL
- Explores monthly revenue trends, top products, country breakdowns, and
  shopping-pattern peaks
- Segments every customer using RFM (Recency, Frequency, Monetary) analysis
- Presents the findings in an interactive Streamlit dashboard

## Tech stack

Python, pandas, numpy, matplotlib, seaborn, SQLite (sqlite3), scikit-learn,
Streamlit, Jupyter.

## Project structure

```
retail_analytics/
├── README.md
├── requirements.txt
├── .gitignore
├── 01_analysis.ipynb     # Main notebook: cleaning, SQL, EDA, RFM
├── 01_analysis.py        # Same logic as a plain Python script
├── app.py                # Streamlit dashboard
├── data/                 # Put online_retail_II.xlsx here
└── outputs/              # Generated charts and processed CSVs
```

## Getting the data

Download **Online Retail II** from the UCI Machine Learning Repository:
https://archive.ics.uci.edu/dataset/502/online+retail+ii

Save the Excel file as `data/online_retail_II.xlsx`.

## How to run

```bash
pip install -r requirements.txt

# Run the analysis (generates the processed CSVs and charts in outputs/)
jupyter notebook 01_analysis.ipynb

# Launch the interactive dashboard
streamlit run app.py
```

## Methodology highlights

**Data cleaning decisions (and the trade-offs):**
- Dropped rows with no Customer ID — necessary for any per-customer analysis,
  but loses roughly 20 percent of the rows.
- Removed cancelled invoices (those starting with `C`) to focus on real sales.
- Kept only positive quantities and prices — negatives and zeros represent
  returns or data errors.

**RFM segmentation:**
- Each customer is scored 1–4 on Recency, Frequency, and Monetary value using
  quartile splits. Recency is scored in reverse (lower is better).
- A simple rule-based mapping turns the three scores into named segments such
  as Champions, Loyal Customers, At Risk, and Lost — these names match how a
  marketing or analytics team would actually talk about customers.

## Example findings

(Replace these once you have run the notebook on the real data.)

- Revenue peaks in November, driven by pre-Christmas demand
- The UK accounts for the large majority of revenue, but several non-UK
  countries have significantly higher average order values
- A small Champions segment drives a disproportionate share of total revenue
- An At Risk segment of previously-valuable customers has stopped purchasing,
  representing a clear target for a re-engagement campaign

## What I would do next

- Build a churn-prediction model using RFM features plus product mix
- Add market-basket analysis to surface frequently co-purchased products
- Connect the dashboard to a live database for refreshing in near-real-time
