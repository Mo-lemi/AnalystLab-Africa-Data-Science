"""Independent recalculation of the Week 8 key figures using only the Python
standard library (zipfile, xml, csv, math, statistics).

It does not use pandas, openpyxl, NumPy, SciPy or the project's mlp_prep
module. It opens the .xlsx file as the zip archive it is, reads the sheet XML
directly, and re-implements from their definitions: Excel time fractions to
minutes, the midnight rule, excess time, efficiency (ratio of totals), the
downtime split by the operator-error flag, the product-mix-expected excess,
the tie-corrected Kruskal-Wallis H, the Mann-Whitney U, the Pearson
chi-square statistic and Cramer's V. It recomputes every figure in
Outputs/key_figures.csv (written by the notebook), prints PASS or FAIL for
each and exits with status 1 if any disagree.

Figures that come from random simulation or permutation (Holm-adjusted
permutation p-values, the power simulation) cannot be recomputed exactly by a
different random generator, so they are listed as SKIP.

Run from the project folder after the notebook:
    python validation/independent_check.py
"""

import csv
import math
import re
import statistics
import sys
import zipfile
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
XLSX = HERE / "Data" / "Manufacturing_Line_Productivity.xlsx"
KEY = HERE / "Outputs" / "key_figures.csv"
REL_TOL = 1e-6
SKIP_PATTERNS = [r"_p_holm$", r"^power_"]

NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
      "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
      "pr": "http://schemas.openxmlformats.org/package/2006/relationships"}


# --- reading the workbook without any Excel library ------------------------------------

def col_index(ref):
    """'C12' -> 2 (zero-based column)."""
    letters = re.match(r"[A-Z]+", ref).group(0)
    n = 0
    for ch in letters:
        n = n * 26 + ord(ch) - 64
    return n - 1


def read_sheets(path):
    with zipfile.ZipFile(path) as z:
        shared = []
        if "xl/sharedStrings.xml" in z.namelist():
            for si in ET.fromstring(z.read("xl/sharedStrings.xml")).findall("m:si", NS):
                shared.append("".join(t.text or "" for t in si.iter(f"{{{NS['m']}}}t")))
        wb = ET.fromstring(z.read("xl/workbook.xml"))
        rels = ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
        target = {r.get("Id"): r.get("Target") for r in rels.findall("pr:Relationship", NS)}
        sheets = {}
        for s in wb.find("m:sheets", NS).findall("m:sheet", NS):
            t = target[s.get(f"{{{NS['r']}}}id")]
            t = t.lstrip("/") if t.startswith("/") else "xl/" + t
            rows = []
            for row in ET.fromstring(z.read(t)).iter(f"{{{NS['m']}}}row"):
                cells = {}
                for c in row.findall("m:c", NS):
                    v = c.find("m:v", NS)
                    if c.get("t") == "inlineStr":
                        val = "".join(x.text or "" for x in c.iter(f"{{{NS['m']}}}t"))
                    elif v is None:
                        continue
                    elif c.get("t") == "s":
                        val = shared[int(v.text)]
                    elif c.get("t") in ("str", "b"):
                        val = v.text
                    else:
                        val = float(v.text)
                    cells[col_index(c.get("r"))] = val
                if cells:
                    rows.append([cells.get(i) for i in range(max(cells) + 1)])
            sheets[s.get("name")] = rows
    return sheets


def minutes_of_day(excel_value):
    """Excel stores a time as a fraction of a day; a value of 1.0451 is 'one day + 01:05'."""
    frac = excel_value - math.floor(excel_value)
    return round(frac * 1440) % 1440


# --- statistics, re-implemented -------------------------------------------------------------

def ranks(values):
    """Average ranks (1-based) with ties sharing the mean rank."""
    order = sorted(range(len(values)), key=lambda i: values[i])
    r = [0.0] * len(values)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and values[order[j + 1]] == values[order[i]]:
            j += 1
        for k in range(i, j + 1):
            r[order[k]] = (i + j) / 2 + 1
        i = j + 1
    return r


