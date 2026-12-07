"""Shared chart style for the Week 7 notebook (Plotly first, Matplotlib for
the few statistical diagnostic plots).

Every Plotly figure is saved twice: an interactive HTML file in
``Visualizations/interactive/`` (hover shows exact values and counts) and a
static PNG in ``Visualizations/`` for the notebook and the PDF report.

Colours (same validated palette as Week 6):
* Survey year is the only categorical identity: 2020 is always blue and 2021
  always orange. The pair passes the colour-vision-deficiency checks, and
  every chart that compares years also names the year in the legend or label.
* Agreement and other five-point scales use a diverging blue (positive) to
  red (negative) scale with a grey neutral midpoint.
* Magnitudes (heatmaps) use a single-hue blue sequential scale.
"""

from __future__ import annotations

import warnings
from pathlib import Path

import matplotlib as mpl
import plotly.graph_objects as go
import plotly.io as pio

PROJECT_DIR = Path(__file__).resolve().parent
VIS_DIR = PROJECT_DIR / "Visualizations"
HTML_DIR = VIS_DIR / "interactive"

SURFACE = "#fcfcfb"
GRID = "#e4e3de"
AXIS = "#c9c8c1"
TEXT = "#0b0b0b"
TEXT_2 = "#52514e"
MUTED = "#8a8983"

YEAR_COLORS = {2020: "#2a78d6", 2021: "#eb6834"}
YEAR_NAMES = {2020: "2020 survey", 2021: "2021 survey"}
OTHER_COLOR = "#8a8983"
# Five-point scales: negative (red) .. neutral (grey) .. positive (blue)
LIKERT5 = ["#a82c2c", "#ec8a89", "#cfcdc6", "#6da7ec", "#184f95"]
# Three-point (less / same / more)
TRIPLE = ["#ec8a89", "#cfcdc6", "#2a78d6"]
ACCENT = "#2a78d6"
SECOND = "#eb6834"
CRITICAL = "#d03b3b"
# Diverging blue <-> red with a grey midpoint (for correlation heatmaps)
DIVERGING = [[0.0, "#184f95"], [0.25, "#6da7ec"], [0.5, "#f0efec"],
             [0.75, "#ec8a89"], [1.0, "#a82c2c"]]
# Sequential single-hue blue (for magnitude heatmaps)
SEQUENTIAL = [[0.0, "#cde2fb"], [0.25, "#86b6ef"], [0.5, "#3987e5"],
              [0.75, "#1c5cab"], [1.0, "#0d366b"]]

FONT = "Inter, Segoe UI, Helvetica Neue, Arial, sans-serif"

_axis = dict(
    showgrid=True, gridcolor=GRID, gridwidth=1, zeroline=False,
    showline=True, linecolor=AXIS, linewidth=1, ticks="outside",
    tickcolor=AXIS, ticklen=4, tickfont=dict(color=TEXT_2, size=12),
    title=dict(font=dict(color=TEXT_2, size=13)),
)

pio.templates["week7"] = go.layout.Template(
    layout=dict(
        font=dict(family=FONT, color=TEXT, size=13),
        paper_bgcolor=SURFACE,
        plot_bgcolor=SURFACE,
        colorway=[YEAR_COLORS[2020], YEAR_COLORS[2021]],
        title=dict(x=0, xanchor="left", font=dict(size=17, color=TEXT)),
        xaxis=_axis, yaxis=_axis,
        legend=dict(orientation="h", yanchor="bottom", y=1.0, x=0, xanchor="left",
                    font=dict(color=TEXT_2, size=12), bgcolor="rgba(0,0,0,0)",
                    title=dict(text="")),
        hoverlabel=dict(bgcolor="white", bordercolor=AXIS, font=dict(color=TEXT, family=FONT)),
        hovermode="closest",
        margin=dict(l=70, r=30, t=90, b=60),
    ),
    data=dict(
        scatter=[go.Scatter(line=dict(width=2), marker=dict(size=8, line=dict(width=2, color=SURFACE)))],
        bar=[go.Bar(marker=dict(line=dict(width=0)))],
    ),
)
pio.templates.default = "week7"

# Keep one headless Chrome open for all PNG exports (much faster than
# starting a new browser for every image).
try:
    import kaleido
    kaleido.start_sync_server(silence_warnings=True)
except Exception:  # older kaleido: fall back to one browser per export
    pass


def title(main: str, sub: str | None = None) -> dict:
    """Two-line chart title: the finding first, the context underneath."""
    text = main if sub is None else f"{main}<br><span style='font-size:13px;color:{TEXT_2}'>{sub}</span>"
    return dict(text=text)


