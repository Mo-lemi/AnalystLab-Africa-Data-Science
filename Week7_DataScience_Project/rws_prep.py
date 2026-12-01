"""Loading, renaming, coding and statistics helpers for the Week 7 Remote
Working Survey analysis (2020 and 2021 survey samples).

Every rule used by the notebook lives here so that it can be unit-tested
(tests/test_rws_prep.py) and so that the notebook, the report and the
independent check all use one definition of each variable.

Design rules
------------
* The raw files are never modified (their SHA-256 hashes are checked).
* Columns are renamed through an explicit specification that checks a
  keyword of the question text at each position, so a reordered or
  different file fails loudly instead of being silently mis-labelled.
* Missing answers stay missing. Skip-logic gaps are never coded as "No",
  "0%" or "disagree".
* The two files are separate survey samples. ``Response ID`` identifies a
  response within one file only and is never used to link the years.
"""

from __future__ import annotations

import hashlib
import math
import re
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

PROJECT_DIR = Path(__file__).resolve().parent
DATA_DIR = PROJECT_DIR / "Data"
RAW_PATHS = {2020: DATA_DIR / "2020_rws.csv", 2021: DATA_DIR / "2021_rws.csv"}
RAW_SHA256 = {
    2020: "97e628063d6efd21d29e97c96b553cce7173bc9c70de52ff26d5f312cbc27147",
    2021: "4f88f32e21dcd107656c3bff7333df795f4f831eaf21a80b20771376cb31b032",
}
RAW_SHAPES = {2020: (1507, 73), 2021: (1512, 109)}


# --- column specification ---------------------------------------------------
# (position, short name, a phrase that must appear in the question text)

def _bw(prefix, start, n, kind="barrier"):
    out = []
    for k in range(n):
        out.append((start + 2 * k, f"{prefix}_most_{k + 1:02d}", "most significant" if kind == "barrier" else
                    ("best aspect" if kind == "aspect" else "biggest barriers")))
        out.append((start + 2 * k + 1, f"{prefix}_least_{k + 1:02d}", "least significant" if kind == "barrier" else
                    ("worst aspect" if kind == "aspect" else "smallest barriers")))
    return out


SPEC_2020 = [
    (0, "response_id", "Response ID"),
    (1, "birth_year", "year were you born"),
    (2, "gender", "gender"),
    (3, "industry", "industry"),
    (4, "industry_detail", "(Detailed)"),
    (5, "occupation", "occupation"),
    (6, "occupation_detail", "(Detailed)"),
    (7, "org_size", "How many people"),
    (8, "manager", "manage people"),
    (9, "household", "household"),
    (10, "tenure", "How long"),
    (11, "region", "Metro"),
    (12, "rw_freq_prev_year", "remote working last year"),
    (13, "sup_prev_encouraged", "encouraged people"),
    (14, "sup_prev_prepared", "well prepared"),
    (15, "sup_prev_common", "common for people"),
    (16, "sup_prev_permission", "easy to get permission"),
    (17, "sup_prev_collaborate", "easily collaborate"),
    (18, "recommend_prev", "recommend remote working"),
    (19, "rw_pref_prev_year", "preferred to work remotely last year"),
    (20, "rw_freq_recent", "in the last 3 months"),
    (21, "sup_encouraged", "encouraged people"),
    (22, "sup_prepared", "well prepared"),
    (23, "sup_common", "common for people"),
    (24, "sup_permission", "easy to get permission"),
    (25, "sup_collaborate", "easily collaborate"),
    (26, "recommend", "recommend remote working"),
    (27, "rw_pref_recent", "preferred to work remotely in the last 3 months"),
    (28, "rw_pref_future", "COVID-19 is cured"),
    (29, "exp_encourage", "encourage more remote working"),
    (30, "exp_support", "make changes to support"),
    (31, "exp_choice", "more choice"),
    (32, "productivity", "how productive are you"),
    (33, "hrs_wp_commute", "attend your employer's workplace"),
    (34, "hrs_wp_work", "attend your employer's workplace"),
    (35, "hrs_wp_personal", "attend your employer's workplace"),
    (36, "hrs_wp_caring", "attend your employer's workplace"),
    (37, "hrs_rm_commute", "do remote work"),
    (38, "hrs_rm_work", "do remote work"),
    (39, "hrs_rm_personal", "do remote work"),
    (40, "hrs_rm_caring", "do remote work"),
] + _bw("bar", 41, 10) + _bw("asp", 61, 6, kind="aspect")

