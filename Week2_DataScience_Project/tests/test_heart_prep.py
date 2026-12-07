"""Unit tests for heart_prep. Run from Week2_DataScience_Project: python -m pytest"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import heart_prep as hp  # noqa: E402


def patients(**overrides):
    """A small cleaned-column frame; override any column with a list."""
    base = {
        "age": [40, 50, 60, 70],
        "sex": ["M", "M", "F", "F"],
        "resting_bp": [140, 0, 130, 120],
        "cholesterol": [289, 0, 0, 250],
        "max_heart_rate": [172, 150, 120, 100],
        "st_depression": [0.0, 1.5, -0.5, 2.0],
    }
    base.update(overrides)
    return pd.DataFrame(base)


# ---------------------------------------------------------------- cleaning and features

def test_hidden_zeros_become_nan_and_cholesterol_is_flagged():
    raw = patients()
    out = hp.hidden_zeros_to_nan(raw)
    assert out["cholesterol_missing"].tolist() == [0, 1, 1, 0]
    assert out["cholesterol"].isna().tolist() == [False, True, True, False]
    assert out["resting_bp"].isna().tolist() == [False, True, False, False]
    assert (raw["cholesterol"] == 0).sum() == 2          # the input is not modified


def test_st_depression_zero_is_not_treated_as_missing():
    out = hp.hidden_zeros_to_nan(patients())
    assert out["st_depression"].notna().all()            # 0 is a valid ST reading


def test_engineered_features():
    out = hp.add_engineered_features(patients())
    assert out["hr_pct_of_predicted"].tolist() == [0.956, 0.882, 0.75, 0.667]   # 172 / (220 - 40) = 0.9556
    assert out["has_st_depression"].tolist() == [0, 1, 0, 1]                    # negative = ST elevation
    assert out["age_group"].astype(str).tolist() == ["<45", "45-54", "55-64", "65+"]
    assert out["age_group"].cat.ordered


@pytest.mark.parametrize("age, group", [(44, "<45"), (45, "45-54"), (54, "45-54"), (64, "55-64"), (65, "65+")])
def test_age_group_boundaries(age, group):
    out = hp.add_engineered_features(patients(age=[age] * 4))
    assert str(out["age_group"].iloc[0]) == group


# ---------------------------------------------------------------- imputation

def test_imputation_uses_training_medians_per_sex_only():
    train = hp.hidden_zeros_to_nan(pd.DataFrame({
        "sex": ["M", "M", "M", "F", "F"],
        "resting_bp": [120, 130, 0, 110, 150],
        "cholesterol": [200, 0, 240, 300, 0],
    }))
    medians = hp.fit_sex_medians(train)
    assert medians.loc["M", "resting_bp"] == 125 and medians.loc["F", "resting_bp"] == 130
    assert medians.loc["M", "cholesterol"] == 220 and medians.loc["F", "cholesterol"] == 300

    test = hp.hidden_zeros_to_nan(pd.DataFrame({
        "sex": ["M", "F"], "resting_bp": [0, 0], "cholesterol": [0, 999],
    }))
    out = hp.impute_by_sex(test, medians)
    assert out["resting_bp"].tolist() == [125, 130]
    assert out["cholesterol"].tolist() == [220, 999]      # recorded values are left alone
    assert out["resting_bp"].dtype.kind == "i"            # whole numbers, as in the raw data


def test_imputation_rounds_half_medians_to_whole_numbers():
    train = pd.DataFrame({"sex": ["M", "M"], "resting_bp": [120.0, 125.0], "cholesterol": [200.0, 201.0]})
    out = hp.impute_by_sex(pd.DataFrame({"sex": ["M"], "resting_bp": [np.nan], "cholesterol": [np.nan]}),
                           hp.fit_sex_medians(train))
    assert out.loc[0, "resting_bp"] == 122               # 122.5 rounds to even
    assert out.loc[0, "cholesterol"] == 200              # 200.5 rounds to even


# ---------------------------------------------------------------- outliers

def test_iqr_fences_and_capping_learned_from_training_set():
    train = pd.DataFrame({"x": [1.0, 2.0, 3.0, 4.0, 5.0, 100.0]})
    lower, upper = hp.fit_iqr_fences(train, ["x"])
    q1, q3 = 2.25, 4.75                                   # linear-interpolation quartiles
    assert lower["x"] == pytest.approx(q1 - 1.5 * (q3 - q1))
    assert upper["x"] == pytest.approx(q3 + 1.5 * (q3 - q1))

    test = pd.DataFrame({"x": [-50.0, 3.0, 50.0], "y": [1, 2, 3]})
    capped = hp.cap_outliers(test, lower, upper)
    assert capped["x"].tolist() == pytest.approx([lower["x"], 3.0, upper["x"]])
    assert len(capped) == 3                               # patients are kept, not deleted
    assert capped["y"].tolist() == [1, 2, 3]              # columns without fences are untouched


# ---------------------------------------------------------------- feature selection

def test_redundant_pair_drops_the_feature_with_lower_mutual_information():
    mi = pd.Series({"a": 0.20, "b": 0.05, "c": 0.10})
    rf = pd.Series({"a": 0.30, "b": 0.30, "c": 0.30})
    to_drop = hp.choose_features_to_drop([("a", "b", 0.95)], mi, rf)
    assert list(to_drop) == ["b"]
    assert "redundant with a" in to_drop["b"]


def test_weaker_pairs_are_not_dropped_and_chains_stop_at_the_first_drop():
    mi = pd.Series({"a": 0.3, "b": 0.2, "c": 0.1})
    rf = pd.Series({"a": 0.3, "b": 0.3, "c": 0.3})
    pairs = [("a", "b", 0.75), ("b", "c", 0.90), ("a", "c", 0.85)]
    to_drop = hp.choose_features_to_drop(pairs, mi, rf)
    # strongest first: (b, c) drops c; (a, c) is skipped because c is already dropped; 0.75 is below 0.8
    assert list(to_drop) == ["c"]


def test_low_relevance_needs_both_methods_to_agree():
    mi = pd.Series({"weak_both": 0.001, "weak_mi_only": 0.001, "fine": 0.2})
    rf = pd.Series({"weak_both": 0.001, "weak_mi_only": 0.05, "fine": 0.2})
    to_drop = hp.choose_features_to_drop([], mi, rf)
    assert list(to_drop) == ["weak_both"]
    assert to_drop["weak_both"].startswith("low relevance")
