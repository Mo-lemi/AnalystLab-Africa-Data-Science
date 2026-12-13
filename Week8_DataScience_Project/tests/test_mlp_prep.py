"""Unit tests for mlp_prep. Run from the project folder: python -m pytest -q"""

import datetime as dt
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import mlp_prep as mp  # noqa: E402


# --- small synthetic tables ------------------------------------------------------

def tiny_tables():
    lp = pd.DataFrame({
        "Date": pd.to_datetime(["2024-01-01"] * 3),
        "Product": ["A-600", "A-600", "B-2L"],
        "Batch": [1, 2, 3],
        "Operator": ["Ann", "Bo", "Ann "],
        "Start Time": [dt.time(8, 0), dt.time(9, 30), dt.time(23, 0)],
        "End Time": [dt.time(9, 30), dt.time(10, 30), dt.datetime(1900, 1, 1, 1, 0)],
    })
    products = pd.DataFrame({"Product": ["A-600", "B-2L"], "Flavor": ["Cola", "Cola"],
                             "Size": ["600 ml", "2 L"], "Min batch time": [60, 100]})
    factors = pd.DataFrame({"Factor": [1, 2, 3], "Description": ["Jam", "Spill", "Other"],
                            "Operator Error": ["No", "Yes", "No"]})
    ld = pd.DataFrame({"Batch": [1, 2, 3], 1: [30.0, np.nan, 10.0], 2: [np.nan, np.nan, 10.0],
                       3: [np.nan, np.nan, np.nan]})
    return lp, products, factors, ld


@pytest.fixture
def tiny():
    lp, products, factors, ld = tiny_tables()
    long = mp.tidy_downtime(ld, factors)
    return mp.build_batches(lp, products, long), long


# --- times ---------------------------------------------------------------------------

def test_clock_minutes_plain_time():
    assert mp.clock_minutes(dt.time(14, 5)) == 14 * 60 + 5


def test_clock_minutes_uses_only_clock_part_of_excel_overflow():
    # Excel stores 25:05 as 1900-01-01 01:05; only 01:05 matters
    assert mp.clock_minutes(dt.datetime(1900, 1, 1, 1, 5)) == 65
    assert mp.clock_minutes(pd.Timestamp("1900-01-01 01:05")) == 65


def test_clock_minutes_rejects_non_time_and_seconds():
    with pytest.raises(TypeError):
        mp.clock_minutes("11:50")
    with pytest.raises(ValueError):
        mp.clock_minutes(dt.time(11, 50, 30))


def test_duration_same_day():
    assert mp.duration_minutes(710, 845) == (135, False)


def test_duration_crossing_midnight():
    # 22:55 -> 01:05 is 2 h 10 min, not -21 h 50 min
    assert mp.duration_minutes(22 * 60 + 55, 65) == (130, True)


def test_duration_rejects_zero():
    with pytest.raises(ValueError):
        mp.duration_minutes(600, 600)


# --- downtime reshaping ----------------------------------------------------------------

def test_tidy_downtime_shape_and_blank_as_zero():
    _, _, factors, ld = tiny_tables()
    long = mp.tidy_downtime(ld, factors)
    assert len(long) == 3 * 3                     # one row per batch x factor
    assert long["minutes"].sum() == 50
    assert long["recorded_blank"].sum() == 6
    assert long.loc[(long.batch == 2), "minutes"].sum() == 0
    assert long["operator_error"].dtype == bool


def test_tidy_downtime_rejects_unknown_factor_column():
    _, _, factors, ld = tiny_tables()
    with pytest.raises(ValueError):
        mp.tidy_downtime(ld.rename(columns={3: 99}), factors)


def test_tidy_downtime_rejects_negative_and_fractional():
    _, _, factors, ld = tiny_tables()
    bad = ld.copy()
    bad.loc[0, 1] = -5
    with pytest.raises(ValueError):
        mp.tidy_downtime(bad, factors)
    bad.loc[0, 1] = 2.5
    with pytest.raises(ValueError):
        mp.tidy_downtime(bad, factors)