BARRIER_CHANGE_ITEMS = [
    "Caring responsibilities", "Connectivity", "Organisation's software and systems", "Difficulty collaborating remotely",
    "Poor management", "IT equipment", "Feeling left out and/or isolated", "Extra costs", "Cyber security",
    "Tasks that can't be done remotely", "Workspace", "Motivation", "Management discourages remote working",
    "Living situation", "Lack of remote working skills", "Health and safety when working remotely",
]

SPEC_2021 = [
    (0, "response_id", "Response ID"),
    (1, "birth_year", "year were you born"),
    (2, "gender", "gender"),
    (3, "tenure", "How long"),
    (4, "industry", "industry"),
    (5, "occupation_detail", "occupation"),
    (6, "org_size", "How many people"),
    (7, "household", "household"),
    (8, "region", "Metro"),
    (9, "rw_freq_q4_2020", "October-December 2020"),
    (10, "rw_pref_q4_2020", "October-December 2020"),
    (11, "rw_freq_recent", "spent working remotely this year"),
    (12, "rw_pref_recent", "so far this year"),
    (13, "rw_pref_future", "COVID-19 is cured"),
    (14, "policy_changed", "changed or updated their policy"),
    (15, "hybrid_any", "part of your day remotely"),
    (16, "hybrid_freq", "How often do you work this way"),
    (17, "hybrid_pref", "How often would you like"),
    (18, "policy_onsite_required", "must be at the employer"),
    (19, "policy_onsite_share", "policy require you to be"),
    (20, "pol_suits", "policy suits me"),
    (21, "pol_choose_amount", "choose how much"),
    (22, "pol_choose_days", "choose which days"),
    (23, "pol_manager_discretion", "direct manager has discretion"),
    (24, "policy_feeling", "How do you feel about your employer"),
    (25, "sup_encouraged", "encouraged people"),
    (26, "sup_prepared", "well prepared"),
    (27, "sup_common", "common for people"),
    (28, "sup_permission", "easy to get permission"),
    (29, "sup_collaborate", "easily collaborate"),
    (30, "promotion_risk", "chances of promotion"),
    (31, "more_breaks", "more regular breaks"),
    (32, "employer_benefit", "positive or a negative for your employer"),
    (33, "most_supportive", "most supportive"),
    (34, "exp_encourage", "encourage more remote working"),
    (35, "exp_support", "make changes to support"),
    (36, "exp_choice", "more choice"),
    (37, "hrs_wp_commute", "attend your employer's workplace"),
    (38, "hrs_wp_work", "attend your employer's workplace"),
    (39, "hrs_wp_caring", "attend your employer's workplace"),
    (40, "hrs_wp_personal", "attend your employer's workplace"),
    (41, "hrs_wp_sleep", "attend your employer's workplace"),
    (42, "hrs_rm_commute", "work remotely, how many hours"),
    (43, "hrs_rm_work", "work remotely, how many hours"),
    (44, "hrs_rm_caring", "work remotely, how many hours"),
    (45, "hrs_rm_personal", "work remotely, how many hours"),
    (46, "hrs_rm_sleep", "work remotely, how many hours"),
    (47, "paycut_interest", "pay cut"),
    (48, "paycut_max", "biggest pay cut"),
] + [(49 + k, f"barchg_{k + 1:02d}", "improved or worsened") for k in range(16)] \
  + _bw("hyb", 65, 14, kind="hybrid") + [
    (93, "wb_feel_better", "I feel better"),
    (94, "wb_more_active", "more active"),
    (95, "wb_see_colleagues", "see my colleagues in person"),
    (96, "manager", "manage people"),
    (97, "mgr_staff_remote", "employees you manage ever work remotely"),
    (98, "mgr_discretion", "discretion to offer or deny"),
    (99, "mgr_retain", "retain employees"),
    (100, "mgr_recruit", "recruit employees"),
    (101, "mgr_team_works_well", "works well together"),
    (102, "mgr_easy_manage", "easy to manage employees remotely"),
    (103, "mgr_poor_performers", "poor performers"),
    (104, "mgr_prepared", "well-prepared to manage"),
    (105, "mgr_results_focus", "focused on results"),
    (106, "mgr_easy_contact", "easy to contact"),
    (107, "productivity", "how productive are you"),
    (108, "mgr_team_productivity", "employees you manage, each hour"),
]

