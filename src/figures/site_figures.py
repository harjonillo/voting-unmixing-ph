"""Print versions of the static site's figures.

Every figure here redraws one card of the site (``web/app.js``) with
matplotlib, from the same baked dataset the site loads (``site/data``, written
by ``scripts/build_static.py``), so a figure in a notebook or in the paper shows
exactly what the site shows. Colors are the site's own: they are read from the
manifest's ``theme`` (the archetype palette, the sequential and diverging
ramps), and an archetype keeps the lineage color slot the site gives it at
every p.

Sizes follow journal conventions: figures are 3.5 in (one column) or 7.2 in
(two columns) wide, text is 7 to 8 pt at that size, and ``save`` writes a vector
PDF (embedded TrueType fonts) and a 300 dpi PNG.

Typical use in a notebook::

    from src.figures import site_figures as sf
    sf.use_paper_style()
    site = sf.Site()                       # MVSA, per ballot where a year has it
    fig = sf.loadings_grid(site, ["2013", "2016", "2019", "2022", "2025"], p=4)
    sf.save(fig, "03_archetypes", "loadings_mvsa_p4")

Run ``python scripts/build_static.py`` first; ``Site`` raises with that
instruction when ``site/data/manifest.json`` is missing.
"""

from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap, to_rgb
from matplotlib.lines import Line2D
from matplotlib.patches import FancyBboxPatch, PathPatch, Patch
from matplotlib.path import Path as MplPath

from src.config import REPO_ROOT
from src.theme import ARCH_PALETTE, DIVERGING_RAMP, SEQUENTIAL_RAMP

SITE_DATA = REPO_ROOT / "site" / "data"
FIG_ROOT = REPO_ROOT / "figures"
YEARS = ["2013", "2016", "2019", "2022", "2025"]

# The site's palettes (src/theme.py), for notebook figures that do not read the
# baked manifest. `site_seq` and `site_div` are registered as colormap names.
CATEGORICAL = list(ARCH_PALETTE)
SAVE_DPI = 300

# Page widths in inches (Elsevier: 90 mm and 190 mm).
COL1, COL2 = 3.54, 7.48

# UI chrome colors of the site (web/app.js, web/styles.css).
INK, INK_2, INK_MUTED = "#0b0b0b", "#52514e", "#6b6a65"
GRID, ZERO, AXIS_LINE, WHISKER = "#efeee9", "#a8a7a0", "#c3c2b7", "#3a3936"
FALLBACK_COLOR = "#8c8b85"
PURITY_GRAY = "#a8a7a0"
NNDSVD_COLOR = "#1f2937"
LINEAGE_SHADES = ["#cfcec8", "#9b9a94", "#5f5e5a", "#0b0b0b"]
LINEAGE_SIM_FLOOR = 0.25
CLOUD_RAMP = ["#d4d3cc", "#33322f"]  # precinct density, light = few precincts
TURNOUT_RAMP = [
    "#f4f3ef", "#dddcd5", "#c3c2b9", "#a5a49c", "#86857e", "#686761", "#4a4945", "#2b2a28",
]  # fmt: skip
METRICS = {
    "cos12": "cosine (top 12)", "cos": "cosine (full)", "spearman": "Spearman r",
    "wtau": "weighted tau", "rbo": "RBO", "jac12": "Jaccard (top 12)",
}  # fmt: skip
ORDER_ARMS = {
    "B": dict(label="shuffled precinct order", fill="#6b6a65", median="#ffffff", dx=-0.17),
    "C": dict(label="varying seed", fill="#ecebe6", median=INK, dx=0.17),
}
METHOD_MARKERS = {"VCA": "^", "MVSA": "o", "NMF": "s"}
UNITS = {
    "ballot": dict(loading="vote/ballot", abundance="share of ballots", rmse="vote/ballot"),
    "vote_sum": dict(loading="vote/vote", abundance="share of votes", rmse="vote/vote"),
}


def _register_cmaps() -> None:
    for name, colors in (("site_seq", SEQUENTIAL_RAMP), ("site_div", DIVERGING_RAMP)):
        for nm, cs in ((name, colors), (name + "_r", colors[::-1])):
            if nm not in mpl.colormaps:
                mpl.colormaps.register(LinearSegmentedColormap.from_list(nm, cs))


def _base_style() -> None:
    """What every figure of the project shares: seaborn's whitegrid, the site's
    categorical palette as the color cycle, the site's ink and grid colors, no
    top or right spines, 300 dpi tight-bbox saves with embedded TrueType fonts."""
    import seaborn as sns

    _register_cmaps()
    sns.set_style("whitegrid")
    mpl.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": ["Instrument Sans", "Helvetica Neue", "Helvetica", "Arial",
                            "DejaVu Sans"],
        "axes.prop_cycle": mpl.cycler(color=CATEGORICAL),
        "image.cmap": "site_seq",
        "axes.edgecolor": AXIS_LINE, "axes.labelcolor": INK_2, "text.color": INK,
        "axes.titlecolor": INK, "xtick.color": INK_MUTED, "ytick.color": INK_MUTED,
        "axes.linewidth": 0.6, "xtick.major.width": 0.6, "ytick.major.width": 0.6,
        "xtick.major.size": 2.5, "ytick.major.size": 2.5,
        "xtick.bottom": True, "ytick.left": True,
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6,
        "axes.axisbelow": True, "axes.titleweight": "regular",
        "legend.frameon": False,
        "savefig.dpi": SAVE_DPI, "savefig.bbox": "tight", "savefig.pad_inches": 0.04,
        "pdf.fonttype": 42, "ps.fonttype": 42,
        "figure.facecolor": "white", "axes.facecolor": "white",
    })  # fmt: skip


def use_notebook_style() -> None:
    """The shared style at screen size, for a notebook's own figures."""
    _base_style()
    mpl.rcParams.update({
        "font.size": 8.5, "axes.titlesize": 9, "axes.labelsize": 8.5,
        "xtick.labelsize": 8, "ytick.labelsize": 8, "legend.fontsize": 8,
        "figure.titlesize": 10, "axes.titlepad": 6, "lines.linewidth": 1.5,
        "figure.dpi": 110,
    })  # fmt: skip


def use_paper_style() -> None:
    """The shared style at print size (figures drawn at the journal's column
    widths): small text, thinner lines."""
    _base_style()
    mpl.rcParams.update({
        "font.size": 7, "axes.titlesize": 8, "axes.labelsize": 7,
        "xtick.labelsize": 6.5, "ytick.labelsize": 6.5, "legend.fontsize": 6.5,
        "figure.titlesize": 8, "axes.titlepad": 4, "lines.linewidth": 1.2,
        "figure.dpi": 110,
    })  # fmt: skip