def test_tidy_downtime_rejects_bad_operator_error_flag():
    _, _, factors, ld = tiny_tables()
    factors.loc[0, "Operator Error"] = "Maybe"
    with pytest.raises(ValueError):
        mp.tidy_downtime(ld, factors)


# --- batch table ---------------------------------------------------------------------------

def test_build_batches_durations_and_excess(tiny):
    b, _ = tiny
    assert b["actual_min"].tolist() == [90, 60, 120]
    assert b["crosses_midnight"].tolist() == [False, False, True]
    assert b["excess_min"].tolist() == [30, 0, 20]
    assert b["relative_excess_pct"].tolist() == [50.0, 0.0, 20.0]


def test_build_batches_downtime_split(tiny):
    b, _ = tiny
    assert b["downtime_min"].tolist() == [30, 0, 20]
    assert b["operator_error_min"].tolist() == [0, 0, 10]
    assert b["non_operator_min"].tolist() == [30, 0, 10]
    assert (b["unexplained_min"] == 0).all()


def test_build_batches_strips_operator_whitespace(tiny):
    b, _ = tiny
    assert set(b["operator"]) == {"Ann", "Bo"}


def test_build_batches_sequence_flags(tiny):
    b, _ = tiny
    assert b["product_changeover"].tolist() == [False, False, True]
    assert b["operator_handover"].tolist() == [False, True, True]
    assert b["continues_previous"].tolist() == [False, True, False]


def test_build_batches_unknown_product_raises():
    lp, products, factors, ld = tiny_tables()
    lp.loc[0, "Product"] = "Z-1L"
    with pytest.raises(ValueError):
        mp.build_batches(lp, products, mp.tidy_downtime(ld, factors))


def test_build_batches_missing_downtime_record_raises():
    lp, products, factors, ld = tiny_tables()
    long = mp.tidy_downtime(ld[ld.Batch != 2], factors)
    with pytest.raises(ValueError):
        mp.build_batches(lp, products, long)


def test_build_batches_duplicate_product_key_raises():
    lp, products, factors, ld = tiny_tables()
    with pytest.raises(Exception):
        mp.build_batches(lp, pd.concat([products, products.iloc[[0]]]), mp.tidy_downtime(ld, factors))


def test_size_to_ml():
    assert mp.size_to_ml("600 ml") == 600
    assert mp.size_to_ml("2 L") == 2000
    with pytest.raises(ValueError):
        mp.size_to_ml("large")


# --- summaries --------------------------------------------------------------------------------

def test_efficiency_is_ratio_of_totals_not_mean_of_ratios(tiny):
    b, _ = tiny
    # (60 + 60 + 100) / (90 + 60 + 120) = 220 / 270
    assert mp.efficiency(b) == pytest.approx(100 * 220 / 270)
    assert mp.efficiency(b) != pytest.approx(b["batch_efficiency_pct"].mean())


def test_group_summary(tiny):
    b, _ = tiny
    s = mp.group_summary(b, "operator")
    assert s.loc["Ann", "batches"] == 2
    assert s.loc["Ann", "efficiency_pct"] == pytest.approx(100 * 160 / 210)
    assert s.loc["Bo", "batches_without_downtime"] == 1
    assert s.loc["Ann", "operator_error_share_pct"] == pytest.approx(100 * 10 / 50)


def test_factor_summary(tiny):
    _, long = tiny
    f = mp.factor_summary(long).set_index("factor")
    assert f.loc[1, "total_min"] == 40 and f.loc[1, "occurrences"] == 2
    assert f["share_of_downtime_pct"].sum() == pytest.approx(100)
    assert f.loc[3, "occurrences"] == 0 and np.isnan(f.loc[3, "mean_min_per_occurrence"])
    assert f["cumulative_share_pct"].iloc[-1] == pytest.approx(100)


def test_expected_excess_by_mix():
    b = pd.DataFrame({"operator": ["A", "A", "B", "B"], "product": ["x", "y", "x", "y"],
                      "excess_min": [10, 30, 20, 40]})
    e = mp.expected_excess_by_mix(b)
    # product means: x 15, y 35 -> each operator expected 50
    assert e.loc["A", "expected_excess_total_min"] == pytest.approx(50)
    assert e.loc["A", "difference_total_min"] == pytest.approx(-10)
    assert e.loc["B", "difference_total_min"] == pytest.approx(10)
    assert e["difference_total_min"].sum() == pytest.approx(0)


