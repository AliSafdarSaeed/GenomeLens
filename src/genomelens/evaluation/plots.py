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
