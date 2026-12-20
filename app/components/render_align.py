"""Drawing frames of the Smith-Waterman and seed tracers."""

from __future__ import annotations

import html

import plotly.graph_objects as go
import streamlit as st

from components import charts, dna
from components.style import ACCENT, METHOD_COLORS


def _in_band(i: int, j: int, band: tuple[int, int] | None) -> bool:
    return band is None or abs((j - i) - band[0]) <= band[1]


def sw_table_html(a: str, b: str, H: dict, visible: set, current=None, sources=(), path=(), band=None) -> str:
    head = "<th></th><th>-</th>" + "".join(f"<th>{html.escape(ch)}</th>" for ch in b)
    rows = [f"<tr>{head}</tr>", "<tr><th>-</th>" + "<td>0</td>" * (len(b) + 1) + "</tr>"]
    path = set(path)
    sources = set(sources)
    for i in range(1, len(a) + 1):
        cells = [f"<th>{html.escape(a[i - 1])}</th>", "<td>0</td>"]
        for j in range(1, len(b) + 1):
            if not _in_band(i, j, band):
                cells.append('<td class="off"></td>')
            elif (i, j) not in visible:
                cells.append('<td class="empty">.</td>')
            else:
                cls = ("cur" if (i, j) == current else "path" if (i, j) in path
                       else "src" if (i, j) in sources else "")
                cells.append(f'<td class="{cls}">{H[(i, j)]}</td>')
        rows.append("<tr>" + "".join(cells) + "</tr>")
    return f'<div style="overflow-x:auto"><table class="gl-grid">{"".join(rows)}</table></div>'


def alignment_rows(aligned_a: str, aligned_b: str, label_a: str, label_b: str) -> list[str]:
    top, bottom = [], []
    for x, y in zip(aligned_a, aligned_b):
        bad = x != y
        top.append(dna.blank("-", "err") if x == "-" else dna.letter(x, "err" if bad else ""))
        bottom.append(dna.blank("-", "err") if y == "-" else dna.letter(y, "err" if bad else ""))
    return [dna.row_html(top, label_a), dna.row_html(bottom, label_b)]


def row_steps(frames: list[dict]) -> list[int]:
    """Frame indices for row-by-row playback: the last cell of each row, then every traceback step."""
    steps = []
    for t, f in enumerate(frames):
        if f["phase"] == "fill":
            nxt = frames[t + 1] if t + 1 < len(frames) else None
            if nxt is None or nxt["phase"] != "fill" or nxt["i"] != f["i"]:
                steps.append(t)
        else:
            steps.append(t)
    return steps


def sw_frame(a: str, b: str, frames: list[dict], final: dict, t: int, band=None,
             label_a: str = "read", label_b: str = "genome") -> None:
    """Draw frame t of a small Smith-Waterman table (up to about 30 x 30)."""
    f = frames[t]
    order = final["order"]
    if f["phase"] == "fill":
        n_filled = sum(1 for fr in frames[: t + 1] if fr["phase"] == "fill")
        visible = set(order[:n_filled])
        i, j = f["i"], f["j"]
        st.markdown(sw_table_html(a, b, final["H"], visible, (i, j), [(i - 1, j - 1), (i - 1, j), (i, j - 1)],
                                  band=band), unsafe_allow_html=True)
        kind = "match +2" if f["s"] > 0 else "mismatch -1"
        st.markdown(
            f"**Cell ({i}, {j})**: {label_a} letter **{a[i - 1]}** vs {label_b} letter **{b[j - 1]}** ({kind}).  \n"
            f"H = max( diagonal {f['diag'] - f['s']} {'+' if f['s'] > 0 else '-'} {abs(f['s'])} = {f['diag']}, "
            f"up {f['up'] + 1} - 1 = {f['up']}, left {f['left'] + 1} - 1 = {f['left']}, 0 ) = **{f['value']}**")
        c1, c2 = st.columns(2)
        c1.metric("Cells filled", f"{n_filled} of {final['cells']}",
                  help="Each cell is one small subproblem: the best score of an alignment ending here.")
        c2.metric("Best score so far", f["best"][0])
    else:
        path = f["path"]
        st.markdown(sw_table_html(a, b, final["H"], set(order), (f["i"], f["j"]), path=path, band=band),
                    unsafe_allow_html=True)
        moves = {"diag": "diagonal: the letters are aligned together",
                 "up": f"up: a gap in the {label_b} (the {label_a} has an extra letter)",
                 "left": f"left: a gap in the {label_a} (the {label_a} is missing a letter)"}
        st.markdown(f"**Traceback** from the best cell back to a 0. Cell ({f['i']}, {f['j']}) came from the "
                    f"{moves[f['move']]}.")
        if t == len(frames) - 1:
            dna.show(alignment_rows(final["aligned_a"], final["aligned_b"], label_a, label_b))
            st.caption(f"Score {final['score']}. Red: mismatches and gaps.")