def save(fig, folder: str, name: str, show_path: bool = True) -> None:
    """Write ``figures/<folder>/<name>.pdf`` and a 300 dpi ``.png``."""
    out = FIG_ROOT / folder
    out.mkdir(parents=True, exist_ok=True)
    for ext in ("pdf", "png"):
        fig.savefig(out / f"{name}.{ext}")
    if show_path:
        print("saved", (out / name).relative_to(REPO_ROOT), "(.pdf, .png)")


# --------------------------------------------------------------------- data
@lru_cache(maxsize=None)
def _read(path: str):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _cap(s: str) -> str:
    return s[:1].upper() + s[1:]


def arch_index(col: str) -> int:
    return int(col.split("_")[1])


def split_label(label: str) -> tuple[str, str]:
    """'Dela Rosa, Bato (PDPLBN) [3]' -> ('Dela Rosa, Bato', 'PDPLBN [3]')."""
    party = re.search(r"\(([^)]*)\)", label)
    rank = re.search(r"\[(\d+)\]", label)
    name = re.sub(r"\s*\([^)]*\)|\s*\[\d+\]", "", label).strip()
    tag = " ".join(x for x in (party.group(1) if party else "", f"[{rank.group(1)}]" if rank else "") if x)
    return name, tag


def party_of(label: str) -> str:
    m = re.search(r"\(([^)]*)\)", label)
    return m.group(1) if m else "—"


class Site:
    """The site's baked dataset for one extraction method.

    Parameters
    ----------
    method : {'mvsa', 'nmf', 'vca'}
    norm : {'ballot', 'vote_sum'} or None
        Normalization family. ``None`` uses per ballot for every year that has
        it and per vote otherwise (no such year since 2026-12-19), which is what the site shows by
        default.
    """

    def __init__(self, method: str = "mvsa", norm: str | None = None, data: Path = SITE_DATA):
        self.data = Path(data)
        man = self.data / "manifest.json"
        if not man.exists():
            raise FileNotFoundError(
                f"{man} not found. Run `python scripts/build_static.py` first."
            )
        self.manifest = _read(str(man))
        self.method, self.norm = method, norm
        self.theme = self.manifest["theme"]
        self.palette = list(self.theme["categorical"])
        self.sequential = [c for _, c in self.theme["sequential"]]
        self.diverging = [c for _, c in self.theme["diverging"]]
        self.method_label = self.manifest["methods"][method]["label"]

    # -- which run
    def norm_for(self, year: str) -> str:
        runs = self.manifest["methods"][self.method]["norms"]
        if self.norm is not None:
            if year not in runs[self.norm]["years"]:
                raise KeyError(f"{year} has no {self.norm} run for {self.method}")
            return self.norm
        return "ballot" if year in runs["ballot"]["years"] else "vote_sum"

    def for_method(self, method: str) -> "Site":
        return Site(method, self.norm, self.data)

    def base(self, year: str) -> Path:
        b = self.manifest["methods"][self.method]["norms"][self.norm_for(year)]["base"]
        return self.data / b if b else self.data

    def proj_base(self, year: str) -> Path:
        """Projections are per normalization, shared by the methods."""
        b = self.manifest["methods"]["mvsa"]["norms"][self.norm_for(year)]["base"]
        return self.data / b if b else self.data

    def meta(self, year: str) -> dict:
        n = self.norm_for(year)
        return self.manifest["methods"][self.method]["norms"][n]["years_meta"][year]

    def units(self, year: str) -> dict:
        return UNITS[self.norm_for(year)]

    def json(self, year: str, rel: str):
        return _read(str(self.base(year) / rel))

    def has(self, year: str, rel: str) -> bool:
        return (self.base(year) / rel).exists()

    # -- colors
    def color(self, col: str) -> str:
        i = arch_index(col)
        return self.palette[i] if i < len(self.palette) else FALLBACK_COLOR

    def ramp(self, col: str) -> LinearSegmentedColormap:
        """The site's map ramp in an archetype's hue (pale tint to dark shade)."""
        c = np.array(to_rgb(self.color(col)))
        white, black = np.ones(3), np.zeros(3)
        mix = lambda a, b, t: a + (b - a) * t  # noqa: E731
        stops = [(0, mix(c, white, 0.92)), (0.25, mix(c, white, 0.6)), (0.55, c),
                 (0.8, mix(c, black, 0.3)), (1, mix(c, black, 0.55))]  # fmt: skip
        return LinearSegmentedColormap.from_list(f"ramp_{col}", stops)

    def p_colors(self, ps) -> list[str]:
        start = max(0, len(self.sequential) - len(ps))
        return [self.sequential[min(len(self.sequential) - 1, start + i)] for i in range(len(ps))]

    # -- the archetypes at one p, named and colored by lineage slot
    def lineage(self, year: str) -> dict:
        return self.json(year, f"lineage/{year}.json")

    def view(self, year: str, p: int, level: str = "province", weighted: bool = True) -> dict:
        """What the site shows for (year, p): loadings and per-unit abundances,
        with archetype k renamed to its lineage slot ``arch_<slot>``.

        Returns a dict with ``cols`` (slot columns, sorted), ``loadings`` and
        ``loadings_std`` (candidates x cols), ``records`` and ``records_std``
        (units x cols, indexed by unit id), ``alliances`` (list per candidate),
        ``n_trials``.
        """
        sw = self.json(year, f"sweep/{year}_p{p}.json")
        slot = {f"arch_{n['k']}": f"arch_{n['color_slot']}"
                for n in self.lineage(year)["nodes"] if n["p"] == p}  # fmt: skip
        ren = {c: slot.get(c, c) for c in sw["arch_cols"]}
        cols = sorted(ren.values(), key=arch_index)
        cand = sw["candidates"]
        load = pd.DataFrame(sw["loadings_mean"], index=cand).rename(columns=ren)[cols]
        std = pd.DataFrame(sw["loadings_std"], index=cand).rename(columns=ren)[cols]
        lv = sw["levels"][level]["w" if weighted else "u"]
        rec = pd.DataFrame(lv["mean"]).set_index("id").rename(columns=ren)[cols]
        rec_std = pd.DataFrame(lv["std"]).set_index("id").rename(columns=ren)[cols]
        nn = sw.get("loadings_nndsvd")
        nn = pd.DataFrame(nn, index=cand).rename(columns=ren)[cols] if nn else None
        return dict(year=year, p=p, level=level, cols=cols, loadings=load, loadings_std=std,
                    loadings_nndsvd=nn,
                    records=rec, records_std=rec_std, alliances=sw.get("alliance_list"),
                    n_trials=self.meta(year).get("sweep_trials"))  # fmt: skip

    @lru_cache(maxsize=None)
    def geo(self, year: str, level: str = "province"):
        import geopandas as gpd

        name = f"{year}_region" if level == "region" else level
        g = gpd.read_file(self.data / "geo" / f"{name}.geojson")
        if "id" not in g.columns:
            ids = [f.get("id") for f in _read(str(self.data / "geo" / f"{name}.geojson"))["features"]]
            g["id"] = ids
        return g


