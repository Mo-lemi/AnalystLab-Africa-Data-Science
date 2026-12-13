# Week 8: Statistical Investigation of Manufacturing Productivity and Downtime Factors

**AnalystLab Africa Experience Lab, Data Science Track (Track 2)**
**Author:** Molemi Molokoane · **Data:** `Manufacturing_Line_Productivity.xlsx` (4 tables: 38 batches, 6 products, 12 downtime factors, 38 downtime records) and `data_dictionary_mlp.csv`, supplied by AnalystLab Africa

**Research problem:** *How efficiently does a soda bottling line run against its minimum batch times, which downtime factors cause the lost time, and do the operators and products differ in performance once each operator's product mix is taken into account?*

> **Small, short and unbalanced data.** The data covers 38 batches over six calendar days (29 August to 3 September 2024, with no records for 1 September) on one line. Operators ran different products in different numbers, so operator and product effects are partly tangled. With 8–11 batches per operator, only large differences are detectable. Every result describes this period. Nothing here is a verdict on an individual operator.

## Key findings

- **The line ran at 64.0% efficiency.** It needed 2,470 minutes at the minimum batch times but took 3,858 minutes. That is 1,388 minutes (23.1 hours) of excess, or 36.5 minutes per batch on average. 35 of 38 batches ran over their minimum
- **Every excess minute is explained by recorded downtime.** Excess time and recorded downtime match exactly in all 38 batches. So blank downtime cells mean "none", and downtime is already inside the elapsed time. The exact match also suggests downtime is attributed to factors after the event
- **Three factors cause 58% of downtime:** Machine adjustment (332 min, 12 batches), Machine failure (254 min, 11 batches) and Inventory shortage (225 min, 9 batches). It takes five factors (adding Batch change and Batch coding error) to reach 80%. Emergency stop never occurred
- **Operator-classified factors account for 56% of downtime minutes.** 43% of those minutes are Machine adjustment, which the company classes as operator error
- **No evidence that the operators differ.** Efficiency ranges from 60.9% to 66.8% with overlapping 95% intervals. After allowing for each operator's product mix, every operator is within 4 minutes per batch of expected (H1–H3 permutation p = 0.65–0.93)
- **That is weak evidence, not proof of equality.** A real 15-minute-per-batch gap would be detected only about 21% of the time with this data. Detecting it reliably would take about 150 batches, four times the current data
- **A pattern worth watching (not significant):** 3 of 5 Batch change events and 3 of 6 Batch coding errors were on Mac's batches. However, all three of those Batch change events came from the 29 August start-up, and the association is not significant (H4 permutation p = 0.32)
- **Products do not differ once batch size is allowed for.** CO-2L (2 L) loses the most minutes, but in proportion to its 98-minute minimum it is in line with the 600 ml products (H5 p = 0.96)
- **Validated:** all 91 recomputable key figures match an independent standard-library recalculation, which reads the .xlsx with `zipfile` and XML and no pandas. 33 unit tests pass, and all 10 robustness variants leave the conclusions unchanged

## Project structure

```
Week8_DataScience_Project/
├── Week8_Manufacturing_Statistical_Analysis.ipynb   # full analysis, executed, with outputs
├── mlp_prep.py                  # loading, time/midnight rules, downtime reshaping, joins, summaries, statistics helpers
├── charts.py                    # shared Plotly/Matplotlib style; saves each chart as PNG + interactive HTML
├── tests/
│   └── test_mlp_prep.py         # 33 unit tests
├── Data/
│   ├── Manufacturing_Line_Productivity.xlsx   # raw workbook, never modified (SHA-256 checked)
│   ├── data_dictionary_mlp.csv                # supplied data dictionary
│   └── Cleaned/                 # cleaned and prepared datasets (deliverable)
│       ├── batches_clean.csv    # one row per batch, every analysis variable
│       ├── downtime_long.csv    # one row per batch x downtime factor (456 rows)
│       └── downtime_events.csv  # the 61 recorded downtime occurrences
├── Outputs/                     # 31 result tables (CSV), including:
│   ├── table_profiles.csv, relationship_checks.csv, data_quality_log.csv, derived_data_dictionary.csv
│   ├── reconciliation.csv, overall_kpis.csv, descriptive_statistics.csv, long_batches.csv
│   ├── downtime_by_factor.csv, operator_vs_non_operator_downtime.csv, downtime_minutes_factor_by_{product,operator}.csv
│   ├── operator_scorecard.csv, operator_product_mix.csv, operator_mix_adjusted_excess.csv, operator_efficiency_ci.csv
│   ├── product_scorecard.csv, product_efficiency_ci.csv, size_comparison_excess.csv
│   ├── hypothesis_tests_summary.csv, exploratory_tests.csv, robustness_checks.csv
│   ├── power_simulation.csv, power_by_sample_size.csv
│   └── key_figures.csv          # figures checked by the independent recalculation
├── Visualizations/              # 15 charts (PNG)
│   └── interactive/             # the Plotly charts as interactive HTML (hover for values)
├── Reports/
│   └── Week8_Manufacturing_Data_Science_Report.pdf   # 15-page Data Science report
├── Presentation/
│   ├── Week8_Manufacturing_Presentation.pdf              # 16-slide stakeholder deck
│   └── Week8_Manufacturing_Presentation_Speaker_Notes.md # what to say on each slide
├── validation/
│   └── independent_check.py     # standard-library-only recalculation of the key figures
├── scripts/
│   └── build_report.py          # builds the PDF from Outputs/ and Visualizations/
├── requirements.txt
└── README.md
```

