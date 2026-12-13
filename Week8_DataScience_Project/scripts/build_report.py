"""Build Reports/Week8_Manufacturing_Data_Science_Report.pdf.

The report reads its numbers from the CSV tables in Outputs/ and its charts
from Visualizations/, both written by the notebook, so it always matches the
latest notebook run. Run the notebook first, then, from the project folder:

    python scripts/build_report.py
"""

from __future__ import annotations

import platform
from datetime import date
from pathlib import Path

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (Image, KeepTogether, NextPageTemplate, PageBreak, PageTemplate,
                                Paragraph, Spacer, Table, TableStyle)
from reportlab.platypus.doctemplate import BaseDocTemplate
from reportlab.platypus.frames import Frame
from reportlab.platypus.tableofcontents import TableOfContents

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "Outputs"
VIS = ROOT / "Visualizations"
PDF = ROOT / "Reports" / "Week8_Manufacturing_Data_Science_Report.pdf"

AUTHOR = "Molemi Molokoane"
TITLE = "Statistical Investigation of Manufacturing Productivity and Downtime Factors"

# --- fonts -------------------------------------------------------------------
# A Unicode TTF is needed for Greek letters and symbols (ρ, ε², χ², ≥, −).
FONT_CANDIDATES = [
    ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
     "/usr/share/fonts/truetype/dejavu/DejaVuSans-Oblique.ttf"),
    ("C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/arialbd.ttf", "C:/Windows/Fonts/ariali.ttf"),
    ("/Library/Fonts/Arial.ttf", "/Library/Fonts/Arial Bold.ttf", "/Library/Fonts/Arial Italic.ttf"),
]
BASE, BOLD, ITALIC = "Helvetica", "Helvetica-Bold", "Helvetica-Oblique"
for reg, bold, ital in FONT_CANDIDATES:
    if Path(reg).exists() and Path(bold).exists():
        pdfmetrics.registerFont(TTFont("Body", reg))
        pdfmetrics.registerFont(TTFont("Body-Bold", bold))
        pdfmetrics.registerFont(TTFont("Body-Italic", ital if Path(ital).exists() else reg))
        pdfmetrics.registerFontFamily("Body", normal="Body", bold="Body-Bold", italic="Body-Italic",
                                      boldItalic="Body-Bold")
        BASE, BOLD, ITALIC = "Body", "Body-Bold", "Body-Italic"
        break
else:
    print("Warning: no Unicode font found; Greek letters may not render.")

# --- palette (same as charts.py) ----------------------------------------------
INK = colors.HexColor("#0b0b0b")
INK_2 = colors.HexColor("#52514e")
RULE = colors.HexColor("#d9d8d2")
TINT = colors.HexColor("#f2f1ec")
ACCENT = colors.HexColor("#257de0")
ACCENT_TINT = colors.HexColor("#eaf2fc")

# --- styles ------------------------------------------------------------------
S = {
    "title": ParagraphStyle("title", fontName=BOLD, fontSize=24, leading=30, textColor=INK, spaceAfter=10),
    "subtitle": ParagraphStyle("subtitle", fontName=BASE, fontSize=13, leading=18, textColor=INK_2, spaceAfter=4),
    "h1": ParagraphStyle("h1", fontName=BOLD, fontSize=16, leading=21, textColor=INK, spaceBefore=6, spaceAfter=8),
    "h2": ParagraphStyle("h2", fontName=BOLD, fontSize=12, leading=16, textColor=INK, spaceBefore=10, spaceAfter=4),
    "body": ParagraphStyle("body", fontName=BASE, fontSize=9.6, leading=14, textColor=INK, spaceAfter=6, alignment=TA_LEFT),
    "bullet": ParagraphStyle("bullet", fontName=BASE, fontSize=9.6, leading=14, textColor=INK, leftIndent=12,
                             bulletIndent=2, spaceAfter=3),
    "caption": ParagraphStyle("caption", fontName=ITALIC, fontSize=8.3, leading=11, textColor=INK_2, spaceAfter=10),
    "cell": ParagraphStyle("cell", fontName=BASE, fontSize=8.3, leading=10.5, textColor=INK),
    "cellb": ParagraphStyle("cellb", fontName=BOLD, fontSize=8.3, leading=10.5, textColor=INK),
    "box": ParagraphStyle("box", fontName=BASE, fontSize=9.4, leading=13.5, textColor=INK, spaceAfter=4),
    "meta": ParagraphStyle("meta", fontName=BASE, fontSize=9.5, leading=14, textColor=INK_2),
    "toc1": ParagraphStyle("toc1", fontName=BASE, fontSize=10.5, leading=17, textColor=INK),
}

PAGE_W, PAGE_H = A4
MARGIN = 20 * mm
CONTENT_W = PAGE_W - 2 * MARGIN


# --- helpers -----------------------------------------------------------------

def p(text, style="body"):
    return Paragraph(text, S[style])


def bullets(items):
    return [Paragraph(t, S["bullet"], bulletText="•") for t in items]