# ------------------------------------------------------------------ helpers
def _nice_step(span: float) -> float:
    if not span > 0:
        return 1.0
    base = 10 ** np.floor(np.log10(span / 5))
    for m in (1, 2, 2.5, 5, 10):
        if span / (m * base) <= 5:
            return m * base
    return 10 * base


def _domain(lo: float, hi: float, max_ticks: int = 5) -> tuple[float, float, float]:
    """Axis range rounded out to a tick step, with at most ``max_ticks`` ticks."""
    st = _nice_step(hi - lo)
    a, b = np.floor(lo / st - 1e-9) * st, np.ceil(hi / st - 1e-9) * st
    while (b - a) / st + 1 > max_ticks:
        st *= 2
        a, b = np.floor(lo / st - 1e-9) * st, np.ceil(hi / st - 1e-9) * st
    return a, b, st


def _hysime_line(ax, k, ps, label=True):
    if k and min(ps) <= k <= max(ps):
        ax.axvline(k, color="#8a8984", lw=0.7, ls=(0, (4, 3)), zorder=1)
        if label:
            ax.annotate(f"HySime k = {k}", (k, 1), xycoords=("data", "axes fraction"),
                        xytext=(0, 2), textcoords="offset points", ha="center", va="bottom",
                        fontsize=6, color=INK_2)  # fmt: skip


def _panel_label(ax, text, **kw):
    ax.annotate(text, (0, 1), xycoords="axes fraction", xytext=(0, 3),
                textcoords="offset points", ha="left", va="bottom", fontsize=7.5,
                color=INK, **kw)  # fmt: skip


def _rasterize_maps(fig) -> None:
    """Draw map polygons as an image inside the PDF (text stays vector): several
    thousand province or municipality outlines per figure otherwise make the file
    tens of megabytes."""
    for ax in fig.axes:
        for coll in ax.collections:
            coll.set_rasterized(True)


# ----------------------------------------------------------------- loadings
def _loadings_axis(ax, site, view, col, top_n, xlim, step, names=True, tag=True, nndsvd=False):
    v = view["loadings"][col].sort_values(ascending=False).head(top_n)
    sd = view["loadings_std"][col].reindex(v.index)
    y = np.arange(len(v))[::-1]
    ax.barh(y, v.values, height=0.58, color=site.color(col), zorder=3)
    ax.errorbar(v.values, y, xerr=sd.values, fmt="none", ecolor=WHISKER, elinewidth=0.7,
                capsize=1.3, capthick=0.7, zorder=4)  # fmt: skip
    if nndsvd and view.get("loadings_nndsvd") is not None:
        nn = view["loadings_nndsvd"][col].reindex(v.index)
        ax.plot(nn.values, y, color=NNDSVD_COLOR, lw=0.6, ls=(0, (1, 1.5)), marker="o", ms=2.2,
                mec="white", mew=0.3, zorder=5)  # fmt: skip
    ax.axvline(0, color=ZERO, lw=0.6, zorder=2)
    ax.set_xlim(*xlim)
    ax.set_xticks(np.arange(xlim[0], xlim[1] + step / 2, step))
    ax.xaxis.set_major_formatter(mpl.ticker.FuncFormatter(lambda t, _: f"{t:g}"))
    ax.set_ylim(-0.6, len(v) - 0.4)
    ax.set_yticks(y)
    if names:
        labs = []
        for lab in v.index:
            n, t = split_label(lab)
            labs.append(f"{n}  {t}" if tag else n)
        ax.set_yticklabels(labs, fontsize=5.6, color=INK)
    else:
        ax.set_yticklabels([])
    ax.tick_params(axis="y", length=0, pad=2)
    ax.grid(axis="y", visible=False)
    ax.spines["left"].set_visible(False)


def loadings_grid(site: Site, years, p: int = 4, top_n: int = 12, shared_x: bool = True,
                  width: float = COL2, row_height: float | None = None, tag: bool = True,
                  nndsvd: bool = False):
    """Candidate loadings per archetype (the site's "Candidate weights per
    endmember" card): one row per year, one panel per archetype, the top
    ``top_n`` candidates by loading, bars = trial mean, whiskers = 1 SD.

    Archetype colors and numbers are the site's lineage slots; they are not
    comparable across years. ``nndsvd=True`` (NMF only) overlays the deterministic
    NNDSVD-initialized run as dark dots, as the site does.
    """
    years = [years] if isinstance(years, str) else list(years)
    views = [site.view(y, p) for y in years]
    row_height = row_height or (0.105 * top_n + 0.55)
    fig, axes = plt.subplots(len(years), p, figsize=(width, row_height * len(years)),
                             squeeze=False)  # fmt: skip
    for r, (y, v) in enumerate(zip(years, views)):
        tops = [v["loadings"][c].sort_values(ascending=False).head(top_n) for c in v["cols"]]
        sds = [v["loadings_std"][c].reindex(t.index) for c, t in zip(v["cols"], tops)]
        lo = min(0, min((t - s).min() for t, s in zip(tops, sds)))
        hi = max((t + s).max() for t, s in zip(tops, sds))
        if nndsvd and v.get("loadings_nndsvd") is not None:
            nns = [v["loadings_nndsvd"][c].reindex(t.index) for c, t in zip(v["cols"], tops)]
            lo, hi = min(lo, min(n.min() for n in nns)), max(hi, max(n.max() for n in nns))
        for j, c in enumerate(v["cols"]):
            if shared_x:
                a, b, st = _domain(lo, hi, 4)
            else:
                a, b, st = _domain(min(0, (tops[j] - sds[j]).min()), (tops[j] + sds[j]).max(), 4)
            ax = axes[r, j]
            _loadings_axis(ax, site, v, c, top_n, (a, b), st, tag=tag, nndsvd=nndsvd)
            ax.set_title(f"Archetype {arch_index(c)}", color=site.color(c), fontsize=7,
                         loc="left", fontweight="bold")  # fmt: skip
            if j == 0:
                ax.annotate(y, (0, 1), xycoords="axes fraction", xytext=(-4, 3),
                            textcoords="offset points", ha="right", va="bottom",
                            fontsize=8, fontweight="bold", color=INK)  # fmt: skip
            # units differ between years (per ballot / per vote), so every row says its own
            ax.set_xlabel(f"loading ({site.units(y)['loading']})", fontsize=6, labelpad=1.5)
    fig.tight_layout(h_pad=0.9, w_pad=0.6)
    return fig


