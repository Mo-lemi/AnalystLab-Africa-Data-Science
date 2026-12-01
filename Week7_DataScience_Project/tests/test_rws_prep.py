"""Unit tests for rws_prep.py. Run from the project folder: python -m pytest tests"""

import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import rws_prep as rp  # noqa: E402


# --- response coding ------------------------------------------------------------------

@pytest.mark.parametrize("label,expected", [
    ("Rarely or never", 0), ("I would not have preferred to work remotely", 0), ("I would prefer not to work remotely ", 0),
    ("Less than 10% of my time", 5), ("10%", 10), ("50% - About half of my time", 50),
    ("50% - I spent about half of my time remote working", 50), ("100% - All of my time", 100),
    ("100% - I spent all of my time remote working", 100),
])
def test_pct_code(label, expected):
    assert rp.pct_code(label) == expected


def test_pct_code_keeps_missing_and_rejects_unknown():
    assert math.isnan(rp.pct_code(np.nan))
    with pytest.raises(ValueError):
        rp.pct_code("Most of the time")
    with pytest.raises(ValueError):
        rp.pct_code("15%")


def test_pct_group_boundaries():
    assert [rp.pct_group(v) for v in (0, 5, 40, 50, 60, 100)] == \
        ["None", "Less than half", "Less than half", "About half", "More than half", "More than half"]
    assert pd.isna(rp.pct_group(np.nan))


@pytest.mark.parametrize("label,expected", [
    ("My productivity is about same when I work remotely", 0),
    ("I’m 50% more productive when working remotely (or more)", 50),
    ("I’m 20% less productive when working remotely", -20),
    ("I’m 50% less productive when working remotely (or less)", -50),
    ("I’m 50% less productive when working remotely (or worse)", -50),
    ("I'm 10% more productive when working remotely", 10),
])
def test_productivity_code(label, expected):
    assert rp.productivity_code(label) == expected


def test_productivity_group():
    assert [rp.productivity_group(v) for v in (-10, 0, 30)] == rp.PROD_GROUPS


def test_likert_codes_are_case_and_space_insensitive():
    assert rp.likert_code("Strongly agree") == 5
    assert rp.likert_code("  somewhat  disagree ") == 2
    assert rp.likert_code("Strongly Positive", rp.POSNEG) == 5
    assert rp.likert_label("Somewhat Negative", rp.POSNEG) == "Somewhat negative"
    assert rp.likert_code("Very likely", rp.LIKELY) == 5
    assert math.isnan(rp.likert_code(np.nan))
    with pytest.raises(ValueError):
        rp.likert_code("Very likely")          # a 'likely' answer is not an agreement answer


def test_barrier_change_keeps_not_a_barrier_separate():
    assert rp.barrier_change_code("Significantly improved") == 2
    assert rp.barrier_change_code("Stayed about the same") == 0
    assert rp.barrier_change_code("Somewhat worsened") == -1
    assert math.isnan(rp.barrier_change_code("Not a barrier for me"))


# --- respondent characteristics -----------------------------------------------------------

def test_harmonise_industry_drops_services_suffix_except_other():
    assert rp.harmonise_industry("Financial and Insurance Services") == "Financial and Insurance"
    assert rp.harmonise_industry("Financial and Insurance") == "Financial and Insurance"
    assert rp.harmonise_industry("Other Services") == "Other Services"


def test_harmonise_occupation_maps_both_formats_to_major_group():
    assert rp.harmonise_occupation("Sales workers - Sales Representatives and Agents") == "Sales"
    assert rp.harmonise_occupation("Sales") == "Sales"
    assert rp.harmonise_occupation("Managers - Specialist Managers") == "Managers"
    with pytest.raises(ValueError):
        rp.harmonise_occupation("Astronauts")


def test_harmonise_org_size_and_gender():
    assert rp.harmonise_org_size("I am the only employee") == rp.harmonise_org_size("I am a sole trader/owner-operator") == "Sole worker"
    assert rp.harmonise_gender("Rather not say") == rp.harmonise_gender("I would rather not say") == "Prefer not to say"


def test_age_rejects_implausible_birth_years():
    assert rp.age_at_survey(1985, 2020) == 35
    assert math.isnan(rp.age_at_survey(1900, 2020))
    assert rp.age_band(29) == "Under 30" and rp.age_band(60) == "60 and over"


# --- time allocation ----------------------------------------------------------------------

def _hours(rows, year, setting="wp"):
    cols = [f"hrs_{setting}_{a}" for a in rp.TIME_ACTIVITIES[year]]
    return pd.DataFrame(rows, columns=cols, dtype=float)


def test_clean_hours_2020_rules():
    df = _hours([[1, 8, 4, 2],        # fine
                 [1, 60, 4, 2],       # impossible value -> that value missing
                 [10, 10, 5, 5],      # total 30 > 24 -> whole row missing
                 [0, 0, 0, 0],        # all zero -> non-answer
                 [1, 8, 4, -1]], 2020)
    h, changed = rp.clean_hours(df, 2020, "wp")
    assert h.iloc[0].tolist() == [1, 8, 4, 2]
    assert math.isnan(h.iloc[1, 1]) and h.iloc[1, 0] == 1
    assert h.iloc[2].isna().all() and h.iloc[3].isna().all()
    assert math.isnan(h.iloc[4, 3])
    assert changed.tolist() == [False, True, True, True, True]


