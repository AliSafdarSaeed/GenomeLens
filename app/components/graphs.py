"""Drawing small de Bruijn graphs (toy examples, up to a few dozen nodes) with Plotly."""

from __future__ import annotations

import math

import plotly.graph_objects as go

from components import charts
from components.style import ACCENT, ERROR_RED, METHOD_COLORS

EDGE_GREY = "#B8BCC4"


def circle_layout(nodes: list[str], reference: str) -> dict[str, tuple[float, float]]:
    """Nodes found in the reference go round a circle in genome order; others sit inside, by a neighbour."""
    k1 = len(nodes[0]) if nodes else 0
    first: dict[str, int] = {}
    for i in range(len(reference) - k1 + 1):
        first.setdefault(reference[i: i + k1], i)
    on = sorted((n for n in nodes if n in first), key=first.get)
    pos: dict[str, tuple[float, float]] = {}
    for r, n in enumerate(on):
        a = math.pi / 2 - 2 * math.pi * r / max(1, len(on))
        pos[n] = (math.cos(a), math.sin(a))
    off = [n for n in nodes if n not in first]
    for j, n in enumerate(off):
        a = math.pi / 2 - 2 * math.pi * (j + 0.5) / max(1, len(off))
        pos[n] = (0.55 * math.cos(a), 0.55 * math.sin(a))
    return pos


def graph_figure(edges: list[tuple[str, str]], pos: dict[str, tuple[float, float]], *,
                 walked: set[tuple[str, str]] = frozenset(), current: tuple[str, str] | None = None,
                 dropped: set[tuple[str, str]] = frozenset(), focus_nodes: set[str] = frozenset(),
                 height: int = 460) -> go.Figure:
    """Nodes as labelled dots, edges as arrows. walked edges purple, current edge dark, dropped edges red."""
    fig = go.Figure()
    annotations = []
    for u, v in edges:
        if (u, v) == current:
            color, width = ACCENT, 3.5
        elif (u, v) in dropped:
            color, width = ERROR_RED, 1.5
        elif (u, v) in walked:
            color, width = METHOD_COLORS["debruijn"], 2.5
        else:
            color, width = EDGE_GREY, 1.5
        (x0, y0), (x1, y1) = pos[u], pos[v]
        if u == v:  # self-loop: a small ring outside the node
            fig.add_shape(type="circle", x0=x0 - 0.06, x1=x0 + 0.06, y0=y0, y1=y0 + 0.16,
                          line=dict(color=color, width=width))
            continue
        annotations.append(dict(x=x1, y=y1, ax=x0, ay=y0, xref="x", yref="y", axref="x", ayref="y",
                                showarrow=True, arrowhead=3, arrowsize=1.1, arrowwidth=width,
                                arrowcolor=color, standoff=17, startstandoff=17, text=""))
    names = list(pos)
    fig.add_trace(go.Scatter(
        x=[pos[n][0] for n in names], y=[pos[n][1] for n in names], mode="markers+text", text=names,
        textfont=dict(family="Source Code Pro, monospace", size=11, color="#1F2937"),
        marker=dict(size=34, color=["#FBEFC6" if n in focus_nodes else "#F4F5FA" for n in names],
                    line=dict(width=1.5, color=[ACCENT if n in focus_nodes else "#9AA0A6" for n in names])),
        hovertemplate="node %{text}<extra></extra>", showlegend=False))
    fig.update_layout(annotations=annotations)
    fig.update_xaxes(visible=False, range=[-1.25, 1.25])
    fig.update_yaxes(visible=False, range=[-1.2, 1.25], scaleanchor="x")
    charts.base_layout(fig, height=height)
    fig.update_layout(margin=dict(l=0, r=0, t=0, b=0))
    return fig