def kruskal_h(values, labels):
    n = len(values)
    r = ranks(values)
    sums, counts = defaultdict(float), Counter(labels)
    for rv, lab in zip(r, labels):
        sums[lab] += rv
    h = 12 / (n * (n + 1)) * sum(sums[g] ** 2 / counts[g] for g in counts) - 3 * (n + 1)
    ties = Counter(values).values()
    correction = 1 - sum(t ** 3 - t for t in ties) / (n ** 3 - n)
    return h / correction


def mann_whitney_u(a, b):
    r = ranks(list(a) + list(b))
    return sum(r[:len(a)]) - len(a) * (len(a) + 1) / 2


def chi2(table):
    rows = [row for row in table if sum(row) > 0]
    cols = [j for j in range(len(rows[0])) if sum(row[j] for row in rows) > 0]
    t = [[row[j] for j in cols] for row in rows]
    total = sum(map(sum, t))
    rs = [sum(row) for row in t]
    cs = [sum(row[j] for row in t) for j in range(len(cols))]
    stat = sum((t[i][j] - rs[i] * cs[j] / total) ** 2 / (rs[i] * cs[j] / total)
               for i in range(len(t)) for j in range(len(cols)))
    return stat, total, min(len(t), len(cols)) - 1


# --- rebuild the analysis tables ----------------------------------------------------------------

S = read_sheets(XLSX)
lp_rows = S["Line productivity"][1:]
prod_rows = S["Products"][1:]
fac_rows = S["Downtime factors"][1:]
ld_rows = S["Line downtime"]
factor_ids = [int(x) for x in ld_rows[1][1:]]
ld_rows = ld_rows[2:]

products = {r[0].strip(): {"flavour": r[1], "size": r[2], "min": float(r[3])} for r in prod_rows}
factors = {int(r[0]): {"name": r[1], "oe": r[2].strip() == "Yes"} for r in fac_rows}
downtime = {}
for r in ld_rows:
    vals = (r + [None] * (len(factor_ids) + 1))[1:len(factor_ids) + 1]
    downtime[int(r[0])] = {f: (v or 0.0) for f, v in zip(factor_ids, vals)}

B = []
for r in lp_rows:
    batch = int(r[2])
    start, end = minutes_of_day(r[4]), minutes_of_day(r[5])
    actual = end - start + (1440 if end < start else 0)
    p = products[r[1].strip()]
    dt = downtime[batch]
    B.append({"batch": batch, "product": r[1].strip(), "operator": r[3].strip(), "actual": actual,
              "crosses": end < start, "min": p["min"], "size": p["size"], "excess": actual - p["min"],
              "downtime": sum(dt.values()), "oe": sum(m for f, m in dt.items() if factors[f]["oe"])})
B.sort(key=lambda b: b["batch"])
OPS = sorted({b["operator"] for b in B})
PRODS = sorted({b["product"] for b in B})

calc = {}
tot_a, tot_s = sum(b["actual"] for b in B), sum(b["min"] for b in B)
calc["n_batches"] = len(B)
calc["total_actual_min"] = tot_a
calc["total_standard_min"] = tot_s
calc["total_excess_min"] = sum(b["excess"] for b in B)
calc["efficiency_overall_pct"] = 100 * tot_s / tot_a
calc["total_downtime_min"] = sum(b["downtime"] for b in B)
calc["operator_error_min_total"] = sum(b["oe"] for b in B)
calc["operator_error_share_pct"] = 100 * calc["operator_error_min_total"] / calc["total_downtime_min"]
calc["n_events"] = sum(1 for d in downtime.values() for m in d.values() if m > 0)
calc["batches_crossing_midnight"] = sum(b["crosses"] for b in B)
calc["reconciliation_abs_difference_total"] = sum(abs(b["excess"] - b["downtime"]) for b in B)
calc["batches_reconciled_exactly"] = sum(b["excess"] == b["downtime"] for b in B)
for name, field in [("actual", "actual"), ("excess", "excess"), ("downtime", "downtime")]:
    v = [b[field] for b in B]
    calc[f"{name}_mean"], calc[f"{name}_median"] = statistics.mean(v), statistics.median(v)
    calc[f"{name}_std"], calc[f"{name}_min"], calc[f"{name}_max"] = statistics.stdev(v), min(v), max(v)
