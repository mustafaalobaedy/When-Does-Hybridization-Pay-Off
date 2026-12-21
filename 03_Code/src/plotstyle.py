"""Shared figure style: dark text, recessive grid, validated categorical palette, 600 dpi."""
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

AUTHOR = "Mustafa Muwafak Alobaedy"
INK, INK2, GRID = "#0b0b0b", "#3a3936", "#d9d8d4"
SERIES = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6250d6", "#e34948"]
MARKERS = ["o", "s", "^", "D", "v", "P", "X", "*"]
BLUES = ["#cde2fb", "#9ec5f4", "#6da7ec", "#3987e5", "#256abf", "#184f95", "#0d366b"]
DIVERGING_NEG, DIVERGING_MID, DIVERGING_POS = "#d95926", "#f2f1ee", "#1c5cab"


def font():
    """Liberation Sans (Linux) or Arial (Windows/macOS): same metrics, so the layout does not change."""
    from matplotlib import font_manager
    names = {f.name for f in font_manager.fontManager.ttflist}
    return next((f for f in ("Liberation Sans", "Arial") if f in names), "DejaVu Sans")


def apply():
    sans = font()
    plt.rcParams.update({
        "font.family": sans, "font.size": 9, "axes.titlesize": 10, "axes.labelsize": 9,
        "xtick.labelsize": 8, "ytick.labelsize": 8, "legend.fontsize": 8,
        "text.color": INK, "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK,
        "axes.edgecolor": INK2, "axes.linewidth": 0.8, "axes.grid": True, "grid.color": GRID,
        "grid.linewidth": 0.6, "axes.axisbelow": True, "axes.spines.top": False,
        "axes.spines.right": False, "legend.frameon": False, "lines.linewidth": 2,
        "savefig.dpi": 600, "savefig.bbox": "tight", "figure.facecolor": "white",
        "axes.facecolor": "white", "pdf.fonttype": 42, "mathtext.fontset": "custom", "mathtext.rm": sans,
    })


def metadata(path, title=None):
    """File metadata naming the author as author and creator (None removes matplotlib's default entry)."""
    meta = {"Author": AUTHOR, **({"Title": title} if title else {})}
    if path.endswith(".pdf"):
        return {**meta, "Creator": AUTHOR, "Producer": None}
    return {**meta, "Software": None}


def save(fig, path):
    fig.savefig(path, facecolor="white", metadata=metadata(path))
    # Vector copy for submission (Elsevier asks for EPS/PDF or >= 1000 dpi for line art).
    pdf = os.path.splitext(path)[0] + ".pdf"
    fig.savefig(pdf, facecolor="white", metadata=metadata(pdf))
    # EPS, the vector format preferred by Springer, with embedded TrueType (Type 42) fonts.
    with plt.rc_context({"ps.fonttype": 42}):
        fig.savefig(os.path.splitext(path)[0] + ".eps", facecolor="white")
    plt.close(fig)