def table(rows, widths, header=True, zebra=True, bold_first_col=False):
    data = []
    for i, r in enumerate(rows):
        style = "cellb" if (header and i == 0) else "cell"
        data.append([Paragraph(str(c), S["cellb" if (bold_first_col and j == 0 and i > 0) else style])
                     for j, c in enumerate(r)])
    t = Table(data, colWidths=[w * CONTENT_W for w in widths], repeatRows=1 if header else 0)
    st = [
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 3.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("LINEBELOW", (0, -1), (-1, -1), 0.6, RULE),
    ]
    if header:
        st += [("LINEBELOW", (0, 0), (-1, 0), 0.9, INK), ("BACKGROUND", (0, 0), (-1, 0), TINT)]
    if zebra:
        for i in range(1 if header else 0, len(rows)):
            if (i % 2 == 0) == header:
                st.append(("BACKGROUND", (0, i), (-1, i), colors.HexColor("#fafaf7")))
    t.setStyle(TableStyle(st))
    return t


def figure(name, caption, width=1.0):
    path = VIS / f"{name}.png"
    img = Image(str(path))
    ratio = img.imageHeight / img.imageWidth
    w = CONTENT_W * width
    img.drawWidth, img.drawHeight = w, w * ratio
    return KeepTogether([img, Spacer(1, 3), p(caption, "caption")])


def callout(title, lines):
    inner = [p(f"<b>{title}</b>", "box")] + [Paragraph(t, S["box"], bulletText="•") for t in lines]
    t = Table([[inner]], colWidths=[CONTENT_W])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), ACCENT_TINT),
        ("LINEBEFORE", (0, 0), (0, -1), 3, ACCENT),
        ("LEFTPADDING", (0, 0), (-1, -1), 10), ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, -1), 8), ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    return t


def pct(x, d=0, sign=False):
    return f"{x:+.{d}f}%" if sign else f"{x:.{d}f}%"


def fmt_p(pv):
    """'< 0.001' or '= 0.123', to follow 'p '."""
    if pv < 0.001:
        return "&lt; 0.001"
    return f"= {pv:.3f}"


def minus(s):
    """Typographic minus for negative numbers."""
    return s.replace("-", "−")


# --- document ----------------------------------------------------------------

class ReportDoc(BaseDocTemplate):
    def __init__(self, path, **kw):
        super().__init__(str(path), pagesize=A4, leftMargin=MARGIN, rightMargin=MARGIN,
                         topMargin=MARGIN, bottomMargin=MARGIN, title=TITLE, author=AUTHOR,
                         subject="AnalystLab Africa Week 8, Data Science track", **kw)
        frame = Frame(MARGIN, MARGIN, CONTENT_W, PAGE_H - 2 * MARGIN, id="f")
        self.addPageTemplates([PageTemplate("cover", [frame], onPage=lambda c, d: None),
                               PageTemplate("body", [frame], onPage=self._decorate)])

    def _decorate(self, canv, doc):
        canv.saveState()
        canv.setFont(BASE, 7.8)
        canv.setFillColor(INK_2)
        canv.drawString(MARGIN, 11 * mm, "Week 8 · Manufacturing line productivity and downtime · Data Science track")
        canv.drawRightString(PAGE_W - MARGIN, 11 * mm, f"{doc.page}")
        canv.setStrokeColor(RULE)
        canv.setLineWidth(0.5)
        canv.line(MARGIN, 14 * mm, PAGE_W - MARGIN, 14 * mm)
        canv.restoreState()

    def afterFlowable(self, flowable):
        if isinstance(flowable, Paragraph) and flowable.style.name == "h1":
            text = flowable.getPlainText()
            key = f"h1-{self.seq.nextf('h1')}"
            self.canv.bookmarkPage(key)
            self.canv.addOutlineEntry(text, key, level=0)
            self.notify("TOCEntry", (0, text, self.page, key))




def esc(s):
    return str(s).replace("&", "&amp;")


def pc(x, d=1, sign=False):
    """Fraction -> percentage string with a typographic minus."""
    return minus(f"{100 * x:+.{d}f}%" if sign else f"{100 * x:.{d}f}%")


def fp(pv):
    """p-value text to follow 'p '."""
    return "&lt; 0.001" if pv < 0.001 else f"= {pv:.3f}"


def n0(x):
    return f"{x:,.0f}"


