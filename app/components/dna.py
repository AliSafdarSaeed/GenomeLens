"""Drawing DNA: coloured letters, reads placed under a genome, typos and indels marked."""

from __future__ import annotations

import html
from dataclasses import dataclass

import streamlit as st

from genomelens.mapping.smith_waterman import smith_waterman


@dataclass
class Cell:
    text: str = ""
    cls: str = ""  # extra CSS classes: err, ok, bad, dim, focus
    title: str = ""
    kind: str = "b"  # b = letter, gap = blank or dash, ins = zero-width insertion mark, tick = ruler


def letter(ch: str, cls: str = "", title: str = "") -> Cell:
    return Cell(ch, cls, title, "b")


def blank(text: str = "", cls: str = "", title: str = "") -> Cell:
    return Cell(text, cls, title, "gap")


def seq_cells(seq: str, cls_at: dict[int, str] | None = None, titles: dict[int, str] | None = None) -> list[Cell]:
    cls_at = cls_at or {}
    titles = titles or {}
    return [letter(ch, cls_at.get(i, ""), titles.get(i, "")) for i, ch in enumerate(seq)]


def _cell_html(c: Cell) -> str:
    title = f' title="{html.escape(c.title)}"' if c.title else ""
    if c.kind == "b":
        base = c.text if c.text in "ACGT" else ""
        return f'<span class="b {base} {c.cls}"{title}>{html.escape(c.text)}</span>'
    if c.kind == "ins":
        return f'<span class="ins {c.cls}"{title}></span>'
    if c.kind == "tick":
        return f'<span class="gap tick" data-n="{html.escape(c.text)}"></span>'
    return f'<span class="gap {c.cls}"{title}>{html.escape(c.text) or "&nbsp;"}</span>'


def row_html(cells: list[Cell], label: str = "", offset: int = 0) -> str:
    lbl = f'<span class="lbl">{html.escape(label)}</span>' if label else ""
    pad = "".join(_cell_html(blank()) for _ in range(max(offset, 0)))
    return lbl + pad + "".join(_cell_html(c) for c in cells)


def block_html(rows: list[str], compact: bool = False) -> str:
    cls = "gl-dna compact" if compact else "gl-dna"
    return f'<div class="{cls}">' + "<br>".join(rows) + "</div>"


def show(rows: list[str], compact: bool = False) -> None:
    st.markdown(block_html(rows, compact), unsafe_allow_html=True)


def ruler_cells(length: int, every: int = 10, start: int = 0) -> list[Cell]:
    return [Cell(str(start + i), kind="tick") if (start + i) % every == 0 else blank() for i in range(length)]


def aligned_read_cells(read: str, genome: str, true_start: int, has_indels: bool = True) -> tuple[int, list[Cell]]:
    """Place a read under the genome, marking substitutions, insertions and deletions.

    Without indels the read lines up letter for letter with the genome from its true
    start, so typos are found by position (exact). With indels the read is aligned
    (Smith-Waterman, our own code) to the genome just after its true start, so the
    gaps line up; letters the local alignment clipped off the ends are placed next
    to it. Returns (column of the first cell, cells).
    """
    if not has_indels:
        return true_start, [
            letter(ch, "", "") if true_start + i < len(genome) and genome[true_start + i] == ch
            else letter(ch, "err", f"typo: genome has {genome[true_start + i] if true_start + i < len(genome) else '?'}")
            for i, ch in enumerate(read)]
    window = genome[true_start: true_start + len(read) + len(read) // 2 + 2]
    aln = smith_waterman(read, window)
    col0 = true_start + aln.b_start - aln.a_start
    cells: list[Cell] = []

    def plain(i: int, col: int) -> Cell:
        ok = 0 <= col < len(genome) and genome[col] == read[i]
        return letter(read[i], "" if ok else "err", "" if ok else f"typo: genome has {genome[col] if 0 <= col < len(genome) else '?'}")

    for i in range(aln.a_start):
        cells.append(plain(i, col0 + i))
    for x, y in zip(aln.aligned_a, aln.aligned_b):
        if x == "-":
            cells.append(blank("-", "err", f"missing letter: genome has {y}"))
        elif y == "-":
            cells.append(Cell("", "", f"extra letter {x} (insertion)", "ins"))
        else:
            cells.append(letter(x, "err" if x != y else "", f"typo: genome has {y}" if x != y else ""))
    col = true_start + aln.b_end
    for i in range(aln.a_end, len(read)):
        cells.append(plain(i, col))
        col += 1
    return col0, cells


def coverage_cells(length: int, spans: list[tuple[int, int]]) -> tuple[list[Cell], list[int]]:
    """A row showing how many reads cover each column; spans are (start, end exclusive)."""
    depth = [0] * length
    for s, e in spans:
        for i in range(max(s, 0), min(e, length)):
            depth[i] += 1
    top = max(depth) or 1
    cells = [Cell(str(d), f"cov{min(9, 1 + 8 * d // top)}" if d else "cov0",
                  f"{d} read(s) cover this letter", "gap") for d in depth]
    return cells, depth


LEGEND = (
    '<div class="gl-dna" style="font-size:0.85rem">'
    '<span class="b A">A</span><span class="b C">C</span><span class="b G">G</span><span class="b T">T</span>'
    '&nbsp; the four letters &nbsp;&nbsp;'
    '<span class="b A err">A</span> typo &nbsp;&nbsp;'
    '<span class="gap err">-</span> missing letter &nbsp;&nbsp;'
    '<span class="b C">C</span><span class="ins"></span><span class="b G">G</span> extra letter (red bar)'
    "</div>"
)
