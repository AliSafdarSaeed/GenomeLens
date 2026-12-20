"""Greedy overlap assembly: a heuristic for the Shortest Common Superstring problem."""

from dataclasses import dataclass


@dataclass
class GreedyResult:
    contigs: list[str]
    comparisons: int  # (read, read, offset) overlap checks


def find_overlaps(reads: list[str], min_overlap: int = 20) -> tuple[list[tuple[int, int, int]], int]:
    """Find, for each ordered pair (a, b), the longest proper suffix of a equal to a prefix of b.

    Any overlap of at least min_overlap letters must begin with b's first
    min_overlap letters, so we index those prefixes in a dict and, for each read a
    and each offset o, only check reads whose prefix equals a[o : o + min_overlap].
    The rest of the overlap is verified letter by letter. This finds exactly the
    same overlaps as comparing all pairs.
    Returns ([(overlap_length, a, b), ...], number of (a, b, offset) checks).
    Time O(R^2 * L) worst case (every read shares every prefix), about O(R * L)
    on real genomes; space O(R) for the index plus the overlap list.
    """
    prefix_index: dict[str, list[int]] = {}
    for b, read in enumerate(reads):
        if len(read) >= min_overlap:
            prefix_index.setdefault(read[:min_overlap], []).append(b)

    overlaps: list[tuple[int, int, int]] = []
    checks = 0
    for a, ra in enumerate(reads):
        found: set[int] = set()
        for o in range(1, len(ra) - min_overlap + 1):  # small o = long overlap, found first
            olen = len(ra) - o
            for b in prefix_index.get(ra[o : o + min_overlap], ()):
                if b == a or b in found or len(reads[b]) < olen:
                    continue
                checks += 1
                rb = reads[b]
                j = min_overlap
                while j < olen and ra[o + j] == rb[j]:
                    j += 1
                if j == olen:
                    overlaps.append((olen, a, b))
                    found.add(b)
    return overlaps, checks


def _find(parent: list[int], x: int) -> int:
    while parent[x] != x:
        parent[x] = parent[parent[x]]
        x = parent[x]
    return x


def greedy_assemble(reads: list[str], min_overlap: int = 20) -> GreedyResult:
    """Assemble reads by greedily merging the pair with the largest overlap.

    Shortest Common Superstring is NP-hard, so this is a heuristic (it can pick
    a wrong merge in repeats), not an exact algorithm.
    1. Drop duplicate reads.
    2. Find all suffix-prefix overlaps of at least min_overlap (find_overlaps).
    3. Sort overlaps from largest to smallest (ties by read ids, so results are
       repeatable) and accept a -> b if a has no successor yet, b has no
       predecessor yet, and a and b are not already in the same chain (union-find
       stops cycles). This is the same as repeatedly merging the two strings with
       the largest overlap, done on reads.
    4. Spell each chain into a contig. Stops when no overlap >= min_overlap is left.
    Returns the contigs and the number of overlap checks.
    Time O(R^2 * L) worst case, dominated on real data by finding overlaps
    (about O(R * L)) and sorting them (O(E log E) for E overlaps); space O(R + E).
    """
    unique = list(dict.fromkeys(reads))
    overlaps, checks = find_overlaps(unique, min_overlap)
    overlaps.sort(key=lambda t: (-t[0], t[1], t[2]))

    n = len(unique)
    succ: dict[int, tuple[int, int]] = {}
    has_pred = [False] * n
    parent = list(range(n))
    for olen, a, b in overlaps:
        if a in succ or has_pred[b]:
            continue
        ra, rb = _find(parent, a), _find(parent, b)
        if ra == rb:
            continue
        succ[a] = (b, olen)
        has_pred[b] = True
        parent[ra] = rb

    contigs = []
    for start in range(n):
        if has_pred[start]:
            continue
        parts = [unique[start]]
        cur = start
        while cur in succ:
            nxt, olen = succ[cur]
            parts.append(unique[nxt][olen:])
            cur = nxt
        contigs.append("".join(parts))
    return GreedyResult(contigs, checks)


def greedy_scs(reads: list[str]) -> str:
    """Greedy superstring: the same greedy merge rule as greedy_assemble, min overlap 1.

    Contained reads are removed first (as for the exact solver), then
    greedy_assemble merges by largest overlap down to overlaps of 1 letter, and the
    remaining contigs are concatenated. After containment removal no two chain ends
    can still overlap (that overlap would have been merged), so the order of
    concatenation does not change the length.
    Time as greedy_assemble plus O(R^2 * L) for containment.
    """
    from genomelens.assembly.exact_scs import remove_contained

    return "".join(greedy_assemble(remove_contained(reads), min_overlap=1).contigs)
