# AnalystLab Africa: Data Science Internship Projects

**Molemi Molokoane** · Data Science Track, AnalystLab Africa Experience Lab (2026)

Eight end-to-end data science projects, one per week of the internship. Each one starts from a raw
dataset and a business brief, and ends with a cleaned dataset, a fully executed notebook, charts and a
written report. Every project documents its assumptions and limitations, and from Week 1 onwards the
headline figures are re-checked by an independent script.

## Projects

| Week | Project | Domain | Main techniques |
|---|---|---|---|
| 1 | [Exploratory Data Analysis on ShopSmart Retail Data](Week1_DataScience_Project/) | Retail (9 related tables, 50,000 orders) | Data cleaning and auditing, KPI design, profitability analysis, RFM features, K-Means segmentation |
| 2 | [Feature Engineering and Preprocessing for Machine Learning](Week2_DataScience_Project/) | Healthcare (heart-disease prediction) | Hidden-missing-value detection, leakage-free imputation, outlier capping, encoding, scaling, feature selection |
| 3 | [Healthcare Operations: Statistical Investigation](Week3_DataScience_Project/) | Hospital encounters and claim costs | Non-parametric tests (Kruskal-Wallis, Spearman), effect sizes, skewed-cost analysis, privacy-safe reporting |
| 4 | [Consumer Complaint Patterns and Response Trends](Week4_DataScience_Project/) | Banking (CFPB complaints) | Trend analysis, chi-square and Cramér's V, timeliness analysis, data-dictionary validation |
| 5 | [Electricity Consumption: Statistical and Time-Series Analysis](Week5_DataScience_Project/) | Energy (10-minute load, 3 zones) | MSTL decomposition, seasonality strength, temperature response, HAC inference, event analysis (Ramadan) |
| 6 | [S&P 500 Stock Performance, 2014–2017](Week6_DataScience_Project/) | Finance (505 stocks, 4 years) | Return and volatility tests, ARCH effects, rolling correlation, STL, out-of-sample forecast comparison (Diebold-Mariano) |
| 7 | [Remote Work, Productivity and Workplace Preferences](Week7_DataScience_Project/) | HR (two employee surveys, 2020 and 2021) | Survey data quality, Mann-Whitney, proportional-odds regression, best-worst scaling, multiple-testing control |
| 8 | [Manufacturing Line Productivity and Downtime](Week8_DataScience_Project/) | Manufacturing (soda bottling line, 38 batches) | Wide-to-long reshaping, efficiency and downtime reconciliation, permutation tests, product-mix adjustment, power analysis |

Each project's README opens with its key findings.

## Skills and tools

- **Analysis:** Python, pandas, NumPy, SciPy, statsmodels, scikit-learn
- **Visualisation:** Matplotlib, seaborn, Plotly (static PNG plus interactive HTML charts)
- **Statistics:** hypothesis testing with effect sizes and confidence intervals, non-parametric methods,
  regression, time-series decomposition, multiple-comparison correction
- **Engineering practice:** reusable prep modules, unit tests (pytest), independent recalculation of key
  figures, pinned dependencies, reproducible notebooks, generated reports (reportlab, docx)
- **Communication:** written reports for a non-technical reader, documented assumptions and limitations

## How each project is organised

```
WeekN_DataScience_Project/
├── WeekN_*.ipynb          # the full analysis, executed, with outputs
├── *_prep.py              # cleaning and analysis functions used by the notebook
├── charts.py              # shared chart style (Weeks 5-8)
├── Data/                  # raw data as supplied (Data/Cleaned/ is rebuilt by the notebook; committed only for Week 8, where it is tiny)
├── Outputs/               # key figures and result tables
├── Visualizations/        # every chart (PNG; Weeks 5-8 also interactive HTML)
├── Reports/               # the written report (PDF)
├── scripts/               # rebuild the report from the outputs
├── tests/                 # unit tests for the prep module
├── validation/            # independent recalculation of the key figures
├── requirements.txt       # pinned package versions
└── README.md              # findings, method, how to reproduce, assumptions, limitations
```

Not every week needs every folder. For example, Week 3's analysis lives entirely in its notebook, so it
has no prep module or unit tests, but it does have an independent check and a privacy check.

## Running a project

Every week has its own pinned `requirements.txt`. All tests and independent checks pass on Python 3.14
(Week 4 was originally built with Python 3.13).

```bash
# from the repository root
python -m venv .venv
source .venv/bin/activate                  # Windows: .venv\Scripts\activate
pip install -r Week8_DataScience_Project/requirements.txt

cd Week8_DataScience_Project
python -m pytest                           # unit tests
python validation/independent_check.py     # independent recalculation (standard library only)
jupyter notebook                           # open the notebook and Run All
```

Each project's README has the exact steps, including how to rebuild its report. The Week 2–4 reports
are built with Node.js (the `docx` package) and exported to PDF. From Week 5 onwards the reports are
built in Python with reportlab.

## Data sources and licences

The datasets were supplied by AnalystLab Africa for the internship. The programme briefs ask interns to
publish their projects on GitHub. The Week 3 brief also asks that no patient names or addresses appear in
public repositories, so that raw data pack is not committed (see the Week 3 README).

| Week | Data | Source |
|---|---|---|
| 1 | ShopSmart retail tables | Fictional company; synthetic data created for the programme |
| 2 | Heart Failure Prediction | [fedesoriano on Kaggle](https://www.kaggle.com/datasets/fedesoriano/heart-failure-prediction), Open Database License (ODbL) |
| 3 | Hospital encounters, patients, procedures | Synthetic records in the format of [Synthea](https://github.com/synthetichealth/synthea); **raw files not committed** |
| 4 | Consumer complaints about Bank of America, 2017–2023 | Consumer Financial Protection Bureau (CFPB) public complaint database |
| 5 | Power consumption of Tetouan City, Morocco | UCI Machine Learning Repository (Salam & El Hibaoui, 2018) |
| 6 | S&P 500 daily prices, 2014–2017 | Supplied without source documentation |
| 7 | Remote-working surveys, 2020 and 2021 | Supplied without source documentation |

## Licence

The code, notebooks, charts and reports are released under the [MIT Licence](LICENSE). The licence does
not cover the datasets, which stay under their original owners' terms (see the table above).
