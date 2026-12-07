"""Independent reconciliation of the Week 2 preprocessing pipeline.

Rebuilds the notebook's preprocessing from the raw Data/heart.csv using only Python's standard
library (no pandas, NumPy or scikit-learn), then compares the result with the files the notebook
saved. A mistake in the notebook's pandas or scikit-learn code (leakage from the test set, a wrong
median, a fence on the wrong column) therefore cannot repeat itself here.

The train/test split itself is random (scikit-learn, seed 42), so it is read from the split column
of Data/heart_cleaned.csv rather than recreated. Everything that is *learned* from the training set
(imputation medians, IQR fences, scaling parameters) is recomputed from scratch.

Checks:
  1. the inspection figures quoted in the README (hidden zeros, disease rates by group),
  2. the split: sizes and class balance,
  3. Data/heart_cleaned.csv: imputation by training median per sex, engineered features, IQR capping,
  4. Data/heart_ml_ready*.csv: RobustScaler output, the 14 selected features, train/test consistency.

Prints PASS/FAIL per check and exits with status 1 if anything fails.

Usage (from the Week2_DataScience_Project folder, after running the notebook):
    python validation/independent_check.py
"""
import csv
import math
import statistics
import sys
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
DATA = PROJECT_DIR / "Data"
TOLERANCE = 1e-9

CONTINUOUS = ["age", "resting_bp", "cholesterol", "max_heart_rate", "st_depression", "hr_pct_of_predicted"]
SELECTED = ["age", "sex", "resting_bp", "cholesterol", "fasting_blood_sugar", "max_heart_rate",
            "exercise_angina", "st_depression", "cholesterol_missing", "has_st_depression",
            "chest_pain_type_ASY", "chest_pain_type_NAP", "st_slope_Down", "st_slope_Flat"]
SCALED = ["age", "resting_bp", "cholesterol", "max_heart_rate", "st_depression"]  # continuous and kept

results = []


def check(name, ok, detail=""):
    results.append(bool(ok))
    print(f"{'PASS' if ok else 'FAIL'}  {name}{':  ' + detail if detail else ''}")


