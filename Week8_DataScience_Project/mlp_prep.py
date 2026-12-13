"""Data preparation and statistics helpers for the Week 8 manufacturing analysis.

Everything the notebook needs to turn the four workbook sheets into analysis
tables lives here, so that each rule is written once, has a docstring that
explains it, and is covered by a unit test (tests/test_mlp_prep.py).

Tables produced
---------------
* ``batches``       one row per production batch (38 rows): times, durations,
                    minimum batch time, excess time, downtime totals, flags.
* ``downtime_long`` one row per batch x downtime factor (38 x 12 = 456 rows),
                    the "long" version of the wide Line downtime sheet.
* ``events``        the rows of ``downtime_long`` with minutes > 0, i.e. the
                    downtime occurrences that were actually recorded.

Key definitions (from the assignment brief)
-------------------------------------------
* Actual duration  = End Time - Start Time in minutes, adding 24 h when the
                     batch runs past midnight.
* Excess time      = actual duration - minimum batch time of the product.
* Efficiency (%)   = total minimum time / total actual time x 100. This is a
                     ratio of totals (each batch weighted by its length), not
                     the mean of per-batch ratios.
"""

from __future__ import annotations

import datetime as dt
import hashlib
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

PROJECT_DIR = Path(__file__).resolve().parent
DATA_DIR = PROJECT_DIR / "Data"
WORKBOOK = DATA_DIR / "Manufacturing_Line_Productivity.xlsx"
DICTIONARY = DATA_DIR / "data_dictionary_mlp.csv"

# SHA-256 of the raw files as supplied: the notebook stops if either changes.
RAW_SHA256 = {
    "Manufacturing_Line_Productivity.xlsx": "4d20d8946686fa41bf24035f0fc06cb30cb4f8590bdd8fbd20a11d13b180ab76",
    "data_dictionary_mlp.csv": "dc4b5d229dc934ba087890633018d14e3d697adfb037513759d65f2a40815c0b",
}

SHEETS = ["Line productivity", "Products", "Downtime factors", "Line downtime"]
MINUTES_PER_DAY = 24 * 60

# Fixed display order (alphabetical) so an operator keeps the same colour everywhere.
OPERATORS = ["Charlie", "Dee", "Dennis", "Mac"]
PRODUCTS = ["CO-600", "CO-2L", "DC-600", "LE-600", "OR-600", "RB-600"]


# --- loading -----------------------------------------------------------------

def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def load_workbook(path: Path = WORKBOOK) -> dict[str, pd.DataFrame]:
    """Read the four sheets exactly as stored (no cleaning).

    The Line downtime sheet has a two-row header: row 1 says "Downtime factor"
    above the factor columns, row 2 holds the factor IDs. We read row 2 as the
    header and convert the factor IDs to int (Excel stores most of them as 2.0, 3.0 ...).
    """
    lp = pd.read_excel(path, sheet_name="Line productivity")
    products = pd.read_excel(path, sheet_name="Products")
    factors = pd.read_excel(path, sheet_name="Downtime factors")
    ld = pd.read_excel(path, sheet_name="Line downtime", header=1)
    ld.columns = ["Batch"] + [int(float(c)) for c in ld.columns[1:]]
    return {"Line productivity": lp, "Products": products, "Downtime factors": factors, "Line downtime": ld}


# --- times and durations ------------------------------------------------------

def clock_minutes(value) -> int:
    """Minutes after midnight for an Excel time cell.

    Excel stores a time as a fraction of a day. A time typed past 24:00 (or a
    formula result over one day) has a whole-day part, which pandas reads as a
    ``datetime`` on 1900-01-01 instead of a plain ``time``. Only the clock part
    is used here; whether the batch ran past midnight is decided by
    ``duration_minutes``, not by that date.
    """
    if isinstance(value, (dt.datetime, pd.Timestamp)):
        value = value.time()
    if not isinstance(value, dt.time):
        raise TypeError(f"expected a time, got {value!r}")
    if value.second or value.microsecond:
        raise ValueError(f"times are expected in whole minutes, got {value}")
    return value.hour * 60 + value.minute