SPECS = {2020: SPEC_2020, 2021: SPEC_2021}

# Time-allocation activity checks (the trailing text of the question)
_ACTIVITY = {"commute": "Preparing for work and commuting", "work": "Working", "personal": "Personal and family time",
             "caring": "Caring and domestic responsibilities", "sleep": "Sleep"}


def normalise_text(s: str) -> str:
    """Collapse runs of whitespace and strip; used to compare question texts."""
    return re.sub(r"\s+", " ", str(s)).strip()


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_raw(year: int) -> pd.DataFrame:
    """Read a raw survey file exactly as supplied (the files start with a BOM)."""
    return pd.read_csv(RAW_PATHS[year], encoding="utf-8-sig")


def rename(raw: pd.DataFrame, year: int) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Rename columns to short names, checking each against its question text.

    Returns the renamed frame and a dictionary (short name, position, full question).
    """
    spec = SPECS[year]
    if raw.shape[1] != RAW_SHAPES[year][1]:
        raise ValueError(f"{year}: expected {RAW_SHAPES[year][1]} columns, found {raw.shape[1]}")
    if len(spec) != raw.shape[1] or sorted(p for p, _, _ in spec) != list(range(raw.shape[1])):
        raise ValueError(f"{year}: specification does not cover every column exactly once")
    names = {}
    rows = []
    for pos, short, phrase in spec:
        q = normalise_text(raw.columns[pos])
        if phrase.lower() not in q.lower():
            raise ValueError(f"{year} column {pos} ({short}): expected '{phrase}' in '{q[:90]}'")
        if short.startswith("hrs_"):
            act = _ACTIVITY[short.rsplit("_", 1)[1]]
            if not q.endswith(act):
                raise ValueError(f"{year} column {pos} ({short}): activity should be '{act}'")
        names[raw.columns[pos]] = short
        rows.append({"short_name": short, "position": pos, "question": q})
    out = raw.rename(columns=names)
    if out.columns.duplicated().any():
        raise ValueError("duplicate short names")
    return out, pd.DataFrame(rows)


# --- response coding ----------------------------------------------------------

NONE_LABELS = {"rarely or never", "i would not have preferred to work remotely", "i would prefer not to work remotely"}
LESS_THAN_10 = "less than 10% of my time"
LESS_THAN_10_VALUE = 5.0  # midpoint of 0-10%, used only for descriptive means; tests use ranks


def pct_code(label) -> float:
    """Remote-working share of work time, in % (0, 5, 10, ..., 100).

    "Rarely or never" and "I would (not have) prefer(red) ..." are 0;
    "Less than 10% of my time" is coded 5 (an interval midpoint; it is an
    ordinal step between 0 and 10, which is how every test treats it).
    """
    if label is None or (isinstance(label, float) and math.isnan(label)):
        return np.nan
    s = normalise_text(label).lower()
    if s in NONE_LABELS:
        return 0.0
    if s == LESS_THAN_10:
        return LESS_THAN_10_VALUE
    m = re.match(r"^(\d{2,3})%", s)
    if not m or int(m.group(1)) % 10 or not 10 <= int(m.group(1)) <= 100:
        raise ValueError(f"Unrecognised remote-time category: {label!r}")
    return float(m.group(1))


PCT_GROUPS = ["None", "Less than half", "About half", "More than half"]


def pct_group(v) -> str | float:
    """Four-level grouping of a remote-time share (used for contingency tables)."""
    if pd.isna(v):
        return np.nan
    if v == 0:
        return "None"
    if v < 50:
        return "Less than half"
    if v == 50:
        return "About half"
    return "More than half"


PROD_GROUPS = ["Less productive", "About the same", "More productive"]


def productivity_code(label) -> float:
    """Self-reported hourly productivity when working remotely, in % relative
    to the employer's workplace: -50 ... 0 ... +50 (the ends are open:
    "50% ... (or more)", "(or less)" in 2020, "(or worse)" in 2021).
    """
    if label is None or (isinstance(label, float) and math.isnan(label)):
        return np.nan
    s = normalise_text(label).replace("’", "'").lower()
    if "about same" in s or "about the same" in s:
        return 0.0
    m = re.search(r"(\d{2})% (more|less) productive", s)
    if not m:
        raise ValueError(f"Unrecognised productivity category: {label!r}")
    v = float(m.group(1))
    if v not in (10, 20, 30, 40, 50):
        raise ValueError(f"Unexpected productivity step: {label!r}")
    return v if m.group(2) == "more" else -v


def productivity_group(v) -> str | float:
    if pd.isna(v):
        return np.nan
    return "More productive" if v > 0 else ("Less productive" if v < 0 else "About the same")


AGREE = ["Strongly disagree", "Somewhat disagree", "Neither agree nor disagree", "Somewhat agree", "Strongly agree"]
POSNEG = ["Strongly negative", "Somewhat negative", "Neither positive nor negative", "Somewhat positive", "Strongly positive"]
LIKELY = ["Very unlikely", "Somewhat unlikely", "Neither unlikely or likely", "Somewhat likely", "Very likely"]
CHANGE = ["Significantly worsened", "Somewhat worsened", "Stayed about the same", "Somewhat improved", "Significantly improved"]
NOT_A_BARRIER = "Not a barrier for me"


def likert_code(label, scale=AGREE) -> float:
    """1..5 position on a five-point scale (case- and whitespace-insensitive); NaN stays NaN."""
    if label is None or (isinstance(label, float) and math.isnan(label)):
        return np.nan
    s = normalise_text(label).lower()
    for i, lab in enumerate(scale, start=1):
        if s == lab.lower():
            return float(i)
    raise ValueError(f"Unrecognised scale label: {label!r}")


def likert_label(label, scale=AGREE):
    """Standardised label text (fixes case differences such as 'Strongly Positive')."""
    v = likert_code(label, scale)
    return np.nan if pd.isna(v) else scale[int(v) - 1]


def barrier_change_code(label) -> float:
    """-2..+2 (worsened .. improved). 'Not a barrier for me' -> NaN (it is not a change rating)."""
    if label is None or (isinstance(label, float) and math.isnan(label)):
        return np.nan
    if normalise_text(label).lower() == NOT_A_BARRIER.lower():
        return np.nan
    return likert_code(label, CHANGE) - 3.0


# --- respondent characteristics -------------------------------------------------

def harmonise_industry(label) -> str | float:
    """2020 labels end in ' Services' where 2021 labels do not (e.g. 'Financial
    and Insurance Services' vs 'Financial and Insurance'). 'Other Services' is
    the same in both years."""
    if pd.isna(label):
        return np.nan
    s = normalise_text(label)
    if s != "Other Services" and s.endswith(" Services"):
        s = s[: -len(" Services")]
    return s


OCCUPATION_MAJOR = ["Managers", "Professionals", "Clerical and administrative", "Sales",
                    "Technicians and trades", "Community and personal service", "Labourers",
                    "Machinery operators and drivers"]


def harmonise_occupation(label) -> str | float:
    """Major occupation group (ANZSCO-style). 2021 gives 'Major - Minor'
    ('Sales workers - Sales Representatives and Agents'); 2020 gives the major
    group directly ('Sales')."""
    if pd.isna(label):
        return np.nan
    s = normalise_text(label).split(" - ")[0]
    s = re.sub(r" workers$", "", s)
    if s not in OCCUPATION_MAJOR:
        raise ValueError(f"Unrecognised occupation group: {label!r}")
    return s


ORG_SIZES = ["Sole worker", "1 to 4", "5 to 19", "20 to 199", "More than 200"]


def harmonise_org_size(label) -> str | float:
    """'I am the only employee' (2020) and 'I am a sole trader/owner-operator'
    (2021) are worded differently; both are grouped as 'Sole worker'."""
    if pd.isna(label):
        return np.nan
    s = normalise_text(label)
    mapping = {"I am the only employee": "Sole worker", "I am a sole trader/owner-operator": "Sole worker",
               "Between 1 and 4": "1 to 4", "Between 5 and 19": "5 to 19", "Between 20 and 199": "20 to 199",
               "More than 200": "More than 200"}
    if s not in mapping:
        raise ValueError(f"Unrecognised organisation size: {label!r}")
    return mapping[s]


def harmonise_gender(label) -> str | float:
    if pd.isna(label):
        return np.nan
    s = normalise_text(label)
    if s in ("Male", "Female"):
        return s
    if s in ("Rather not say", "I would rather not say"):
        return "Prefer not to say"
    return "Other"


def harmonise_household(label) -> str | float:
    return np.nan if pd.isna(label) else normalise_text(label)


AGE_BANDS = ["Under 30", "30-39", "40-49", "50-59", "60 and over"]
MIN_BIRTH_YEAR = 1920  # anything earlier (e.g. 1900) is treated as an invalid entry


def age_at_survey(birth_year, survey_year: int) -> float:
    """Approximate age (survey year minus birth year). Implausible birth years -> NaN."""
    if pd.isna(birth_year):
        return np.nan
    b = int(birth_year)
    age = survey_year - b
    if b < MIN_BIRTH_YEAR or age < 15:
        return np.nan
    return float(age)


def age_band(age) -> str | float:
    if pd.isna(age):
        return np.nan
    if age < 30:
        return "Under 30"
    if age < 40:
        return "30-39"
    if age < 50:
        return "40-49"
    if age < 60:
        return "50-59"
    return "60 and over"


# --- time allocation -------------------------------------------------------------

TIME_ACTIVITIES = {2020: ["commute", "work", "personal", "caring"], 2021: ["commute", "work", "personal", "caring", "sleep"]}
MAX_ROW_TOTAL_2020 = 24.0


def clean_hours(df: pd.DataFrame, year: int, setting: str) -> tuple[pd.DataFrame, pd.Series]:
    """Clean one day's time-allocation grid ('wp' = workplace day, 'rm' = remote day).

    Rules (documented in the cleaning log):
      * An hour value below 0 or above 24 is impossible and is set to missing.
      * 2020 (no sum constraint, no sleep item): a row whose four activities
        add to more than 24 hours is internally impossible, and a row of all
        zeros is a non-answer; in both cases the whole row is set to missing
        for that setting.
      * 2021 (constant-sum question, 'should add to 24 hours', with sleep): a
        blank item in a row whose other items already add to 24 (within 0.1 h
        of rounding) is a zero.
    Returns the cleaned hours and a boolean Series marking rows that were changed.
    """
    cols = [f"hrs_{setting}_{a}" for a in TIME_ACTIVITIES[year]]
    h = df[cols].astype(float).copy()
    changed = pd.Series(False, index=df.index)
    bad_value = (h < 0) | (h > 24)
    changed |= bad_value.any(axis=1)
    h = h.mask(bad_value)
    if year == 2020:
        total = h.sum(axis=1, min_count=1)
        drop = (total > MAX_ROW_TOTAL_2020) | (h.fillna(0) == 0).all(axis=1) & h.notna().any(axis=1)
        changed |= drop
        h.loc[drop, :] = np.nan
    else:
        filled = h.fillna(0.0)
        blanks = h.isna() & np.isclose(filled.sum(axis=1).to_numpy(), 24.0, atol=0.1)[:, None]
        changed |= blanks.any(axis=1)
        h = h.mask(blanks, 0.0)
    return h, changed


# --- best-worst (MaxDiff) blocks -------------------------------------------------------

def block_items(question: str) -> list[str]:
    """The items listed after ' - ' in a best/worst question header (in order, duplicates kept)."""
    tail = normalise_text(question).split(" - ", 1)[1]
    return [x.strip() for x in tail.split(" ; ")]


def check_block(most: pd.Series, least: pd.Series, items: list[str]) -> dict:
    """Validity checks for one best-worst block.

    A block is usable only if (a) every answer is one of the items in its
    header, (b) the header lists no item twice, and (c) no respondent chose
    the same item as both most and least significant. Answers and header
    items are compared after whitespace normalisation (one 2020 item is
    written "The number of hours  I work", with two spaces).
    """
    answered = most.notna() & least.notna()
    m, l = most[answered].map(normalise_text), least[answered].map(normalise_text)
    items = [normalise_text(x) for x in items]
    outside_m = int((~m.isin(items)).sum())
    outside_l = int((~l.isin(items)).sum())
    dup_items = sorted({x for x in items if items.count(x) > 1})
    same = int((m == l).sum())
    return {"n_answered": int(answered.sum()), "n_items_listed": len(items), "duplicated_items": "; ".join(dup_items),
            "answers_not_in_header_most": outside_m, "answers_not_in_header_least": outside_l,
            "same_item_most_and_least": same,
            "usable": outside_m == 0 and outside_l == 0 and not dup_items and same == 0}


def best_worst_scores(blocks: list[tuple[pd.Series, pd.Series, list[str]]], normalise: bool = True) -> pd.DataFrame:
    """Count-based best-worst scores over usable blocks.

    For each item: times shown (respondents × blocks it appeared in), times
    chosen as most and least, and the standardised score
    (most − least) / shown, in [−1, 1]. Positive = more often the biggest
    barrier than the smallest. Text is whitespace-normalised first.
    """
    shown, most_c, least_c = {}, {}, {}
    for most, least, items in blocks:
        answered = most.notna() & least.notna()
        if normalise:  # skip only when the caller has already normalised (bootstrap speed)
            most, least = most.map(normalise_text, na_action="ignore"), least.map(normalise_text, na_action="ignore")
            items = [normalise_text(x) for x in items]
        n = int(answered.sum())
        for it in items:
            shown[it] = shown.get(it, 0) + n
        for it, c in most[answered].value_counts().items():
            most_c[it] = most_c.get(it, 0) + int(c)
        for it, c in least[answered].value_counts().items():
            least_c[it] = least_c.get(it, 0) + int(c)
    out = pd.DataFrame({"times_shown": pd.Series(shown)})
    out["times_most"] = pd.Series(most_c).reindex(out.index).fillna(0).astype(int)
    out["times_least"] = pd.Series(least_c).reindex(out.index).fillna(0).astype(int)
    out["bw_score"] = (out.times_most - out.times_least) / out.times_shown
    out["share_most_when_shown"] = out.times_most / out.times_shown
    out["share_least_when_shown"] = out.times_least / out.times_shown
    return out.sort_values("bw_score", ascending=False)


# --- full preparation -------------------------------------------------------------------

PCT_COLUMNS = {2020: ["rw_freq_prev_year", "rw_pref_prev_year", "rw_freq_recent", "rw_pref_recent", "rw_pref_future"],
               2021: ["rw_freq_q4_2020", "rw_pref_q4_2020", "rw_freq_recent", "rw_pref_recent", "rw_pref_future",
                      "hybrid_freq", "hybrid_pref", "policy_onsite_share"]}
AGREE_COLUMNS = {
    2020: ["sup_prev_encouraged", "sup_prev_prepared", "sup_prev_common", "sup_prev_permission", "sup_prev_collaborate",
           "recommend_prev", "sup_encouraged", "sup_prepared", "sup_common", "sup_permission", "sup_collaborate",
           "recommend", "exp_encourage", "exp_support", "exp_choice"],
    2021: ["pol_suits", "pol_choose_amount", "pol_choose_days", "pol_manager_discretion", "sup_encouraged", "sup_prepared",
           "sup_common", "sup_permission", "sup_collaborate", "promotion_risk", "more_breaks", "wb_feel_better", "wb_more_active", "wb_see_colleagues", "mgr_discretion",
           "mgr_retain", "mgr_recruit", "mgr_team_works_well", "mgr_easy_manage", "mgr_poor_performers", "mgr_prepared",
           "mgr_results_focus", "mgr_easy_contact"],
}
POSNEG_COLUMNS = {2020: [], 2021: ["policy_feeling", "employer_benefit"]}
# The post-COVID expectation items ask "How likely ...?" in both years, but the
# 2020 file records agree/disagree answers and the 2021 file likely/unlikely
# answers, so the scales are coded separately and compared only with a caveat.
LIKELY_COLUMNS = {2020: [], 2021: ["exp_encourage", "exp_support", "exp_choice"]}
# mgr_team_productivity is NOT coded: in the supplied 2021 file it is a word-for-word
# copy of each manager's own productivity answer (see notebook Section 2.6), so it
# cannot be analysed.
PROD_COLUMNS = {2020: ["productivity"], 2021: ["productivity"]}


def prepare(raw: pd.DataFrame, year: int) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Renamed, coded analysis frame for one survey year, plus its question dictionary.

    Original text answers are kept (standardised); numeric codes are added
    with suffixes: ``_pct`` (remote share, %), ``_grp`` (4-level group),
    ``_score`` (Likert 1-5), ``_pp`` (productivity, % vs workplace).
    """
    df, dictionary = rename(raw, year)
    df.insert(0, "survey_year", year)
    df["gender"] = df["gender"].map(harmonise_gender)
    df["industry"] = df["industry"].map(harmonise_industry)
    occ = df["occupation"] if year == 2020 else df["occupation_detail"]
    df["occupation_major"] = occ.map(harmonise_occupation)
    df["org_size"] = df["org_size"].map(harmonise_org_size)
    df["household"] = df["household"].map(harmonise_household)
    df["tenure"] = df["tenure"].map(normalise_text)
    df["age"] = df["birth_year"].map(lambda b: age_at_survey(b, year))
    df["age_band"] = df["age"].map(age_band)
    df["dependent_children"] = df["household"].str.contains("with dependent children", na=False)

    for c in PCT_COLUMNS[year]:
        df[f"{c}_pct"] = df[c].map(pct_code)
        df[f"{c}_grp"] = df[f"{c}_pct"].map(pct_group)
    for c in AGREE_COLUMNS[year]:
        df[c] = df[c].map(lambda x: likert_label(x, AGREE))
        df[f"{c}_score"] = df[c].map(lambda x: likert_code(x, AGREE))
    for c in POSNEG_COLUMNS[year]:
        df[c] = df[c].map(lambda x: likert_label(x, POSNEG))
        df[f"{c}_score"] = df[c].map(lambda x: likert_code(x, POSNEG))
    for c in LIKELY_COLUMNS[year]:
        df[c] = df[c].map(lambda x: likert_label(x, LIKELY))
        df[f"{c}_score"] = df[c].map(lambda x: likert_code(x, LIKELY))
    for c in PROD_COLUMNS[year]:
        df[f"{c}_pp"] = df[c].map(productivity_code)
        df[f"{c}_grp"] = df[f"{c}_pp"].map(productivity_group)
    if year == 2021:
        for k in range(1, 17):
            df[f"barchg_{k:02d}_score"] = df[f"barchg_{k:02d}"].map(barrier_change_code)
        df["paycut_max_pct"] = 100 * df["paycut_max"]
    for setting in ("wp", "rm"):
        h, changed = clean_hours(df, year, setting)
        for c in h.columns:
            df[f"{c}_clean"] = h[c]
        df[f"hrs_{setting}_changed"] = changed
    # Gap between preferred and actual remote share in the most recent reference period
    df["pref_minus_actual_recent"] = df["rw_pref_recent_pct"] - df["rw_freq_recent_pct"]
    df["future_minus_recent"] = df["rw_pref_future_pct"] - df["rw_freq_recent_pct"]
    return df, dictionary


# --- statistics helpers ------------------------------------------------------------------

def holm(pvalues) -> np.ndarray:
    """Holm-Bonferroni adjusted p-values (same order as the input)."""
    p = np.asarray(pvalues, dtype=float)
    order = np.argsort(p)
    m = len(p)
    adj = np.empty(m)
    running = 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (m - rank) * p[i]))
        adj[i] = running
    return adj


