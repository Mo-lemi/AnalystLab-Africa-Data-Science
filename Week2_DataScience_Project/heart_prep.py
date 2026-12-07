"""Preprocessing functions for the Week 2 heart-disease pipeline.

The notebook (Week2_Feature_Engineering.ipynb) imports these so the same code can be unit-tested
(tests/test_heart_prep.py). Every step that learns from data is split into a `fit_*` function,
called on the training set only, and a function that applies what was learned to any set. That
split is what keeps test-set information out of the preprocessing (no data leakage).
"""
import numpy as np
import pandas as pd

HIDDEN_ZERO_COLUMNS = ["resting_bp", "cholesterol"]   # a value of 0 is physiologically impossible
AGE_GROUP_BINS = [0, 44, 54, 64, 120]
AGE_GROUP_LABELS = ["<45", "45-54", "55-64", "65+"]


def hidden_zeros_to_nan(df: pd.DataFrame) -> pd.DataFrame:
    """Flag missing cholesterol first (it predicts the target), then turn impossible zeros into NaN."""
    df = df.copy()
    df["cholesterol_missing"] = (df["cholesterol"] == 0).astype(int)
    df[HIDDEN_ZERO_COLUMNS] = df[HIDDEN_ZERO_COLUMNS].replace(0, np.nan)
    return df


def add_engineered_features(df: pd.DataFrame) -> pd.DataFrame:
    """Add hr_pct_of_predicted, has_st_depression and an ordered age_group."""
    df = df.copy()
    df["hr_pct_of_predicted"] = (df["max_heart_rate"] / (220 - df["age"])).round(3)
    df["has_st_depression"] = (df["st_depression"] > 0).astype(int)
    df["age_group"] = pd.cut(df["age"], bins=AGE_GROUP_BINS, labels=AGE_GROUP_LABELS, ordered=True)
    return df


def fit_sex_medians(train: pd.DataFrame, cols=HIDDEN_ZERO_COLUMNS) -> pd.DataFrame:
    """Median of each column for each sex, learned from the training set only."""
    return train.groupby("sex", observed=True)[cols].median()


def impute_by_sex(frame: pd.DataFrame, medians: pd.DataFrame) -> pd.DataFrame:
    """Fill each missing value with the training median for the patient's sex, as a whole number."""
    frame = frame.copy()
    sex = frame["sex"].astype(str)
    for col in medians.columns:
        frame[col] = frame[col].fillna(sex.map(medians[col].to_dict()))
        frame[col] = frame[col].round().astype(int)  # whole numbers again, as in the raw data
    return frame


def fit_iqr_fences(train: pd.DataFrame, cols) -> tuple:
    """Lower and upper IQR fences (Q1 - 1.5 IQR, Q3 + 1.5 IQR), learned from the training set only."""
    q1, q3 = train[cols].quantile(0.25), train[cols].quantile(0.75)
    iqr = q3 - q1
    return q1 - 1.5 * iqr, q3 + 1.5 * iqr


def cap_outliers(frame: pd.DataFrame, lower: pd.Series, upper: pd.Series) -> pd.DataFrame:
    """Clip each fenced column to its fences (winsorise): extreme patients are kept, not deleted."""
    frame = frame.copy()
    for col in lower.index:
        frame[col] = frame[col].clip(lower=lower[col], upper=upper[col])
    return frame


def choose_features_to_drop(pairs, mi: pd.Series, rf_importance: pd.Series,
                            redundancy_threshold: float = 0.8, mi_min: float = 0.01,
                            rf_min: float = 0.02) -> dict:
    """Apply the two pre-stated drop rules and return {feature: reason}.

    Rule 1: for each pair with |r| above the threshold (strongest first), drop the feature with the
            lower mutual information, unless one of the pair is already being dropped.
    Rule 2: drop features that both methods rate as uninformative (MI and RF importance both low).
    """
    to_drop = {}
    for a, b, r in sorted(pairs, key=lambda p: -abs(p[2])):
        if abs(r) > redundancy_threshold and a not in to_drop and b not in to_drop:
            weaker, stronger = (a, b) if mi[a] < mi[b] else (b, a)
            to_drop[weaker] = f"redundant with {stronger} (r = {r:.2f}), lower mutual information"
    for col in mi.index:
        if col not in to_drop and mi[col] < mi_min and rf_importance[col] < rf_min:
            to_drop[col] = f"low relevance (MI = {mi[col]:.4f}, RF = {rf_importance[col]:.4f})"
    return to_drop