# --------------------------------------------------------------------- maps
def abundance_maps(site: Site, years, p: int = 4, level: str = "province",
                   quantity: str = "mean", fixed_range: bool = False, width: float = COL2,
                   panel_height: float = 1.75):
    """Mean abundance per unit (the site's map): rows = years, columns =
    archetypes, each map in its archetype's hue. ``quantity='std'`` maps the SD
    across the sweep's trials. The color range is per map unless
    ``fixed_range`` (0 to 1)."""
    years = [years] if isinstance(years, str) else list(years)
    fig, axes = plt.subplots(len(years), p, figsize=(width, panel_height * len(years)),
                             squeeze=False)  # fmt: skip
    for r, y in enumerate(years):
        v = site.view(y, p, level)
        g = site.geo(y, level)
        rec = v["records" if quantity == "mean" else "records_std"]
        for j, c in enumerate(v["cols"]):
            ax = axes[r, j]
            gg = g.merge(rec[[c]], left_on="id", right_index=True, how="left")
            vals = gg[c].dropna()
            lo, hi = (0, 1) if fixed_range else (vals.min(), vals.max())
            g.plot(ax=ax, color="#f7f6f3", edgecolor="none")
            gg.dropna(subset=[c]).plot(ax=ax, column=c, cmap=site.ramp(c), vmin=lo, vmax=hi,
                                       edgecolor="white", linewidth=0.12)  # fmt: skip
            ax.set_axis_off()
            ax.set_aspect("equal")
            if r == 0:
                ax.set_title(f"Archetype {arch_index(c)}", color=site.color(c), fontsize=7,
                             fontweight="bold")  # fmt: skip
            if j == 0:
                ax.annotate(y, (0.02, 0.98), xycoords="axes fraction", ha="left", va="top",
                            fontsize=8, fontweight="bold")  # fmt: skip
            cax = ax.inset_axes([0.62, 0.86, 0.34, 0.035])
            cb = fig.colorbar(mpl.cm.ScalarMappable(mpl.colors.Normalize(lo, hi), site.ramp(c)),
                              cax=cax, orientation="horizontal")  # fmt: skip
            cb.outline.set_visible(False)
            cb.set_ticks([lo, hi])
            cb.set_ticklabels([f"{lo:.2f}", f"{hi:.2f}"])
            cax.tick_params(labelsize=5, length=0, pad=1)
    fig.subplots_adjust(left=0.01, right=0.99, top=0.96, bottom=0.01, wspace=0.02, hspace=0.04)
    _rasterize_maps(fig)
    return fig


def dominant_maps(site: Site, years, p: int = 4, level: str = "province",
                  width: float = COL2, panel_height: float = 2.3):
    """Archetype with the highest mean abundance in each unit, one map per year."""
    years = [years] if isinstance(years, str) else list(years)
    fig, axes = plt.subplots(1, len(years), figsize=(width, panel_height), squeeze=False)
    for ax, y in zip(axes[0], years):
        v = site.view(y, p, level)
        g = site.geo(y, level)
        dom = v["records"].dropna(how="all").idxmax(axis=1).rename("dom")
        gg = g.merge(dom, left_on="id", right_index=True, how="left")
        g.plot(ax=ax, color="#f7f6f3", edgecolor="none")
        for c in v["cols"]:
            sel = gg[gg["dom"] == c]
            if len(sel):
                sel.plot(ax=ax, color=site.color(c), edgecolor="white", linewidth=0.12)
        ax.set_axis_off()
        ax.set_title(y, fontsize=8, fontweight="bold")
        ax.legend(handles=[Patch(color=site.color(c), label=f"A{arch_index(c)}") for c in v["cols"]],
                  loc="upper right", fontsize=5.5, handlelength=0.9, handleheight=0.8,
                  borderpad=0, labelspacing=0.25, handletextpad=0.4)  # fmt: skip
    fig.subplots_adjust(left=0.01, right=0.99, top=0.92, bottom=0.01, wspace=0.02)
    _rasterize_maps(fig)
    return fig


def turnout_maps(site: Site, years, level: str = "province", width: float = COL2,
                 panel_height: float = 2.3):
    """Turnout per unit (voters who voted / registered voters), for the years
    whose files have both counts."""
    years = [y for y in ([years] if isinstance(years, str) else years)
             if any(r.get("turnout") is not None
                    for r in site.json(y, f"values/{y}_{level}_w.json")["records"])]  # fmt: skip
    cmap = LinearSegmentedColormap.from_list("turnout", TURNOUT_RAMP)
    fig, axes = plt.subplots(1, len(years), figsize=(width, panel_height), squeeze=False)
    for ax, y in zip(axes[0], years):
        rec = pd.DataFrame(site.json(y, f"values/{y}_{level}_w.json")["records"]).set_index("id")
        g = site.geo(y, level).merge(rec[["turnout"]], left_on="id", right_index=True, how="left")
        lo, hi = g["turnout"].min(), g["turnout"].max()
        g.plot(ax=ax, color="#f7f6f3", edgecolor="none")
        g.dropna(subset=["turnout"]).plot(ax=ax, column="turnout", cmap=cmap, vmin=lo, vmax=hi,
                                          edgecolor="white", linewidth=0.12)  # fmt: skip
        ax.set_axis_off()
        ax.set_title(y, fontsize=8, fontweight="bold")
        cax = ax.inset_axes([0.6, 0.9, 0.36, 0.03])
        cb = fig.colorbar(mpl.cm.ScalarMappable(mpl.colors.Normalize(lo, hi), cmap), cax=cax,
                          orientation="horizontal")  # fmt: skip
        cb.outline.set_visible(False)
        cb.set_ticks([lo, hi])
        cb.set_ticklabels([f"{lo:.0f}%", f"{hi:.0f}%"])
        cax.tick_params(labelsize=5.5, length=0, pad=1)
    fig.subplots_adjust(left=0.01, right=0.99, top=0.92, bottom=0.01, wspace=0.02)
    _rasterize_maps(fig)
    return fig


