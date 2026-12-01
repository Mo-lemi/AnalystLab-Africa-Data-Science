"""Independent recalculation of the Week 7 key figures using only the Python
standard library (csv, math, re, statistics).

It reads the two raw survey files directly, without pandas, NumPy, SciPy or
the project's rws_prep module, and re-implements from their definitions:
the response coding, the industry harmonisation, the best-worst block
validity rule and scores, the time-allocation cleaning rules, percentages,
means and medians, Mann-Whitney U with its tie-corrected normal p-value,
Spearman's rho and the chi-square statistic. It recomputes every figure in
Outputs/key_figures.csv (written by the notebook), prints PASS or FAIL for
each and exits with status 1 if any disagree.

Columns are addressed by position, as documented in the notebook's data
dictionary (Outputs/data_dictionary.csv).

Run from the project folder after the notebook:
    python validation/independent_check.py
"""

import csv
import math
import re
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
RAW = {2020: HERE / "Data" / "2020_rws.csv", 2021: HERE / "Data" / "2021_rws.csv"}
KEY = HERE / "Outputs" / "key_figures.csv"
REL_TOL = 1e-6


def read(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.reader(f))
    return rows[0], rows[1:]


def norm(s):
    return re.sub(r"\s+", " ", s).strip()


def blank(v):
    """Missing answer: the files use both an empty field and the text 'NA'."""
    return v.strip() in ("", "NA")


# --- coding rules, re-implemented ---------------------------------------------------

def pct(v):
    """Remote share: none -> 0, 'Less than 10%' -> 5, 'NN%...' -> NN; blank -> None."""
    if blank(v):
        return None
    s = norm(v).lower()
    if s.startswith("rarely or never") or s.startswith("i would not have preferred") or s.startswith("i would prefer not"):
        return 0.0
    if s.startswith("less than 10%"):
        return 5.0
    return float(s.split("%")[0])


def prod(v):
    if blank(v):
        return None
    s = norm(v).lower()
    if "about same" in s:
        return 0.0
    m = re.search(r"(\d+)% (more|less)", s)
    return float(m.group(1)) * (1 if m.group(2) == "more" else -1)


AGREE = {"strongly disagree": 1, "somewhat disagree": 2, "neither agree nor disagree": 3, "somewhat agree": 4, "strongly agree": 5}


def agree(v):
    return None if blank(v) else AGREE[norm(v).lower()]


def group(p):
    if p == 0:
        return "none"
    if p < 50:
        return "less_than_half"
    if p == 50:
        return "about_half"
    return "more_than_half"


def industry(v):
    s = norm(v)
    return s[: -len(" Services")] if s.endswith(" Services") and s != "Other Services" else s


# --- statistics from first principles ---------------------------------------------------

def mean(xs):
    return math.fsum(xs) / len(xs)


def ranks(xs):
    """Average ranks (1-based) with ties sharing the mean rank."""
    order = sorted(range(len(xs)), key=lambda i: xs[i])
    r = [0.0] * len(xs)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and xs[order[j + 1]] == xs[order[i]]:
            j += 1
        avg = (i + j) / 2 + 1
        for k in range(i, j + 1):
            r[order[k]] = avg
        i = j + 1
    return r


def pearson(x, y):
    mx, my = mean(x), mean(y)
    sxy = math.fsum((a - mx) * (b - my) for a, b in zip(x, y))
    sxx = math.fsum((a - mx) ** 2 for a in x)
    syy = math.fsum((b - my) ** 2 for b in y)
    return sxy / math.sqrt(sxx * syy)


def spearman(pairs):
    x = [a for a, b in pairs]
    y = [b for a, b in pairs]
    return pearson(ranks(x), ranks(y))


def mann_whitney(x, y):
    """U for x and the two-sided asymptotic p-value with tie and continuity corrections."""
    n1, n2 = len(x), len(y)
    r = ranks(x + y)
    u1 = math.fsum(r[:n1]) - n1 * (n1 + 1) / 2
    u2 = n1 * n2 - u1
    n = n1 + n2
    counts = {}
    for v in x + y:
        counts[v] = counts.get(v, 0) + 1
    tie = math.fsum(t ** 3 - t for t in counts.values())
    s = math.sqrt(n1 * n2 / 12 * ((n + 1) - tie / (n * (n - 1))))
    z = (max(u1, u2) - n1 * n2 / 2 - 0.5) / s
    p = min(1.0, math.erfc(z / math.sqrt(2)))
    return u1, p


def chi2(table):
    rows = [sum(r) for r in table]
    cols = [sum(c) for c in zip(*table)]
    n = sum(rows)
    return math.fsum((table[i][j] - rows[i] * cols[j] / n) ** 2 / (rows[i] * cols[j] / n)
                     for i in range(len(rows)) for j in range(len(cols)))


