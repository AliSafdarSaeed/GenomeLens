"""Tracer for Smith-Waterman, full table or banded: every cell filled, then every traceback step.

Mirrors mapping/smith_waterman.py: same scores, same row-major fill order, same
choice of best cell (first in row order) and the same traceback order (diagonal,
up, left). In banded mode only cells with |(j - i) - diag| <= w are filled and
every other cell counts as 0, exactly as banded_smith_waterman stores them.
"""

from __future__ import annotations


def sw_trace(a: str, b: str, *, band: tuple[int, int] | None = None,
             match: int = 2, mismatch: int = -1, gap: int = -1) -> tuple[list[dict], dict]:
    """Record a Smith-Waterman run.

    band: None for the full table, or (diag, w) for the banded version.
    Fill frame: phase "fill", i, j, s (match or mismatch score), diag, up, left
    (the three candidate values before taking the max), value, best (score, i, j).
    Traceback frame: phase "trace", i, j, move ("diag", "up" or "left").
    Final: score, a_start, a_end, b_start, b_end, aligned_a, aligned_b, cells,
    H (dict (i, j) -> value of filled cells), order (filled cells in fill order), path.
    """
    m, n = len(a), len(b)
    H: dict[tuple[int, int], int] = {}
    order: list[tuple[int, int]] = []
    frames: list[dict] = []

    def in_band(i: int, j: int) -> bool:
        return band is None or abs((j - i) - band[0]) <= band[1]

    def value(i: int, j: int) -> int:
        return H.get((i, j), 0)

    best, bi, bj = 0, 0, 0
    for i in range(1, m + 1):
        for j in range(1, n + 1):
            if not in_band(i, j):
                continue
            s = match if a[i - 1] == b[j - 1] else mismatch
            d = value(i - 1, j - 1) + s
            up = (value(i - 1, j) if in_band(i - 1, j) else 0) + gap
            left = (value(i, j - 1) if in_band(i, j - 1) else 0) + gap
            v = max(d, up, left, 0)
            H[(i, j)] = v
            order.append((i, j))
            if v > best:
                best, bi, bj = v, i, j
            frames.append({"phase": "fill", "i": i, "j": j, "s": s, "diag": d, "up": up, "left": left,
                           "value": v, "best": (best, bi, bj)})

    out_a: list[str] = []
    out_b: list[str] = []
    path: list[tuple[int, int]] = []
    i, j = bi, bj
    while i > 0 and j > 0 and value(i, j) > 0:
        path.append((i, j))
        h = value(i, j)
        s = match if a[i - 1] == b[j - 1] else mismatch
        if h == value(i - 1, j - 1) + s:
            move = "diag"
            out_a.append(a[i - 1])
            out_b.append(b[j - 1])
            ni, nj = i - 1, j - 1
        elif h == value(i - 1, j) + gap:
            move = "up"
            out_a.append(a[i - 1])
            out_b.append("-")
            ni, nj = i - 1, j
        else:
            move = "left"
            out_a.append("-")
            out_b.append(b[j - 1])
            ni, nj = i, j - 1
        frames.append({"phase": "trace", "i": i, "j": j, "move": move, "path": path[:]})
        i, j = ni, nj
    path.reverse()
    final = {
        "score": best, "a_start": i, "a_end": bi, "b_start": j, "b_end": bj,
        "aligned_a": "".join(reversed(out_a)), "aligned_b": "".join(reversed(out_b)),
        "cells": len(order), "H": H, "order": order, "path": path,
    }
    return frames, final