# ------------------------------------------------------- party / alliance mix
def mixing_table(site: Site, year: str, p: int = 4, by: str = "alliance") -> pd.DataFrame:
    """Summed loadings per party or alliance (rows) and archetype (columns),
    most prominent group first. A candidate on several slates counts under each."""
    v = site.view(year, p)
    load = v["loadings"]
    rows = []
    for i, lab in enumerate(load.index):
        if by == "alliance":
            groups = (v["alliances"][i] if v["alliances"] else None) or ["Independent / none"]
        else:
            groups = [party_of(lab)]
        for g in groups:
            rows.append((g, i))
    df = pd.DataFrame(rows, columns=["group", "i"])
    out = df.groupby("group")["i"].apply(lambda ix: load.iloc[list(ix)].sum()).unstack()
    out["n"] = df.groupby("group").size()
    return out.loc[out[v["cols"]].sum(axis=1).sort_values(ascending=False).index]


def mixing_matrix(site: Site, years, p: int = 4, by: str = "alliance", max_rows: int = 8,
                  ncols: int = 3, width: float = COL2, cell_height: float = 0.17,
                  label_chars: int = 30):
    """Party / alliance mixing (the site's matrix): summed loadings per group
    and archetype, on the site's diverging ramp scaled by the table's largest
    absolute value with square-root easing. One panel per year; the number in
    parentheses is the group's candidates in the data."""
    years = [years] if isinstance(years, str) else list(years)
    tabs = [mixing_table(site, y, p, by).head(max_rows) for y in years]
    ncols = min(ncols, len(years))
    nrows = int(np.ceil(len(years) / ncols))
    nrow = max(len(t) for t in tabs)
    fig, axes = plt.subplots(nrows, ncols, squeeze=False,
                             figsize=(width, nrows * (cell_height * nrow + 0.5)))  # fmt: skip
    cmap = LinearSegmentedColormap.from_list("div", site.diverging)
    for ax in axes.flat[len(years):]:
        ax.set_visible(False)
    for ax, y, t in zip(axes.flat, years, tabs):
        cols = [c for c in t.columns if c != "n"]
        z = t[cols].to_numpy(float)
        m = max(1e-12, np.abs(z).max())
        shade = np.sign(z) * np.sqrt(np.abs(z) / m)
        ax.imshow(shade, cmap=cmap, vmin=-1, vmax=1, aspect="auto",
                  extent=(-0.5, len(cols) - 0.5, len(t) - 0.5, -0.5))  # fmt: skip
        ax.set_ylim(nrow - 0.5, -0.5)  # same row height in every panel
        digits = 1 if m >= 10 else 2 if m >= 1 else 3
        for (i, j), val in np.ndenumerate(z):
            ax.text(j, i, f"{val:.{digits}f}".replace("-", "\u2212"), ha="center", va="center",
                    fontsize=5.6, color="white" if abs(shade[i, j]) > 0.6 else INK)  # fmt: skip
        ax.set_xticks(range(len(cols)))
        ax.set_xticklabels([f"A{arch_index(c)}" for c in cols], fontsize=6.5, fontweight="bold")
        for tl, c in zip(ax.get_xticklabels(), cols):
            tl.set_color(site.color(c))
        ax.xaxis.tick_top()
        ax.set_yticks(range(len(t)))
        short = lambda g: g if len(g) <= label_chars else g[: label_chars - 1] + "\u2026"  # noqa: E731
        ax.set_yticklabels([f"{short(g)} ({n})" for g, n in zip(t.index, t["n"])],
                           fontsize=5.8, color=INK)  # fmt: skip
        ax.tick_params(length=0, pad=2)
        ax.grid(False)
        for s in ax.spines.values():
            s.set_visible(False)
        ax.set_title(y, fontsize=8, fontweight="bold", loc="left", pad=11)
    fig.tight_layout(w_pad=1.0, h_pad=0.8)
    return fig


# ---------------------------------------------------- abundance distributions
def abundance_distributions(site: Site, years, p: int = 4, level: str = "municipality",
                            bins: int = 20, share: bool = True, width: float = COL2,
                            row_height: float = 1.05):
    """Distribution of each archetype's abundance across units (the site's
    "Abundance distributions" tab): rows = years, columns = archetypes; the
    dashed line is the median over units."""
    years = [years] if isinstance(years, str) else list(years)
    fig, axes = plt.subplots(len(years), p, figsize=(width, row_height * len(years)),
                             squeeze=False, sharex=True)  # fmt: skip
    edges = np.linspace(0, 1, bins + 1)
    for r, y in enumerate(years):
        v = site.view(y, p, level)
        top = 0
        for j, c in enumerate(v["cols"]):
            ax = axes[r, j]
            x = v["records"][c].dropna().to_numpy()
            w = np.full(len(x), 1 / len(x)) if share else None
            h, _, _ = ax.hist(x, bins=edges, weights=w, color=site.color(c), edgecolor="white",
                              linewidth=0.3, zorder=3)  # fmt: skip
            top = max(top, h.max())
            ax.axvline(np.median(x), color=INK, lw=0.7, ls=(0, (3, 2)), zorder=4)
            ax.set_xlim(0, 1)
            ax.set_xticks([0, 0.5, 1])
            ax.set_xticklabels(["0", "0.5", "1"])
            ax.grid(axis="x", visible=False)
            if r == 0:
                ax.set_title(f"Archetype {arch_index(c)}", color=site.color(c), fontsize=7,
                             fontweight="bold")  # fmt: skip
            if j == 0:
                ax.set_ylabel(f"{y}\n" + ("share of units" if share else "units"), color=INK)
                ax.annotate(site.units(y)["abundance"], (0.98, 0.94), xycoords="axes fraction",
                            ha="right", va="top", fontsize=5.5, color=INK_MUTED)  # fmt: skip
            if r == len(years) - 1:
                ax.set_xlabel("abundance")
        for j in range(p):
            axes[r, j].set_ylim(0, top * 1.08)
            if j:
                axes[r, j].set_yticklabels([])
    fig.tight_layout(h_pad=0.5, w_pad=0.5)
    return fig