def cramers_v(table: pd.DataFrame, correction: bool = True) -> float:
    """Cramér's V for an r x c table; with the Bergsma (2013) bias correction by default."""
    obs = np.asarray(table, dtype=float)
    chi2 = stats.chi2_contingency(obs, correction=False)[0]
    n = obs.sum()
    r, k = obs.shape
    phi2 = chi2 / n
    if not correction:
        return math.sqrt(phi2 / min(r - 1, k - 1))
    phi2c = max(0.0, phi2 - (k - 1) * (r - 1) / (n - 1))
    rc = r - (r - 1) ** 2 / (n - 1)
    kc = k - (k - 1) ** 2 / (n - 1)
    return math.sqrt(phi2c / min(kc - 1, rc - 1))


def chi_square(table: pd.DataFrame) -> dict:
    """Pearson chi-square test of independence with assumption check and effect size."""
    obs = np.asarray(table, dtype=float)
    chi2, p, dof, exp = stats.chi2_contingency(obs, correction=False)
    return {"chi2": chi2, "dof": int(dof), "p_value": p, "n": int(obs.sum()), "cramers_v": cramers_v(table),
            "min_expected": float(exp.min()), "pct_cells_expected_below_5": float(100 * (exp < 5).mean())}


def mann_whitney(x, y) -> dict:
    """Two-sided Mann-Whitney U (tie-corrected, asymptotic) with effect sizes.

    ``prob_superiority`` = P(X > Y) + 0.5 P(X = Y) (the common-language
    effect size); ``rank_biserial`` = 2 * prob_superiority - 1, positive when
    x tends to be larger than y.
    """
    x = np.asarray(pd.Series(x).dropna(), dtype=float)
    y = np.asarray(pd.Series(y).dropna(), dtype=float)
    u, p = stats.mannwhitneyu(x, y, alternative="two-sided", method="asymptotic")
    ps = u / (len(x) * len(y))
    return {"n_x": len(x), "n_y": len(y), "median_x": float(np.median(x)), "median_y": float(np.median(y)),
            "mean_x": float(x.mean()), "mean_y": float(y.mean()), "U": float(u), "p_value": float(p),
            "prob_superiority": float(ps), "rank_biserial": float(2 * ps - 1)}


