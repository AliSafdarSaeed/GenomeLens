"""Plotly chart builders. Every chart reads the benchmark CSVs (or a live run's numbers)."""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go

from components.data import GENOME_LENGTHS, GENOME_NAMES, load_csv
from components.style import METHOD_COLORS, METHOD_LABELS, OUTCOME_COLORS

FONT = dict(family="Source Sans Pro, sans-serif", size=14, color="#1F2937")


def base_layout(fig: go.Figure, title: str = "", height: int = 380, **kw) -> go.Figure:
    """Apply shared styling, title and pixel height in place and return the same figure."""
    fig.update_layout(
        title=dict(text=title, x=0, font=dict(size=16)) if title else None,
        height=height, font=FONT, plot_bgcolor="white", paper_bgcolor="white",
        margin=dict(l=10, r=10, t=50 if title else 20, b=10),
        legend=dict(orientation="h", yanchor="top", y=-0.3, x=0, title=None),
        hoverlabel=dict(bgcolor="white", font_size=13),
        **kw,
    )
    fig.update_xaxes(showgrid=False, linecolor="#9AA0A6", ticks="outside")
    fig.update_yaxes(gridcolor="#ECEDEF", linecolor="#9AA0A6", zeroline=False)
    return fig


def show(fig: go.Figure, key: str | None = None) -> None:
    """Draw a figure without the Plotly toolbar (hover tooltips stay)."""
    import streamlit as st

    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False}, key=key)


def worst_case_chart() -> go.Figure:
    """Comparisons vs genome length on the all-A genome, naive vs KMP, for each read length."""
    df = load_csv("mapping_worst_case")
    fig = go.Figure()
    dashes = {25: "dot", 50: "dash", 100: "solid"}
    for method in ("naive", "kmp"):
        for m, g in df[df.method == method].groupby("read_length"):
            fig.add_trace(go.Scatter(
                x=g.genome_length, y=g.comparisons, mode="lines+markers",
                name=f"{METHOD_LABELS[method]}, read of {m}",
                line=dict(color=METHOD_COLORS[method], dash=dashes.get(m, "solid"), width=2.5),
                customdata=g[["n_times_m"]],
                hovertemplate=(f"{METHOD_LABELS[method]}, read length {m}<br>genome %{{x:,}} letters"
                               "<br>%{y:,} comparisons<br>n·m = %{customdata[0]:,}<extra></extra>"),
            ))
    fig.update_xaxes(type="log", title="Genome length n (letters, log scale)", dtick=1)
    fig.update_yaxes(type="log", title="Letter comparisons (log scale)", dtick=1)
    return base_layout(fig, "Worst case: all-A genome, read A...AC", height=470)


def real_genome_ops_chart() -> go.Figure:
    """Comparisons per read on real genomes, error-free reads: naive vs KMP."""
    df = load_csv("mapping")
    df = df[(df.error_rate == 0) & (df.indel_rate == 0) & df.method.isin(["naive", "kmp"])].copy()
    df["per_read"] = df.total_ops / df.n_reads
    fig = go.Figure()
    for method in ("naive", "kmp"):
        g = df[df.method == method]
        fig.add_trace(go.Bar(
            x=[GENOME_NAMES[x] for x in g.genome], y=g.per_read, name=METHOD_LABELS[method],
            marker_color=METHOD_COLORS[method],
            hovertemplate=f"{METHOD_LABELS[method]}<br>%{{x}}: %{{y:,.0f}} comparisons per read<extra></extra>",
        ))
    fig.update_yaxes(title="Comparisons per read")
    return base_layout(fig, "Real genomes: naive is only a little slower", barmode="group", height=380)


def outcome_bar(fractions: dict[str, float], title: str = "", height: int = 120) -> go.Figure:
    """One horizontal stacked bar: correct / ambiguous / wrong / unmapped shares."""
    fig = go.Figure()
    for o in ("correct", "ambiguous", "wrong", "unmapped"):
        v = 100 * fractions.get(o, 0)
        fig.add_trace(go.Bar(
            x=[v], y=[""], orientation="h", name=o.capitalize(), marker_color=OUTCOME_COLORS[o],
            text=[f"{v:.0f}%" if v >= 8 else ""], textposition="inside", insidetextanchor="middle",
            hovertemplate=f"{o.capitalize()}: %{{x:.1f}}%<extra></extra>",
        ))
    fig.update_xaxes(range=[0, 100], showgrid=False, showticklabels=False, ticks="", showline=False)
    fig.update_yaxes(showticklabels=False, showline=False)
    base_layout(fig, title, height=height, barmode="stack", showlegend=False)
    fig.update_layout(margin=dict(l=0, r=0, t=30 if title else 0, b=0))
    return fig