def sw_heatmap(a: str, b: str, final: dict, upto_row: int, path=(), band=None) -> None:
    """Draw a big table (the full 100 x 120 read) as a heatmap, filled up to a row."""
    H = final["H"]
    z, text = [], []
    for i in range(1, len(a) + 1):
        row = []
        for j in range(1, len(b) + 1):
            row.append(H.get((i, j)) if i <= upto_row and (i, j) in H else None)
        z.append(row)
    fig = go.Figure(go.Heatmap(z=z, colorscale=[[0, "#F4F5FA"], [1, ACCENT]], showscale=False,
                               hovertemplate="read letter %{y}, genome letter %{x}<br>score %{z}<extra></extra>",
                               x=list(range(1, len(b) + 1)), y=list(range(1, len(a) + 1))))
    if path:
        fig.add_trace(go.Scatter(x=[p[1] for p in path], y=[p[0] for p in path], mode="lines",
                                 line=dict(color=METHOD_COLORS["seed_extend"], width=3), name="traceback",
                                 hoverinfo="skip"))
    fig.update_yaxes(autorange="reversed", title="Read letter (row)")
    fig.update_xaxes(title="Genome window letter (column)")
    charts.base_layout(fig, height=430, showlegend=False)
    charts.show(fig)


def seed_frame(read: str, true_start: int, typo_at: set[int], frames: list[dict], t: int) -> None:
    f = frames[t]
    k = len(f["seed"])
    cls = {p: "err" for p in typo_at}
    for p in range(f["offset"], f["offset"] + k):
        cls.setdefault(p, "focus")
    dna.show([dna.row_html(dna.seq_cells(read, cls), "read")], compact=True)
    hits = ", ".join(f"{h:,}" for h in f["hits"][:6]) + (" ..." if len(f["hits"]) > 6 else "")
    if f["hits"]:
        votes = ", ".join(f"{v:,}" for v in f["voted"][:6])
        st.markdown(f"**Seed {t + 1}** (read letters {f['offset']} to {f['offset'] + k - 1}) `{f['seed']}` is in "
                    f"the index at genome position {hits}. Each hit votes for the read starting at hit minus "
                    f"{f['offset']}: **{votes}**.")
    else:
        st.markdown(f"**Seed {t + 1}** (read letters {f['offset']} to {f['offset'] + k - 1}) `{f['seed']}` is "
                    "**not in the index**: it contains a typo, so no exact 12-letter piece of the genome matches. "
                    "No vote.")
    votes = sorted(f["votes"].items(), key=lambda kv: (-kv[1], kv[0]))[:6]
    fig = go.Figure(go.Bar(
        x=[f"start {c:,}" for c, _ in votes], y=[v for _, v in votes],
        marker_color=[METHOD_COLORS["seed_extend"] if c == true_start else "#9AA0A6" for c, _ in votes],
        width=0.5 if len(votes) > 1 else 0.25, hovertemplate="%{x}: %{y} votes<extra></extra>"))
    fig.update_yaxes(title="Votes", dtick=1)
    charts.base_layout(fig, "Votes so far (green: the true start)", height=260)
    charts.show(fig)
