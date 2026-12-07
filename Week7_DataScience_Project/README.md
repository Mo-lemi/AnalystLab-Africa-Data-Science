# Week 7: Statistical Investigation of Remote Work, Employee Productivity and Workplace Preferences, 2020–2021

**AnalystLab Africa Experience Lab, Data Science Track (Track B)**
**Author:** Molemi Molokoane · **Data:** `2020_rws.csv` (1,507 responses × 73 columns) and `2021_rws.csv` (1,512 responses × 109 columns), remote-working surveys supplied by AnalystLab Africa

**Research problem:** *Did post-pandemic preferences for remote work and self-reported remote productivity differ between the 2020 and 2021 survey samples, and which employee experiences and characteristics are associated with wanting more remote work and feeling productive remotely?*

> **Two separate survey samples, self-reported answers.** The files hold different respondents with no shared identifier. `Response ID` is just 1…n in each file. This is **not a panel study**: a year difference describes the 2021 *sample* compared with the 2020 *sample*, never people changing their minds. Productivity is **self-reported** (perceived hourly productivity at home compared with the workplace), not measured output. All results are associations in observational data.

## Key findings

- **Employees want hybrid, and the two samples agree.** If COVID-19 were eradicated, 50% remote was the most common preference. 40% (2020) and 42% (2021) wanted more than half of their time remote, and only 6–7% wanted none. **No year difference:** Mann-Whitney p = 0.64, r = 0.01; adjusted odds ratio 1.05 (95% CI 0.92–1.20)
- **Most believe they are at least as productive remotely.** 54% (2020) and 64% (2021) say they are more productive per hour. The 2021 sample is higher even after adjusting for its different make-up (OR 1.37, 1.20–1.56). The link with how much people actually work remotely is weak (ρ = 0.13 and 0.17)
- **Support goes with advocacy and satisfaction.** Organisational encouragement and recommending remote work: ρ = 0.42, the strongest tested association (83% of those encouraged would recommend it, against 44% of those not). The support index and "the policy suits me" (2021): ρ = 0.57. The 2021 sample reported 7–14 points less support than the 2020 sample did for mid-2020
- **Collaboration and isolation are the persistent barriers.** They ranked highest in 2020 (best-worst scores). In 2021, isolation was the only one of 16 barriers that more people said had *worsened* than improved (31% against 23%). Collaborating with remote colleagues was also the top barrier in the office. The worst aspects of remote work: socialising, working relationships and learning
- **A remote day frees about 1.1 hours of commuting** in both samples, mostly reallocated to personal and family time
- **Managers prefer less remote time than their staff** (both samples, r = −0.14 and −0.16). In 2021, 68% say remote work helps retention, but only 48% find poor performers easy to manage remotely
- **2021 policy:** 73% saw a policy update and 61% had worked part-day hybrid. 50% have an attendance rule and **13% are unsure** whether they do. 69% feel positive about their policy, and choosing *how much* to work remotely is the feature most linked to it suiting them (ρ = 0.57)
- **Data quality:** 5 of 10 barrier blocks in 2020 are corrupted (an item listed twice; "most" answers shifted to the wrong block). The 2021 "team productivity" column is a copy of managers' own answers in all 697 rows. Two filters are undocumented (136 and 616 respondents). Category labels and one scale differ between years. All of these were found, documented and contained
- **Validated:** 128 of 128 key figures match an independent standard-library recalculation, 40 unit tests pass, and all 16 robustness checks leave the conclusions unchanged

## Project structure

