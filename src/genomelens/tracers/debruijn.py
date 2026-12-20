"""Tracers for de Bruijn assembly: building the graph k-mer by k-mer, and Hierholzer's walk.

Mirrors assembly/debruijn.py: build_trace counts k-mers in the same read order
and keeps those seen at least min_count times, giving exactly build_graph's
edges; hierholzer_trace follows the same stack rule as hierholzer (take the next
unused out-edge in list order, else pop onto the path).
"""

from __future__ import annotations

from genomelens.assembly.debruijn import DeBruijnGraph, build_graph


def build_trace(reads: list[str], k: int, min_count: int = 2) -> tuple[list[dict], dict]:
    """One frame per k-mer read from the reads, then one "filter" frame.

    Frame (phase "count"): read, offset, kmer, count (times seen so far), new (first time).
    Frame (phase "filter"): kept (k-mers with count >= min_count), dropped.
    Final: counts (all k-mers), graph (the real build_graph result).
    """
    counts: dict[str, int] = {}
    frames: list[dict] = []
    for r, read in enumerate(reads):
        for i in range(len(read) - k + 1):
            kmer = read[i: i + k]
            counts[kmer] = counts.get(kmer, 0) + 1
            frames.append({"phase": "count", "read": r, "offset": i, "kmer": kmer, "count": counts[kmer],
                           "new": counts[kmer] == 1})
    kept = [km for km, c in counts.items() if c >= min_count]
    dropped = [km for km, c in counts.items() if c < min_count]
    frames.append({"phase": "filter", "kept": kept, "dropped": dropped})
    return frames, {"counts": counts, "graph": build_graph(reads, k, min_count)}


def hierholzer_trace(graph: DeBruijnGraph, start: str) -> tuple[list[dict], list[str]]:
    """One frame per stack step of Hierholzer's algorithm.

    Frame: action ("walk" along edge u -> v, or "back" when u has no unused edge
    and moves to the path), u, v (None for "back"), stack, path (built back to
    front), used (edges walked so far, as (u, v, index in u's out list)).
    Returns (frames, path) where path equals hierholzer(graph, start).
    """
    next_edge = {v: 0 for v in graph.nodes}
    stack = [start]
    path: list[str] = []
    used: list[tuple[str, str, int]] = []
    frames: list[dict] = []
    while stack:
        u = stack[-1]
        outs = graph.out_edges[u]
        if next_edge[u] < len(outs):
            v = outs[next_edge[u]]
            used.append((u, v, next_edge[u]))
            stack.append(v)
            next_edge[u] += 1
            frames.append({"action": "walk", "u": u, "v": v, "stack": stack[:], "path": path[:], "used": used[:]})
        else:
            path.append(stack.pop())
            frames.append({"action": "back", "u": u, "v": None, "stack": stack[:], "path": path[:],
                           "used": used[:]})
    path.reverse()
    return frames, path
