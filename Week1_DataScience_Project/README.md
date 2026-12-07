# Week 1: Exploratory Data Analysis on ShopSmart Retail Data

**Mission DS01** · AnalystLab Africa Experience Lab, Data Science Track
**Author:** Molemi Molokoane · **Client:** ShopSmart Retail Ltd. (fictional)

An end-to-end exploratory analysis of ShopSmart's 2025 retail data: nine related tables, 50,000 orders,
5,000 customers, 500 products and 25 stores across Nigeria. It covers loading, cleaning, KPIs,
visualisation, correlation, feature engineering, ten business questions and a bonus K-Means customer
segmentation.

## Key findings

- **₦2.25B revenue** from 16,529 completed orders (AOV ₦136K), but **only 1 in 3 orders completes**. Cancelled and pending orders hold ₦4.57B.
- **27% of completed order lines sold below cost**, losing ₦226M. The top 10 products by revenue and by profit have no products in common.
- Stores, categories, months and customer segments perform **very evenly**. The best store (Lagos STR003) leads mainly because it completes more of its orders.
- Gold, Silver and Bronze members **spend the same**. RFM segmentation shows that purchase frequency is what drives customer value.
- **₦3.17B of stock at cost**: 417 of 500 items are overstocked, and only 21 need restocking.
- The data is complete but **inconsistent**: discounts were misapplied, regions contradict states, and half the returns are dated before their order.

## Project structure

```
Week1_DataScience_Project/
├── Week1_EDA.ipynb          # the full analysis (executed, with outputs)
├── shopsmart_prep.py        # cleaning, feature and KPI functions used by the notebook
├── Data/                    # the nine raw ShopSmart tables and the data dictionary, never modified
│   └── Cleaned/             # cleaned tables and engineered features (rebuilt by the notebook, not committed)
├── Outputs/                 # KPIs, insights, cleaning log and restock list
├── Visualizations/          # every chart from the notebook (PNG)
├── EDA_Report.pdf           # written report for ShopSmart management
├── Presentation.pptx        # 13-slide findings deck with speaker notes
├── scripts/
│   └── build_report.py      # regenerates EDA_Report.pdf from the notebook outputs
├── tests/
│   └── test_shopsmart_prep.py   # unit tests for shopsmart_prep
├── validation/
│   └── independent_check.py     # recomputes the key figures without pandas
├── requirements.txt
└── README.md
```

### Outputs

| File | Description |
|---|---|
| `Outputs/kpis.json`, `Outputs/insights.json` | Headline numbers used by the report and the independent check |
| `Outputs/cleaning_log.csv` | Every cleaning step, with the number of rows affected |
| `Outputs/restock_list.csv` | Inventory items at or below their reorder level |
| `Data/Cleaned/*_clean.csv` | One cleaned file per source table (Order_Items is dropped because it duplicates Orders) |
| `Data/Cleaned/sales_master.csv` | Orders joined to products, customers, stores and the return flag |
| `Data/Cleaned/sales_features.csv` | `sales_master` plus profit, margin, below-cost flag, calendar and age-group features |
| `Data/Cleaned/customer_features.csv` | Customer-level RFM, CLV estimate, days since last purchase, completion and return rates |
| `Data/Cleaned/inventory_features.csv` | Stock cover, Low/Medium/High status and days of supply |
| `Data/Cleaned/customer_segments.csv` | K-Means RFM segment for each customer |

The files in `Data/Cleaned/` total about 37 MB, so they are not committed. Running the notebook rebuilds them.

## How to reproduce

```bash
# from the repository root
python -m venv .venv
source .venv/bin/activate              # Windows: .venv\Scripts\activate
pip install -r Week1_DataScience_Project/requirements.txt

cd Week1_DataScience_Project
python -m nbconvert --to notebook --execute --inplace Week1_EDA.ipynb   # or open it and Run All
python scripts/build_report.py         # rebuild EDA_Report.pdf from Outputs/ and Visualizations/
```

**Unit tests** (`python -m pytest`) cover the cleaning, KPI and feature functions in `shopsmart_prep.py`:
discount handling, missing-value policy, return flags, joins, KPI definitions, age bands and inventory status.
Result: **18 passed**.

**Independent check** (needs only Python 3, no packages; run after the notebook):

```bash
python validation/independent_check.py
```

It reads the raw CSVs with Python's `csv` module, recomputes every KPI and business-question answer, and
compares them with `Outputs/kpis.json` and `Outputs/insights.json`. It also checks every figure quoted in
Key findings above. Result: **41 passed, 0 failed**.

## Key analysis decisions

- **Revenue = Completed orders only.** Pending and cancelled orders are reported separately as unrealised demand.
- **Discount is a percentage.** The source `line_total` subtracted 0–20 as naira. Net sales were recomputed as `qty × price × (1 − discount/100)`.
- **Region comes from state.** The source `region` field puts Lagos in all four regions, so stores are mapped to Nigeria's six geopolitical zones instead.
- **Impossible records are flagged, not deleted.** For example, returns dated before their order are kept, with flags, so analyses can include or exclude them.
- **Products are linked to suppliers by brand.** Every supplier is named "<Brand> Supplies", which gives a 100% match.

## What the analysis covers

| Part | Notebook section |
|---|---|
| Environment setup | Part 1 and `requirements.txt` |
| Loading and inspection | Part 2: structure, types, missing values (missingno), data-dictionary coverage |
| Data cleaning | Part 3: duplicates, missing values, types, dates, renaming, inconsistent values, cleaning log |
| Headline KPIs | Part 4: ten KPIs, saved to `Outputs/kpis.json` |
| Visualisation | Part 5: ten charts (`Visualizations/01–10`) |
| Correlation | Part 6: correlation matrices, heatmaps, pair plot, interpretation |
| Feature engineering | Part 7: order, customer (RFM, CLV) and inventory features, with reasons |
| Business questions | Part 8: ten questions, each answered with a table or chart |
| Report | `EDA_Report.pdf` and `Presentation.pptx` |
| Customer segmentation | K-Means on RFM features, compared with the existing membership tiers |

## Limitations

The dataset appears to be synthetic. Distributions are very uniform, and names often contradict the
recorded gender. As a result, differences between groups are small and every finding should be
validated on production data. There is only one year of sales, so growth and seasonality cannot be
confirmed year on year.

## Responsible data handling

ShopSmart is a fictional company and the data is synthetic. The customer and supplier tables contain
generated names, emails and phone numbers (for example `@example.net` addresses). None of these fields
are used in the analysis, and no individual customer is named in the report.

## Attribution

- **Data:** the ShopSmart retail tables and data dictionary, supplied by AnalystLab Africa for the Week 1 assignment.
- **Tools:** Python, pandas, NumPy, Matplotlib, seaborn, missingno, SciPy, scikit-learn, reportlab and pytest.
  No external code was copied.