```
Week7_DataScience_Project/
├── Week7_Remote_Work_Statistical_Analysis.ipynb   # full analysis, executed, with outputs
├── rws_prep.py                  # checked column specification, coding rules, cleaning rules, best-worst scoring, statistics helpers
├── charts.py                    # shared Plotly/Matplotlib style; saves each chart as PNG + interactive HTML
├── tests/
│   └── test_rws_prep.py         # 40 unit tests
├── Data/
│   ├── 2020_rws.csv             # raw data, never modified (SHA-256 checked)
│   └── 2021_rws.csv
├── Outputs/                     # 44 aggregate result tables (CSV), including:
│   ├── data_dictionary.csv, question_comparability.csv, reference_periods.csv, category_harmonisation.csv
│   ├── data_quality_summary.csv, cleaning_log.csv, missing_values_by_question.csv, best_worst_block_validity.csv
│   ├── sample_composition.csv, descriptive_statistics.csv, frequency_tables.csv
│   ├── remote_participation_by_period.csv, actual_vs_preferred_remote_time.csv, future_preference_distribution.csv
│   ├── productivity_distribution.csv, organisational_support_by_year.csv, time_allocation.csv
│   ├── barriers_2020_best_worst_scores.csv, barrier_change_2021.csv, best_worst_aspects_2020.csv
│   ├── policy_and_hybrid_2021.csv, manager_statements_2021.csv
│   ├── h1_…h6_*.csv, hypothesis_tests_summary.csv, relationships_exploratory.csv
│   ├── comparative_survey_analysis.csv, comparative_time_allocation.csv, robustness_checks.csv
│   └── key_figures.csv          # 128 figures checked by the independent recalculation
├── Visualizations/              # 18 charts (PNG)
│   └── interactive/             # the same charts as interactive HTML (hover for values and n)
├── Reports/
│   └── Week7_Remote_Work_Data_Science_Report.pdf   # 20-page Data Science report
├── validation/
│   └── independent_check.py     # standard-library-only recalculation of the key figures
├── scripts/
│   └── build_report.py          # builds the PDF from Outputs/ and Visualizations/
├── requirements.txt
└── README.md
```

### Notebook sections

0. Research problem, supporting questions, intended users and measurable success criteria
1. Setup and data integrity (raw-file hashes)
2. Dataset inspection and preparation: structure and types, common and year-specific questions (a comparability table), missing values traced to skip logic, duplicates, inconsistent categories, best-worst block validity, the duplicated 2021 column, outliers and impossible hours, reference periods, sample composition, data-quality summary and cleaning log
3. Exploratory analysis: participation, actual against preferred time, post-COVID preference, productivity, organisational support, best/worst aspects, barriers, time allocation, 2021 policy and hybrid work, managers
4. Descriptive statistics, with how ordinal answers are treated
5. Hypothesis tests H1–H6 and the Holm correction
6. Relationships between employee experiences
7. Comparative survey analysis (comparable questions only)
8. Validation: robustness checks, key figures with independent recalculation, unit tests, raw-file hashes, privacy check
9. Limitations
10. Findings, recommendations, the brief's 13 business questions answered, contribution to the other tracks

### Visualizations

| # | Chart | # | Chart |
|---|---|---|---|
| 01 | Sample composition by industry | 10 | Time allocation, workplace against remote day |
| 02 | Time-allocation outliers (before cleaning) | 11 | Part-day hybrid frequency, actual against preferred (2021) |
| 03 | Remote participation by reference period | 12 | Policy, wellbeing and career statements (2021) |
| 04 | Actual against preferred remote time | 13 | Managers' views (2021) |
| 05 | Post-COVID preference by year | 14 | Year effect: odds ratios, unadjusted and adjusted |
| 06 | Self-reported productivity by year | 15 | Productivity by remote frequency |
| 07 | Organisational support by year | 16 | Preference by industry, with intervals |
| 08 | 2020 barriers, best-worst scores with bootstrap intervals | 17 | Spearman correlations between experience measures (2021) |
| 09 | 2021 barrier change (improved/worsened) | 18 | Comparable questions, 2020 against 2021 |

All charts are made with **Plotly** and also saved as interactive HTML. Survey year always has the same colour (2020 blue, 2021 orange), from a palette checked for colour-vision deficiency. Agreement scales use a diverging blue (positive) to red (negative) scale with a grey midpoint. Every value is also in `Outputs/`.

## Method

