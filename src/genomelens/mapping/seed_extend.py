"""Seed-and-extend read mapping: k-mer seeds vote on a position, Smith-Waterman verifies it."""

from dataclasses import dataclass

from genomelens.mapping.smith_waterman import banded_smith_waterman, smith_waterman

PAD = 10  # extra genome letters on each side of the candidate window
DEFAULT_BAND = 10  # band half-width for the banded option: covers the whole +-PAD window


@dataclass
class MapResult:
    start: int | None  # 0-based mapped start, None if unmapped
    score: int
    ops: int  # index lookups + Smith-Waterman cells


def _align_candidate(read: str, genome: str, cand: int, band: int | None):
    """Align the read to genome[cand - PAD : cand + len(read) + PAD]; return (start, score, cells)."""
    w_start = max(0, cand - PAD)
    w_end = min(len(genome), cand + len(read) + PAD)
    window = genome[w_start:w_end]
    if band is None:
        aln = smith_waterman(read, window)
    else:
        aln = banded_smith_waterman(read, window, diag=cand - w_start, w=band)
    return w_start + aln.b_start - aln.a_start, aln.score, aln.cells


def seed_extend_map(read: str, genome: str, index: dict[str, list[int]], k: int = 12,
                    band: int | None = None) -> MapResult:
    """Map one read to the genome.

    1. Cut the read into non-overlapping k-mer seeds at offsets 0, k, 2k, ...
    2. Look each seed up in the index; every hit votes for start = hit - offset.
    3. Take the candidate with the most votes (ties: lowest position).
    4. Align the read against genome[candidate - PAD : candidate + len(read) + PAD]
       with Smith-Waterman; the mapped start is the window start plus the genome-side
       alignment start minus the read-side alignment start.
       With band = None the full table is filled (O(m * (m + 2*PAD)) cells); with
       band = w only cells within w of the candidate's diagonal are filled (O(m * w)).
    Returns a MapResult; start is None when no seed hits.
    Time about O(m / k) lookups + O(h) votes for h hits + O(m * (m + 2*PAD)) DP cells
    per read; space O(m^2) for the DP table.
    """
    m = len(read)
    votes: dict[int, int] = {}
    lookups = 0
    for offset in range(0, m - k + 1, k):
        lookups += 1
        for hit in index.get(read[offset : offset + k], ()):
            cand = hit - offset
            votes[cand] = votes.get(cand, 0) + 1
    if not votes:
        return MapResult(None, 0, lookups)

    best_cand, best_votes = None, 0
    for cand, v in votes.items():
        if v > best_votes or (v == best_votes and cand < best_cand):
            best_cand, best_votes = cand, v

    start, score, cells = _align_candidate(read, genome, best_cand, band)
    return MapResult(start, score, lookups + cells)