def pct(v: float) -> str:
    """Format a fraction as a percentage with one decimal place."""
    return f"{100 * v:.1f}%"


def per_read(df: pd.DataFrame) -> pd.Series:
    """Return operations per read for each row. Exclude index builds with zero reads first."""
    return df.total_ops / df.n_reads


GENOME_ORDER = ["phix174", "sarscov2", "lambda", "ecoli"]
MAP_METHODS = ["naive", "kmp", "seed_extend", "seed_extend_banded"]
KIND_LABELS = {"phix": "phiX174 windows", "repeats": "planted repeats"}


def _mapping_rows() -> pd.DataFrame:
    """Return a copy of the rows for plotted mapping methods, excluding index builds."""
    df = load_csv("mapping")
    return df[df.method.isin(MAP_METHODS)].copy()


def correct_vs_typos_chart(genome: str) -> go.Figure:
    """Correct share vs substitution rate, one line per method, no indels."""
    df = _mapping_rows()
    df = df[(df.genome == genome) & (df.indel_rate == 0)]
    fig = go.Figure()
    for m in MAP_METHODS:
        g = df[df.method == m].sort_values("error_rate")
        if g.empty:
            continue
        fig.add_trace(go.Scatter(
            x=100 * g.error_rate, y=100 * g.correct, name=METHOD_LABELS[m], mode="lines+markers",
            line=dict(color=METHOD_COLORS[m], width=2.5, dash="dot" if m == "seed_extend_banded" else "solid"),
            hovertemplate=f"{METHOD_LABELS[m]}<br>%{{x}}% typos: %{{y:.1f}}% correct<extra></extra>"))
    fig.update_xaxes(title="Typo rate (substitutions, %)")
    fig.update_yaxes(title="Reads placed correctly (%)", range=[-3, 103])
    return base_layout(fig, f"Correct reads vs typos, {GENOME_NAMES[genome]}", height=400)


def ops_vs_genome_chart() -> go.Figure:
    """Operations per read vs genome length (log), error-free reads."""
    df = _mapping_rows()
    df = df[(df.error_rate == 0) & (df.indel_rate == 0)].copy()
    df["n"] = df.genome.map(GENOME_LENGTHS)
    df["per_read"] = df.total_ops / df.n_reads
    fig = go.Figure()
    for m in MAP_METHODS:
        g = df[df.method == m].sort_values("n")
        fig.add_trace(go.Scatter(
            x=g.n, y=g.per_read, name=METHOD_LABELS[m], mode="lines+markers",
            line=dict(color=METHOD_COLORS[m], width=2.5), customdata=[GENOME_NAMES[x] for x in g.genome],
            hovertemplate=f"{METHOD_LABELS[m]}<br>%{{customdata}}: %{{y:,.0f}} operations per read<extra></extra>"))
    fig.update_xaxes(type="log", title="Genome length (letters, log scale)", dtick=1)
    fig.update_yaxes(type="log", title="Operations per read (log scale)", dtick=1)
    return base_layout(fig, "Cost per read as the genome grows", height=400)


def indel_chart() -> go.Figure:
    """Compare mapping methods across indel rates with substitutions fixed at 1%."""
    df = _mapping_rows()
    df = df[(df.error_rate == 0.01) & df.genome.isin(["phix174", "sarscov2", "lambda"])]
    fig = go.Figure()
    for m in MAP_METHODS:
        for genome, g in df[df.method == m].groupby("genome"):
            g = g.sort_values("indel_rate")
            fig.add_trace(go.Scatter(
                x=100 * g.indel_rate, y=100 * g.correct, mode="lines+markers", legendgroup=m,
                name=METHOD_LABELS[m], showlegend=genome == "phix174",
                line=dict(color=METHOD_COLORS[m], width=2, dash="dot" if m == "seed_extend_banded" else "solid"),
                hovertemplate=f"{METHOD_LABELS[m]}, {GENOME_NAMES[genome]}<br>%{{x}}% indels: "
                              "%{y:.1f}% correct<extra></extra>"))
    fig.update_xaxes(title="Indel rate (%), on top of 1% substitutions", dtick=0.5)
    fig.update_yaxes(title="Reads placed correctly (%)", range=[-3, 103])
    return base_layout(fig, "Extra and missing letters (one line per genome)", height=400)