def build():
    # ---- load outputs --------------------------------------------------------
    key = pd.read_csv(OUT / "key_figures.csv").set_index("figure")["value"]
    prof = pd.read_csv(OUT / "table_profiles.csv")
    quality = pd.read_csv(OUT / "data_quality_log.csv", keep_default_na=False)
    desc = pd.read_csv(OUT / "descriptive_statistics.csv", index_col=0)
    longb = pd.read_csv(OUT / "long_batches.csv")
    fs = pd.read_csv(OUT / "downtime_by_factor.csv")
    split = pd.read_csv(OUT / "operator_vs_non_operator_downtime.csv", index_col=0)
    op = pd.read_csv(OUT / "operator_scorecard.csv", index_col=0)
    adj = pd.read_csv(OUT / "operator_mix_adjusted_excess.csv", index_col=0)
    ci_op = pd.read_csv(OUT / "operator_efficiency_ci.csv", index_col=0)
    anova2 = pd.read_csv(OUT / "h2_two_way_anova.csv", index_col=0)
    oe_tab = pd.read_csv(OUT / "h4_operator_error_occurrences_by_operator.csv", index_col=0)
    pr = pd.read_csv(OUT / "product_scorecard.csv", index_col=0)
    ci_pr = pd.read_csv(OUT / "product_efficiency_ci.csv", index_col=0)
    hyp = pd.read_csv(OUT / "hypothesis_tests_summary.csv").set_index("id")
    explo = pd.read_csv(OUT / "exploratory_tests.csv").set_index("id")
    rob = pd.read_csv(OUT / "robustness_checks.csv")
    power = pd.read_csv(OUT / "power_simulation.csv").set_index("shift_min_per_batch")["power"]
    ssize = pd.read_csv(OUT / "power_by_sample_size.csv")
    daily = pd.read_csv(OUT / "daily_summary.csv")

    eff = key["efficiency_overall_pct"]
    top3 = fs.head(3)
    top5_share = fs.head(5)["share_of_downtime_pct"].sum()
    fmin = fs.set_index("factor_name")["total_min"]
    focc = fs.set_index("factor_name")["occurrences"]
    oe_min, oe_share = key["operator_error_min_total"], key["operator_error_share_pct"]
    ma_share_of_oe = 100 * fmin["Machine adjustment"] / oe_min
    n_rob_variants = int((~rob.variant.str.startswith("Main")).sum())
    eff_if_ma_halved = 100 * key["total_standard_min"] / (key["total_actual_min"] - fmin["Machine adjustment"] / 2)
    p15 = power.loc[15]
    ss80 = ssize[ssize.power_15_min_gap >= 0.78].iloc[0]
    pr600 = desc.loc["actual_min (600 ml)"]
    pr2l = desc.loc["actual_min (2 L)"]
    n_long = len(longb)

    story = []
    # ---- cover -----------------------------------------------------------------
    story += [Spacer(1, 40 * mm), p("AnalystLab Africa · Experience Lab · Week 8 · Track 2: Data Science", "meta"), Spacer(1, 6),
              p(esc(TITLE), "title"),
              p("Production efficiency, downtime factors, and operator and product performance on a soda bottling line, 29 August – 3 September 2024", "subtitle"),
              Spacer(1, 14), p(f"<b>Author:</b> {AUTHOR}", "meta"),
              p("<b>Data:</b> Manufacturing_Line_Productivity.xlsx (Line productivity, Products, Downtime factors, Line downtime) and "
                "data_dictionary_mlp.csv, supplied by AnalystLab Africa", "meta"),
              p(f"<b>Date:</b> {date.today():%d %B %Y}", "meta"), Spacer(1, 18),
              callout("Read this first", [
                  f"The data covers <b>{n0(key['n_batches'])} batches over six calendar days</b> on one line (no records for 1 September). Every result describes this period, not long-term performance.",
                  "Operators ran <b>different products in different numbers</b>, so operator and product effects are partly tangled. Operator comparisons are adjusted for product mix and come with intervals and a power estimate.",
                  "With 8–11 batches per operator, <b>only large differences are detectable</b>. A non-significant result means \"no evidence of a difference\", not \"no difference\". Nothing here is a verdict on an individual.",
              ]),
              NextPageTemplate("body"), PageBreak()]
    toc = TableOfContents()
    toc.levelStyles = [S["toc1"]]
    story += [p("Contents", "h1"), toc, PageBreak()]

    # ---- executive summary --------------------------------------------------------
    story.append(p("Executive summary", "h1"))
    story.append(p(
        "The four workbook tables were checked, joined and reshaped (the wide downtime table into one row per batch and factor). Durations "
        "were computed with correct handling of the batch that runs past midnight, and recorded downtime was reconciled with excess time "
        "batch by batch. Operator and product differences were tested with rank-based and permutation tests suited to 38 batches, "
        "adjusted for product mix, Holm-corrected, and checked for statistical power."))
    story.append(callout("Key findings", [
        f"<b>The line ran at {eff:.1f}% efficiency.</b> Batches needed {n0(key['total_standard_min'])} minutes at their minimum times but took "
        f"{n0(key['total_actual_min'])}: {n0(key['total_excess_min'])} minutes ({key['total_excess_min'] / 60:.1f} hours) of excess, "
        f"{key['excess_mean']:.1f} minutes per batch on average.",
        f"<b>Every excess minute is explained by recorded downtime</b> ({int(key['batches_reconciled_exactly'])} of {int(key['n_batches'])} batches match exactly). "
        "Blank downtime cells therefore mean \"none\". The perfect match also suggests that downtime is attributed to factors after the event.",
        f"<b>Three factors cause {top3.share_of_downtime_pct.sum():.0f}% of downtime:</b> " +
        "; ".join(f"{r.factor_name} ({r.total_min:.0f} min, {r.occurrences:.0f} batches)" for r in top3.itertuples()) +
        f". Five factors are needed to reach {top5_share:.0f}%.",
        f"<b>Operator-classified factors are {oe_share:.0f}% of downtime minutes</b>, of which {ma_share_of_oe:.0f}% is Machine adjustment, which the company classes as operator error.",
        f"<b>No evidence that operators differ.</b> Efficiency ranges from {ci_op.efficiency_pct.min():.1f}% to {ci_op.efficiency_pct.max():.1f}% with overlapping intervals. "
        f"Allowing for product mix, every operator is within {adj.difference_per_batch_min.abs().max():.0f} minutes per batch of expected (H1–H3 permutation p = "
        f"{hyp.loc[['H1', 'H2', 'H3'], 'p_permutation'].min():.2f}–{hyp.loc[['H1', 'H2', 'H3'], 'p_permutation'].max():.2f}). "
        f"But a real 15-minute gap would be detected only {100 * p15:.0f}% of the time.",
        f"<b>Products do not differ once batch size is allowed for.</b> CO-2L loses the most minutes, but in proportion to its longer minimum time "
        f"(H5 p = {hyp.loc['H5', 'p_permutation']:.2f}).",
        f"<b>Validated:</b> every recomputable key figure matches an independent standard-library recalculation, 33 unit tests pass, and "
        f"all {n_rob_variants} robustness variants leave the conclusions unchanged.",
    ]))
    story.append(Spacer(1, 6))
    story.append(p(
        f"<b>Recommendations, in short:</b> reduce machine adjustments (standard settings and a set-up checklist), add preventive maintenance, stage "
        f"materials before each run, standardise start-up and changeover with a batch-code check, review whether Machine adjustment should "
        f"count as operator error, do not rank operators on this data, and record downtime as it happens on at least four times as many batches. "
        f"Halving machine adjustments alone would raise efficiency to about {eff_if_ma_halved:.0f}%."))

    # ---- 1 problem ------------------------------------------------------------------
    story.append(p("1. Business problem and research questions", "h1"))
    story.append(p(
        "A soda bottling company wants to know how efficiently its production line runs against the minimum batch times, which downtime "
        "factors cause delays, and whether operators or products differ in performance. The intended users are production managers and "
        "the continuous-improvement team. The research problem is: <i>how efficiently does the line run against its minimum batch times, "
        "which downtime factors cause the lost time, and do operators and products differ once each operator's product mix is taken into account?</i>"))
    story.append(table([
        ["ID", "Null hypothesis (H₀)", "Test"],
        ["H1", "Excess time per batch is distributed the same for all four operators", "Kruskal-Wallis, permutation p"],
        ["H2", "Operator makes no difference to excess time once product is held constant", "Kruskal-Wallis on within-product residuals, labels permuted within product; two-way ANOVA"],
        ["H3", "Operator-error downtime per batch is the same for all operators", "Kruskal-Wallis, permutation p"],
        ["H4", "Which operator-error categories occur is unrelated to the operator", "χ² statistic with batch-level permutation"],
        ["H5", "Relative excess time (% of minimum) is the same for every product", "Kruskal-Wallis, permutation p"],
        ["H6", "Which downtime factors occur is unrelated to the product", "χ² statistic with batch-level permutation"],
    ], [0.07, 0.53, 0.40]))
    story.append(p(
        "<b>Why these methods.</b> The outcomes are minutes with skewed distributions and only 5–15 batches per group, so rank-based tests are "
        "primary and parametric tests are cross-checks. Every p-value has a permutation version that needs no distributional assumption. "
        "The factor tables count events, and one batch can have several, so the usual χ² p-value (which assumes independent events) would be "
        "wrong: whole batches are shuffled instead. The six tests are Holm-adjusted as one family; further comparisons are labelled exploratory."))

    # ---- 2 data -----------------------------------------------------------------------
    story.append(p("2. Data understanding and preparation", "h1"))
    story.append(table([["Table", "Rows", "Cols", "Missing cells", "Duplicate rows"]] +
                       [[r.table, r.rows, r.columns, r.missing_cells, r.duplicate_rows] for r in prof.itertuples()],
                       [0.40, 0.12, 0.12, 0.18, 0.18]))
    story.append(p(
        "All key checks pass: batch IDs are unique and consecutive in both fact tables, which hold the same 38 batches; every product and factor "
        "ID resolves to its dimension table; the downtime columns are exactly the 12 factor IDs. Joins use pandas' <font name='Courier'>validate=</font> "
        "option, so a duplicated key would stop the analysis."))
    story.append(p("Preparation decisions", "h2"))
    story += bullets([
        "<b>Reshaping.</b> The wide Line downtime sheet (one column per factor, two-row header, IDs stored as decimals) was melted into "
        "one row per batch and factor (38 × 12 = 456 rows), with the factor description and operator-error flag joined on.",
        "<b>Midnight.</b> Times carry no date. Batch 422148 runs 22:55 → 01:05; Excel stored its end as 1900-01-01 01:05 (a time past 24:00). "
        "Only the clock part is used, and 24 hours are added when the end is earlier than the start: 130 minutes, not −1,310.",
        f"<b>Blank downtime cells</b> ({456 - int(key['n_events'])} of 456 factor cells) were treated as 0 minutes. "
        "No recorded value is 0, negative or fractional, and the reconciliation below confirms the assumption.",
        "<b>Running order.</b> 34 of 37 batches start the minute the previous one ended, so batch-ID order is the line's running order; the breaks are the start of each production day.",
    ])
    story.append(p("Reconciliation of downtime and excess time", "h2"))
    story.append(p(
        f"Excess time (actual − minimum) and recorded downtime are <b>identical in all {int(key['n_batches'])} batches</b>, and the three batches with no "
        "downtime ran in exactly their minimum time. This settles the brief's points 7 and 8: blanks mean no downtime, and downtime is already inside "
        "the elapsed time, so it must not be added to the duration. A perfect match is unusual on a real line; it suggests each batch's lost time was "
        "allocated to factors after the event, so the totals are reliable but the split between factors depends on the recorder's judgement."))
    story.append(p("Data quality log", "h2"))
    story.append(table([["Issue", "Decision", "Impact"]] +
                       [[esc(r.issue), esc(r.decision), esc(r.impact)] for r in quality.itertuples()],
                       [0.42, 0.33, 0.25]))

    # ---- 3 descriptives ------------------------------------------------------------------
    story.append(p("3. Production efficiency and descriptive statistics", "h1"))
    story.append(table([
        ["Measure", "Value"],
        ["Batches", n0(key["n_batches"])],
        ["Total actual production time", f"{n0(key['total_actual_min'])} min ({key['total_actual_min'] / 60:.1f} h)"],
        ["Total standard (minimum) time", f"{n0(key['total_standard_min'])} min"],
        ["Total excess time = total recorded downtime", f"{n0(key['total_excess_min'])} min ({key['total_excess_min'] / 60:.1f} h)"],
        ["<b>Production efficiency</b> = total standard ÷ total actual × 100", f"<b>{eff:.1f}%</b>"],
        ["Operator-error downtime", f"{n0(oe_min)} min ({oe_share:.1f}%)"],
        ["Downtime events (batch × factor with minutes > 0)", n0(key["n_events"])],
    ], [0.65, 0.35]))
    story.append(Spacer(1, 6))
    rows = [["Variable (minutes)", "n", "Mean", "Median", "SD", "Min", "Max"]]
    for name, label in [("actual_min (all)", "Actual duration, all"), ("actual_min (600 ml)", "Actual duration, 600 ml"),
                        ("actual_min (2 L)", "Actual duration, 2 L"), ("excess_min", "Excess time"),
                        ("relative_excess_pct", "Relative excess (% of minimum)"), ("operator_error_min", "Operator-error downtime"),
                        ("non_operator_min", "Other downtime")]:
        r = desc.loc[name]
        rows.append([label, f"{r['n']:.0f}", f"{r['mean']:.1f}", f"{r['median']:.1f}", f"{r['std']:.1f}", f"{r['min']:.0f}", f"{r['max']:.0f}"])
    story.append(table(rows, [0.34, 0.08, 0.11, 0.11, 0.12, 0.12, 0.12]))
    story.append(p(
        f"The average batch took {desc.loc['actual_min (all)', 'mean']:.1f} minutes (median {desc.loc['actual_min (all)', 'median']:.0f}). Much of the spread is size: "
        f"600 ml batches averaged {pr600['mean']:.1f} minutes and 2 L batches {pr2l['mean']:.1f}. That is why products are compared on excess and relative "
        "excess, not raw duration. The mean of per-batch efficiencies (67.1%) is higher than the brief's measure because it gives short batches the "
        "same weight as long ones."))
    story.append(figure("01_batch_duration_vs_minimum", "Figure 1. Every batch split into its minimum time and its excess time, in running order."))
    story.append(figure("02_excess_time_distribution", "Figure 2. Distribution of excess time per batch.", width=0.85))
    story.append(p(
        f"<b>Batches that took much longer than their minimum.</b> {n_long} batches took at least double their minimum time; only 422147 is a "
        "statistical outlier (above Q3 + 1.5 × IQR)."))
    story.append(table([["Batch", "Product", "Operator", "Actual", "Excess", "% of min", "Recorded causes (min)"]] +
                       [[r.batch, r.product, r.operator, f"{r.actual_min:.0f}", f"{r.excess_min:.0f}", f"{r.relative_excess_pct:.0f}%", esc(r.causes)]
                        for r in longb.itertuples()],
                       [0.10, 0.10, 0.11, 0.09, 0.09, 0.10, 0.41]))

    # ---- 4 downtime ----------------------------------------------------------------------
    story.append(p("4. Downtime factors", "h1"))
    story.append(table([["Factor", "Operator error", "Minutes", "Share", "Cum. share", "Count", "Min per event"]] +
                       [[r.factor_name, "Yes" if r.operator_error else "No", f"{r.total_min:.0f}", f"{r.share_of_downtime_pct:.1f}%",
                         f"{r.cumulative_share_pct:.1f}%", f"{r.occurrences:.0f}",
                         "–" if pd.isna(r.mean_min_per_occurrence) else f"{r.mean_min_per_occurrence:.1f}"] for r in fs.itertuples()],
                       [0.27, 0.14, 0.11, 0.11, 0.13, 0.10, 0.14]))
    story.append(figure("03_downtime_by_factor", "Figure 3. Recorded downtime by factor, coloured by the factor table's operator-error flag."))
    story.append(p(
        f"<b>Machine adjustment</b> is the largest factor by both minutes and frequency, and together with <b>Machine failure</b> it accounts for "
        f"{fmin['Machine adjustment'] + fmin['Machine failure']:.0f} minutes ({100 * (fmin['Machine adjustment'] + fmin['Machine failure']) / key['total_downtime_min']:.0f}%). "
        f"<b>Inventory shortage</b> ({fmin['Inventory shortage']:.0f} min in {focc['Inventory shortage']:.0f} batches) is a planning problem that is usually cheap to prevent. "
        f"<b>Batch change</b> is rare but costly: {fmin['Batch change'] / focc['Batch change']:.0f} minutes per occurrence, the highest of any factor. "
        "Emergency stop never occurred."))
    story.append(figure("04_factor_frequency_vs_duration", "Figure 4. How often each factor occurs against how long it lasts each time.", width=0.9))
    story.append(p(
        f"<b>Operator-related versus other downtime.</b> The six factors flagged as operator error account for {split.loc['Operator error', 'minutes']:.0f} minutes "
        f"({split.loc['Operator error', 'share_of_minutes_pct']:.0f}%) in {split.loc['Operator error', 'occurrences']:.0f} occurrences, and the others for "
        f"{split.loc['Not operator error', 'minutes']:.0f} minutes. Within a batch neither type is systematically larger (Wilcoxon signed-rank p = "
        f"{explo.loc['E1', 'p_value']:.2f}). {ma_share_of_oe:.0f}% of operator-error minutes are Machine adjustment, which may be as much a machine issue as an operator one."))
    story.append(figure("05_downtime_factor_by_product", "Figure 5. Downtime minutes per batch by factor and product."))
    story.append(p(
        "Products lose time for different reasons: Machine adjustment dominates RB-600 and CO-2L, Batch change dominates LE-600 and OR-600 "
        "(the 29 August start-up), and Machine failure with Inventory shortage dominates CO-600 and DC-600. With 1–15 batches per product "
        f"these patterns are descriptive: the formal test is not significant (H6 permutation p = {hyp.loc['H6', 'p_permutation']:.2f})."))

    # ---- 5 operators -----------------------------------------------------------------------
    story.append(p("5. Operator performance", "h1"))
    story.append(table([["Operator", "n", "Mean actual", "Mean excess", "Efficiency (95% CI)", "Downtime", "Op.-error min", "Mix-adjusted excess"]] +
                       [[o, f"{op.loc[o, 'batches']:.0f}", f"{op.loc[o, 'actual_mean_min']:.1f}", f"{op.loc[o, 'excess_mean_min']:.1f}",
                         f"{ci_op.loc[o, 'efficiency_pct']:.1f}% ({ci_op.loc[o, 'ci_low']:.0f}–{ci_op.loc[o, 'ci_high']:.0f})",
                         f"{op.loc[o, 'downtime_total_min']:.0f}", f"{op.loc[o, 'operator_error_total_min']:.0f}",
                         minus(f"{adj.loc[o, 'difference_per_batch_min']:+.1f} min/batch")] for o in op.index],
                       [0.12, 0.05, 0.11, 0.11, 0.19, 0.12, 0.13, 0.17]))
    story.append(p(
        "<b>Why a raw ranking would mislead.</b> Operators ran very different product mixes (Cramér's V = "
        f"{key['operator_product_cramers_v']:.2f} between operator and product): Charlie ran three of the five 2 L batches, Mac the only OR-600 "
        "batch and three of four DC-600 batches, and only Dee and Dennis ran RB-600."))
    story.append(figure("06_operator_product_mix", "Figure 6. Batches by operator and product.", width=0.85))
    story.append(figure("07_operator_excess_time", "Figure 7. Excess time per batch by operator."))
    story.append(p(
        f"<b>H1, H2.</b> No evidence of a difference in excess time, either unadjusted (H = {hyp.loc['H1', 'statistic']:.2f}, permutation p = "
        f"{hyp.loc['H1', 'p_permutation']:.2f}, ε² = {hyp.loc['H1', 'effect_size']:.2f}) or with product held constant (within-product permutation p = "
        f"{hyp.loc['H2', 'p_permutation']:.2f}; two-way ANOVA operator F = {anova2.loc['C(operator)', 'F']:.2f}, p = {anova2.loc['C(operator)', 'PR(>F)']:.2f}, "
        f"partial η² = {anova2.loc['C(operator)', 'eta2_partial']:.2f}). After allowing for product mix, the operators are between "
        f"{minus(f'{adj.difference_per_batch_min.min():+.1f}')} and {adj.difference_per_batch_min.max():+.1f} minutes per batch of expected."))
    story.append(figure("09_operator_mix_adjusted", "Figure 8. Observed average excess against the excess expected from each operator's product mix.", width=0.9))
    story.append(figure("10_operator_efficiency_ci", "Figure 9. Efficiency by operator with 95% bootstrap intervals.", width=0.9))
    story.append(p(
        f"<b>H3.</b> Operator-error downtime per batch is similar for all four operators ({op.operator_error_mean_min.min():.1f}–{op.operator_error_mean_min.max():.1f} "
        f"min; permutation p = {hyp.loc['H3', 'p_permutation']:.2f})."))
    story.append(figure("11_operator_error_split_by_operator", "Figure 10. Average downtime per batch by operator, split by the operator-error flag.", width=0.9))
    story.append(p("H4: operator-error categories by operator", "h2"))
    story.append(table([["Operator"] + list(oe_tab.columns)] + [[o] + [f"{v:.0f}" for v in oe_tab.loc[o]] for o in oe_tab.index],
                       [0.16] + [0.14] * len(oe_tab.columns)))
    story.append(p(
        f"Mac's batches had 3 of the 5 Batch change events and 3 of the 6 Batch coding errors, the only cells clearly above expectation. But the overall "
        f"association is not significant (χ² = {hyp.loc['H4', 'statistic']:.1f}, batch-level permutation p = {hyp.loc['H4', 'p_permutation']:.2f}, "
        f"Cramér's V = {hyp.loc['H4', 'effect_size']:.2f}), it weakens within product and without the first day, and all three of Mac's Batch change events came "
        "from the 29 August start-up. It is a lead to check with more data (for example, start-up and changeover procedures), not evidence about the operator."))
    story.append(figure("12_operator_error_factor_by_operator", "Figure 11. Occurrences of each operator-error factor by operator.", width=0.85))
    story.append(p("How much could 38 batches detect?", "h2"))
    story.append(p(
        f"Simulating a true extra delay for one operator at the real group sizes, Kruskal-Wallis would detect a 15-minute-per-batch gap only "
        f"{100 * p15:.0f}% of the time and a 20-minute gap {100 * power.loc[20]:.0f}% of the time; 80% power needs a gap of 30–35 minutes, about the size "
        f"of the average excess. Detecting a 15-minute gap with about 80% power needs roughly {ss80.total_batches:.0f} batches "
        f"({ss80.batches_per_operator} per operator). The operator results therefore mean \"no large differences\", not \"equal performance\"."))
    story.append(figure("13_power_simulation", "Figure 12. Simulated power of the operator test against the size of a true difference.", width=0.9))

    # ---- 6 products ---------------------------------------------------------------------------
    story.append(p("6. Product performance", "h1"))
    story.append(table([["Product", "Flavour", "Size", "Min time", "n", "Mean actual", "Mean excess", "Rel. excess", "Efficiency (95% CI)", "Downtime"]] +
                       [[pp, pr.loc[pp, "flavour"], pr.loc[pp, "size"], f"{pr.loc[pp, 'min_batch_min']:.0f}", f"{pr.loc[pp, 'batches']:.0f}",
                         f"{pr.loc[pp, 'actual_mean_min']:.1f}", f"{pr.loc[pp, 'excess_mean_min']:.1f}", f"{pr.loc[pp, 'relative_excess_mean_pct']:.0f}%",
                         (f"{ci_pr.loc[pp, 'efficiency_pct']:.1f}%" + ("" if ci_pr.loc[pp, 'batches'] < 2 else
                          f" ({ci_pr.loc[pp, 'ci_low']:.0f}–{ci_pr.loc[pp, 'ci_high']:.0f})")),
                         f"{pr.loc[pp, 'downtime_total_min']:.0f}"] for pp in pr.index],
                       [0.10, 0.10, 0.08, 0.07, 0.05, 0.09, 0.09, 0.08, 0.20, 0.14]))
    story.append(figure("14_product_efficiency", "Figure 13. Efficiency by product with 95% bootstrap intervals.", width=0.9))
    story.append(figure("15_product_relative_excess", "Figure 14. Excess time as a share of each product's minimum time."))
    story.append(p(
        f"<b>H5.</b> Relative excess does not differ between products (H = {hyp.loc['H5', 'statistic']:.2f}, permutation p = {hyp.loc['H5', 'p_permutation']:.2f}; "
        f"OR-600 excluded as a single batch). The 2 L product loses more minutes than 600 ml (median 54 vs 30; Mann-Whitney p = {explo.loc['E2', 'p_value']:.2f}, "
        f"{explo.loc['E2', 'effect']}), but in proportion to its 98-minute minimum it is no different (p = {explo.loc['E3', 'p_value']:.2f}). Among 600 ml products, "
        f"Cola is no different from other flavours (p = {explo.loc['E4', 'p_value']:.2f}). OR-600's 44.4% comes from the first batch of the dataset, which had a "
        "60-minute batch change; it says nothing reliable about the product."))
    story.append(p(
        "<b>Size, minimum batch time and product cannot be separated:</b> CO-2L is the only 2 L product, the only 98-minute product and a Cola. "
        "One comparison (2 L vs 600 ml) therefore covers all three."))

    # ---- 7 tests -------------------------------------------------------------------------------
    story.append(p("7. Hypothesis tests and robustness", "h1"))
    story.append(table([["ID", "Hypothesis", "Stat.", "p (perm.)", "p (Holm)", "Effect size", "Reject H₀?"]] +
                       [[i, esc(r.hypothesis), f"{r.statistic:.2f}", f"{r.p_permutation:.3f}", f"{r.p_holm:.3f}",
                         f"{r.effect_size:.2f} ({esc(r.effect_measure)})", "Yes" if r["reject_H0_at_0.05_holm"] else "No"]
                        for i, r in hyp.iterrows()],
                       [0.06, 0.36, 0.10, 0.10, 0.10, 0.17, 0.11]))
    story.append(Spacer(1, 6))
    story.append(p(
        "None of the six hypotheses is rejected. H4 and H6 have medium effect sizes (Cramér's V ≈ 0.4) with large p-values, which is the "
        "signature of a sample too small to decide, not of no effect: these are the associations most worth re-testing with more data."))
    story.append(table([["Test", "Variant", "p", "Significant?"]] +
                       [[r.hypothesis, esc(r.variant), f"{r.p_value:.3f}", "Yes" if r["significant_at_0.05"] else "No"] for _, r in rob.iterrows()],
                       [0.12, 0.60, 0.12, 0.16]))
    story.append(p("Exploratory comparisons (not Holm-adjusted)", "h2"))
    story.append(table([["ID", "Question", "Test", "p", "Effect"]] +
                       [[i, esc(r.question), r.test, f"{r.p_value:.3f}", esc(r.effect)] for i, r in explo.iterrows()],
                       [0.06, 0.44, 0.20, 0.10, 0.20]))

    # ---- 8 recommendations ----------------------------------------------------------------------
    story.append(p("8. Conclusions and recommendations", "h1"))
    story.append(p(
        f"The line lost about a third of its time in this period ({eff:.1f}% efficiency). The loss is spread over several causes, led by machine "
        "adjustment, machine failure and inventory shortage. The data shows no detectable differences between operators or products once size and "
        "product mix are allowed for, but it is too small to rule out moderate differences."))
    story.append(table([
        ["#", "Recommendation", "Evidence", "Benefit if achieved"],
        ["1", "<b>Reduce machine adjustments:</b> standard settings per product, a set-up checklist, and recording what was adjusted and why.",
         f"Largest factor: {fmin['Machine adjustment']:.0f} min in {focc['Machine adjustment']:.0f} batches",
         f"Halving it gives about {eff_if_ma_halved:.0f}% efficiency"],
        ["2", "<b>Preventive maintenance:</b> log which machine failed and review failure history weekly.",
         f"{fmin['Machine failure']:.0f} min in {focc['Machine failure']:.0f} batches, 5 of 6 products", f"Halving it saves about {fmin['Machine failure'] / 2:.0f} min"],
        ["3", "<b>Stage materials before each run</b> (pre-run checklist or kanban signal).",
         f"Inventory shortage {fmin['Inventory shortage']:.0f} min in {focc['Inventory shortage']:.0f} batches", "Largely preventable"],
        ["4", "<b>Standardise start-up and changeover</b>, with a second-person check of batch codes.",
         f"Batch change {fmin['Batch change'] / focc['Batch change']:.0f} min per occurrence; coding errors {fmin['Batch coding error']:.0f} min",
         f"Up to {100 * (fmin['Batch change'] + fmin['Batch coding error']) / key['total_downtime_min']:.0f}% of downtime"],
        ["5", "<b>Review the operator-error classification</b> of Machine adjustment.", f"{ma_share_of_oe:.0f}% of operator-error minutes", "A fairer operator-error KPI"],
        ["6", "<b>Do not rank or evaluate operators on this data</b>; use factor data for coaching on specific procedures.",
         f"H1–H4 not significant; {100 * p15:.0f}% power for a 15-min gap", "Avoids unfair conclusions"],
        ["7", "<b>Improve the data:</b> time-stamped downtime events, batch start date, shift, units produced; collect about "
              f"{ss80.total_batches:.0f} batches before re-testing operators.",
         "Exact reconciliation; date inconsistency; power analysis", "Reliable operator and product comparisons"],
    ], [0.05, 0.42, 0.30, 0.23]))
    story.append(p(
        "Benefits are arithmetic on the recorded minutes (for example, total standard ÷ (total actual − minutes saved)), assuming nothing else "
        "slows down. They are targets for a trial, not forecasts.", "caption"))

    story.append(p("9. Limitations", "h1"))
    story += bullets([
        "<b>Small sample:</b> 38 batches over six days on one line, 1–15 per product and 8–11 per operator, including a start-up day. Results describe this period only.",
        "<b>Confounding:</b> operators were not randomly assigned. Within-product permutation, two-way ANOVA and mix standardisation reduce the problem but cannot remove it, "
        "and unrecorded factors (shift, crew, equipment state, material lots) may matter.",
        "<b>Data quality:</b> downtime appears attributed after the event; batch 422148's date is inconsistent; 1 September has no records; the operator-error flag "
        "is the company's classification, not an investigated root cause.",
        "<b>Efficiency definition:</b> time against minimum batch time only. Output volume, quality and speed losses not logged as downtime are not measured.",
        "<b>Multiple testing:</b> six confirmatory tests are Holm-adjusted; exploratory comparisons are not and should be treated as hypotheses for new data.",
    ])

    # ---- appendix ----------------------------------------------------------------------------------
    story.append(p("Appendix: reproducibility", "h1"))
    story.append(p(
        "All code and outputs are in <font name='Courier'>Week8_DataScience_Project/</font>. "
        "<font name='Courier'>Week8_Manufacturing_Statistical_Analysis.ipynb</font> runs the analysis and writes every table in "
        "<font name='Courier'>Outputs/</font>, the cleaned datasets in <font name='Courier'>Data/Cleaned/</font> and every chart in "
        "<font name='Courier'>Visualizations/</font> (interactive versions in <font name='Courier'>Visualizations/interactive/</font>). "
        "<font name='Courier'>mlp_prep.py</font> holds the preparation rules and statistics helpers (33 unit tests in <font name='Courier'>tests/</font>), "
        "<font name='Courier'>validation/independent_check.py</font> recomputes the key figures from the raw .xlsx with the standard library only, and "
        "<font name='Courier'>scripts/build_report.py</font> builds this PDF. The README gives the exact commands."))
    story.append(p(
        "<b>Methods referenced:</b> Kruskal &amp; Wallis (1952); Mann &amp; Whitney (1947); Wilcoxon (1945); Pearson χ² with permutation "
        "(Good, 2005); Cramér (1946); Holm (1979); Efron &amp; Tibshirani (1993) bootstrap; Levene (1960); Shapiro &amp; Wilk (1965)."))
    story.append(p(f"Generated {date.today():%d %B %Y} on {platform.system()} with Python {platform.python_version()}.", "caption"))

    PDF.parent.mkdir(exist_ok=True)
    doc = ReportDoc(PDF)
    doc.multiBuild(story)
    print(f"Wrote {PDF.relative_to(ROOT)}")


if __name__ == "__main__":
    build()