def duration_minutes(start_min: int, end_min: int) -> tuple[int, bool]:
    """Elapsed minutes from start to end and whether midnight was crossed.

    If the end clock time is earlier than the start, the batch finished on the
    next day, so 24 h is added. This assumes no batch runs for 24 h or more,
    which holds here (the longest is under 4 h). A zero duration is rejected
    because it cannot be told apart from a full day.
    """
    crosses = end_min < start_min
    dur = end_min - start_min + (MINUTES_PER_DAY if crosses else 0)
    if dur <= 0:
        raise ValueError(f"zero or negative duration: start {start_min}, end {end_min}")
    return dur, crosses


# --- tidy tables -------------------------------------------------------------

def tidy_downtime(ld: pd.DataFrame, factors: pd.DataFrame) -> pd.DataFrame:
    """Wide Line downtime sheet -> one row per batch and factor.

    Blank cells become 0 minutes. This is an assumption, documented in the
    notebook and tested against the data: if blanks meant "unknown", recorded
    downtime would fall short of the excess time, and it never does.
    """
    factor_ids = set(factors["Factor"].astype(int))
    cols = [c for c in ld.columns if c != "Batch"]
    if set(cols) != factor_ids:
        raise ValueError(f"factor columns {sorted(cols)} do not match factor IDs {sorted(factor_ids)}")
    long = ld.melt(id_vars="Batch", var_name="factor", value_name="minutes")
    long["recorded_blank"] = long["minutes"].isna()
    long["minutes"] = long["minutes"].fillna(0)
    if (long["minutes"] < 0).any():
        raise ValueError("negative downtime minutes")
    if not np.allclose(long["minutes"], long["minutes"].round()):
        raise ValueError("downtime minutes are expected to be whole numbers")
    long["minutes"] = long["minutes"].astype(int)
    long["factor"] = long["factor"].astype(int)
    f = factors.rename(columns={"Factor": "factor", "Description": "factor_name", "Operator Error": "operator_error"})
    f["operator_error"] = f["operator_error"].str.strip().map({"Yes": True, "No": False})
    if f["operator_error"].isna().any():
        raise ValueError("Operator Error must be Yes or No")
    long = long.merge(f, on="factor", how="left", validate="many_to_one")
    long = long.rename(columns={"Batch": "batch"})
    return long.sort_values(["batch", "factor"]).reset_index(drop=True)