# --- statistics -----------------------------------------------------------------------------------

def test_kruskal_matches_scipy_and_effect_size():
    v = pd.Series([1, 2, 3, 10, 11, 12, 20, 21, 22], dtype=float)
    g = pd.Series(list("aaabbbccc"))
    r = mp.kruskal(v, g)
    assert r["statistic"] == pytest.approx(stats.kruskal([1, 2, 3], [10, 11, 12], [20, 21, 22]).statistic)
    assert r["effect_size"] == pytest.approx((r["statistic"] - 2) / 6)


def test_mann_whitney_rank_biserial_sign():
    r = mp.mann_whitney([10, 11, 12], [1, 2, 3])
    assert r["effect_size"] == pytest.approx(1.0)
    assert mp.mann_whitney([1, 2, 3], [10, 11, 12])["effect_size"] == pytest.approx(-1.0)


def test_chi2_stat_matches_scipy_and_drops_empty():
    t = np.array([[10, 5, 0], [3, 12, 0]])
    expected = stats.chi2_contingency(t[:, :2], correction=False).statistic
    assert mp.chi2_stat(t) == pytest.approx(expected)


def test_cramers_v_bounds():
    assert mp.cramers_v(np.array([[10, 0], [0, 10]])) == pytest.approx(1.0)
    assert mp.cramers_v(np.array([[5, 5], [5, 5]])) == pytest.approx(0.0)


def test_permutation_test_detects_clear_difference_and_never_zero():
    values = np.array([1, 2, 3, 4, 5, 50, 51, 52, 53, 54], float)
    labels = np.array(list("aaaaabbbbb"))
    r = mp.permutation_test(lambda l: mp.kruskal_h(values, l), labels, n_perm=999)
    assert 0 < r["p_value"] < 0.02


def test_permutation_test_null_is_not_significant():
    rng = np.random.default_rng(1)
    values = rng.normal(size=40)
    labels = np.array(list("ab") * 20)
    assert mp.permutation_test(lambda l: mp.kruskal_h(values, l), labels, n_perm=499)["p_value"] > 0.05


def test_permutation_test_stratified_keeps_strata_composition():
    labels = np.array(list("aabb"))
    strata = np.array([0, 0, 1, 1])
    seen = []

    def stat(lab):
        seen.append(tuple(lab))
        return 0.0
    mp.permutation_test(stat, labels, n_perm=50, strata=strata)
    # within each stratum the labels are fixed (aa / bb), so every shuffle equals the original
    assert set(seen) == {tuple("aabb")}


def test_occurrence_table():
    long = pd.DataFrame({"batch": [1, 1, 2, 2], "factor": [5, 6, 5, 6], "minutes": [10, 0, 3, 7]})
    t = mp.occurrence_table(long, pd.Series({1: "A", 2: "B"}), [5, 6])
    assert t.tolist() == [[1, 0], [1, 1]]


def test_bootstrap_ci_contains_point_estimate():
    b = pd.DataFrame({"operator": ["A"] * 6, "min_batch_min": [60] * 6, "actual_min": [60, 80, 100, 70, 90, 120]})
    ci = mp.bootstrap_efficiency_ci(b, "operator", n_boot=2000)
    assert ci.loc["A", "ci_low"] <= ci.loc["A", "efficiency_pct"] <= ci.loc["A", "ci_high"]


def test_simulated_power_increases_with_shift():
    rng = np.random.default_rng(0)
    values = rng.normal(30, 10, 40)
    p = mp.simulated_power(values, [10, 10, 10, 8], [0, 40], n_sim=300)
    assert p.loc[0, "power"] < 0.15
    assert p.loc[1, "power"] > 0.8


def test_holm():
    adj = mp.holm([0.01, 0.04, 0.03])
    assert adj.tolist() == pytest.approx([0.03, 0.06, 0.06])