def outcome_split_chart(error_rate: float) -> go.Figure:
    """Correct / ambiguous / wrong / unmapped shares per genome for full seed-and-extend and KMP."""
    df = _mapping_rows()
    df = df[(df.error_rate == error_rate) & (df.indel_rate == 0) & df.method.isin(["kmp", "seed_extend"])]
    df = df.assign(order=df.genome.map(GENOME_ORDER.index)).sort_values(["order", "method"])
    labels = [f"{GENOME_NAMES[g]}, {METHOD_LABELS[m].split(' (')[0]}" for g, m in zip(df.genome, df.method)]
    fig = go.Figure()
    for o in ("correct", "ambiguous", "wrong", "unmapped"):
        fig.add_trace(go.Bar(y=labels, x=100 * df[o], orientation="h", name=o.capitalize(),
                             marker_color=OUTCOME_COLORS[o],
                             hovertemplate=f"%{{y}}<br>{o}: %{{x:.1f}}%<extra></extra>"))
    fig.update_xaxes(title="Share of reads (%)", range=[0, 100])
    fig.update_yaxes(autorange="reversed")
    return base_layout(fig, f"What happened to each read, {100 * error_rate:g}% typos", barmode="stack",
                       height=120 + 28 * len(labels))


def banded_chart() -> go.Figure:
    """Compare full and banded alignment work at 1% substitutions with no indels."""
    df = _mapping_rows()
    df = df[df.method.isin(["seed_extend", "seed_extend_banded"]) & (df.indel_rate == 0)
            & (df.error_rate == 0.01)].copy()
    df["per_read"] = df.total_ops / df.n_reads
    df = df.assign(order=df.genome.map(GENOME_ORDER.index)).sort_values("order")
    fig = go.Figure()
    for m in ("seed_extend", "seed_extend_banded"):
        g = df[df.method == m]
        fig.add_trace(go.Bar(x=[GENOME_NAMES[x] for x in g.genome], y=g.per_read, name=METHOD_LABELS[m],
                             marker_color=METHOD_COLORS[m],
                             customdata=g.seconds,
                             hovertemplate=f"{METHOD_LABELS[m]}<br>%{{x}}: %{{y:,.0f}} operations per read, "
                                           "%{customdata:.2f} s in all<extra></extra>"))
    fig.update_yaxes(title="Operations per read")
    return base_layout(fig, "Full vs banded table, 1% typos", barmode="group", height=380)


def assembly_chart(metric: str, coverage: int, error_rate: float, log: bool = True) -> go.Figure:
    """One assembly metric per genome for greedy and de Bruijn (k = 31, min count 2 and 3)."""
    df = load_csv("assembly")
    df = df[(df.coverage == coverage) & (df.error_rate == error_rate)].copy()
    df["k"] = pd.to_numeric(df.k, errors="coerce")
    df["min_count"] = pd.to_numeric(df.min_count, errors="coerce")
    df = df[(df.method == "greedy") | (df.k == 31)]
    series = [("greedy", None, "Greedy", METHOD_COLORS["greedy"]),
              ("debruijn", 2, "de Bruijn, min count 2", "#B9A3E0"),
              ("debruijn", 3, "de Bruijn, min count 3", METHOD_COLORS["debruijn"])]
    fig = go.Figure()
    for method, mc, name, color in series:
        g = df[df.method == method]
        if mc is not None:
            g = g[g.min_count == mc]
        if g.empty:
            continue
        g = g.assign(order=g.genome.map(GENOME_ORDER.index)).sort_values("order")
        fig.add_trace(go.Bar(x=[GENOME_NAMES[x] for x in g.genome], y=g[metric], name=name, marker_color=color,
                             hovertemplate=f"{name}<br>%{{x}}: %{{y:,}}<extra></extra>"))
    titles = {"n50": "N50 (letters)", "n_contigs": "Contigs", "genome_fraction": "Genome fraction (%)",
              "seconds": "Seconds"}
    fig.update_yaxes(title=titles[metric] + (" (log scale)" if log else ""), type="log" if log else "linear", dtick=1 if log else None)
    return base_layout(fig, f"{titles[metric]}, {coverage}x coverage, {100 * error_rate:g}% typos",
                       barmode="group", height=380)