def best_worst(rows, header, pairs):
    """Scores over valid blocks only. pairs: list of (most_col, least_col)."""
    shown, most, least = {}, {}, {}
    for mc, lc in pairs:
        items = [x.strip() for x in norm(header[lc]).split(" - ", 1)[1].split(" ; ")]
        answers = [(norm(r[mc]), norm(r[lc])) for r in rows if not blank(r[mc]) and not blank(r[lc])]
        valid = (len(set(items)) == len(items)
                 and items == [x.strip() for x in norm(header[mc]).split(" - ", 1)[1].split(" ; ")]
                 and all(m in items and l in items and m != l for m, l in answers))
        if not valid:
            continue
        for it in items:
            shown[it] = shown.get(it, 0) + len(answers)
        for m, l in answers:
            most[m] = most.get(m, 0) + 1
            least[l] = least.get(l, 0) + 1
    return {it: (most.get(it, 0) - least.get(it, 0)) / shown[it] for it in shown}


def clean_hours(rows, cols, year):
    """Cleaned hours per row for the given activity columns (same rules as the notebook)."""
    out = []
    for r in rows:
        h = [None if blank(r[c]) else float(r[c]) for c in cols]
        h = [None if (v is not None and (v < 0 or v > 24)) else v for v in h]
        if year == 2020:
            present = [v for v in h if v is not None]
            if present and (math.fsum(present) > 24 or all(v == 0 for v in present)):
                h = [None] * len(h)
        else:
            total = math.fsum(v for v in h if v is not None)
            if abs(total - 24) <= 0.1:
                h = [0.0 if v is None else v for v in h]
        out.append(h)
    return out


# --- recompute -----------------------------------------------------------------------------

H, R = {}, {}
for y in (2020, 2021):
    H[y], R[y] = read(RAW[y])
calc = {}
COL = {2020: dict(future=28, prod=32, freq_recent=20, industry=3, sup=range(21, 26),
                  wp=dict(commute=33, work=34), rm=dict(commute=37, work=38)),
       2021: dict(future=13, prod=107, freq_recent=11, industry=4, sup=range(25, 30),
                  wp=dict(commute=37, work=38), rm=dict(commute=42, work=43))}
TIME_COLS = {2020: {"wp": [33, 34, 35, 36], "rm": [37, 38, 39, 40]}, 2021: {"wp": [37, 38, 39, 40, 41], "rm": [42, 43, 44, 45, 46]}}
SUP = ["sup_encouraged", "sup_prepared", "sup_common", "sup_permission", "sup_collaborate"]

future = {}
for y in (2020, 2021):
    rows, c = R[y], COL[y]
    calc[f"n_{y}"] = len(rows)
    f = [pct(r[c["future"]]) for r in rows]
    fa = [v for v in f if v is not None]
    future[y] = fa
    calc[f"future_n_{y}"] = len(fa)
    for g in ("none", "less_than_half", "about_half", "more_than_half"):
        calc[f"future_pct_{g}_{y}"] = 100 * sum(group(v) == g for v in fa) / len(fa)
    calc[f"future_mean_{y}"] = mean(fa)
    calc[f"future_median_{y}"] = statistics.median(fa)
    p = [prod(r[c["prod"]]) for r in rows]
    calc[f"prod_mean_{y}"] = mean(p)
    calc[f"prod_pct_more_{y}"] = 100 * sum(v > 0 for v in p) / len(p)
    calc[f"prod_pct_less_{y}"] = 100 * sum(v < 0 for v in p) / len(p)
    calc[f"h2_rho_{y}"] = spearman([(pct(r[c["freq_recent"]]), prod(r[c["prod"]])) for r in rows])

    # H3: industry x 4 preference groups, industries with < 40 answers combined
    answered = [r for r in rows if not blank(r[c["future"]])]
    counts = {}
    for r in answered:
        counts[industry(r[c["industry"]])] = counts.get(industry(r[c["industry"]]), 0) + 1
    labels = sorted({(k if counts[k] >= 40 else "small") for k in counts})
    gl = ["none", "less_than_half", "about_half", "more_than_half"]
    tab = {lab: [0] * 4 for lab in labels}
    for r in answered:
        k = industry(r[c["industry"]])
        tab[k if counts[k] >= 40 else "small"][gl.index(group(pct(r[c["future"]])))] += 1
    calc[f"h3_chi2_{y}"] = chi2(list(tab.values()))

    for name, col in zip(SUP, c["sup"]):
        s = [agree(r[col]) for r in rows if not blank(r[col])]
        calc[f"{name}_pct_agree_{y}"] = 100 * sum(v >= 4 for v in s) / len(s)

    for setting in ("wp", "rm"):
        cleaned = clean_hours(rows, TIME_COLS[y][setting], y)
        for a in ("commute", "work"):
            j = TIME_COLS[y][setting].index(c[setting][a])
            vals = [h[j] for h in cleaned if h[j] is not None]
            calc[f"hrs_{setting}_{a}_mean_{y}"] = mean(vals)

