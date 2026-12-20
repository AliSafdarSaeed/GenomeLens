"""Figures for the benchmark CSVs (matplotlib)."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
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