def build_batches(lp: pd.DataFrame, products: pd.DataFrame, downtime_long: pd.DataFrame) -> pd.DataFrame:
    """One row per batch with every analysis variable.

    Joins: Line productivity -> Products on Product (many-to-one) and ->
    downtime totals on Batch (one-to-one). ``validate=`` makes pandas raise if
    a key is duplicated, and ``indicator`` checks that every batch matched.
    """
    b = lp.rename(columns={"Date": "date", "Product": "product", "Batch": "batch", "Operator": "operator"}).copy()
    b["operator"] = b["operator"].str.strip()
    b["product"] = b["product"].str.strip()
    b["start_min"] = b["Start Time"].map(clock_minutes)
    b["end_min"] = b["End Time"].map(clock_minutes)
    b["end_cell_has_day"] = b["End Time"].map(lambda v: isinstance(v, (dt.datetime, pd.Timestamp)))
    dur = [duration_minutes(s, e) for s, e in zip(b["start_min"], b["end_min"])]
    b["actual_min"] = [d for d, _ in dur]
    b["crosses_midnight"] = [c for _, c in dur]
    b["start_time"] = b["start_min"].map(lambda m: f"{m // 60:02d}:{m % 60:02d}")
    b["end_time"] = b["end_min"].map(lambda m: f"{m // 60:02d}:{m % 60:02d}")

    p = products.rename(columns={"Product": "product", "Flavor": "flavour", "Size": "size",
                                 "Min batch time": "min_batch_min"}).copy()
    p["product"] = p["product"].str.strip()
    p["size_ml"] = p["size"].map(size_to_ml)
    b = b.merge(p, on="product", how="left", validate="many_to_one", indicator=True)
    if (b["_merge"] != "both").any():
        raise ValueError(f"batches with unknown product: {b.loc[b._merge != 'both', 'batch'].tolist()}")
    b = b.drop(columns="_merge")

    dl = downtime_long
    tot = dl.groupby("batch").agg(
        downtime_min=("minutes", "sum"),
        n_events=("minutes", lambda s: int((s > 0).sum())),
    )
    tot["operator_error_min"] = dl[dl.operator_error].groupby("batch")["minutes"].sum()
    tot["non_operator_min"] = dl[~dl.operator_error].groupby("batch")["minutes"].sum()
    tot = tot.fillna(0).astype(int).reset_index()
    b = b.merge(tot, on="batch", how="left", validate="one_to_one", indicator=True)
    if (b["_merge"] != "both").any():
        raise ValueError(f"batches without a downtime record: {b.loc[b._merge != 'both', 'batch'].tolist()}")
    b = b.drop(columns="_merge")

    b["excess_min"] = b["actual_min"] - b["min_batch_min"]
    # Excess as a share of the product's minimum time, so 600 ml (60 min) and
    # 2 L (98 min) batches can be compared on one scale.
    b["relative_excess_pct"] = 100 * b["excess_min"] / b["min_batch_min"]
    b["batch_efficiency_pct"] = 100 * b["min_batch_min"] / b["actual_min"]
    # Positive = time over the minimum that no recorded downtime explains;
    # negative = more downtime recorded than the batch actually lost.
    b["unexplained_min"] = b["excess_min"] - b["downtime_min"]
    b["any_downtime"] = b["downtime_min"] > 0

    # Production order. Batch IDs are sequential and each batch starts when
    # the previous one ended, so the ID order is the line's running order.
    b = b.sort_values("batch").reset_index(drop=True)
    b["seq"] = np.arange(1, len(b) + 1)
    prev_product = b["product"].shift()
    prev_operator = b["operator"].shift()
    # First batch of a new product run (the first batch in the file counts:
    # whatever ran before it is not in the data, so it is flagged separately).
    b["product_changeover"] = (b["product"] != prev_product) & prev_product.notna()
    b["operator_handover"] = (b["operator"] != prev_operator) & prev_operator.notna()
    b["continues_previous"] = b["start_min"] == b["end_min"].shift()
    b["start_hour"] = b["start_min"] // 60
    order = ["date", "seq", "batch", "product", "flavour", "size", "size_ml", "operator",
             "start_time", "end_time", "start_min", "end_min", "crosses_midnight", "end_cell_has_day",
             "actual_min", "min_batch_min", "excess_min", "relative_excess_pct", "batch_efficiency_pct",
             "downtime_min", "operator_error_min", "non_operator_min", "n_events", "unexplained_min",
             "any_downtime", "product_changeover", "operator_handover", "continues_previous", "start_hour"]
    return b[order]


def size_to_ml(size: str) -> int:
    """'600 ml' -> 600, '2 L' -> 2000."""
    s = str(size).strip().lower().replace(" ", "")
    if s.endswith("ml"):
        return int(float(s[:-2]))
    if s.endswith("l"):
        return int(round(float(s[:-1]) * 1000))
    raise ValueError(f"unrecognised size {size!r}")


# --- summaries ---------------------------------------------------------------

def efficiency(df: pd.DataFrame) -> float:
    """Production efficiency (%) = total minimum time / total actual time x 100."""
    return 100 * df["min_batch_min"].sum() / df["actual_min"].sum()


def group_summary(batches: pd.DataFrame, by: str) -> pd.DataFrame:
    """Operator or product scorecard. Efficiency is a ratio of totals per group."""
    g = batches.groupby(by)
    out = pd.DataFrame({
        "batches": g.size(),
        "actual_total_min": g["actual_min"].sum(),
        "standard_total_min": g["min_batch_min"].sum(),
        "actual_mean_min": g["actual_min"].mean(),
        "actual_median_min": g["actual_min"].median(),
        "excess_total_min": g["excess_min"].sum(),
        "excess_mean_min": g["excess_min"].mean(),
        "excess_median_min": g["excess_min"].median(),
        "relative_excess_mean_pct": g["relative_excess_pct"].mean(),
        "efficiency_pct": g.apply(efficiency, include_groups=False),
        "downtime_total_min": g["downtime_min"].sum(),
        "downtime_mean_min": g["downtime_min"].mean(),
        "operator_error_total_min": g["operator_error_min"].sum(),
        "operator_error_mean_min": g["operator_error_min"].mean(),
        "batches_without_downtime": g["any_downtime"].apply(lambda s: int((~s).sum())),
    })
    out["operator_error_share_pct"] = 100 * out["operator_error_total_min"] / out["downtime_total_min"]
    return out