for y, col, name in [(2020, 12, "prev_year"), (2020, 20, "recent"), (2021, 9, "q4_2020"), (2021, 11, "recent")]:
    v = [pct(r[col]) for r in R[y]]
    calc[f"any_remote_rw_freq_{name}_{y}"] = 100 * sum(x > 0 for x in v) / len(v)
for y, act, pref, name in [(2020, 12, 19, "prev_year"), (2020, 20, 27, "recent"), (2021, 9, 10, "q4_2020"), (2021, 11, 12, "recent")]:
    d = [pct(r[pref]) - pct(r[act]) for r in R[y]]
    calc[f"wanted_more_{name}_{y}"] = 100 * sum(x > 0 for x in d) / len(d)

u, p = mann_whitney(future[2021], future[2020])
calc["h1_U"], calc["h1_p_value"] = u, p
pairs = [(agree(r[21]), agree(r[26])) for r in R[2020] if not blank(r[21]) and not blank(r[26])]
calc["h4_rho"], calc["h4_n"] = spearman(pairs), len(pairs)

for item, score in best_worst(R[2020], H[2020], [(41 + 2 * k, 42 + 2 * k) for k in range(10)]).items():
    calc["bw_barrier_2020::" + item] = score
for item, score in best_worst(R[2020], H[2020], [(61 + 2 * k, 62 + 2 * k) for k in range(6)]).items():
    calc["bw_aspect_2020::" + item] = score

CHANGE = {"significantly worsened": -2, "somewhat worsened": -1, "stayed about the same": 0, "somewhat improved": 1, "significantly improved": 2}
BARRIERS = ["Caring responsibilities", "Connectivity", "Organisation's software and systems", "Difficulty collaborating remotely",
            "Poor management", "IT equipment", "Feeling left out and/or isolated", "Extra costs", "Cyber security",
            "Tasks that can't be done remotely", "Workspace", "Motivation", "Management discourages remote working",
            "Living situation", "Lack of remote working skills", "Health and safety when working remotely"]
for k, name in enumerate(BARRIERS):
    vals = [norm(r[49 + k]).lower() for r in R[2021]]
    rated = [CHANGE[v] for v in vals if v != "not a barrier for me"]
    calc["barrier_net_improved_2021::" + name] = 100 * (sum(v > 0 for v in rated) - sum(v < 0 for v in rated)) / len(rated)
    calc["barrier_not_a_barrier_2021::" + name] = 100 * sum(v == "not a barrier for me" for v in vals) / len(vals)

r21 = R[2021]
calc["pct_policy_changed_2021"] = 100 * sum(r[14] == "Yes" for r in r21) / len(r21)
calc["pct_hybrid_any_2021"] = 100 * sum(r[15] == "Yes" for r in r21) / len(r21)
calc["pct_onsite_required_yes_2021"] = 100 * sum(r[18].strip() == "Yes" for r in r21) / len(r21)
calc["pct_onsite_required_unsure_2021"] = 100 * sum(r[18].strip() == "Unsure" for r in r21) / len(r21)
calc["pct_paycut_interested_2021"] = 100 * sum(r[47].strip() == "Yes" for r in r21) / len(r21)
calc["paycut_median_2021"] = statistics.median([100 * float(r[48]) for r in r21 if not blank(r[48])])

MGR = ["mgr_discretion", "mgr_retain", "mgr_recruit", "mgr_team_works_well", "mgr_easy_manage", "mgr_poor_performers",
       "mgr_prepared", "mgr_results_focus", "mgr_easy_contact"]
for k, name in enumerate(MGR):
    s = [agree(r[98 + k]) for r in r21 if not blank(r[98 + k])]
    calc[f"{name}_pct_agree_2021"] = 100 * sum(v >= 4 for v in s) / len(s)
calc["mgr_team_productivity_identical_rows"] = sum(norm(r[107]) == norm(r[108]) for r in r21 if not blank(r[108]))

# --- compare -----------------------------------------------------------------------------------

with open(KEY, newline="", encoding="utf-8") as f:
    expected = list(csv.DictReader(f))

passed = failed = 0
for row in expected:
    name, want = row["figure"], float(row["value"])
    got = calc.get(name)
    if got is None:
        print(f"FAIL  {name}: not recomputed")
        failed += 1
        continue
    ok = math.isclose(got, want, rel_tol=REL_TOL, abs_tol=1e-9)
    print(f"{'PASS' if ok else 'FAIL'}  {name[:60]:<60} notebook {want:>16,.6f}   independent {got:>16,.6f}")
    passed += ok
    failed += not ok
extra = sorted(set(calc) - {r["figure"] for r in expected})
if extra:
    print(f"\nNote: {len(extra)} recomputed figures are not in key_figures.csv: {extra[:5]}")
print(f"\n{passed} passed, {failed} failed")
sys.exit(1 if failed or not expected else 0)