# ------------------------------------------------------------------ lineage
def lineage_network(site: Site, year: str, metric: str = "jac12", n_top: int = 3,
                    p_max: int = 7, fixed_shades: bool = True, width: float = COL2,
                    height: float = 4.2):
    """Archetype lineage (the site's network): one column per p, one box per
    archetype listing its top candidates, bordered in its lineage color. Links
    are shaded by the chosen similarity in four equal bins; solid = the
    linear-sum-assignment p to p+1 match, dashed = other pairs at or above 0.25."""
    lin = site.lineage(year)
    ps = [p for p in lin["ps"] if p <= p_max]
    nodes = lin["nodes"]
    by_p = {p: sorted([n for n in nodes if n["p"] == p], key=lambda n: n["color_slot"]) for p in ps}
    idx = {id(n): i for i, n in enumerate(nodes)}
    links = [l for l in lin["links"]
             if nodes[l["source"]]["p"] in ps and nodes[l["target"]]["p"] in ps
             and (l["matched"] or l["sims"][metric] >= LINEAGE_SIM_FLOOR)]  # fmt: skip
    vals = [l["sims"][metric] for l in links]
    lo, hi = (0.0, 1.0) if fixed_shades else (min(vals), max(vals))
    edges = np.linspace(lo, hi, 5)

    fig, ax = plt.subplots(figsize=(width, height))
    ax.set_axis_off()
    bw, line_h = 0.74, 0.115
    bh = line_h * (n_top + 0.9)
    ymax = max(ps)
    pos = {}
    for ci, p in enumerate(ps):
        col = by_p[p]
        span = ymax * (bh + 0.12)
        for r, n in enumerate(col):
            y = span - (r + 0.5) * span / len(col)
            pos[idx[id(n)]] = (ci, y)
    for l in sorted(links, key=lambda l: l["sims"][metric]):
        (x0, y0), (x1, y1) = pos[l["source"]], pos[l["target"]]
        a, b = x0 + bw / 2, x1 - bw / 2
        path = MplPath([(a, y0), ((a + b) / 2, y0), ((a + b) / 2, y1), (b, y1)],
                       [MplPath.MOVETO, MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4])  # fmt: skip
        k = int(np.clip(np.searchsorted(edges, l["sims"][metric], side="right") - 1, 0, 3))
        ax.add_patch(PathPatch(path, fc="none", ec=LINEAGE_SHADES[k],
                               lw=1.1 if l["matched"] else 0.6,
                               ls="-" if l["matched"] else (0, (3, 2)),
                               zorder=2 + k))  # fmt: skip
    for i, (x, y) in pos.items():
        n = nodes[i]
        c = site.color(f"arch_{n['color_slot']}")
        ax.add_patch(FancyBboxPatch((x - bw / 2, y - bh / 2), bw, bh,
                                    boxstyle="square,pad=0", fc="white", ec=c, lw=1.1, zorder=10))  # fmt: skip
        ax.text(x - bw / 2 + 0.03, y + bh / 2 - 0.03, f"A{n['color_slot']}", ha="left", va="top",
                fontsize=5.6, color=c, fontweight="bold", zorder=11)  # fmt: skip
        for t, cand in enumerate(n["top"][:n_top]):
            ax.text(x + bw / 2 - 0.03, y + bh / 2 - 0.03 - t * line_h, cand["name"], ha="right",
                    va="top", fontsize=5.6, color=INK, zorder=11)  # fmt: skip
    top_y = ymax * (bh + 0.12)
    dist = site.json(year, f"distinctness/{year}.json") if site.has(year, f"distinctness/{year}.json") else None
    for ci, p in enumerate(ps):
        txt = f"p = {p}"
        if dist and str(p) in dist["distinct"]:
            txt += f"\nmin d = {dist['distinct'][str(p)][metric]['min']:.2f}"
        ax.text(ci, top_y + 0.06, txt, ha="center", va="bottom", fontsize=6.5, color=INK_2,
                linespacing=1.3)  # fmt: skip
    ax.set_xlim(-bw / 2 - 0.05, len(ps) - 1 + bw / 2 + 0.05)
    ax.set_ylim(-0.02, top_y + 0.4)
    handles = [Line2D([], [], color=LINEAGE_SHADES[k], lw=1.4,
                      label=f"{edges[k]:.2f} to {edges[k + 1]:.2f}") for k in range(4)]  # fmt: skip
    handles += [Line2D([], [], color=WHISKER, lw=1.1, label="matched p to p+1"),
                Line2D([], [], color=WHISKER, lw=0.6, ls=(0, (3, 2)), label="other pair")]
    ax.legend(handles=handles, loc="lower center", bbox_to_anchor=(0.5, -0.07), ncol=6,
              fontsize=6, title=f"link shade: {METRICS[metric]} similarity", title_fontsize=6,
              handlelength=1.8, columnspacing=1.2)  # fmt: skip
    return fig


# ----------------------------------------------------- choosing p: diagnostics
def distinctness_panels(site: Site, years, metric: str = "jac12", stat: str = "min",
                        p_max: int = 10, width: float = COL2, height: float = 1.75,
                        others: bool = True):
    """Archetype distinctness vs p (the site's card): pairwise distance between
    one run's archetypes for every metric, the chosen one drawn thick; dotted,
    right axis: that run's reconstruction RMSE. One panel per year."""
    years = [years] if isinstance(years, str) else list(years)
    fig, axes = plt.subplots(1, len(years), figsize=(width, height), squeeze=False)
    mcol = {m: site.palette[i] for i, m in enumerate(METRICS)}
    for ax, y in zip(axes[0], years):
        d = site.json(y, f"distinctness/{y}.json")
        ps = [p for p in d["ps"] if p <= p_max]
        get = lambda m: [d["distinct"][str(p)][m][stat] for p in ps]  # noqa: E731
        if others:
            for m in METRICS:
                if m != metric:
                    ax.plot(ps, get(m), color=mcol[m], lw=0.7, alpha=0.55)
        ax.plot(ps, get(metric), color=mcol[metric], lw=1.6, marker="o", ms=3.2,
                mec="white", mew=0.6, zorder=5)  # fmt: skip
        ax.set_ylim(0, 1)
        ax.set_yticks([0, 0.25, 0.5, 0.75, 1])
        ax.set_xticks(ps[::2] if len(ps) > 6 else ps)
        ax.grid(axis="x", visible=False)
        _hysime_line(ax, site.meta(y).get("hysime_kf"), ps, label=False)
        ax.set_title(y, fontsize=8, fontweight="bold")
        ax.set_xlabel("archetypes p")
        if ax is axes[0, 0]:
            ax.set_ylabel(f"{stat} pairwise distance")
        else:
            ax.set_yticklabels([])
        if d.get("rmse"):
            r = [d["rmse"].get(str(p)) for p in ps]
            q = max(v for v in r if v is not None) / 4
            mag = 10 ** np.floor(np.log10(q))
            st = next(f * mag for f in (1, 2, 2.5, 5, 10) if f * mag >= q)
            ax2 = ax.twinx()
            ax2.plot(ps, r, color=INK, lw=0.9, ls=(0, (1, 1.5)))
            ax2.set_ylim(0, 4 * st)
            ax2.set_yticks(np.arange(0, 4.5 * st, st))
            ax2.yaxis.set_major_formatter(mpl.ticker.FuncFormatter(lambda t, _: f"{t:g}"))
            ax2.grid(False)
            ax2.spines["right"].set_visible(True)
            ax2.tick_params(labelsize=5.5, pad=1)
            if ax is axes[0, -1]:
                ax2.set_ylabel("RMSE")
    h = [Line2D([], [], color=mcol[metric], lw=1.6, marker="o", ms=3.2, mec="white",
                label=_cap(METRICS[metric]))]  # fmt: skip
    if others:
        h += [Line2D([], [], color=mcol[m], lw=0.9, alpha=0.7, label=_cap(METRICS[m]))
              for m in METRICS if m != metric]  # fmt: skip
    h += [Line2D([], [], color=INK, lw=0.9, ls=(0, (1, 1.5)), label="Reconstruction RMSE"),
          Line2D([], [], color="#8a8984", lw=0.7, ls=(0, (4, 3)), label="HySime k")]
    fig.legend(handles=h, loc="lower center", ncol=len(h), bbox_to_anchor=(0.5, -0.02),
               handlelength=1.8, columnspacing=1.1)  # fmt: skip
    fig.tight_layout(w_pad=0.4, rect=(0, 0.07, 1, 1))
    return fig


