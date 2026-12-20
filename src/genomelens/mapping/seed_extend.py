"""Seed-and-extend read mapping: k-mer seeds vote on a position, Smith-Waterman verifies it."""

from dataclasses import dataclass, field

from genomelens.mapping.smith_waterman import banded_smith_waterman, smith_waterman

PAD = 10  # extra genome letters on each side of the candidate window
DEFAULT_BAND = 10  # band half-width for the banded option: covers the whole +-PAD window
DEFAULT_MAX_CANDIDATES = 10  # repeat-aware option: align at most this many tied candidates
SAME_PLACE = 5  # mapped starts within this many bp count as the same place


@dataclass
class MapResult:
    start: int | None  # 0-based mapped start, None if unmapped
    score: int
    ops: int  # index lookups + Smith-Waterman cells of the first (lowest) candidate
    positions: list[int] = field(default_factory=list)  # best-scoring starts, merged within SAME_PLACE
    extra_ops: int = 0  # cells for the extra candidates aligned by the repeat-aware option

    @property
    def ambiguous(self) -> bool:
        """True when two or more different places share the best alignment score."""
        return len(self.positions) >= 2


def merge_close_positions(positions: list[int], tolerance: int = SAME_PLACE) -> list[int]:
    """Sort positions and drop any within tolerance of the last one kept. Time O(p log p)."""
    merged: list[int] = []
    for p in sorted(positions):
        if not merged or p - merged[-1] > tolerance:
            merged.append(p)
    return merged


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
                    band: int | None = None, max_candidates: int = 1) -> MapResult:
    """Map one read to the genome.

    1. Cut the read into non-overlapping k-mer seeds at offsets 0, k, 2k, ...
    2. Look each seed up in the index; every hit votes for start = hit - offset.
    3. Take the candidate with the most votes (ties: lowest position).
    4. Align the read against genome[candidate - PAD : candidate + len(read) + PAD]
       with Smith-Waterman; the mapped start is the window start plus the genome-side
       alignment start minus the read-side alignment start.
       With band = None the full table is filled (O(m * (m + 2*PAD)) cells); with
       band = w only cells within w of the candidate's diagonal are filled (O(m * w)).
    5. Repeat-aware option (max_candidates > 1): also align the other candidates tied
       on the top vote count, lowest first, up to max_candidates in total. Every
       mapped start with the best score goes into positions (starts within SAME_PLACE
       bp are merged); two or more positions means the read is ambiguous.
    start, score and ops always come from the lowest top-voted candidate, exactly as
    with max_candidates = 1, so the old results do not change; the cost of the
    extra alignments is reported separately in extra_ops.
    Returns a MapResult; start is None when no seed hits.
    Time about O(m / k) lookups + O(h) votes for h hits + c alignments of
    O(m * (m + 2*PAD)) cells (or O(m * w) banded), c <= max_candidates;
    space O(m^2) for the DP table.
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
    if max_candidates <= 1:
        return MapResult(start, score, lookups + cells, [start])

    tied = sorted(c for c, v in votes.items() if v == best_votes)[:max_candidates]
    scored = [(start, score)]
    extra = 0
    for cand in tied[1:]:
        s, sc, c = _align_candidate(read, genome, cand, band)
        scored.append((s, sc))
        extra += c
    top = max(sc for _, sc in scored)
    positions = merge_close_positions([s for s, sc in scored if sc == top])
    return MapResult(start, score, lookups + cells, positions, extra)