ev = [m for d in downtime.values() for m in d.values() if m > 0]
calc["downtime_per_event_mean"] = statistics.mean(ev)

for f, info in factors.items():
    calc[f"factor_minutes::{info['name']}"] = sum(downtime[b][f] for b in downtime)
    calc[f"factor_occurrences::{info['name']}"] = sum(downtime[b][f] > 0 for b in downtime)

for o in OPS:
    g = [b for b in B if b["operator"] == o]
    calc[f"operator_batches::{o}"] = len(g)
    calc[f"operator_efficiency_pct::{o}"] = 100 * sum(b["min"] for b in g) / sum(b["actual"] for b in g)
    calc[f"operator_excess_mean::{o}"] = statistics.mean(b["excess"] for b in g)
    calc[f"operator_error_min::{o}"] = sum(b["oe"] for b in g)

prod_mean = {p: statistics.mean(b["excess"] for b in B if b["product"] == p) for p in PRODS}
for o in OPS:
    g = [b for b in B if b["operator"] == o]
    calc[f"operator_mix_adjusted_diff_per_batch::{o}"] = sum(b["excess"] - prod_mean[b["product"]] for b in g) / len(g)

for p in PRODS:
    g = [b for b in B if b["product"] == p]
    calc[f"product_efficiency_pct::{p}"] = 100 * sum(b["min"] for b in g) / sum(b["actual"] for b in g)
    calc[f"product_downtime_min::{p}"] = sum(b["downtime"] for b in g)

mix = [[sum(1 for b in B if b["operator"] == o and b["product"] == p) for p in PRODS] for o in OPS]
s_, n_, k_ = chi2(mix)
calc["operator_product_cramers_v"] = math.sqrt(s_ / (n_ * k_))

calc["h1_H"] = kruskal_h([b["excess"] for b in B], [b["operator"] for b in B])
calc["h3_H"] = kruskal_h([b["oe"] for b in B], [b["operator"] for b in B])
b5 = [b for b in B if b["product"] != "OR-600"]
calc["h5_H"] = kruskal_h([100 * b["excess"] / b["min"] for b in b5], [b["product"] for b in b5])

oe_factors = [f for f in factor_ids if factors[f]["oe"]]
calc["h4_chi2"] = chi2([[sum(downtime[b["batch"]][f] > 0 for b in B if b["operator"] == o) for f in oe_factors]
                        for o in OPS])[0]
recorded = [f for f in factor_ids if any(downtime[b][f] > 0 for b in downtime)]
calc["h6_chi2"] = chi2([[sum(downtime[b["batch"]][f] > 0 for b in b5 if b["product"] == p) for f in recorded]
                        for p in PRODS if p != "OR-600"])[0]

two_l = [b["excess"] for b in B if b["size"].replace(" ", "").upper() == "2L"]
six = [b["excess"] for b in B if b["size"].replace(" ", "").upper() != "2L"]
calc["size_mwu_U_excess"] = mann_whitney_u(two_l, six)

# --- compare ------------------------------------------------------------------------------------

with open(KEY, newline="", encoding="utf-8") as f:
    expected = list(csv.DictReader(f))

passed = failed = skipped = 0
for row in expected:
    name, want = row["figure"], float(row["value"])
    if any(re.search(p, name) for p in SKIP_PATTERNS):
        print(f"SKIP  {name[:60]:<60} (simulation / permutation based)")
        skipped += 1
        continue
    got = calc.get(name)
    if got is None:
        print(f"FAIL  {name}: not recomputed")
        failed += 1
        continue
    ok = math.isclose(got, want, rel_tol=REL_TOL, abs_tol=1e-9)
    print(f"{'PASS' if ok else 'FAIL'}  {name[:60]:<60} notebook {want:>14,.6f}   independent {got:>14,.6f}")
    passed += ok
    failed += not ok
extra = sorted(set(calc) - {r["figure"] for r in expected})
if extra:
    print(f"\nNote: {len(extra)} recomputed figures are not in key_figures.csv: {extra[:5]}")
print(f"\n{passed} passed, {failed} failed, {skipped} skipped")
sys.exit(1 if failed or not expected else 0)