def order_sensitivity_panels(site: Site, years, metric: str = "jac12", p_max: int = 7,
                             width: float = COL2, height: float = 1.75):
    """Sensitivity to precinct order (the site's card): matched similarity of
    each trial's archetypes to the reference run, pooled over trials and
    archetypes. Dark boxes = shuffled precinct order, light = varying seed; box =
    quartiles, whiskers to 1.5 IQR, diamond = mean. One panel per year."""
    years = [years] if isinstance(years, str) else list(years)
    fig, axes = plt.subplots(1, len(years), figsize=(width, height), squeeze=False)
    for ax, y in zip(axes[0], years):
        d = site.json(y, f"order_sensitivity/{y}.json")
        keep = [i for i, p in enumerate(d["ps"]) if p <= p_max]
        ps = [d["ps"][i] for i in keep]
        for arm, a in ORDER_ARMS.items():
            data = [d["sims"][arm][metric][i] for i in keep]
            x = np.arange(len(ps)) + a["dx"]
            ax.boxplot(data, positions=x, widths=0.26, patch_artist=True, manage_ticks=False,
                       boxprops=dict(facecolor=a["fill"], edgecolor=WHISKER, linewidth=0.5),
                       medianprops=dict(color=a["median"], linewidth=1.0),
                       whiskerprops=dict(color=WHISKER, linewidth=0.5),
                       capprops=dict(color=WHISKER, linewidth=0.5),
                       flierprops=dict(marker="o", ms=1.2, mfc=WHISKER, mec="none", alpha=0.6),
                       zorder=3)  # fmt: skip
            ax.scatter(x, [np.mean(v) for v in data], marker="D", s=7, fc="white", ec=INK,
                       lw=0.5, zorder=6)  # fmt: skip
        ax.set_xticks(range(len(ps)))
        ax.set_xticklabels(ps)
        ax.set_xlim(-0.6, len(ps) - 0.4)
        ax.set_ylim(-0.05, 1.03)
        ax.set_yticks([0, 0.25, 0.5, 0.75, 1])
        ax.grid(axis="x", visible=False)
        ax.set_title(y, fontsize=8, fontweight="bold")
        ax.set_xlabel("archetypes p")
        if ax is axes[0, 0]:
            ax.set_ylabel(f"matched similarity\n({METRICS[metric]})")
        else:
            ax.set_yticklabels([])
    h = [Patch(fc=a["fill"], ec=WHISKER, lw=0.5, label=_cap(a["label"]))
         for a in ORDER_ARMS.values()]  # fmt: skip
    h.append(Line2D([], [], marker="D", ms=3.5, mfc="white", mec=INK, mew=0.5, ls="none", label="Mean"))
    fig.legend(handles=h, loc="lower center", ncol=3, bbox_to_anchor=(0.5, -0.02))
    fig.tight_layout(w_pad=0.4, rect=(0, 0.07, 1, 1))
    return fig


def rmse_panels(site: Site, years, methods=("mvsa", "nmf", "vca"), width: float = COL2,
                height: float = 1.6):
    """Reconstruction RMSE vs p from the sweeps (trial mean), one panel per
    year, one line per method."""
    years = [years] if isinstance(years, str) else list(years)
    fig, axes = plt.subplots(1, len(years), figsize=(width, height), squeeze=False)
    for ax, y in zip(axes[0], years):
        for m in methods:
            s = site.for_method(m)
            r = s.meta(y).get("sweep_rmse") or {}
            ps = sorted(int(p) for p in r)
            if not ps:
                continue
            em = m == site.method
            ax.plot(ps, [r[str(p)] for p in ps], color=INK if em else PURITY_GRAY,
                    lw=1.3 if em else 0.9, marker=METHOD_MARKERS[s.method_label], ms=3.2,
                    mfc="white", mew=0.8, zorder=5 if em else 3)  # fmt: skip
        _hysime_line(ax, site.meta(y).get("hysime_kf"), ps, label=False)
        ax.set_ylim(0, None)
        ax.set_xticks(ps)
        ax.grid(axis="x", visible=False)
        ax.set_title(f"{y}", fontsize=8, fontweight="bold")
        ax.set_xlabel("archetypes p")
        ax.set_ylabel(f"RMSE ({site.units(y)['rmse']})")
    h = [Line2D([], [], color=INK if m == site.method else PURITY_GRAY, lw=1.1,
                marker=METHOD_MARKERS[site.for_method(m).method_label], ms=3.2, mfc="white",
                label=site.for_method(m).method_label) for m in methods]  # fmt: skip
    h.append(Line2D([], [], color="#8a8984", lw=0.7, ls=(0, (4, 3)), label="HySime k"))
    fig.legend(handles=h, loc="lower center", ncol=len(h), bbox_to_anchor=(0.5, -0.02))
    fig.tight_layout(w_pad=0.5, rect=(0, 0.07, 1, 1))
    return fig