def factor_summary(events_or_long: pd.DataFrame) -> pd.DataFrame:
    """Minutes, occurrences and shares per downtime factor (all 12 factors kept)."""
    d = events_or_long
    g = d.groupby(["factor", "factor_name", "operator_error"])
    out = g["minutes"].agg(total_min="sum", occurrences=lambda s: int((s > 0).sum())).reset_index()
    out["mean_min_per_occurrence"] = out["total_min"] / out["occurrences"].replace(0, np.nan)
    out["share_of_downtime_pct"] = 100 * out["total_min"] / out["total_min"].sum()
    out = out.sort_values(["total_min", "occurrences"], ascending=False).reset_index(drop=True)
    out["cumulative_share_pct"] = out["share_of_downtime_pct"].cumsum()
    out["rank_by_minutes"] = np.arange(1, len(out) + 1)
    out["rank_by_frequency"] = out["occurrences"].rank(ascending=False, method="min").astype(int)
    return out


def expected_excess_by_mix(batches: pd.DataFrame, group: str = "operator", within: str = "product") -> pd.DataFrame:
    """Observed vs product-mix-expected excess time per operator.

    Each batch's expected excess is the mean excess of *its product* across all
    operators. Summing those over an operator's batches gives what that operator
    would have lost with an average performance on the same product mix
    (indirect standardisation). Observed minus expected is the part of the gap
    not explained by which products the operator happened to run.
    """
    b = batches.copy()
    b["expected_excess_min"] = b.groupby(within)["excess_min"].transform("mean")
    g = b.groupby(group)
    out = pd.DataFrame({
        "batches": g.size(),
        "observed_excess_total_min": g["excess_min"].sum(),
        "expected_excess_total_min": g["expected_excess_min"].sum(),
    })
    out["difference_total_min"] = out["observed_excess_total_min"] - out["expected_excess_total_min"]
    out["difference_per_batch_min"] = out["difference_total_min"] / out["batches"]
    out["observed_to_expected_ratio"] = out["observed_excess_total_min"] / out["expected_excess_total_min"]
    return out


# --- statistics --------------------------------------------------------------

def kruskal(values: pd.Series, groups: pd.Series) -> dict:
    """Kruskal-Wallis H with epsilon-squared effect size.

    epsilon^2 = (H - k + 1) / (n - k), floored at 0: roughly the share of the
    rank variance explained by the groups (0.01 small, 0.08 medium, 0.26 large).
    """
    samples = [values[groups == g].to_numpy() for g in pd.unique(groups)]
    h, p = stats.kruskal(*samples)
    n, k = len(values), len(samples)
    eps2 = max(0.0, (h - k + 1) / (n - k))
    return {"statistic": float(h), "p_value": float(p), "n": n, "groups": k, "effect_size": eps2}


def mann_whitney(a, b) -> dict:
    """Two-sided Mann-Whitney U with rank-biserial r = 1 - 2U/(n1 n2).

    r > 0 means values in ``a`` tend to be larger. Exact p-values are used when
    there are no ties and the groups are small; otherwise the normal approximation.
    """
    a, b = np.asarray(a, float), np.asarray(b, float)
    res = stats.mannwhitneyu(a, b, alternative="two-sided")
    u = float(res.statistic)
    r = 2 * u / (len(a) * len(b)) - 1
    return {"statistic": u, "p_value": float(res.pvalue), "n": len(a) + len(b), "effect_size": r}


def chi2_stat(table: np.ndarray) -> float:
    """Pearson chi-square statistic of a contingency table (rows/columns that are all 0 are dropped)."""
    t = np.asarray(table, float)
    t = t[t.sum(axis=1) > 0][:, t.sum(axis=0) > 0]
    expected = t.sum(axis=1, keepdims=True) * t.sum(axis=0, keepdims=True) / t.sum()
    return float(((t - expected) ** 2 / expected).sum())


def cramers_v(table: np.ndarray) -> float:
    t = np.asarray(table, float)
    t = t[t.sum(axis=1) > 0][:, t.sum(axis=0) > 0]
    k = min(t.shape) - 1
    return float(np.sqrt(chi2_stat(t) / (t.sum() * k))) if k > 0 else float("nan")


