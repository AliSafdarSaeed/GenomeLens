"""Naive (brute-force) exact string matching."""


def naive_search(text: str, pattern: str) -> tuple[list[int], int]:
    """Find every position where pattern occurs exactly in text.

    Tries each shift i in 0..n-m and compares characters left to right until
    a mismatch or a full match.
    Returns (sorted 0-based match positions, number of character comparisons).
    Time O(n * m) worst case, O(n) typical on random DNA; extra space O(1)
    besides the output.
    """
    n, m = len(text), len(pattern)
    positions: list[int] = []
    comparisons = 0
    if m == 0 or m > n:
        return positions, comparisons
    for i in range(n - m + 1):
        j = 0
        while j < m:
            comparisons += 1
            if text[i + j] != pattern[j]:
                break
            j += 1
        if j == m:
            positions.append(i)
    return positions, comparisons
