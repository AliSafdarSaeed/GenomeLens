"""Figures for the benchmark CSVs (matplotlib)."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch
import pandas as pd

METHOD_LABELS = {"naive": "Naive", "kmp": "KMP", "seed_extend": "Seed-and-extend"}
METHOD_COLORS = {"naive": "#d1495b", "kmp": "#edae49", "seed_extend": "#00798c"}
# naive is drawn dashed with a bigger marker so it stays visible where it overlaps KMP
METHOD_STYLE = {"naive": dict(ls="--", marker="o", ms=8), "kmp": dict(ls="-", marker="o", ms=5),
                "seed_extend": dict(ls="-", marker="s", ms=5)}


def plot_ops_vs_genome_size(df: pd.DataFrame, genome_lengths: dict[str, int], out: Path) -> None:
    """Mean operations per read against genome length (log-log), error rate 0."""
    d = df[(df["error_rate"] == 0.0) & df["method"].isin(METHOD_LABELS)].copy()
    d["length"] = d["genome"].map(genome_lengths)
    d["ops_per_read"] = d["total_ops"] / d["n_reads"]
    fig, ax = plt.subplots(figsize=(7, 4.5))
    for method, label in METHOD_LABELS.items():
        m = d[d["method"] == method].sort_values("length")
        if len(m):
            ax.plot(m["length"], m["ops_per_read"], label=label, color=METHOD_COLORS[method],
                    **METHOD_STYLE[method])
    for i, (g, length) in enumerate(sorted(genome_lengths.items(), key=lambda x: x[1])):
        ax.axvline(length, color="#bbb", lw=0.8, zorder=0)
        ax.text(length, 1.01, g, transform=ax.get_xaxis_transform(),
                ha="right" if i % 2 else "left", fontsize=8, color="#555")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("Genome length (bp, log scale)")
    ax.set_ylabel("Operations per read (log scale)")
    ax.set_title("Mapping cost per read vs genome size (error-free reads)", pad=18)
    ax.grid(True, which="major", alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    plt.close(fig)


def plot_accuracy_vs_error_rate(df: pd.DataFrame, out: Path) -> None:
    """Mapping accuracy against read error rate, one panel per genome."""
    d = df[df["method"].isin(METHOD_LABELS)]
    genomes = list(dict.fromkeys(d["genome"]))
    fig, axes = plt.subplots(1, len(genomes), figsize=(3.6 * len(genomes), 3.8), sharey=True)
    if len(genomes) == 1:
        axes = [axes]
    for ax, g in zip(axes, genomes):
        for method, label in METHOD_LABELS.items():
            m = d[(d["genome"] == g) & (d["method"] == method)].sort_values("error_rate")
            if len(m):
                ax.plot(m["error_rate"] * 100, m["accuracy"] * 100, label=label,
                        color=METHOD_COLORS[method], **METHOD_STYLE[method])
        ax.set_title(g)
        ax.set_xlabel("Error rate (%)")
        ax.set_ylim(-5, 105)
        ax.grid(True, alpha=0.3)
    axes[0].set_ylabel("Reads mapped within ±5 bp (%)")
    axes[0].legend(fontsize=8)
    fig.suptitle("Mapping accuracy vs read error rate (naive and KMP give identical results)")
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    plt.close(fig)


# Validated default categorical slots (dataviz reference palette), used in fixed order
SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600"]
TEXT_SECONDARY = "#666666"


def _style_axes(ax) -> None:
    ax.grid(True, which="major", color="#e5e5e5", lw=0.8)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color("#999999")
    ax.tick_params(colors=TEXT_SECONDARY)


def plot_worst_case(df: pd.DataFrame, out: Path) -> None:
    """Comparisons vs genome length on the worst-case input, naive solid and KMP dashed."""
    fig, ax = plt.subplots(figsize=(7.5, 4.8))
    read_lengths = sorted(df["read_length"].unique())
    for color, m in zip(SERIES, read_lengths):
        for method, ls in (("naive", "-"), ("kmp", "--")):
            d = df[(df["read_length"] == m) & (df["method"] == method)].sort_values("genome_length")
            ax.plot(d["genome_length"], d["comparisons"], ls=ls, lw=2, marker="o", ms=5,
                    color=color)
        last = df[(df["read_length"] == m) & (df["method"] == "naive")].sort_values("genome_length").iloc[-1]
        ax.annotate(f"naive, m = {m}", (last["genome_length"], last["comparisons"]),
                    textcoords="offset points", xytext=(6, 0), va="center", fontsize=8,
                    color=TEXT_SECONDARY)
    kmp_last = df[df["method"] == "kmp"].sort_values("genome_length").iloc[-1]
    ax.annotate("KMP, every m (about 2n)", (kmp_last["genome_length"], kmp_last["comparisons"]),
                textcoords="offset points", xytext=(6, -10), va="center", fontsize=8,
                color=TEXT_SECONDARY)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlim(right=df["genome_length"].max() * 4)
    ax.set_xlabel("Genome length n (log scale)", color=TEXT_SECONDARY)
    ax.set_ylabel("Character comparisons (log scale)", color=TEXT_SECONDARY)
    ax.set_title("Worst case: genome A...A, read A...AC\nnaive grows as n·m, KMP stays linear in n",
                 fontsize=11)
    _style_axes(ax)
    key = [plt.Line2D([], [], color=TEXT_SECONDARY, lw=2, ls="-", label="Naive"),
           plt.Line2D([], [], color=TEXT_SECONDARY, lw=2, ls="--", label="KMP")]
    ax.legend(handles=key, fontsize=9, frameon=False, loc="upper left", handlelength=3)
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    plt.close(fig)


ASSEMBLY_LABELS = {"greedy": "Greedy", "debruijn": "de Bruijn (k = 31)"}


def _setting_label(row) -> str:
    return f"{row['genome']}\n{row['coverage']}x, {row['error_rate'] * 100:g}% err"


def _grouped_bars(ax, groups: list[str], series: dict[str, list[float]], log: bool = False) -> None:
    """Bars per group, one colour per series in fixed slot order, white gaps between bars."""
    width = 0.8 / len(series)
    for i, (label, values) in enumerate(series.items()):
        xs = [g + (i - (len(series) - 1) / 2) * width for g in range(len(groups))]
        ax.bar(xs, values, width, color=SERIES[i], edgecolor="white", linewidth=1.5, label=label)
    ax.set_xticks(range(len(groups)))
    ax.set_xticklabels(groups, fontsize=8)
    if log:
        ax.set_yscale("log")
    _style_axes(ax)
    ax.grid(False, axis="x")


def plot_greedy_vs_debruijn(df: pd.DataFrame, out: Path) -> None:
    """N50 and time for greedy vs de Bruijn (k = 31) on every setting where both ran."""
    greedy = df[df["method"] == "greedy"]
    db = df[(df["method"] == "debruijn") & (df["k"] == 31) & (df["min_count"] == 2)]
    keys = ["genome", "coverage", "error_rate"]
    both = greedy.merge(db, on=keys, suffixes=("_g", "_d")).sort_values(keys)
    groups = [_setting_label(r) for _, r in both.iterrows()]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.5))
    _grouped_bars(ax1, groups, {"Greedy": list(both["n50_g"]), ASSEMBLY_LABELS["debruijn"]: list(both["n50_d"])}, log=True)
    ax1.set_ylabel("N50 (bp, log scale)", color=TEXT_SECONDARY)
    ax1.set_title("N50: higher is better", fontsize=10)
    _grouped_bars(ax2, groups, {"Greedy": list(both["seconds_g"]), ASSEMBLY_LABELS["debruijn"]: list(both["seconds_d"])})
    ax2.set_ylabel("Time (s)", color=TEXT_SECONDARY)
    ax2.set_title("Run time: lower is better", fontsize=10)
    ax1.legend(fontsize=8, frameon=False)
    fig.suptitle("Greedy overlap vs de Bruijn assembly")
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    plt.close(fig)


def plot_effect_of_k(df: pd.DataFrame, out: Path) -> None:
    """de Bruijn on SARS-CoV-2 30x: N50 and number of contigs as k changes, one line per error rate."""
    d = df[(df["method"] == "debruijn") & (df["genome"] == "sarscov2") & (df["coverage"] == 30)
           & (df["min_count"] == 2)]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 4))
    for color, err in zip(SERIES, sorted(d["error_rate"].unique())):
        e = d[d["error_rate"] == err].sort_values("k")
        label = f"{err * 100:g}% errors"
        ax1.plot(e["k"], e["n50"], marker="o", ms=8, lw=2, color=color, label=label)
        ax2.plot(e["k"], e["n_contigs"], marker="o", ms=8, lw=2, color=color, label=label)
    for ax, ylab in ((ax1, "N50 (bp, log scale)"), (ax2, "Number of contigs (log scale)")):
        ax.set_yscale("log")
        ax.set_xticks(sorted(d["k"].unique()))
        ax.set_xlabel("k", color=TEXT_SECONDARY)
        ax.set_ylabel(ylab, color=TEXT_SECONDARY)
        _style_axes(ax)
    ax1.legend(fontsize=8, frameon=False, loc="center right")
    fig.suptitle("Effect of k on de Bruijn assembly (SARS-CoV-2, 30x)")
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    plt.close(fig)


def plot_effect_of_errors(df: pd.DataFrame, out: Path) -> None:
    """N50 and number of contigs at 0% vs 1% read errors for each method, genome and coverage.

    A third bar shows de Bruijn with a stricter k-mer filter (min count 3) where it was run.
    """
    base = df[(df["method"] == "greedy") | ((df["k"] == 31) & (df["min_count"] == 2))]
    strict = df[(df["method"] == "debruijn") & (df["k"] == 31) & (df["min_count"] == 3)]
    keys = ["method", "genome", "coverage"]
    clean = base[base["error_rate"] == 0.0].set_index(keys)
    noisy = base[base["error_rate"] == 0.01].set_index(keys)
    strict = strict[strict["error_rate"] == 0.01].set_index(keys)
    order = sorted(clean.index.intersection(noisy.index),
                   key=lambda t: (t[0] != "greedy", ["phix174", "sarscov2", "lambda"].index(t[1]), t[2]))
    groups = [f"{'greedy' if m == 'greedy' else 'dB k31'}\n{g} {c}x" for m, g, c in order]
    nan = float("nan")

    def series(col: str) -> dict[str, list[float]]:
        return {
            "0% errors": [clean.loc[t, col] for t in order],
            "1% errors": [noisy.loc[t, col] for t in order],
            "1% errors, min count 3": [strict.loc[t, col] if t in strict.index else nan for t in order],
        }

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(11, 7), sharex=True)
    _grouped_bars(ax1, groups, series("n50"), log=True)
    ax1.set_ylabel("N50 (bp, log scale)", color=TEXT_SECONDARY)
    _grouped_bars(ax2, groups, series("n_contigs"), log=True)
    ax2.set_ylabel("Number of contigs (log scale)", color=TEXT_SECONDARY)
    ax1.legend(fontsize=8, frameon=False, ncol=3, loc="upper left")
    fig.suptitle("Effect of 1% read errors on assembly (de Bruijn k-mer filter: min count 2, or 3 where shown)")
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    plt.close(fig)


def plot_mapping_track(genome_length: int, true_starts: list[int], mapped: list[int | None],
                       tolerance: int = 5):
    """The genome as a line, correct mapped starts as ticks above it, wrong or unmapped below it."""
    correct = [m for m, t in zip(mapped, true_starts) if m is not None and abs(m - t) <= tolerance]
    wrong = [t for m, t in zip(mapped, true_starts) if m is None or abs(m - t) > tolerance]
    fig, ax = plt.subplots(figsize=(10, 2.2))
    ax.plot([0, genome_length], [0, 0], color="#999999", lw=3, solid_capstyle="round")
    ax.scatter(correct, [0.35] * len(correct), marker="|", s=250, color=SERIES[0],
               label=f"Mapped correctly ({len(correct)})")
    ax.scatter(wrong, [-0.35] * len(wrong), marker="|", s=250, color=SERIES[1],
               label=f"Wrong or unmapped, at true start ({len(wrong)})")
    ax.set_ylim(-0.8, 0.8)
    ax.set_xlim(-genome_length * 0.01, genome_length * 1.01)
    ax.set_yticks([])
    ax.set_xlabel("Genome position (bp)", color=TEXT_SECONDARY)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.tick_params(colors=TEXT_SECONDARY)
    ax.legend(fontsize=8, frameon=False, loc="upper center", bbox_to_anchor=(0.5, 1.35), ncol=2)
    fig.tight_layout()
    return fig


def compacted_graph(unitigs: list[str], k: int) -> tuple[list[str], list[tuple[str, str, str]]]:
    """Nodes and edges of the compacted de Bruijn graph: each unitig is one edge between its end (k-1)-mers."""
    edges = [(u[: k - 1], u[-(k - 1):], u) for u in unitigs]
    nodes = list(dict.fromkeys(n for e in edges for n in e[:2]))
    return nodes, edges


def plot_compacted_graph(unitigs: list[str], k: int, reference: str):
    """Draw the compacted de Bruijn graph.

    Nodes found in the reference are placed left to right in genome order; other
    nodes (from errors) sit just above or below their neighbour. Edges whose
    sequence follows the reference are blue, others (error paths) are orange and curved.
    """
    nodes, edges = compacted_graph(unitigs, k)
    first_pos: dict[str, int] = {}
    for i in range(len(reference) - k + 2):
        first_pos.setdefault(reference[i : i + k - 1], i)
    placed = sorted((n for n in nodes if n in first_pos), key=first_pos.get)
    placed_pos = [first_pos[n] for n in placed]
    xy = {n: (float(rank), 0.0) for rank, n in enumerate(placed)}

    def rank_of(pos: int) -> float:
        """Fractional rank of a reference position among the placed nodes (binary search)."""
        lo, hi = 0, len(placed_pos)
        while lo < hi:
            mid = (lo + hi) // 2
            if placed_pos[mid] < pos:
                lo = mid + 1
            else:
                hi = mid
        return lo - 0.5

    flip = 1
    for u, v, seq in edges:
        if u in xy and v in xy:
            continue
        # anchor: the first (k-1)-mer of this path that is in the reference
        anchor = next((first_pos[seq[i : i + k - 1]] for i in range(len(seq) - k + 2)
                       if seq[i : i + k - 1] in first_pos), None)
        base = rank_of(anchor) if anchor is not None else -1.0
        for n, dx in ((u, -0.3), (v, 0.3)):
            if n not in xy:
                x = xy[v if n == u else u][0] + dx if (v if n == u else u) in xy else base + dx
                xy[n] = (x, 0.6 * flip)
        flip = -flip

    fig, ax = plt.subplots(figsize=(11, 3.6))
    label = len(edges) <= 40
    bend = 1
    for u, v, seq in edges:
        true_path = len(seq) <= k - 1 or seq[1:k] in first_pos
        color = SERIES[0] if true_path else SERIES[1]
        if u == v:
            ax.scatter(*xy[u], s=400, facecolors="none", edgecolors=color, lw=1.5)
            continue
        rad = 0.0 if true_path else 0.35 * bend
        if not true_path:
            bend = -bend
        ax.add_patch(FancyArrowPatch(xy[u], xy[v], arrowstyle="-|>", mutation_scale=10, lw=1.5,
                                     color=color, connectionstyle=f"arc3,rad={rad}",
                                     shrinkA=5, shrinkB=5))
        if label:
            mx, my = (xy[u][0] + xy[v][0]) / 2, (xy[u][1] + xy[v][1]) / 2
            ax.text(mx, my + 0.08, f"{len(seq)}", fontsize=7, ha="center", color=TEXT_SECONDARY)
    xs = [p[0] for p in xy.values()]
    ys = [p[1] for p in xy.values()]
    ax.scatter(xs, ys, s=25, color="#191919", zorder=3)
    ax.set_xlim(min(xs) - 0.8, max(xs) + 0.8)
    ax.set_ylim(-1.1, 1.1)
    ax.axis("off")
    key = [plt.Line2D([], [], color=SERIES[0], lw=2, label="Path that matches the reference"),
           plt.Line2D([], [], color=SERIES[1], lw=2, label="Path from read errors")]
    ax.legend(handles=key, fontsize=8, frameon=False, loc="upper left")
    ax.set_title(f"Compacted de Bruijn graph: {len(nodes)} nodes, {len(edges)} edges "
                 f"(each edge is a non-branching path{', labelled with its length' if label else ''})",
                 fontsize=9)
    fig.tight_layout()
    return fig


# ---------------- Version 2 figures ----------------

GENOME_ORDER = ["phix174", "sarscov2", "lambda", "ecoli"]
OUTCOME_COLORS = {"correct": SERIES[0], "ambiguous": SERIES[3], "wrong": "#ec4647", "unmapped": "#999999"}
V2_METHODS = {"kmp": ("KMP (exact)", SERIES[1], "--"),
              "seed_extend": ("Seed-and-extend, full DP", SERIES[0], "-"),
              "seed_extend_banded": ("Seed-and-extend, banded DP (w = 10)", SERIES[2], ":")}


def plot_outcome_split(df: pd.DataFrame, out: Path) -> None:
    """Stacked correct / ambiguous / wrong / unmapped for seed-and-extend, per genome and error rate.

    Top panel: the whole 0-100%. Bottom panel: only the reads that were not correct,
    because they are too thin to see at full scale.
    """
    d = df[(df["method"] == "seed_extend") & (df["indel_rate"] == 0)]
    d = d.assign(order=d["genome"].map(GENOME_ORDER.index)).sort_values(["order", "error_rate"])
    labels = [f"{g}\n{e * 100:g}%" for g, e in zip(d["genome"], d["error_rate"])]
    xs = list(range(len(d)))
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(11, 6.5), sharex=True)
    for ax, outcomes in ((ax1, ["correct", "ambiguous", "wrong", "unmapped"]),
                         (ax2, ["ambiguous", "wrong", "unmapped"])):
        bottom = [0.0] * len(d)
        for o in outcomes:
            vals = list(d[o] * 100)
            ax.bar(xs, vals, 0.75, bottom=bottom, color=OUTCOME_COLORS[o], edgecolor="white",
                   linewidth=1.5, label=o.capitalize())
            bottom = [b + v for b, v in zip(bottom, vals)]
        _style_axes(ax)
        ax.grid(False, axis="x")
    ax1.set_ylabel("Reads (%)", color=TEXT_SECONDARY)
    ax2.set_ylabel("Reads not correct (%)", color=TEXT_SECONDARY)
    ax2.set_xticks(xs)
    ax2.set_xticklabels(labels, fontsize=8)
    ax2.set_xlabel("Genome and substitution error rate", color=TEXT_SECONDARY)
    handles, names = ax1.get_legend_handles_labels()
    ax2.legend(handles, names, fontsize=8, frameon=False, ncol=4, loc="upper left")
    fig.suptitle("Repeat-aware seed-and-extend: correct, ambiguous, wrong and unmapped reads")
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    plt.close(fig)


def plot_banded_vs_full(df: pd.DataFrame, out: Path) -> None:
    """Full vs banded Smith-Waterman inside seed-and-extend: cells per read, time per read, accuracy."""
    d = df[df["method"].isin(["seed_extend", "seed_extend_banded"])].copy()
    d["ops_per_read"] = d["total_ops"] / d["n_reads"]
    d["ms_per_read"] = 1000 * d["seconds"] / d["n_reads"]
    d["condition"] = [f"{g}\n{e * 100:g}% sub" + (f"\n+{i * 100:g}% id" if i > 0 else "")
                      for g, e, i in zip(d["genome"], d["error_rate"], d["indel_rate"])]
    d = d.assign(order=d["genome"].map(GENOME_ORDER.index)).sort_values(["order", "indel_rate", "error_rate"])
    full = d[d["method"] == "seed_extend"].set_index("condition")
    band = d[d["method"] == "seed_extend_banded"].set_index("condition")
    conds = [c for c in full.index if c in band.index]
    fig, axes = plt.subplots(3, 1, figsize=(14, 9.5), sharex=True)
    _grouped_bars(axes[0], conds, {"Full DP": [full.loc[c, "ops_per_read"] for c in conds],
                                   "Banded DP (w = 10)": [band.loc[c, "ops_per_read"] for c in conds]})
    axes[0].set_ylabel("Operations per read", color=TEXT_SECONDARY)
    _grouped_bars(axes[1], conds, {"Full DP": [full.loc[c, "ms_per_read"] for c in conds],
                                   "Banded DP (w = 10)": [band.loc[c, "ms_per_read"] for c in conds]})
    axes[1].set_ylabel("Time per read (ms)", color=TEXT_SECONDARY)
    _grouped_bars(axes[2], conds, {"Full DP": [100 * full.loc[c, "accuracy"] for c in conds],
                                   "Banded DP (w = 10)": [100 * band.loc[c, "accuracy"] for c in conds]})
    lo = min(100 * min(full["accuracy"].min(), band["accuracy"].min()), 95)
    axes[2].set_ylim(lo - 1, 100.5)
    axes[2].set_ylabel(f"Accuracy (%, axis starts at {lo - 1:g})", color=TEXT_SECONDARY)
    axes[2].tick_params(axis="x", labelsize=7)
    axes[2].set_xlabel("Genome and error rates (id = indel rate)", color=TEXT_SECONDARY)
    fig.suptitle("Banded vs full Smith-Waterman in seed-and-extend")
    handles, names = axes[0].get_legend_handles_labels()
    fig.legend(handles, names, fontsize=9, frameon=False, ncol=2, loc="upper center", bbox_to_anchor=(0.5, 0.955))
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    fig.savefig(out, dpi=150)
    plt.close(fig)


def plot_accuracy_vs_indels(df: pd.DataFrame, out: Path) -> None:
    """Accuracy vs indel rate (1% substitutions throughout): exact KMP vs full and banded seed-and-extend."""
    d = df[(df["error_rate"] == 0.01) & df["method"].isin(V2_METHODS) & (df["genome"] != "ecoli")]
    genomes = [g for g in GENOME_ORDER if g in set(d["genome"])]
    fig, axes = plt.subplots(1, len(genomes), figsize=(4 * len(genomes), 4), sharey=True)
    for ax, g in zip(axes, genomes):
        for method, (label, color, ls) in V2_METHODS.items():
            m = d[(d["genome"] == g) & (d["method"] == method)].sort_values("indel_rate")
            ax.plot(m["indel_rate"] * 100, m["accuracy"] * 100, ls=ls, lw=2, marker="o", ms=8,
                    color=color, label=label)
        ax.set_title(g, fontsize=10)
        ax.set_xlabel("Indel rate (%), plus 1% substitutions", color=TEXT_SECONDARY)
        ax.set_xticks([0, 0.5, 1])
        ax.set_ylim(-5, 105)
        _style_axes(ax)
    axes[0].set_ylabel("Reads mapped within ±5 bp (%)", color=TEXT_SECONDARY)
    axes[0].legend(fontsize=8, frameon=False, loc="center left")
    fig.suptitle("Insertions and deletions: exact matching fails, the DP's gap moves absorb them")
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    plt.close(fig)


SCS_KINDS = {"phix": ("phiX174 windows", SERIES[0]), "repeats": ("Random genome + planted repeats", SERIES[1])}


def plot_scs_runtime(df: pd.DataFrame, out: Path) -> None:
    """Exact SCS (Held-Karp DP) time vs number of reads R, log scale, against greedy."""
    fig, ax = plt.subplots(figsize=(8, 4.8))
    for kind, (label, color) in SCS_KINDS.items():
        d = df[df["kind"] == kind]
        if d.empty:
            continue
        g = d.groupby("R")
        med, lo, hi = g["exact_seconds"].median(), g["exact_seconds"].min(), g["exact_seconds"].max()
        ax.errorbar(med.index, med, yerr=[med - lo, hi - med], color=color, lw=2, marker="o", ms=7,
                    capsize=3, label=f"Exact DP, {label}")
        gm = g["greedy_seconds"].median()
        ax.plot(gm.index, gm, color=color, lw=2, ls="--", marker="s", ms=6, label=f"Greedy, {label}")
    phix = df[df["kind"] == "phix"].groupby("R")["exact_seconds"].median()
    if len(phix):
        r0 = phix.index[len(phix) // 2]
        ref = [phix[r0] * (2 ** r * r * r) / (2 ** r0 * r0 * r0) for r in phix.index]
        ax.plot(phix.index, ref, color="#999999", lw=1.5, ls=":", label="2^R · R² (scaled)")
    ax.set_yscale("log")
    ax.set_xlabel("Reads R", color=TEXT_SECONDARY)
    ax.set_ylabel("Time per instance (s, log scale)", color=TEXT_SECONDARY)
    ax.set_title("Exact shortest common superstring grows as 2^R; greedy stays tiny", fontsize=11)
    _style_axes(ax)
    ax.legend(fontsize=8, frameon=False, loc="upper left")
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    plt.close(fig)


def plot_scs_ratio(df: pd.DataFrame, out: Path) -> None:
    """Greedy length / optimal length: distribution per R for real-like inputs, and the adversarial family."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.6), gridspec_kw={"width_ratios": [3, 2]})
    offsets = {"phix": -0.25, "repeats": 0.25}
    for kind, (label, color) in SCS_KINDS.items():
        d = df[df["kind"] == kind]
        if d.empty:
            continue
        for r, grp in d.groupby("R"):
            xs = [r + offsets[kind] + ((i % 7) - 3) * 0.04 for i in range(len(grp))]
            ax1.scatter(xs, grp["ratio"], s=16, color=color, alpha=0.6, edgecolors="none")
        mean = d.groupby("R")["ratio"].mean()
        ax1.plot(mean.index + offsets[kind], mean, color=color, lw=2, marker="D", ms=6, label=f"{label} (mean)")
    ax1.axhline(1.0, color="#999999", lw=1, ls=":")
    ph = df[df["kind"] == "phix"]
    if len(ph):
        ax1.text(0.02, 0.80, f"phiX174: greedy optimal in {int((ph['ratio'] == 1).sum())} of {len(ph)} instances",
                 transform=ax1.transAxes, ha="left", fontsize=8, color=TEXT_SECONDARY)
    ax1.set_xticks(sorted(df[df["kind"] != "adversarial"]["R"].unique()))
    ax1.set_xlabel("Reads R", color=TEXT_SECONDARY)
    ax1.set_ylabel("Greedy length / optimal length", color=TEXT_SECONDARY)
    ax1.set_title("Real-like inputs (each dot is one instance)", fontsize=10)
    _style_axes(ax1)
    ax1.legend(fontsize=8, frameon=False, loc="upper left")

    adv = df[df["kind"] == "adversarial"].sort_values("k")
    ax2.plot(adv["k"], adv["ratio"], color=SERIES[2], lw=2, marker="o", ms=8, label="Greedy / optimal")
    ax2.axhline(2.0, color="#999999", lw=1.5, ls="--", label="Limit 2")
    ax2.set_ylim(0.9, 2.1)
    ax2.set_xlabel("k in c(ab)^k, (ba)^k, (ab)^k c", color=TEXT_SECONDARY)
    ax2.set_title("Adversarial family: greedy approaches 2x the optimum", fontsize=10)
    _style_axes(ax2)
    ax2.legend(fontsize=8, frameon=False, loc="lower right")
    fig.suptitle("How far is greedy from the shortest superstring?")
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    plt.close(fig)