def read(name):
    with open(DATA / name, encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def quantile(values, q):
    """Linear-interpolation quantile, the default in pandas and NumPy."""
    s = sorted(values)
    pos = (len(s) - 1) * q
    lo = math.floor(pos)
    hi = min(lo + 1, len(s) - 1)
    return s[lo] + (s[hi] - s[lo]) * (pos - lo)


def rate(rows, cond):
    group = [r for r in rows if cond(r)]
    return sum(r["HeartDisease"] for r in group) / len(group)


def close(a, b, tol=TOLERANCE):
    return abs(a - b) <= tol * max(1.0, abs(b))


def main():
    raw = read("heart.csv")
    for r in raw:
        for col in ["Age", "RestingBP", "Cholesterol", "FastingBS", "MaxHR", "HeartDisease"]:
            r[col] = int(r[col])
        r["Oldpeak"] = float(r["Oldpeak"])

    # ---- 1. Inspection figures quoted in the README ------------------------------------
    print("Inspection (README key findings)")
    zero_chol = sum(r["Cholesterol"] == 0 for r in raw)
    check("918 patients", len(raw) == 918, f"{len(raw)}")
    check("172 cholesterol values recorded as 0 (19%)",
          zero_chol == 172 and round(zero_chol / len(raw) * 100) == 19, f"{zero_chol} ({zero_chol / len(raw):.1%})")
    pairs = [
        ("disease rate, cholesterol = 0: 88%", lambda r: r["Cholesterol"] == 0, 88),
        ("disease rate, cholesterol recorded: 48%", lambda r: r["Cholesterol"] > 0, 48),
        ("disease rate, flat ST slope: 83%", lambda r: r["ST_Slope"] == "Flat", 83),
        ("disease rate, upward ST slope: 20%", lambda r: r["ST_Slope"] == "Up", 20),
        ("disease rate, asymptomatic chest pain: 79%", lambda r: r["ChestPainType"] == "ASY", 79),
        ("disease rate, exercise angina: 85%", lambda r: r["ExerciseAngina"] == "Y", 85),
        ("disease rate, no exercise angina: 35%", lambda r: r["ExerciseAngina"] == "N", 35),
    ]
    for name, cond, pct in pairs:
        got = rate(raw, cond)
        check(name, round(got * 100) == pct, f"{got:.1%}")

    # ---- 2. Split ------------------------------------------------------------------------
    print("\nTrain/test split")
    cleaned = {int(r["patient_id"]): r for r in read("heart_cleaned.csv")}
    split = {pid: r["split"] for pid, r in cleaned.items()}
    train_ids = sorted(p for p, s in split.items() if s == "train")
    test_ids = sorted(p for p, s in split.items() if s == "test")
    check("every raw patient kept, none duplicated", sorted(cleaned) == list(range(len(raw))))
    check("stratified 80/20 split: 734 / 184", (len(train_ids), len(test_ids)) == (734, 184),
          f"{len(train_ids)} / {len(test_ids)}")
    pos_train = statistics.mean(raw[p]["HeartDisease"] for p in train_ids)
    pos_test = statistics.mean(raw[p]["HeartDisease"] for p in test_ids)
    check("class balance preserved (within 2 points)", abs(pos_train - pos_test) < 0.02,
          f"train {pos_train:.1%}, test {pos_test:.1%}")

    # ---- 3. Rebuild heart_cleaned.csv ----------------------------------------------------
    print("\nCleaning, imputation, feature engineering and capping (Data/heart_cleaned.csv)")
    rows = {}
    for pid, r in enumerate(raw):
        rows[pid] = {
            "age": r["Age"], "sex": r["Sex"],
            "resting_bp": r["RestingBP"] or None,        # 0 is impossible: treat as missing
            "cholesterol": r["Cholesterol"] or None,
            "max_heart_rate": r["MaxHR"], "st_depression": r["Oldpeak"],
            "cholesterol_missing": int(r["Cholesterol"] == 0),
            "hr_pct_of_predicted": round(r["MaxHR"] / (220 - r["Age"]) * 1000) / 1000,
            "has_st_depression": int(r["Oldpeak"] > 0),
            "heart_disease": r["HeartDisease"],
        }

    # Imputation: median per sex, learned from the training rows only, rounded to a whole number.
    medians = {}
    for sex in ("M", "F"):
        for col in ("resting_bp", "cholesterol"):
            vals = [rows[p][col] for p in train_ids if rows[p]["sex"] == sex and rows[p][col] is not None]
            medians[(sex, col)] = statistics.median(vals)
    for r in rows.values():
        for col in ("resting_bp", "cholesterol"):
            if r[col] is None:
                r[col] = medians[(r["sex"], col)]
            r[col] = round(r[col])
    print(f"      training medians: " + ", ".join(f"{s} {c} {m:g}" for (s, c), m in medians.items()))

    # IQR fences from the (imputed) training rows; both sets are clipped to them.
    fences = {}
    for col in CONTINUOUS:
        vals = [rows[p][col] for p in train_ids]
        q1, q3 = quantile(vals, 0.25), quantile(vals, 0.75)
        fences[col] = (q1 - 1.5 * (q3 - q1), q3 + 1.5 * (q3 - q1))
    for r in rows.values():
        for col in CONTINUOUS:
            lo, hi = fences[col]
            r[col] = min(max(r[col], lo), hi)

    for col in CONTINUOUS + ["cholesterol_missing", "has_st_depression", "heart_disease"]:
        bad = [p for p in rows if not close(float(cleaned[p][col]), rows[p][col])]
        check(f"{col} matches the independent rebuild", not bad, f"{len(bad)} mismatches" if bad else "918 rows")
    missing_left = sum(cleaned[p][c] == "" for p in cleaned for c in cleaned[p])
    check("no missing values left", missing_left == 0, f"{missing_left} empty cells")

    # ---- 4. Scaling and the ML-ready files -----------------------------------------------
    print("\nScaling and feature selection (Data/heart_ml_ready*.csv)")
    train = {int(r["patient_id"]): r for r in read("heart_ml_ready_train.csv")}
    test = {int(r["patient_id"]): r for r in read("heart_ml_ready_test.csv")}
    combined = {int(r["patient_id"]): r for r in read("heart_ml_ready.csv")}
    header = list(next(iter(train.values())).keys())
    check("14 selected features plus the target, in the expected order",
          header == ["patient_id"] + SELECTED + ["heart_disease"], f"{len(header) - 2} features")
    check("train and test files hold the right patients",
          sorted(train) == train_ids and sorted(test) == test_ids)
    check("combined file = train + test, with the split column",
          all(combined[p]["split"] == split[p] for p in combined) and len(combined) == 918)

    # RobustScaler: (x - training median) / training IQR, learned on the capped training rows.
    for col in SCALED:
        vals = [rows[p][col] for p in train_ids]
        med, iqr = quantile(vals, 0.5), quantile(vals, 0.75) - quantile(vals, 0.25)
        bad = [p for p, f in ((p, train.get(p) or test.get(p)) for p in rows)
               if not close(float(f[col]), (rows[p][col] - med) / iqr)]
        check(f"{col} scaled with training median {med:g} and IQR {iqr:g}", not bad,
              f"{len(bad)} mismatches" if bad else "918 rows")
    files_agree = all(combined[p][c] == (train.get(p) or test.get(p))[c] for p in combined for c in SELECTED)
    check("combined file agrees with the train and test files", files_agree)

    print(f"\n{sum(results)} passed, {len(results) - sum(results)} failed")
    sys.exit(0 if all(results) else 1)


if __name__ == "__main__":
    main()