### Notebook sections

0. Research questions (management's Q1–Q6), six hypotheses, test choices and success criteria
1. Setup and data integrity (raw-file SHA-256 hashes) and the data dictionary
2. Data understanding: structure of each table, keys and relationships, the batch that crosses midnight, missing downtime values
3. Data preparation: wide-to-long reshape of Line downtime, validated joins, analysis variables, reconciliation of downtime with excess time, data quality log, saved datasets
4. Descriptive statistics and line efficiency (Q1), including batches that took much longer than their minimum
5. Downtime factor investigation (Q2): minutes, frequency, shares, operator vs other downtime, factor × product
6. Operator performance (Q3, Q4): product mix, H1 unadjusted, H2 adjusted for product, mix-adjusted comparison, bootstrap intervals, H3/H4 operator-error analysis, robustness, power and sample size
7. Product performance (Q5): scorecard, H5, size/flavour/minimum time, H6 factor × product
8. Exploratory: changeovers, operator handovers, daily summary
9. Hypothesis test summary with Holm adjustment
10. Conclusions, recommendations (Q6) and limitations

## Methods in brief

| Question | Method | Why |
|---|---|---|
| Efficiency | total minimum ÷ total actual × 100 (ratio of totals) | The brief's definition; weights long batches correctly |
| Operator / product differences (H1, H3, H5) | Kruskal-Wallis with ε², plus a 9,999-shuffle permutation p-value | Skewed minutes and 5–15 batches per group, so normality cannot be relied on (Shapiro-Wilk rejects it for one operator) |
| Operator effect with product held constant (H2) | Kruskal-Wallis on within-product residuals, labels permuted **within product**; two-way ANOVA (Type II) as a cross-check | Operators ran different products (Cramér's V = 0.53) |
| Factor × operator / product (H4, H6) | χ² statistic with **batch-level** permutation, Cramér's V, adjusted residuals | One batch can have several events, so the textbook χ² p-value (independent events) would be wrong |
| Uncertainty | Percentile bootstrap (10,000 resamples) of efficiency per operator and product | Shows how much 8–11 batches can move an efficiency figure |
| What could be detected | Simulated power of Kruskal-Wallis at the real group sizes, and at multiples of them | Interprets "not significant" honestly |
| Multiple tests | Holm adjustment across H1–H6; other comparisons labelled exploratory | Family-wise error control |

## Data decisions

Details and evidence are in notebook Sections 2–3 and `Outputs/data_quality_log.csv`. **No batch is dropped and nothing is imputed.**

- **Two-row header in Line downtime:** row 2 holds the factor IDs, stored as decimals (2.0, 3.0 …). It is read as the header and the IDs are converted to integers.
- **Wide to long:** the 12 factor columns are melted to one row per batch and factor (456 rows). The rows with minutes > 0 are the 61 downtime events.
- **Blank downtime = 0 minutes.** No recorded value is 0, negative or fractional, and recorded downtime equals excess time in all 38 batches, which confirms the rule. A `recorded_blank` flag keeps it visible.
- **Midnight:** times carry no date. The end of batch 422148 is stored as `1900-01-01 01:05` (Excel's form of 25:05). Only the clock part is used, and 24 hours are added when the end is earlier than the start, giving 130 minutes (naive subtraction gives −1,310).
- **Batch 422148's date** (3 September) is inconsistent: it starts at 22:55, the minute batch 422147 ended on 2 September. The recorded date is kept and documented. Only the daily summary uses dates.
- **Running order:** 34 of 37 batches start the minute the previous one ended, so batch-ID order is the running order. The breaks are the start of each production day.
- **OR-600 has one batch.** It is shown descriptively and left out of the product tests.

## How to reproduce

Use Python 3.12 or later (tested with 3.14) and the pinned versions in `requirements.txt`. Static chart export uses kaleido, which needs Google Chrome or Chromium; if neither is installed, run `plotly_get_chrome` once.

```bash
# from the repository root
python -m venv .venv
source .venv/bin/activate              # Windows: .venv\Scripts\activate
pip install -r Week8_DataScience_Project/requirements.txt
cd Week8_DataScience_Project
python -m nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=1800 Week8_Manufacturing_Statistical_Analysis.ipynb
python scripts/build_report.py         # builds Reports/Week8_Manufacturing_Data_Science_Report.pdf
```

A full run takes about 2–3 minutes of computing, most of it in the permutation tests and power simulations. All random seeds are fixed. The notebook stops with an error if a raw-file hash changes or any key, join or reshape check fails.

**Unit tests:** `python -m pytest tests` gives **33 passed**.

**Independent recalculation** (needs only Python 3, no packages; run after the notebook):

```bash
python validation/independent_check.py
```

It opens the `.xlsx` file as a zip archive and reads the sheet XML directly. It then re-implements, from their definitions: the Excel time conversion, the midnight rule, excess time, efficiency, the operator-error split, the product-mix expectation, tie-corrected Kruskal-Wallis H, Mann-Whitney U, the χ² statistic and Cramér's V. It uses no pandas, openpyxl, NumPy, SciPy or `mlp_prep`. Result: **91 passed, 0 failed, 7 skipped**. The skipped figures are Holm-adjusted permutation p-values and a power-simulation result, which depend on a random generator and cannot be reproduced exactly by a different implementation.

## Libraries

| Library | Used for |
|---|---|
| pandas, NumPy, openpyxl | Loading the workbook, reshaping, joins, aggregation |
| SciPy | Kruskal-Wallis, Mann-Whitney U, Wilcoxon, Shapiro-Wilk, Levene |
| statsmodels | Two-way ANOVA, Welch's ANOVA |
| Plotly (+ kaleido), Matplotlib | Charts as interactive HTML and static PNG; ANOVA residual diagnostics |
| reportlab | PDF report |
| pytest | Unit tests |

## Assumptions

- A blank downtime cell means the factor did not occur (supported by the exact reconciliation).
- No batch runs for 24 hours or more, so an end time earlier than the start means the batch ended the next day.
- The `Operator Error` flag in the Downtime factors table is the definition of operator-related downtime, as the brief requires.
- Batch-ID order is the running order (supported by 34 of 37 back-to-back starts).

## Limitations

- **Small sample:** 38 batches, 1–15 per product and 8–11 per operator, over six days that include a start-up day.
- **Confounding:** operators were not randomly assigned to products or times. The adjustments reduce the problem but cannot remove it, and unrecorded influences (shift, crew, equipment state, material lots) may matter.
- **Data quality:** downtime appears attributed after the event, one date is inconsistent, 1 September has no records, and the operator-error flag is a classification, not a root-cause investigation.
- **Efficiency is time-based only:** output volume, quality and speed losses not recorded as downtime are not measured.

The full discussion is in notebook Section 10 and report Section 9.

## Recommendations (summary)

1. **Reduce machine adjustments:** standard settings per product, a set-up checklist, and recording what was adjusted. Halving them alone would raise efficiency to about 67%.
2. **Preventive maintenance** for machine failures, with a log of which machine failed.
3. **Stage materials before each run** to prevent inventory shortages.
4. **Standardise start-up and changeover**, with a second-person check of batch codes.
5. **Review whether Machine adjustment should count as operator error.**
6. **Do not rank or evaluate operators on this data**; use the factor data for procedure-specific coaching.
7. **Improve the data:** time-stamped downtime events, the batch start date, shift and units produced, and about 150 batches before re-testing operator differences.
