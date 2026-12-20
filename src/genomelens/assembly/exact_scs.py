"""Exact Shortest Common Superstring by dynamic programming over subsets (Held-Karp style).

Only feasible for a handful of reads: the running time grows as 2^R, which is the
practical face of SCS being NP-hard.
"""

from array import array
from dataclasses import dataclass

from genomelens.mapping.kmp import kmp_search, prefix_function


@dataclass
class SCSResult:
    superstring: str
    length: int
    states: int  # (subset, last read) DP states reached


def remove_contained(reads: list[str]) -> list[str]:
    """Drop duplicate reads and reads that are substrings of another read.

    A contained read never changes the shortest superstring, and the DP below
    assumes no read sits inside another. Substring checks use our KMP search.
    Keeps the first-seen order. Time O(R^2 * L), space O(R * L).
    """
    unique = list(dict.fromkeys(reads))
    kept = []
    for i, r in enumerate(unique):
        contained = False
        for j, s in enumerate(unique):
            if i != j and len(s) >= len(r) and kmp_search(s, r)[0]:
                contained = True
                break
        if not contained:
            kept.append(r)
    return kept


def overlap(a: str, b: str) -> int:
    """Length of the longest proper suffix of a that is also a prefix of b.

    Uses the KMP prefix function of b + separator + a: its last value is the
    longest prefix of b ending at the end of a. Time O(len(a) + len(b)).
    """
    pi, _ = prefix_function(b + "\x00" + a)
    return min(pi[-1], len(a) - 1, len(b) - 1) if pi else 0


def merge_in_order(reads: list[str], order: list[int], ov: list[list[int]]) -> str:
    """Spell the superstring that merges the reads in the given order."""
    parts = [reads[order[0]]]
    for prev, cur in zip(order, order[1:]):
        parts.append(reads[cur][ov[prev][cur]:])
    return "".join(parts)


def exact_scs(reads: list[str]) -> SCSResult:
    """Shortest superstring of the reads, exactly.

    After removing contained reads, the shortest superstring is the merge order
    with the largest total overlap between neighbours. dp[mask][last] is the best
    total overlap of an order that uses exactly the reads in mask and ends with
    last; it is extended one read at a time:
        dp[mask | {nxt}][nxt] = max(dp[mask][last] + overlap(last, nxt))
    Parent pointers rebuild the best order. Length = sum of lengths - best overlap.
    Time O(2^R * R^2) after an O(R^2 * L) overlap table; space O(2^R * R).
    """
    reads = remove_contained(reads)
    r = len(reads)
    if r == 0:
        return SCSResult("", 0, 0)
    ov = [[overlap(a, b) if i != j else 0 for j, b in enumerate(reads)] for i, a in enumerate(reads)]
    size = 1 << r
    # flat tables indexed mask * r + last; array('i') keeps 4 bytes per entry
    dp = array("i", [-1]) * (size * r)
    parent = array("i", [-1]) * (size * r)
    for i in range(r):
        dp[(1 << i) * r + i] = 0
    states = 0
    for mask in range(1, size):
        base = mask * r
        for last in range(r):
            v = dp[base + last]
            if v < 0:
                continue
            states += 1
            row = ov[last]
            for nxt in range(r):
                bit = 1 << nxt
                if mask & bit:
                    continue
                idx = (mask | bit) * r + nxt
                nv = v + row[nxt]
                if nv > dp[idx]:
                    dp[idx] = nv
                    parent[idx] = last

    full = size - 1
    last = max(range(r), key=lambda i: (dp[full * r + i], -i))
    best = dp[full * r + last]
    order = []
    mask = full
    while last != -1:
        order.append(last)
        prev = parent[mask * r + last]
        mask ^= 1 << last
        last = prev
    order.reverse()
    superstring = merge_in_order(reads, order, ov)
    assert len(superstring) == sum(map(len, reads)) - best
    return SCSResult(superstring, len(superstring), states)
