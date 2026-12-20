"""Tracer for greedy overlap assembly: every overlap considered, accepted or skipped, and the chains so far.

Mirrors assembly/greedy.py greedy_assemble: same duplicate removal, the real
find_overlaps, the same sort order and the same three skip rules (a already has
a next read, b already has a previous read, a and b already in one chain).
"""

from __future__ import annotations

from genomelens.assembly.greedy import _find, find_overlaps


def _chains(unique: list[str], succ: dict[int, tuple[int, int]], has_pred: list[bool]) -> list[dict]:
    """Every chain as {reads: [ids], offsets: [start of each read in the contig], contig}."""
    out = []
    for start in range(len(unique)):
        if has_pred[start]:
            continue
        ids, offsets, parts = [start], [0], [unique[start]]
        pos, cur = 0, start
        while cur in succ:
            nxt, olen = succ[cur]
            pos += len(unique[cur]) - olen
            ids.append(nxt)
            offsets.append(pos)
            parts.append(unique[nxt][olen:])
            cur = nxt
        out.append({"reads": ids, "offsets": offsets, "contig": "".join(parts)})
    return out


def greedy_trace(reads: list[str], min_overlap: int = 20) -> tuple[list[dict], dict]:
    """Record a greedy assembly run.

    Frame: olen, a, b, decision ("merge", "a_has_next", "b_has_prev", "same_chain"),
    chains (after the decision). Final: unique (reads after dropping duplicates),
    overlaps (sorted), contigs, checks.
    """
    unique = list(dict.fromkeys(reads))
    overlaps, checks = find_overlaps(unique, min_overlap)
    overlaps.sort(key=lambda t: (-t[0], t[1], t[2]))

    n = len(unique)
    succ: dict[int, tuple[int, int]] = {}
    has_pred = [False] * n
    parent = list(range(n))
    frames: list[dict] = []
    for olen, a, b in overlaps:
        if a in succ:
            decision = "a_has_next"
        elif has_pred[b]:
            decision = "b_has_prev"
        else:
            ra, rb = _find(parent, a), _find(parent, b)
            if ra == rb:
                decision = "same_chain"
            else:
                succ[a] = (b, olen)
                has_pred[b] = True
                parent[ra] = rb
                decision = "merge"
        frames.append({"olen": olen, "a": a, "b": b, "decision": decision,
                       "chains": _chains(unique, succ, has_pred)})
    chains = _chains(unique, succ, has_pred)
    return frames, {"unique": unique, "overlaps": overlaps, "contigs": [c["contig"] for c in chains],
                    "chains": chains, "checks": checks}