def color(year: int) -> str:
    return YEAR_COLORS.get(year, OTHER_COLOR)


def end_labels(fig: go.Figure, series: dict, row=None, col=None, fmt="{name}", xshift=6,
               log: bool = False, min_gap: float = 0.045):
    """Direct label at the right end of each line. ``series`` maps name -> (x, y).

    Labels closer than ``min_gap`` (a fraction of the plotted y span) are
    pushed apart so they never overlap. With ``log=True`` the positions are
    handled in log10 units, which is how Plotly places annotations on a log axis.
    """
    import numpy as np

    ys_all = [np.asarray(t.y, dtype=float) for t in fig.data if t.y is not None]
    ys_all = np.concatenate([v[np.isfinite(v)] for v in ys_all]) if ys_all else np.array([0.0, 1.0])
    if log:
        ys_all = np.log10(ys_all[ys_all > 0])
    span = float(ys_all.max() - ys_all.min()) or 1.0
    gap = min_gap * span
    items = sorted(((np.log10(y) if log else y, name, x) for name, (x, y) in series.items()))
    placed = []
    for y, name, x in items:
        if placed and y - placed[-1][0] < gap:
            y = placed[-1][0] + gap
        placed.append((y, name, x))
    for y, name, x in placed:
        kw = dict(row=row, col=col) if row is not None else {}
        fig.add_annotation(x=x, y=y, text=fmt.format(name=name), showarrow=False, xanchor="left",
                           xshift=xshift, font=dict(size=11, color=TEXT), **kw)
    return fig


def save(fig: go.Figure, name: str, width: int = 1000, height: int = 560, show: bool = True):
    """Write ``name``.png (static, 2x) and ``name``.html (interactive), then show the PNG.

    The notebook displays the static PNG rather than the live figure so that it
    renders on GitHub (which strips Plotly's JavaScript) and stays small. The
    interactive version, with hover values, is the HTML file.
    """
    VIS_DIR.mkdir(exist_ok=True)
    HTML_DIR.mkdir(exist_ok=True)
    has_legend = fig.layout.showlegend is not False and any(
        t.showlegend is not False and t.name for t in fig.data)
    top = 125 if has_legend else 95
    if fig.layout.annotations and any(a.yref == "paper" and (a.y or 0) >= 1 for a in fig.layout.annotations):
        top += 20  # room for subplot titles
    # Long category labels (survey statements, industries) must never be clipped
    fig.update_yaxes(automargin=True)
    fig.update_xaxes(automargin=True)
    fig.update_layout(
        width=width, height=height, margin_t=top,
        title=dict(yref="container", y=1 - 26 / height, yanchor="top", x=0.012, xref="container"),
        legend=dict(yref="container", y=1 - 84 / height, yanchor="top", traceorder="normal"),
    )
    with warnings.catch_warnings():
        # plotly passes browser options that kaleido's shared server ignores; harmless, so not shown
        warnings.filterwarnings("ignore", message="The kopts argument is ignored", category=UserWarning)
        fig.write_image(VIS_DIR / f"{name}.png", width=width, height=height, scale=2)
    html = fig.to_html(include_plotlyjs="cdn", full_html=True,
                       config={"displaylogo": False, "responsive": True})
    (HTML_DIR / f"{name}.html").write_text(html, encoding="utf-8")
    if show:
        from IPython.display import Image, display
        display(Image(filename=str(VIS_DIR / f"{name}.png"), width=width))
    return fig


# Matplotlib style for diagnostic plots
MPL_RC = {
    "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE,
    "axes.edgecolor": AXIS, "axes.labelcolor": TEXT_2, "axes.titlecolor": TEXT,
    "axes.titlesize": 11, "axes.titleweight": "normal", "axes.titlelocation": "left",
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8,
    "axes.spines.top": False, "axes.spines.right": False,
    "xtick.color": TEXT_2, "ytick.color": TEXT_2, "font.size": 9.5,
    "font.family": "sans-serif", "lines.linewidth": 1.4,
    "axes.prop_cycle": mpl.cycler(color=[YEAR_COLORS[2020], YEAR_COLORS[2021]]),
    "figure.dpi": 110, "savefig.dpi": 200, "savefig.bbox": "tight",
}
mpl.rcParams.update(MPL_RC)


def save_mpl(fig, name: str):
    VIS_DIR.mkdir(exist_ok=True)
    fig.savefig(VIS_DIR / f"{name}.png")
    return fig