| Question | Method | Why |
|---|---|---|
| H1 Post-COVID preference, 2021 against 2020 | **Mann-Whitney U** with bootstrap CI for P(X>Y); chi-square on 4 groups; **proportional-odds regression** with 8 covariates | Independent samples, ordinal outcome with ties; the samples differ in age, gender and industry |
| H2 Remote frequency and productivity | **Spearman's ρ** with Bonett-Wright CI; chi-square | Two ordinal variables; years tested separately because the frequency questions cover different periods |
| H3 Industry and preference | **Chi-square of independence** (industries with n<40 combined; expected counts checked), Cramér's V; Kruskal-Wallis, ε² | Two categorical variables |
| H4 Encouragement and recommending remote work (2020) | Spearman's ρ; chi-square on 3×3 | Two ordinal variables |
| H5, H6 Region; managers | Mann-Whitney U, rank-biserial r | Two independent groups, ordinal outcome |
| Barriers, aspects | **Best-worst scaling** (most − least) / times shown, over **valid blocks only**, bootstrap intervals | The 2020 questions are best-worst blocks |
| Actual against preferred, workplace against remote day | Paired **Wilcoxon signed-rank** | The same respondent answered both, for the same period |
| Multiple testing | **Holm** across the 12 confirmatory tests; effect sizes reported for every test | Large samples make tiny effects "significant" |

## Data decisions

Details and evidence are in notebook Section 2, `Outputs/data_quality_summary.csv` and `Outputs/cleaning_log.csv`. **No row is deleted, and no answer is imputed.** Missing answers stay missing, and every exclusion applies to a single question.

- **Skip logic:** every block of missing answers is traced to its filter question, with an exact match (for example, the 9 manager statements apply to the 595 managers whose staff work remotely). Blanks are never counted as "no" or "disagree", and each percentage uses the respondents who were asked as its denominator. Missing answers appear in the files as both `NA` and empty fields.
- **Comparable questions only:** post-COVID preference and productivity are compared directly. Support statements are compared with a caveat (3 against 6 months). Expectation items are compared only as share positive, because the scale changed from agree/disagree to likely/unlikely. Current remote frequency, barriers and time-grid levels are not compared across years.
- **Harmonised categories:** 2020 industry labels end in " Services"; occupations are mapped to 8 major groups; the sole-worker wording differs; there are gender and household label variants; productivity ends in "(or less)" in one year and "(or worse)" in the other; scale-label case differs.
- **Coding:** remote share is coded 0, 5 ("less than 10%"), 10…100; productivity −50…+50; five-point scales 1–5. All tests are rank-based or categorical, so the 5% coding does not drive any conclusion (checked by recoding it to 0 and 10).
- **Corrupted best-worst blocks (2020 barriers):** blocks 2, 5, 8 and 9 list "Lack of motivation" twice, and in blocks 8–10 the "most significant" answers belong to the previous block. Only the 5 valid blocks are scored, so cyber security and lack of motivation cannot be ranked.
- **Duplicated column (2021):** "productivity of the employees you manage" equals each manager's own productivity answer in 697 of 697 rows, and it is not analysed.
- **Time allocation:** in 2020, values below 0 or above 24, rows totalling more than 24 hours, and all-zero rows are set to missing (17 rows). In 2021, a blank in a row that already adds to 24 is a zero (69 rows).
- **Birth year 1900** (2 respondents): age is set to missing.

## How to reproduce

Use Python 3.12 or later (tested with 3.14) and the pinned versions in `requirements.txt`. Static chart export uses kaleido, which needs Google Chrome or Chromium. If neither is installed, run `plotly_get_chrome` once.

```bash
# from the repository root
python -m venv .venv
source .venv/bin/activate              # Windows: .venv\Scripts\activate
pip install -r Week7_DataScience_Project/requirements.txt
cd Week7_DataScience_Project
python -m nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=1800 Week7_Remote_Work_Statistical_Analysis.ipynb
python scripts/build_report.py         # builds Reports/Week7_Remote_Work_Data_Science_Report.pdf
```

A full run takes about 2 minutes. It rebuilds every table in `Outputs/` and every chart, and random seeds are fixed. **The run stops with an error if any validation fails:** the raw-file hashes (checked at the start and the end), the skip-logic matches, the robustness checks, the independent recalculation, the unit tests or the privacy check.

**Unit tests:** `python -m pytest tests` gives **40 passed**.

**Independent recalculation** (needs only Python 3, no packages; run after the notebook):

```bash
python validation/independent_check.py
```

It reads the raw CSVs with the `csv` module and re-implements, from their definitions, the response coding, the industry harmonisation, the best-worst validity rule and scores, the time-cleaning rules, percentages, means and medians, Mann-Whitney U and its tie-corrected p-value, Spearman's ρ and the chi-square statistic. It uses no pandas, NumPy, SciPy or `rws_prep`. Result: **128 passed, 0 failed**.