def test_clean_hours_2021_blank_is_zero_only_when_row_sums_to_24():
    df = _hours([[1, 8, np.nan, 7, 8],      # sums to 24 without the blank -> blank = 0
                 [1, 8, np.nan, 5, 8]], 2021)   # sums to 22 -> blank stays missing
    h, changed = rp.clean_hours(df, 2021, "wp")
    assert h.iloc[0, 2] == 0 and math.isnan(h.iloc[1, 2])
    assert changed.tolist() == [True, False]


# --- best-worst blocks ----------------------------------------------------------------------

def test_block_items_keeps_duplicates():
    q = "Select the most significant barrier - A ; B ; Lack of motivation ; Lack of motivation"
    assert rp.block_items(q) == ["A", "B", "Lack of motivation", "Lack of motivation"]


def test_check_block_flags_each_failure():
    items = ["A", "B", "C"]
    ok = rp.check_block(pd.Series(["A", "B"]), pd.Series(["B", "C"]), items)
    assert ok["usable"]
    same = rp.check_block(pd.Series(["A", "B"]), pd.Series(["A", "C"]), items)
    assert not same["usable"] and same["same_item_most_and_least"] == 1
    outside = rp.check_block(pd.Series(["D", "B"]), pd.Series(["A", "C"]), items)
    assert not outside["usable"] and outside["answers_not_in_header_most"] == 1
    dup = rp.check_block(pd.Series(["A"]), pd.Series(["B"]), ["A", "B", "B"])
    assert not dup["usable"] and dup["duplicated_items"] == "B"


def test_check_block_ignores_whitespace_differences():
    r = rp.check_block(pd.Series(["The number of hours  I work"]), pd.Series(["A"]), ["The number of hours I work", "A"])
    assert r["usable"]


def test_best_worst_scores():
    most = pd.Series(["A", "A", "B", "A"])
    least = pd.Series(["C", "B", "C", "C"])
    s = rp.best_worst_scores([(most, least, ["A", "B", "C"])])
    assert s.loc["A", "bw_score"] == pytest.approx(3 / 4)
    assert s.loc["B", "bw_score"] == pytest.approx(0)
    assert s.loc["C", "bw_score"] == pytest.approx(-3 / 4)
    assert s.times_shown.eq(4).all()


# --- statistics helpers ---------------------------------------------------------------------

def test_holm():
    adj = rp.holm([0.01, 0.04, 0.03, 0.5])
    assert np.allclose(adj, [0.04, 0.09, 0.09, 0.5])


def test_cramers_v_perfect_and_null_association():
    perfect = pd.DataFrame([[50, 0], [0, 50]])
    assert rp.cramers_v(perfect, correction=False) == pytest.approx(1.0)
    null = pd.DataFrame([[25, 25], [25, 25]])
    assert rp.cramers_v(null) == pytest.approx(0.0)


def test_mann_whitney_effect_size_direction():
    r = rp.mann_whitney([5, 6, 7, 8], [1, 2, 3, 4])
    assert r["prob_superiority"] == 1.0 and r["rank_biserial"] == 1.0
    assert r["U"] == stats.mannwhitneyu([5, 6, 7, 8], [1, 2, 3, 4]).statistic


def test_kruskal_epsilon_squared():
    r = rp.kruskal({"a": [1, 2, 3], "b": [4, 5, 6]})
    assert r["epsilon_squared"] == pytest.approx(r["H"] / 5)


def test_spearman_interval_contains_estimate():
    rng = np.random.default_rng(0)
    x = rng.normal(size=200)
    r = rp.spearman(x, x + rng.normal(size=200))
    assert r["ci_low"] < r["rho"] < r["ci_high"]


def test_wilson_ci():
    lo, hi = rp.wilson_ci(50, 100)
    assert lo == pytest.approx(0.4038, abs=1e-4) and hi == pytest.approx(0.5962, abs=1e-4)


def test_frequency_table_uses_two_denominators():
    s = pd.Series(["Yes", "No", "Yes", np.nan])
    f = rp.frequency_table(s, order=["Yes", "No"])
    assert f.loc["Yes", "pct_of_all"] == pytest.approx(50)
    assert f.loc["Yes", "pct_of_answered"] == pytest.approx(200 / 3)
    assert f.loc["(no answer)", "n"] == 1


# --- whole-file checks --------------------------------------------------------------------------

@pytest.mark.parametrize("year", [2020, 2021])
def test_rename_specification_matches_raw_file(year):
    raw = rp.load_raw(year)
    df, dictionary = rp.rename(raw, year)
    assert df.shape == rp.RAW_SHAPES[year]
    assert dictionary.short_name.is_unique and len(dictionary) == raw.shape[1]


def test_rename_rejects_a_reordered_file():
    raw = rp.load_raw(2020)
    cols = list(raw.columns)
    cols[12], cols[19] = cols[19], cols[12]
    with pytest.raises(ValueError):
        rp.rename(raw[cols], 2020)
