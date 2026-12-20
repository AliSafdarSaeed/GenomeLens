"""Tracer for the seed and vote steps of seed-and-extend.

Mirrors mapping/seed_extend.py: non-overlapping k-letter seeds at offsets 0, k,
2k, ...; every index hit votes for start = hit - offset; the winner is the
candidate with the most votes (ties: lowest position). The alignment step reuses
the real smith_waterman / banded_smith_waterman on the same window, so the
mapped start and the repeat-aware positions equal seed_extend_map's.
"""

from __future__ import annotations

from genomelens.mapping.seed_extend import PAD, merge_close_positions
from genomelens.mapping.smith_waterman import banded_smith_waterman, smith_waterman


def _align(read: str, genome: str, cand: int, band: int | None) -> tuple[int, int, int, int]:
    """(mapped start, score, window start, window end), as seed_extend_map aligns a candidate."""
    w_start = max(0, cand - PAD)
    w_end = min(len(genome), cand + len(read) + PAD)
    window = genome[w_start:w_end]
    if band is None:
        aln = smith_waterman(read, window)
    else:
        aln = banded_smith_waterman(read, window, diag=cand - w_start, w=band)
    return w_start + aln.b_start - aln.a_start, aln.score, w_start, w_end


def seed_trace(read: str, genome: str, index: dict[str, list[int]], k: int = 12,
               band: int | None = None, max_candidates: int = 10) -> tuple[list[dict], dict]:
    """One frame per seed lookup.

    Frame: offset, seed, hits (genome positions), voted (candidate starts this
    seed voted for), votes (all votes so far), lookups.
    Final: candidate (winner), best_votes, tied (top-voted candidates, lowest
    first, at most max_candidates), start, score, window (start, end) of the
    winner, positions (best-scoring starts, merged within 5 bp), lookups.
    start is None when no seed hits.
    """
    m = len(read)
    votes: dict[int, int] = {}
    frames: list[dict] = []
    lookups = 0
    for offset in range(0, m - k + 1, k):
        lookups += 1
        seed = read[offset: offset + k]
        hits = list(index.get(seed, ()))
        voted = []
        for hit in hits:
            cand = hit - offset
            votes[cand] = votes.get(cand, 0) + 1
            voted.append(cand)
        frames.append({"offset": offset, "seed": seed, "hits": hits, "voted": voted, "votes": dict(votes),
                       "lookups": lookups})
    if not votes:
        return frames, {"candidate": None, "best_votes": 0, "tied": [], "start": None, "score": 0,
                        "window": None, "positions": [], "lookups": lookups}

    best_cand, best_votes = None, 0
    for cand, v in votes.items():
        if v > best_votes or (v == best_votes and cand < best_cand):
            best_cand, best_votes = cand, v
    start, score, w_start, w_end = _align(read, genome, best_cand, band)
    tied = sorted(c for c, v in votes.items() if v == best_votes)[:max(1, max_candidates)]
    scored = [(start, score)] + [_align(read, genome, c, band)[:2] for c in tied[1:]]
    top = max(sc for _, sc in scored)
    positions = merge_close_positions([s for s, sc in scored if sc == top])
    return frames, {"candidate": best_cand, "best_votes": best_votes, "tied": tied, "start": start,
                    "score": score, "window": (w_start, w_end), "positions": positions, "lookups": lookups}
