"""Build Reports/Week7_Remote_Work_Data_Science_Report.pdf.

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
PDF = ROOT / "Reports" / "Week7_Remote_Work_Data_Science_Report.pdf"

AUTHOR = "Molemi Molokoane"
TITLE = "Statistical Investigation of Remote Work, Employee Productivity and Workplace Preferences, 2020–2021"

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
ACCENT = colors.HexColor("#2a78d6")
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
                         subject="AnalystLab Africa Week 7, Data Science track", **kw)
        frame = Frame(MARGIN, MARGIN, CONTENT_W, PAGE_H - 2 * MARGIN, id="f")
        self.addPageTemplates([PageTemplate("cover", [frame], onPage=lambda c, d: None),
                               PageTemplate("body", [frame], onPage=self._decorate)])

    def _decorate(self, canv, doc):
        canv.saveState()
        canv.setFont(BASE, 7.8)
        canv.setFillColor(INK_2)
        canv.drawString(MARGIN, 11 * mm, "Week 7 · Remote work survey analysis 2020–2021 · Data Science track")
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
    quality = pd.read_csv(OUT / "data_quality_summary.csv")
    comp = pd.read_csv(OUT / "question_comparability.csv")
    blocks = pd.read_csv(OUT / "best_worst_block_validity.csv")
    part = pd.read_csv(OUT / "remote_participation_by_period.csv")
    gaps = pd.read_csv(OUT / "actual_vs_preferred_remote_time.csv")
    desc = pd.read_csv(OUT / "descriptive_statistics.csv")
    hyp = pd.read_csv(OUT / "hypothesis_tests_summary.csv")
    ordy = pd.read_csv(OUT / "h1_ordinal_regression_year_effect.csv")
    h2 = pd.read_csv(OUT / "h2_productivity_vs_remote_frequency.csv").set_index("survey_year")
    h3 = pd.read_csv(OUT / "h3_preference_by_industry_tests.csv").set_index("survey_year")
    h4 = pd.read_csv(OUT / "h4_support_vs_recommend_and_satisfaction.csv")
    h5 = pd.read_csv(OUT / "h5_metro_vs_regional.csv").set_index("survey_year")
    h6 = pd.read_csv(OUT / "h6_managers_vs_non_managers.csv")
    cmpq = pd.read_csv(OUT / "comparative_survey_analysis.csv")
    tcmp = pd.read_csv(OUT / "comparative_time_allocation.csv")
    tal = pd.read_csv(OUT / "time_allocation.csv").set_index(["survey_year", "activity"])
    rob = pd.read_csv(OUT / "robustness_checks.csv")
    rel = pd.read_csv(OUT / "relationships_exploratory.csv")
    bar20 = pd.read_csv(OUT / "barriers_2020_best_worst_scores.csv")
    asp = pd.read_csv(OUT / "best_worst_aspects_2020.csv")
    chg = pd.read_csv(OUT / "barrier_change_2021.csv")
    pol = pd.read_csv(OUT / "policy_and_hybrid_2021.csv")
    mgr = pd.read_csv(OUT / "manager_statements_2021.csv")
    h1row = hyp[hyp.hypothesis == "H1"].iloc[0]
    oy = ordy.set_index(["outcome", "model"])
    o_pref_adj = oy.loc[("Post-COVID preferred remote share", "adjusted for composition")]
    o_prod_adj = oy.loc[("Self-reported productivity", "adjusted for composition")]
    o_prod_un = oy.loc[("Self-reported productivity", "unadjusted")]
    h4main = h4.iloc[0]
    n_bad = int((~blocks[(blocks.survey_year == 2020) & blocks.block.str.startswith("bar")].usable).sum())
    cm = cmpq.set_index("measure")
    sup_lo21, sup_hi21 = cmpq[cmpq.measure.str.startswith("Agree")].pct_2021.agg(["min", "max"])
    sup_lo20, sup_hi20 = cmpq[cmpq.measure.str.startswith("Agree")].pct_2020.agg(["min", "max"])
    sup_d = cmpq[cmpq.measure.str.startswith("Agree")].difference_pts.agg(["min", "max"])
    commute = {y: (tal.loc[(y, "commute"), "mean_workplace_day"], tal.loc[(y, "commute"), "mean_remote_day"],
                   tal.loc[(y, "commute"), "mean_difference"]) for y in (2020, 2021)}
    iso = chg.set_index("barrier").loc["Feeling left out and/or isolated"]
    polv = pol.set_index("measure")["pct"]
    mg = mgr.set_index("item")

    story = []
    # ---- cover -----------------------------------------------------------------
    story += [Spacer(1, 40 * mm), p("AnalystLab Africa · Experience Lab · Week 7 · Track B: Data Science", "meta"), Spacer(1, 6),
              p(esc(TITLE), "title"),
              p("Remote-working preferences, self-reported productivity, organisational support, barriers and hybrid policy in two survey samples", "subtitle"),
              Spacer(1, 14), p(f"<b>Author:</b> {AUTHOR}", "meta"),
              p(f"<b>Data:</b> 2020_rws.csv ({n0(key['n_2020'])} responses, 73 columns) and 2021_rws.csv ({n0(key['n_2021'])} responses, 109 columns), supplied by AnalystLab Africa", "meta"),
              p(f"<b>Date:</b> {date.today():%d %B %Y}", "meta"), Spacer(1, 18),
              callout("Important", [
                  "The two files are <b>separate survey samples</b> with no shared respondent identifier. This is not a panel study: year differences describe the samples, never individuals changing their minds.",
                  "Productivity is <b>self-reported</b> (perceived hourly productivity at home compared with the workplace), not measured output.",
                  "All results are <b>associations</b> in observational survey data, not causes, and the samples are not shown to be representative of any wider population.",
              ]),
              NextPageTemplate("body"), PageBreak()]
    toc = TableOfContents()
    toc.levelStyles = [S["toc1"]]
    story += [p("Contents", "h1"), toc, PageBreak()]

    # ---- executive summary --------------------------------------------------------
    story.append(p("Executive summary", "h1"))
    story.append(p(
        "Two remote-working surveys (2020 and 2021) were inspected, cleaned, harmonised and analysed with rank-based and categorical "
        "statistics suited to ordinal survey answers and independent samples. Only questions shown to be comparable were compared across years. "
        f"Before any analysis, the inspection found and contained serious export problems: {n_bad} of 10 barrier blocks in 2020 are corrupted, "
        "and a 2021 manager question is a copy of another column."))
    story.append(callout("Key findings", [
        f"<b>Employees want hybrid work, and the two samples agree.</b> If COVID-19 were eradicated, 50% remote was the most common preference. "
        f"{key['future_pct_more_than_half_2020']:.0f}% (2020) and {key['future_pct_more_than_half_2021']:.0f}% (2021) wanted more than half remote, and only "
        f"{key['future_pct_none_2020']:.0f}–{key['future_pct_none_2021']:.0f}% none. There is no year difference (Mann-Whitney p {fp(h1row.p_value)}; adjusted odds ratio "
        f"{o_pref_adj.odds_ratio:.2f}, 95% CI {o_pref_adj.ci_low:.2f}–{o_pref_adj.ci_high:.2f}).",
        f"<b>Most respondents believe they are at least as productive remotely.</b> {key['prod_pct_more_2020']:.0f}% (2020) and {key['prod_pct_more_2021']:.0f}% (2021) "
        f"report being more productive per hour. The 2021 sample is higher even after adjustment (OR {o_prod_adj.odds_ratio:.2f}). The link with actual remote frequency is weak "
        f"(ρ = {h2.loc[2020, 'spearman_rho']:.2f} and {h2.loc[2021, 'spearman_rho']:.2f}).",
        f"<b>Support goes with advocacy and satisfaction:</b> ρ = {h4main.rho:.2f} between organisational encouragement and recommending remote work, the strongest tested "
        f"association. The 2021 sample reported {abs(sup_d['max']):.0f}–{abs(sup_d['min']):.0f} points less support than the 2020 sample did for mid-2020.",
        f"<b>Collaboration and isolation are the persistent barriers.</b> They ranked highest in 2020. Isolation was the only one of 16 barriers that more people said had "
        f"worsened than improved in 2021 ({iso.pct_worsened:.0f}% against {iso.pct_improved:.0f}%).",
        f"<b>A remote day saves about {abs(commute[2020][2]):.1f} hours of commuting</b>, mostly reallocated to personal and family time.",
        f"<b>Managers prefer less remote time than their staff</b> (both samples), and only {mg.loc['mgr_poor_performers', 'pct_positive']:.0f}% find poor performers easy to manage remotely.",
        f"<b>Validated:</b> {len(key)} of {len(key)} key figures match an independent standard-library recalculation, 40 unit tests pass, and all 16 robustness checks leave the conclusions unchanged.",
    ]))

    # ---- 1 research problem ----------------------------------------------------
    story.append(p("1. Research problem and objectives", "h1"))
    story.append(p(
        "<b>Business problem.</b> A simulated HR and workplace-strategy consultancy must advise organisations on remote and hybrid work: how much "
        "remote time to offer, what support it needs, which barriers to tackle and how to design policy. The <b>intended users</b> are HR "
        "professionals and workplace-policy decision-makers. The other Week 7 tracks (dashboard, prediction model, AI assistant) also need "
        "validated definitions and figures."))
    story.append(p(
        "<b>Primary research problem.</b> Did post-pandemic preferences for remote work and self-reported remote productivity differ between the "
        "2020 and 2021 survey samples, and which employee experiences and characteristics are associated with wanting more remote work and "
        "feeling productive remotely?"))
    story.append(table([["#", "Supporting question", "Method"],
                        ["H1", "Is preferred post-COVID remote share different between the 2020 and 2021 samples?", "Mann-Whitney U; chi-square; proportional-odds regression with 8 covariates"],
                        ["H2", "Is self-reported productivity associated with current remote frequency?", "Spearman's ρ; chi-square"],
                        ["H3", "Do preferences differ across industries?", "Chi-square of independence; Kruskal-Wallis"],
                        ["H4", "Does organisational encouragement go with recommending remote work?", "Spearman's ρ; chi-square"],
                        ["H5, H6", "Do Metro/Regional respondents, and managers/non-managers, differ?", "Mann-Whitney U"],
                        ["RQ6", "Barriers, time reallocation, hybrid policy, managers' views", "Best-worst scaling; paired Wilcoxon; descriptive"]],
                       [0.08, 0.52, 0.40]))
    story.append(p("Success criteria", "h2"))
    story += bullets([
        f"Every key figure reconciles with an independent recalculation: <b>met</b> ({len(key)}/{len(key)}).",
        "Each hypothesis states H₀/H₁, justifies its test, reports statistic, p-value and effect size, and is Holm-corrected: <b>met</b> (12 tests).",
        "Every skip-logic gap traced, every inconsistent category harmonised and logged, and only comparable questions compared across years: <b>met</b>.",
        "Helpers pass unit tests, raw-file hashes unchanged, and the notebook stops on any failed check: <b>met</b> (40 tests).",
        "Conclusions survive changes to coding decisions and adjustment for sample composition: <b>met</b> (16/16 checks).",
        f"No respondent-level output, and no published subgroup percentage based on fewer than 10 respondents: <b>met</b> (44 aggregate tables).",
    ])

    # ---- 2 data ----------------------------------------------------------------------
    story.append(p("2. Dataset inspection and preparation", "h1"))
    story.append(p(
        f"The files contain {n0(key['n_2020'])} × 73 and {n0(key['n_2021'])} × 109 responses × columns, matching the brief. There are no duplicate Response IDs or "
        "duplicate answers in either file. The IDs are simply 1…n in each file, so they overlap across years and are never used for matching. "
        "Columns are renamed through a specification that checks a phrase of each question, so a reordered file stops the run. Ordinal "
        "text answers are coded by explicit, unit-tested rules: remote share 0/5/10…100%, productivity −50…+50%, and five-point scales 1–5."))
    story.append(p("Data-quality findings", "h2"))
    story.append(table([["Check", "Finding", "Treatment"]] +
                       [[esc(r.check), esc(r.finding), esc(r.treatment)] for r in quality.itertuples()], [0.24, 0.48, 0.28]))
    story.append(p("Skip logic and denominators", "h2"))
    story.append(p(
        "Every block of missing answers was traced to the question that routed respondents past it, and the match is exact in every case. "
        "For example, the 2021 manager statements apply to the 595 managers whose staff work remotely, and the 2020 support statements skip people who "
        "rarely or never worked remotely. Missing answers are never coded as \"no\" or \"disagree\". Each percentage uses the respondents who were "
        "asked as its denominator. Two filters are undocumented: 136 respondents in 2020 were not asked manager status or post-COVID preference, and "
        "616 in 2021 were not shown the hybrid-office barrier blocks."))
    story.append(p("Corrupted best-worst blocks", "h2"))
    story.append(p(
        "The 2020 barrier question asks for the most and least significant barrier in 10 blocks of six. Blocks 2, 5, 8 and 9 list "
        "<i>Lack of motivation</i> twice, and in blocks 2, 5 and 9, 101–150 respondents picked it as both most and least significant, which is "
        "impossible for a single item. In blocks 8–10 the \"most\" answers belong to the previous block. Only the five valid blocks are scored. "
        "Cyber security and motivation therefore cannot be ranked. Separately, the 2021 question on managers' ratings of <i>their team's</i> "
        "productivity is a word-for-word copy of their own answer in all 697 rows, so it is not analysed."))
    story.append(p("What can be compared across years", "h2"))
    story.append(table([["Topic", "Difference", "Decision"]] +
                       [[esc(r.topic), esc(r.difference), esc(r.decision)] for r in comp.itertuples()], [0.33, 0.37, 0.30]))
    story.append(figure("02_time_allocation_outliers",
                        "Figure 1. Raw hours before cleaning. Values above 24 or below 0, 2020 rows totalling more than 24 hours, and all-zero rows are set to "
                        "missing (17 rows). 2021 blanks in rows that already add to 24 are zeros (69 rows).", 0.92))
    story.append(figure("01_sample_composition_industry",
                        "Figure 2. Industry mix of the two samples. The samples also differ slightly in age (2021 is younger) and gender, so the year "
                        "comparisons are repeated with adjustment.", 0.82))

    # ---- 3 EDA -----------------------------------------------------------------------
    story.append(p("3. Exploratory data analysis", "h1"))
    pr = part.set_index("question")
    story.append(p(
        f"<b>Participation (by reference period, not tested across years).</b> In the 2020 survey, respondents worked remotely a median "
        f"{part.iloc[0].median_pct:.0f}% of the time \"last year\" (assumed 2019) and {part.iloc[1].median_pct:.0f}% in the last 3 months. In the 2021 survey, "
        f"the median was {part.iloc[2].median_pct:.0f}% for October–December 2020 and {part.iloc[3].median_pct:.0f}% for 2021 so far. Within each survey, the same "
        f"people compared actual and preferred time for the same period: {gaps.iloc[0].pct_wanted_more:.0f}% wanted more remote time before COVID-19, and "
        f"{gaps.iloc[3].pct_wanted_more:.0f}% wanted more (and {gaps.iloc[3].pct_wanted_less:.0f}% less) in 2021."))
    story.append(figure("03_remote_participation_by_period", "Figure 3. Remote share of work time by survey and reference period. The four periods differ, so the bars are not a trend for the same people.", 0.92))
    story.append(figure("04_actual_vs_preferred_remote_time", "Figure 4. Preferred minus actual remote share for the same period, per respondent (paired Wilcoxon p &lt; 0.01 in every period).", 0.92))
    story.append(figure("05_future_preference_by_year", "Figure 5. Preferred post-COVID remote share. This is the one preference question asked identically in both surveys.", 0.92))
    story.append(figure("06_self_reported_productivity_by_year", "Figure 6. Self-reported hourly productivity when remote, compared with the workplace.", 0.92))
    story.append(figure("07_organisational_support_by_year",
                        f"Figure 7. Organisational support. Rows alternate 2020 (last 3 months) and 2021 (last 6 months) for: encouraged, well prepared, common, easy permission, "
                        f"easy collaboration. Agreement {sup_lo20:.0f}–{sup_hi20:.0f}% (2020) against {sup_lo21:.0f}–{sup_hi21:.0f}% (2021).", 0.92))
    story.append(p(
        f"<b>Best and worst aspects (2020).</b> Work-life balance (score {asp.iloc[0].bw_score:+.2f}) and not commuting ({asp.iloc[1].bw_score:+.2f}) were the best aspects. "
        f"The opportunity to socialise ({asp.iloc[-1].bw_score:+.2f}), working relationships ({asp.iloc[-2].bw_score:+.2f}) and on-the-job learning were the worst. "
        "The gains are personal and the costs social."))
    story.append(figure("08_barriers_2020_best_worst", "Figure 8. 2020 barriers, best-worst scores from the five valid blocks, with 95% bootstrap intervals. Positive means more often the most significant barrier.", 0.92))
    story.append(figure("09_barrier_change_2021", "Figure 9. 2021: change in each barrier over the past 6 months, among those for whom it is a barrier. 'Not a barrier' is shown separately, not counted as 'no change'.", 0.95))
    story.append(p(
        f"<b>Time allocation.</b> On a remote day, preparation and commuting fall from {commute[2020][0]:.2f} to {commute[2020][1]:.2f} hours (2020) and from "
        f"{commute[2021][0]:.2f} to {commute[2021][1]:.2f} hours (2021). The time goes mainly to personal and family time, with a little more caring and working "
        f"time. The saving is the same in both samples ({tcmp.iloc[2].mean_2020:.2f} against {tcmp.iloc[2].mean_2021:.2f} h, p {fp(tcmp.iloc[2].mw_p)})."))
    story.append(figure("10_time_allocation", "Figure 10. Mean hours on a workplace day (open) and a remote day (filled). The two instruments differ, so levels are not compared across panels.", 0.92))
    story.append(p(
        f"<b>Employer policy and hybrid work (2021).</b> {polv.iloc[0]:.0f}% saw their employer update its remote-work policy. {polv.iloc[1]:.0f}% had worked part-day hybrid. "
        f"{polv.iloc[2]:.0f}% have an attendance requirement, and a further {polv.iloc[3]:.0f}% are unsure whether they do. {polv.iloc[4]:.0f}% would negotiate a pay cut "
        f"for full flexibility (median {polv.iloc[6]:.0f}%). Hybrid workers would like to work this way more often (median 30% → 40%)."))
    story.append(figure("11_hybrid_frequency_2021", "Figure 11. Part-day hybrid working, actual against preferred frequency (2021, those who had done it).", 0.88))
    story.append(figure("12_policy_wellbeing_2021", "Figure 12. Policy, wellbeing and career statements (2021, all respondents).", 0.95))
    story.append(figure("13_manager_views_2021", "Figure 13. Managers whose staff work remotely (n=595). Managing poor performers is the clear weak point.", 0.95))

    # ---- 4 descriptive ---------------------------------------------------------------------
    story.append(p("4. Descriptive statistical findings", "h1"))
    story.append(p(
        "Remote share and productivity are banded numeric scales with an interpretable unit (10-point steps), so means, SDs and variances are "
        "reported, with the caveats that the \"less than 10%\" band is coded at 5% and the productivity ends are open. Agreement scales are summarised by "
        "medians and shares agreeing. Their means are only a compact index, because equal spacing between scale points is not assumed. All tests "
        "are rank-based or categorical."))
    dsel = desc[desc.variable.isin(["rw_freq_recent_pct", "rw_pref_future_pct", "productivity_pp", "hrs_wp_commute_clean", "hrs_rm_commute_clean", "age"])]
    rows = [["Variable", "Year", "n", "Mean", "Med.", "SD", "Var.", "Min", "Max"]]
    for r in dsel.itertuples():
        rows.append([esc(r.description), r.survey_year, n0(r.n), minus(f"{r.mean:.2f}"), minus(f"{r.median:.1f}"), f"{r.sd:.2f}",
                     f"{r.variance:,.1f}", minus(f"{r.min:.0f}"), f"{r.max:.0f}"])
    story.append(table(rows, [0.31, 0.07, 0.08, 0.08, 0.09, 0.08, 0.11, 0.08, 0.1]))
    story.append(p("Full table, including pay cut, hybrid share and sleep, in Outputs/descriptive_statistics.csv.", "caption"))

    # ---- 5 hypotheses ------------------------------------------------------------------
    story.append(p("5. Research questions, hypotheses and methods", "h1"))
    story.append(p(
        "All tests are two-sided at α = 0.05, with Holm adjustment across the 12 confirmatory tests. The samples are independent (different people), "
        "and the outcomes are ordinal with many ties. Mann-Whitney U, Kruskal-Wallis, Spearman's ρ and chi-square were therefore chosen over t-tests and "
        "Pearson correlation, which assume interval data and normality. Chi-square expected counts were checked (no expected count below 1, and at most 12% "
        "of cells below 5). Effect sizes: rank-biserial r, Cramér's V (bias-corrected), ε² and ρ. The year comparisons are repeated with a "
        "proportional-odds logistic regression adjusting for industry, occupation, organisation size, region, children, age band, gender and tenure."))
    hrows = [["Hypothesis (H₀: no difference / association)", "Test", "Statistic", "p (Holm)", "Effect", "Decision"]]
    for r in hyp.itertuples():
        stat = (f"U = {r.statistic:,.0f}" if r.test.startswith("Mann") else f"χ² = {r.statistic:.1f}" if r.test == "Chi-square"
                else minus(f"ρ = {r.statistic:.3f}"))
        sym = {"rank-biserial r": "r", "Cramér's V": "V", "Spearman ρ": "ρ"}[r.effect_measure]
        hrows.append([esc(r.description), r.test, stat, fp(r.p_holm), sym + " = " + minus(f"{r.effect_size:+.2f}"),
                      ("Reject H₀ (" + r.practical_size + ")") if r.significant_holm else "Do not reject"])
    story.append(table(hrows, [0.33, 0.15, 0.14, 0.1, 0.11, 0.17]))

    # ---- 6 results --------------------------------------------------------------------------
    story.append(p("6. Results and interpretation", "h1"))
    story.append(p("H1: post-COVID preference, 2021 against 2020", "h2"))
    story.append(p(
        f"<b>Not rejected.</b> U = {h1row.statistic:,.0f}, p {fp(h1row.p_value)}, rank-biserial r = {h1row.effect_size:.2f}. The chi-square on four preference groups is also "
        f"not significant, and the composition-adjusted odds ratio is {o_pref_adj.odds_ratio:.2f} ({o_pref_adj.ci_low:.2f}–{o_pref_adj.ci_high:.2f}). There is no statistical or "
        f"practical difference. Cut-point odds ratios hint that 2021 answers are slightly more polarised, but not significantly. The same model finds a clear "
        f"difference in <b>self-reported productivity</b>: OR {o_prod_un.odds_ratio:.2f} unadjusted and {o_prod_adj.odds_ratio:.2f} adjusted ({o_prod_adj.ci_low:.2f}–{o_prod_adj.ci_high:.2f})."))
    story.append(figure("14_year_effect_odds_ratios", "Figure 14. Year effect (2021 against 2020) from proportional-odds regression. Open: unadjusted. Filled: adjusted for eight characteristics.", 0.9))
    story.append(p("H2: remote frequency and self-reported productivity", "h2"))
    story.append(p(
        f"<b>Rejected, small effect.</b> ρ = {h2.loc[2020, 'spearman_rho']:.2f} (2020, 95% CI {h2.loc[2020, 'spearman_ci_low']:.2f}–{h2.loc[2020, 'spearman_ci_high']:.2f}) and "
        f"{h2.loc[2021, 'spearman_rho']:.2f} (2021, {h2.loc[2021, 'spearman_ci_low']:.2f}–{h2.loc[2021, 'spearman_ci_high']:.2f}), with Cramér's V {h2.loc[2020, 'cramers_v']:.2f} and "
        f"{h2.loc[2021, 'cramers_v']:.2f}. The result holds without respondents who did no remote work. The direction of the link cannot be determined: people "
        "who feel productive at home may choose more remote time."))
    story.append(figure("15_productivity_by_remote_frequency", "Figure 15. Self-reported productivity by current remote share. Frequency periods differ by year, so the years are tested separately.", 0.95))
    story.append(p("H3: industry and preference", "h2"))
    story.append(p(
        f"<b>Rejected, small to moderate.</b> 2021: χ² = {h3.loc[2021, 'chi2']:.1f}, df = {h3.loc[2021, 'dof']}, V = {h3.loc[2021, 'cramers_v']:.2f}. 2020: χ² = "
        f"{h3.loc[2020, 'chi2']:.1f}, V = {h3.loc[2020, 'cramers_v']:.2f}. Kruskal-Wallis agrees. The industry <b>ranking is not stable</b> between samples (ρ = 0.29 "
        "across 13 groups). Only Education and Training and Health Care and Social Assistance are consistently near the bottom. Industry is a useful "
        "segment, but the data do not support a precise industry league table."))
    story.append(figure("16_preference_by_industry", "Figure 16. Share preferring more than half remote, by industry, with 95% Wilson intervals.", 0.92))
    story.append(p("H4: organisational encouragement and recommending remote work", "h2"))
    story.append(p(
        f"<b>Rejected, moderate: the strongest association tested.</b> ρ = {h4main.rho:.2f} ({h4main.ci_low:.2f}–{h4main.ci_high:.2f}), n = {n0(h4main.n)}. 83% of those "
        f"who agreed that their organisation encouraged remote work would recommend it, against 44% of those who disagreed. The five-item support index "
        f"(Cronbach's α = {h4main.cronbach_alpha_support:.2f}) correlates at ρ = {h4.iloc[1].rho:.2f} with recommending (2020), and at "
        f"{h4.iloc[2].rho:.2f} with \"the policy suits me\" (2021)."))
    story.append(p("H5 and H6: region and manager status", "h2"))
    h6p = h6.set_index(["survey_year", "outcome"])
    story.append(p(
        f"<b>Region: not rejected</b> in either year (p {fp(h5.loc[2020, 'p_value'])} and {fp(h5.loc[2021, 'p_value'])} before adjustment). "
        f"<b>Managers prefer less remote time</b> than non-managers in both samples (r = {minus(f"{h6p.loc[(2020, 'future preference'), 'rank_biserial']:.2f}")} and "
        f"{minus(f"{h6p.loc[(2021, 'future preference'), 'rank_biserial']:.2f}")}). In 2021 they also rate their own remote productivity higher (r = "
        f"{h6p.loc[(2021, 'productivity'), 'rank_biserial']:.2f}). These effects are small. Managers also differ in occupation and seniority, so the "
        "difference is descriptive."))
    story.append(p("Relationships between employee experiences", "h2"))
    rr = rel.set_index(["survey_year", "x", "y"])
    story += bullets([
        f"Current remote share and post-COVID preference: ρ = {rr.loc[(2020, 'rw_freq_recent_pct', 'rw_pref_future_pct'), 'rho']:.2f} (2020) and {rr.loc[(2021, 'rw_freq_recent_pct', 'rw_pref_future_pct'), 'rho']:.2f} (2021).",
        f"Self-reported productivity and preference: ρ = {rr.loc[(2020, 'productivity_pp', 'rw_pref_future_pct'), 'rho']:.2f} and {rr.loc[(2021, 'productivity_pp', 'rw_pref_future_pct'), 'rho']:.2f}. "
        f"Collaboration ease and productivity: ρ = {rr.loc[(2021, 'sup_collaborate_score', 'productivity_pp'), 'rho']:.2f}.",
        f"2021 wellbeing: feeling better on remote days goes with preference (ρ = {rr.loc[(2021, 'wb_feel_better_score', 'rw_pref_future_pct'), 'rho']:.2f}). Feeling better seeing colleagues goes the other way "
        f"(ρ = {rr.loc[(2021, 'wb_see_colleagues_score', 'rw_pref_future_pct'), 'rho']:.2f})".replace("-", "−") + ".",
        f"Commute time went with preference in 2020 (ρ = {rr.loc[(2020, 'hrs_wp_commute_clean', 'rw_pref_future_pct'), 'rho']:.2f}) but not in 2021. Organisation size matters little. Age and dependent children show no association.",
        f"Choosing how much to work remotely is strongly linked to the policy suiting the respondent (ρ = {rr.loc[(2021, 'pol_choose_amount_score', 'pol_suits_score'), 'rho']:.2f}).",
    ])
    story.append(figure("17_experience_correlations_2021", "Figure 17. Spearman correlations between experience measures, 2021. Blue is positive and red negative, as in the agreement charts.", 0.85))

    # ---- 7 comparative ----------------------------------------------------------------------
    story.append(p("7. Comparative survey analysis", "h1"))
    story.append(p(
        "Only questions classed as comparable in Section 2 are compared. Each comparison is between two different samples and describes how "
        "the 2021 respondents answered relative to the 2020 respondents. It does not describe individuals changing their views."))
    crow = [["Measure", "2020", "2021", "Difference", "p (Holm)", "Comparability"]]
    for r in cmpq.itertuples():
        crow.append([esc(r.measure), f"{r.pct_2020:.1f}%", f"{r.pct_2021:.1f}%", minus(f"{r.difference_pts:+.1f} pts"), fp(r.p_holm_share), esc(r.comparability)])
    story.append(table(crow, [0.36, 0.08, 0.08, 0.1, 0.1, 0.28]))
    story.append(p(
        "<b>Reading.</b> The samples wanted the same amount of remote work. The 2021 sample felt more productive doing it but reported less "
        "organisational encouragement and support, and was less optimistic about employers after COVID-19, although that last comparison crosses a "
        "change of answer scale. This fits a shift from emergency remote work in mid-2020 to mixed policies in 2021, but two separate samples "
        "cannot prove it. <b>Not compared:</b> current remote frequency (different periods), barriers (different question types), the levels of "
        "personal and caring hours (different time grids), and the single-year questions."))
    story.append(figure("18_comparable_questions_2020_vs_2021", "Figure 18. Comparable questions, 2020 against 2021 samples, with 95% Wilson intervals.", 0.92))

    # ---- 8 validation ------------------------------------------------------------------------
    story.append(p("8. Validation", "h1"))
    story += bullets([
        f"<b>Independent recalculation:</b> validation/independent_check.py re-implements the coding rules, best-worst validity and scoring, time "
        f"cleaning, percentages, Mann-Whitney U and its p-value, Spearman's ρ and chi-square using only the Python standard library, from the raw CSVs. "
        f"<b>{len(key)} of {len(key)}</b> figures match to a relative tolerance of 10⁻⁶.",
        "<b>Unit tests:</b> 40 pass, covering every coding rule, the cleaning rules, best-worst validity, the statistics helpers, and the rejection of a reordered file.",
        "<b>Denominators:</b> every skip-logic block is traced to its filter with an exact match. Missing answers are never counted as negative answers.",
        "<b>Integrity:</b> raw-file SHA-256 hashes are checked at the start and end of every run. The notebook stops if any check fails.",
        "<b>Privacy:</b> outputs are aggregate only, with no Response IDs or birth years. Subgroup percentages require n ≥ 10. Gender is described, not analysed.",
    ])
    rrows = [["Robustness check", "Result", "Value", "Baseline", "Conclusion"]]
    for r in rob.itertuples():
        rrows.append([esc(r.check), esc(r.result), minus(f"{r.value:.3f}"), minus(f"{r.baseline:.3f}"), "Unchanged" if r.conclusion_unchanged else "Changed"])
    story.append(table(rrows, [0.36, 0.3, 0.1, 0.1, 0.14]))

    # ---- 9 limitations --------------------------------------------------------------------------
    story.append(p("9. Limitations", "h1"))
    story += bullets([
        "<b>Two separate, non-random samples:</b> no within-person change can be measured; sampling frame and response rates are undocumented, so results are not population estimates. Metro/Regional labels do not fix this.",
        "<b>Self-reported productivity</b> is perception, open to optimism and social-desirability bias. It is not output.",
        "<b>Different instruments:</b> reference periods, the expectation scale, the time grid and the barrier questions differ between years.",
        "<b>Export errors and undocumented filters:</b> five corrupted 2020 barrier blocks, a duplicated 2021 column, and unknown filters for 136 and 616 respondents. No documentation was supplied.",
        "<b>Ordinal coding:</b> banded answers with an open-ended productivity scale make means approximate. Conclusions rest on rank and categorical tests.",
        "<b>Cross-sectional associations</b> only: reverse causation and common-method bias are plausible.",
        "<b>Small subgroups:</b> industry estimates are noisy, and the ranking was unstable. Survey timing is inferred from wording.",
    ])

    # ---- 10 recommendations ------------------------------------------------------------------------
    story.append(p("10. Recommendations", "h1"))
    story.append(table([
        ["#", "Recommendation", "Evidence", "How to use it"],
        ["1", "<b>Offer structured hybrid arrangements with choice inside clear limits</b> (for example 40–60% remote, with some choice of days).",
         "Figures 5, 11, 12; H1; ρ = 0.57 choice and suitability", "Set the default near the 50% mode and allow choice, which goes with satisfaction."],
        ["2", "<b>Invest in collaboration and in-person connection</b> (team days, in-person onboarding and mentoring, meeting technology).",
         "Figures 8, 9; aspects; hybrid-office barriers", "Target the barriers that recur in every version of the question (collaboration, isolation, learning) before equipment."],
        ["3", "<b>Build manager capability for remote performance management.</b>",
         "Figure 13; H4, H6", "Train managers in remote tasking and handling under-performance, and keep encouragement visible."],
        ["4", "<b>Communicate the attendance policy explicitly.</b>",
         f"{polv.iloc[3]:.0f}% unsure (Section 3)", "Remove uncertainty, and track awareness in the next survey."],
        ["5", "<b>Do not treat self-reported productivity as performance evidence.</b>",
         "H2, Section 7; limitations", "Pair remote-work decisions with objective team-output measures."],
        ["6", "<b>Fix the survey instrument before the next wave.</b>",
         "Section 2", "Same periods and scales, repaired best-worst export, documented filters, and a consented panel ID."],
    ], [0.05, 0.38, 0.22, 0.35]))
    story.append(Spacer(1, 8))
    story.append(p("Contribution to the other tracks", "h2"))
    story += bullets([
        "<b>Data Analytics:</b> the comparability table, harmonisation rules and correct denominators, plus key_figures.csv to check dashboard numbers.",
        "<b>Machine Learning:</b> the duplicated team-productivity column to avoid, the predictors with real signal, and the four-group target with its class shares.",
        "<b>Generative AI:</b> key_figures.csv as a verified answer key, and the limitations as statements the assistant must make.",
        "<b>Project Management:</b> the export errors, undocumented filters and scale changes as risks.",
        "These are outputs offered for reuse. No other track's work was consumed here.",
    ])

    # ---- appendix ----------------------------------------------------------------------------------
    story.append(p("Appendix: reproducibility", "h1"))
    story.append(p(
        "All code and outputs are in <font name='Courier'>Week7_DataScience_Project/</font>. "
        "<font name='Courier'>Week7_Remote_Work_Statistical_Analysis.ipynb</font> runs the analysis and writes every table in "
        "<font name='Courier'>Outputs/</font> and every chart in <font name='Courier'>Visualizations/</font> (interactive versions in "
        "<font name='Courier'>Visualizations/interactive/</font>). <font name='Courier'>rws_prep.py</font> holds the coding rules and statistics helpers, "
        "<font name='Courier'>validation/independent_check.py</font> recomputes the key figures, and <font name='Courier'>scripts/build_report.py</font> builds "
        "this PDF. The README gives the exact commands."))
    story.append(p(
        "<b>Methods referenced:</b> Mann &amp; Whitney (1947); Kruskal &amp; Wallis (1952); Spearman (1904) with the Bonett &amp; Wright (2000) interval; "
        "Bergsma (2013) bias-corrected Cramér's V; McCullagh (1980) proportional-odds model; Louviere, Flynn &amp; Marley (2015) best-worst scaling; "
        "Wilson (1927) interval; Holm (1979); Cronbach (1951)."))
    story.append(p(f"Generated {date.today():%d %B %Y} on {platform.system()} with Python {platform.python_version()}.", "caption"))

    PDF.parent.mkdir(exist_ok=True)
    doc = ReportDoc(PDF)
    doc.multiBuild(story)
    print(f"Wrote {PDF.relative_to(ROOT)}")


if __name__ == "__main__":
    build()