## Libraries

| Library | Used for |
|---|---|
| pandas, NumPy | Loading, coding, aggregation, descriptive statistics |
| SciPy | Mann-Whitney U, Wilcoxon, Kruskal-Wallis, chi-square, Spearman |
| statsmodels | Proportional-odds (ordinal logistic) regression |
| Plotly (+ kaleido) | Charts as interactive HTML and static PNG |
| reportlab | PDF report |
| pytest | Unit tests |

## Assumptions

- The 2020 survey's "last year" means 2019, before COVID-19, and its "last 3 months" fall in mid-2020. The 2021 survey states October–December 2020 explicitly. Fieldwork dates are not given in the files.
- "Less than 10% of my time" is coded at 5%, and the open-ended productivity ends are coded at ±50%.
- "I am the only employee" (2020) and "I am a sole trader/owner-operator" (2021) are treated as the same size band.
- Answers in a best-worst block are valid only if the block passes all three validity checks.

## Limitations

- **Two separate, non-random samples:** no within-person change can be measured, and the results are not population estimates. The Metro/Regional labels do not make the samples representative.
- **Self-reported productivity** is perception, not output.
- **Different instruments:** reference periods, one response scale, the time grid and the barrier questions differ between the years.
- **Export errors and undocumented filters**, and no survey documentation.
- **Cross-sectional associations only:** reverse causation and common-method bias are plausible.
- **Small subgroups:** the industry ranking was not stable between samples (ρ = 0.29).

The full discussion is in notebook Section 9 and report Section 9.

## Recommendations (summary)

1. Offer **structured hybrid arrangements with employee choice** inside clear limits (around the 50% mode).
2. Invest in **collaboration practices and in-person connection** (team days, onboarding, mentoring, meeting technology) before equipment.
3. **Build manager capability** for remote performance management.
4. **Communicate the attendance policy explicitly** (13% are unsure).
5. **Do not treat self-reported productivity as performance evidence**: pair decisions with objective output measures.
6. **Fix the survey instrument** before the next wave: keep periods and scales the same, repair the export, document filters, and add a consented panel identifier.

Each recommendation's evidence is in notebook Section 10 and report Section 10.

## Contribution to the other Week 7 tracks

- **Data Analytics:** the comparability table, harmonisation rules and correct denominators, plus `key_figures.csv` for checking dashboard numbers.
- **Machine Learning:** a warning not to use the duplicated team-productivity column; the predictors that carry signal (current remote share, feeling better remotely, productivity, support) and those that do not (age, children); the four-group preference target with its 2021 class shares (7 / 32 / 19 / 42%).
- **Generative AI:** `key_figures.csv` as an independently verified answer key, and the limitations as statements the assistant must make.
- **Project Management:** the export errors, undocumented filters and scale changes as inputs to the risk register.

These are outputs offered for reuse. No other track's work was consumed.

## Responsible data handling

- The raw survey files are anonymous. They contain no names, contact details or addresses, location is recorded only as metro or regional, and `Response ID` is just a row number. They are included so the analysis can be reproduced; the findings are reported only in aggregate.
- Outputs are **aggregate only**. No Response IDs or birth years leave the notebook (an automated check enforces this), and no published subgroup percentage rests on fewer than 10 respondents.
- Gender is described for sample composition only and is not used for subgroup findings.
- The raw files are never modified, and their SHA-256 hashes are checked at the start and the end of every run.
- Self-reported perceptions are not presented as measured performance, and associations are not presented as causes.

## Attribution

- **Data:** supplied by AnalystLab Africa for the Week 7 assignment. No survey documentation was supplied with the files.
- **Methods:** Mann & Whitney (1947); Kruskal & Wallis (1952); Spearman (1904) with the Bonett & Wright (2000) interval; Bergsma (2013) bias-corrected Cramér's V; McCullagh (1980) proportional-odds model; Louviere, Flynn & Marley (2015) best-worst scaling; Wilson (1927) interval; Holm (1979); Cronbach (1951). No external code was copied.
- **Tools:** Python, pandas, NumPy, SciPy, statsmodels, Plotly, reportlab and pytest.