def kruskal(groups: dict) -> dict:
    """Kruskal-Wallis H with epsilon-squared effect size (H / (n - 1))."""
    arrays = [np.asarray(pd.Series(v).dropna(), dtype=float) for v in groups.values()]
    h, p = stats.kruskal(*arrays)
    n = sum(len(a) for a in arrays)
    return {"H": float(h), "dof": len(arrays) - 1, "p_value": float(p), "n": n, "epsilon_squared": float(h / (n - 1))}


def spearman(x, y) -> dict:
    """Spearman rho on complete pairs, with a Fisher-z 95% interval using the
    Bonett & Wright (2000) variance (1 + rho^2/2) / (n - 3)."""
    d = pd.DataFrame({"x": x, "y": y}).dropna()
    n = len(d)
    res = stats.spearmanr(d.x, d.y)
    rho = float(res.statistic)
    se = math.sqrt((1 + rho ** 2 / 2) / (n - 3))
    z = math.atanh(rho)
    return {"n": n, "rho": rho, "p_value": float(res.pvalue), "ci_low": math.tanh(z - 1.96 * se),
            "ci_high": math.tanh(z + 1.96 * se)}


def wilson_ci(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """Wilson score interval for a proportion."""
    if n == 0:
        return (np.nan, np.nan)
    phat = k / n
    denom = 1 + z ** 2 / n
    centre = (phat + z ** 2 / (2 * n)) / denom
    half = z * math.sqrt(phat * (1 - phat) / n + z ** 2 / (4 * n ** 2)) / denom
    return (centre - half, centre + half)


def describe_numeric(s: pd.Series) -> dict:
    """Descriptive statistics used throughout Section 4 (sample SD and variance, ddof=1)."""
    v = pd.Series(s).dropna().astype(float)
    return {"n": len(v), "missing": int(pd.Series(s).isna().sum()), "mean": v.mean(), "median": v.median(),
            "sd": v.std(ddof=1), "variance": v.var(ddof=1), "min": v.min(), "q1": v.quantile(0.25),
            "q3": v.quantile(0.75), "max": v.max(), "iqr": v.quantile(0.75) - v.quantile(0.25),
            "skewness": float(stats.skew(v, bias=False)) if len(v) > 2 else np.nan}


def frequency_table(s: pd.Series, order=None, dropna: bool = False) -> pd.DataFrame:
    """Counts with two percentages: of all respondents in the file and of those who answered."""
    counts = s.value_counts(dropna=dropna)
    if order is not None:
        idx = list(order) + ([np.nan] if (not dropna and s.isna().any()) else [])
        counts = counts.reindex(idx).fillna(0).astype(int)
    out = counts.rename("n").to_frame()
    out["pct_of_all"] = 100 * out["n"] / len(s)
    answered = int(s.notna().sum())
    out["pct_of_answered"] = np.where(out.index.isna(), np.nan, 100 * out["n"] / answered) if answered else np.nan
    out.index = out.index.map(lambda v: "(no answer)" if pd.isna(v) else v)
    return out