# ------------------------------------------------------------------- purity
def purity_panels(site: Site, years, methods=("vca", "mvsa", "nmf"), width: float = COL2,
                  row_height: float = 1.55):
    """Pixel purity checks (the site's three purity cards), one row per year:
    share of precincts outside each method's simplex; smallest per-archetype
    maximum purity (both mean and 1 SD over the sweep's trials); and the number of
    precincts at or above a purity threshold, one line per p, for the Site's
    method."""
    years = [years] if isinstance(years, str) else list(years)
    fig, axes = plt.subplots(len(years), 3, figsize=(width, row_height * len(years)),
                             squeeze=False)  # fmt: skip
    for r, y in enumerate(years):
        data = {}
        for m in methods:
            s = site.for_method(m)
            if s.has(y, f"purity/{y}.json"):
                data[m] = (s, s.json(y, f"purity/{y}.json"))
        own = data[site.method][1]
        for ax, key, lab in ((axes[r, 0], "share_outside", "share of precincts outside"),
                             (axes[r, 1], "min_arch_purity", "smallest per-archetype\nmax purity")):  # fmt: skip
            for m in sorted(data, key=lambda m: m == site.method):
                s, d = data[m]
                em = m == site.method
                ax.errorbar(d["ps"], d[key]["mean"], yerr=d[key]["std"],
                            color=INK if em else PURITY_GRAY, lw=1.2 if em else 0.8,
                            marker=METHOD_MARKERS[s.method_label], ms=3.2, mfc="white", mew=0.8,
                            elinewidth=0.6, capsize=1.2, zorder=5 if em else 3)  # fmt: skip
            ax.set_ylim(-0.04, 1.06)
            ax.set_yticks([0, 0.25, 0.5, 0.75, 1])
            ax.set_xticks(own["ps"])
            ax.grid(axis="x", visible=False)
            _hysime_line(ax, site.meta(y).get("hysime_kf"), own["ps"], label=False)
            ax.set_ylabel(lab)
        axes[r, 0].annotate(y, (0, 1), xycoords="axes fraction", xytext=(0, 3),
                            textcoords="offset points", fontsize=8, fontweight="bold")  # fmt: skip
        ax = axes[r, 2]
        cols = site.p_colors(own["ps"])
        for p, c in zip(own["ps"], cols):
            n = np.array(own["n_at_least"][str(p)], float)
            n[n <= 0] = np.nan
            ax.plot(own["thresholds"], n, color=c, lw=1.1, marker="o", ms=1.6)
        ax.set_yscale("log")
        ax.set_xlim(-0.02, 1.02)
        ax.set_ylabel("precincts at or\nabove threshold")
        if r == len(years) - 1:
            axes[r, 0].set_xlabel("archetypes p")
            axes[r, 1].set_xlabel("archetypes p")
            ax.set_xlabel(f"purity threshold ({site.method_label})")
    h = [Line2D([], [], color=INK if m == site.method else PURITY_GRAY, lw=1.0,
                marker=METHOD_MARKERS[data[m][0].method_label], ms=3.2, mfc="white",
                label=data[m][0].method_label) for m in methods if m in data]  # fmt: skip
    h.append(Line2D([], [], color="#8a8984", lw=0.7, ls=(0, (4, 3)), label="HySime k"))
    h += [Line2D([], [], color=c, lw=1.2, label=f"p = {p}") for p, c in zip(own["ps"], cols)]
    fig.tight_layout(h_pad=0.6, w_pad=0.8)
    fig.legend(handles=h, loc="upper center", ncol=len(h), bbox_to_anchor=(0.5, 0.0),
               handlelength=1.6, columnspacing=1.0)  # fmt: skip
    return fig


# -------------------------------------------------------------- projections
def _density_image(d: dict, bins: int, coarsen: int = 4):
    """log10 precinct count on the baked grid, summed over ``coarsen`` x
    ``coarsen`` cells so the cloud stays visible at print size."""
    n = np.zeros(bins * bins)
    n[np.cumsum(d["idx"])] = d["count"]  # idx holds gaps between filled cells
    n = n.reshape(bins // coarsen, coarsen, bins // coarsen, coarsen).sum(axis=(1, 3))
    with np.errstate(divide="ignore"):
        z = np.where(n > 0, np.log10(n), np.nan)
    ext = d["extent"]
    return z, (ext["x"][0], ext["x"][1], ext["y"][0], ext["y"][1])


def projection_panels(site: Site, years, p: int = 4, projection: str = "pca",
                      methods=("VCA", "MVSA", "NMF"), width: float = COL2,
                      height: float = 1.85):
    """Archetypes in the precinct cloud (the site's card): the precincts as a
    log-count density in two dimensions (PCA: PC1 x PC2, or UMAP), with each
    method's archetypes at p overlaid. The Site's method takes the archetype
    colors; the others are gray. One panel per year."""
    years = [years] if isinstance(years, str) else list(years)
    fig, axes = plt.subplots(1, len(years), figsize=(width, height), squeeze=False)
    cmap = LinearSegmentedColormap.from_list("cloud", CLOUD_RAMP)
    for ax, y in zip(axes[0], years):
        d = _read(str(site.proj_base(y) / "projections" / f"{y}.json"))
        pr = d[projection]
        z, ext = _density_image(pr["density"], d["bins"])
        ax.imshow(z, origin="lower", extent=ext, cmap=cmap, aspect="auto", vmin=0,
                  interpolation="nearest", zorder=1)  # fmt: skip
        lin = site.lineage(y)
        slot = {n["k"]: n["color_slot"] for n in lin["nodes"] if n["p"] == p}
        ends = pr["ends"][str(p)]
        for m in methods:
            if m not in ends:
                continue
            pts = np.array(ends[m])[:, :2]
            em = m == site.method_label
            cols = [site.color(f"arch_{slot.get(k, k)}") for k in range(len(pts))] if em else PURITY_GRAY
            ax.scatter(pts[:, 0], pts[:, 1], marker=METHOD_MARKERS[m], s=26 if em else 14,
                       c=cols, edgecolors="white" if em else INK_MUTED,
                       linewidths=0.6 if em else 0.4, zorder=6 if em else 4)  # fmt: skip
            if em and len(pts) > 2:
                hull = pts[np.argsort(np.arctan2(*(pts - pts.mean(0)).T[::-1]))]
                ax.plot(*np.vstack([hull, hull[:1]]).T, color=INK, lw=0.5, zorder=5)
        ax.grid(False)
        ax.set_xticks([])
        ax.set_yticks([])
        for s in ax.spines.values():
            s.set_visible(False)
        ax.margins(0.06)
        ax.autoscale_view()
        ax.set_title(y, fontsize=8, fontweight="bold")
        if projection == "pca":
            e = pr["explained"]
            ax.set_xlabel(f"PC1 ({100 * e[0]:.0f}%)")
            ax.set_ylabel(f"PC2 ({100 * e[1]:.0f}%)", labelpad=1)
        else:
            ax.set_xlabel("UMAP 1")
            ax.set_ylabel("UMAP 2", labelpad=1)
    h = [Line2D([], [], marker=METHOD_MARKERS[m], ls="none", ms=4.5 if m == site.method_label else 3.5,
                mfc=INK if m == site.method_label else PURITY_GRAY, mec="none",
                label=m + (" (colored by archetype)" if m == site.method_label else ""))
         for m in methods]  # fmt: skip
    fig.legend(handles=h, loc="lower center", ncol=len(h), bbox_to_anchor=(0.5, -0.02))
    fig.tight_layout(w_pad=0.3, rect=(0, 0.06, 1, 1))
    return fig
