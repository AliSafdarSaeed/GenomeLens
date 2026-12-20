"""Plotly chart builders. Every chart reads the benchmark CSVs (or a live run's numbers)."""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go

from components.data import GENOME_NAMES, load_csv
from components.style import METHOD_COLORS, METHOD_LABELS, OUTCOME_COLORS

FONT = dict(family="Source Sans Pro, sans-serif", size=14, color="#1F2937")


def base_layout(fig: go.Figure, title: str = "", height: int = 380, **kw) -> go.Figure:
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
    fig.update_xaxes(type="log", title="Genome length n (letters, log scale)")
    fig.update_yaxes(type="log", title="Letter comparisons (log scale)")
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
    return f"{100 * v:.1f}%"


def per_read(df: pd.DataFrame) -> pd.Series:
    return df.total_ops / df.n_reads