def permutation_test(stat_fn, labels: np.ndarray, n_perm: int = 9999, seed: int = 8,
                     strata: np.ndarray | None = None) -> dict:
    """Permutation p-value for ``stat_fn(labels)`` (larger = stronger effect).

    The group labels are shuffled ``n_perm`` times; the p-value is the share of
    shuffles that give a statistic at least as large as the observed one, with
    the +1 correction so it can never be exactly 0. With ``strata`` the labels
    are only shuffled *within* each stratum (for example within product), which
    keeps the product mix of every shuffled dataset identical to the real one.
    No distributional assumption is needed, which is why it suits 38 batches.
    """
    rng = np.random.default_rng(seed)
    labels = np.asarray(labels)
    observed = stat_fn(labels)
    if strata is None:
        blocks = [np.arange(len(labels))]
    else:
        strata = np.asarray(strata)
        blocks = [np.flatnonzero(strata == s) for s in pd.unique(strata)]
    count = 0
    perm = labels.copy()
    for _ in range(n_perm):
        for idx in blocks:
            perm[idx] = rng.permutation(labels[idx])
        if stat_fn(perm) >= observed - 1e-12:
            count += 1
    return {"statistic": float(observed), "p_value": (count + 1) / (n_perm + 1), "n_perm": n_perm}


def kruskal_h(values: np.ndarray, labels: np.ndarray) -> float:
    """H statistic only (tie-corrected), for use inside permutation tests."""
    groups = [values[labels == g] for g in np.unique(labels)]
    return float(stats.kruskal(*groups).statistic)


def occurrence_table(downtime_long: pd.DataFrame, batch_labels: pd.Series, factors: list[int]) -> np.ndarray:
    """Counts of downtime occurrences: rows = label (operator/product), columns = factor."""
    present = (downtime_long.pivot(index="batch", columns="factor", values="minutes")[factors] > 0).astype(int)
    labels = batch_labels.reindex(present.index)
    return present.groupby(labels.to_numpy()).sum().to_numpy()


def bootstrap_efficiency_ci(batches: pd.DataFrame, by: str, n_boot: int = 10000, seed: int = 8,
                            level: float = 0.95) -> pd.DataFrame:
    """Percentile bootstrap CI of efficiency per group, resampling that group's batches.

    With 6-11 batches per operator the intervals are wide; that width is the
    honest message about how much 38 batches can tell us.
    """
    rng = np.random.default_rng(seed)
    rows = []
    for name, g in batches.groupby(by):
        std, act = g["min_batch_min"].to_numpy(float), g["actual_min"].to_numpy(float)
        idx = rng.integers(0, len(g), size=(n_boot, len(g)))
        eff = 100 * std[idx].sum(axis=1) / act[idx].sum(axis=1)
        lo, hi = np.quantile(eff, [(1 - level) / 2, 1 - (1 - level) / 2])
        rows.append({by: name, "batches": len(g), "efficiency_pct": 100 * std.sum() / act.sum(),
                     "ci_low": lo, "ci_high": hi})
    return pd.DataFrame(rows).set_index(by)


def simulated_power(values: np.ndarray, group_sizes: list[int], shifts: list[float], n_sim: int = 2000,
                    alpha: float = 0.05, seed: int = 8) -> pd.DataFrame:
    """Power of Kruskal-Wallis to detect one group being ``shift`` minutes worse.

    Each simulated dataset draws batches (with replacement) from the observed
    excess times, splits them into groups of the real sizes, adds ``shift`` to
    the smallest group and runs the test. The share of simulations with
    p < alpha is the power. It answers: "if one operator really were X minutes
    slower per batch, how often would 38 batches show it?"
    """
    rng = np.random.default_rng(seed)
    values = np.asarray(values, float)
    sizes = list(group_sizes)
    target = int(np.argmin(sizes))
    rows = []
    for shift in shifts:
        hits = 0
        for _ in range(n_sim):
            groups = [rng.choice(values, size=s, replace=True) for s in sizes]
            groups[target] = groups[target] + shift
            if stats.kruskal(*groups).pvalue < alpha:
                hits += 1
        rows.append({"shift_min_per_batch": shift, "power": hits / n_sim})
    return pd.DataFrame(rows)


def holm(p_values) -> np.ndarray:
    """Holm step-down adjusted p-values (controls the family-wise error rate)."""
    p = np.asarray(p_values, float)
    order = np.argsort(p)
    m = len(p)
    adj = np.empty(m)
    running = 0.0
    for rank, i in enumerate(order):
        running = max(running, (m - rank) * p[i])
        adj[i] = min(1.0, running)
    return adj