def effect_of_k_chart() -> go.Figure:
    df = load_csv("assembly")
    df["k"] = pd.to_numeric(df.k, errors="coerce")
    df["min_count"] = pd.to_numeric(df.min_count, errors="coerce")
    df = df[(df.method == "debruijn") & (df.genome == "sarscov2") & (df.coverage == 30) & (df.min_count == 2)]
    fig = go.Figure()
    for err, g in df.groupby("error_rate"):
        g = g.sort_values("k")
        fig.add_trace(go.Scatter(x=g.k, y=g.n50, mode="lines+markers", name=f"{100 * err:g}% typos",
                                 line=dict(width=2.5, color=METHOD_COLORS["debruijn"],
                                           dash="solid" if err == 0 else "dot"),
                                 hovertemplate=f"{100 * err:g}% typos, k = %{{x}}: N50 %{{y:,}}<extra></extra>"))
    fig.update_xaxes(title="k", tickvals=[21, 31, 41])
    fig.update_yaxes(title="N50 (letters, log scale)", type="log", dtick=1)
    return base_layout(fig, "Effect of k, de Bruijn on SARS-CoV-2 at 30x", height=380)


def scs_runtime_chart() -> go.Figure:
    df = load_csv("scs_exact")
    df = df[df.kind != "adversarial"]
    fig = go.Figure()
    for kind, g in df.groupby("kind"):
        med = g.groupby("R").agg(exact=("exact_seconds", "median"), greedy=("greedy_seconds", "median"),
                                 lo=("exact_seconds", "min"), hi=("exact_seconds", "max")).reset_index()
        dash = "solid" if kind == "phix" else "dot"
        fig.add_trace(go.Scatter(
            x=med.R, y=med.exact, mode="lines+markers", name=f"Exact, {KIND_LABELS[kind]}",
            line=dict(color=METHOD_COLORS["exact"], width=2.5, dash=dash),
            customdata=med[["lo", "hi"]],
            hovertemplate=f"Exact, {KIND_LABELS[kind]}<br>R = %{{x}}: median %{{y:.3g}} s "
                          "(%{customdata[0]:.3g} to %{customdata[1]:.3g})<extra></extra>"))
        fig.add_trace(go.Scatter(
            x=med.R, y=med.greedy, mode="lines+markers", name=f"Greedy, {KIND_LABELS[kind]}",
            line=dict(color=METHOD_COLORS["greedy"], width=2.5, dash=dash),
            hovertemplate=f"Greedy, {KIND_LABELS[kind]}<br>R = %{{x}}: median %{{y:.3g}} s<extra></extra>"))
    fig.update_xaxes(title="Number of reads R", dtick=2)
    fig.update_yaxes(type="log", title="Seconds (log scale)")
    return base_layout(fig, "Time to solve vs number of reads", height=420)


def scs_ratio_chart() -> go.Figure:
    df = load_csv("scs_exact")
    df = df[df.kind != "adversarial"]
    fig = go.Figure()
    for kind, g in df.groupby("kind"):
        s = g.groupby("R").agg(mean=("ratio", "mean"), worst=("ratio", "max"),
                               opt=("ratio", lambda r: (r == 1).mean())).reset_index()
        dash = "solid" if kind == "phix" else "dot"
        fig.add_trace(go.Scatter(
            x=s.R, y=s.worst, mode="lines+markers", name=f"Worst, {KIND_LABELS[kind]}",
            line=dict(color=METHOD_COLORS["greedy"], width=2.5, dash=dash), customdata=100 * s.opt,
            hovertemplate=f"{KIND_LABELS[kind]}<br>R = %{{x}}: worst ratio %{{y:.3f}}, greedy optimal on "
                          "%{customdata:.0f}%<extra></extra>"))
    fig.update_xaxes(title="Number of reads R", dtick=2)
    fig.update_yaxes(title="Greedy length / shortest length")
    return base_layout(fig, "How much longer greedy's answer is (1 = optimal)", height=380)


def adversarial_chart(k_now: int | None = None) -> go.Figure:
    df = load_csv("scs_exact")
    df = df[df.kind == "adversarial"].copy()
    df["k"] = df.k.astype(int)
    df = df.sort_values("k")
    fig = go.Figure(go.Scatter(
        x=df.k, y=df.ratio, mode="lines+markers", line=dict(color=METHOD_COLORS["greedy"], width=2.5),
        marker=dict(size=[14 if k == k_now else 7 for k in df.k]), name="greedy / optimal",
        customdata=df[["greedy_len", "optimal_len"]],
        hovertemplate="k = %{x}: greedy %{customdata[0]}, optimal %{customdata[1]}, ratio %{y:.2f}<extra></extra>"))
    fig.add_hline(y=2, line_dash="dot", line_color="#9AA0A6", annotation_text="2 (the limit)",
                  annotation_position="bottom right")
    fig.update_xaxes(title="k", dtick=1)
    fig.update_yaxes(title="Greedy length / shortest length", range=[0.9, 2.1])
    return base_layout(fig, "The trap gets worse as k grows", height=340, showlegend=False)
