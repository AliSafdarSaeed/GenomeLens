"""Knuth-Morris-Pratt exact string matching."""


def prefix_function(pattern: str) -> tuple[list[int], int]:
    """Compute the KMP prefix function (failure table) of pattern.

    pi[q] is the length of the longest proper prefix of pattern[:q+1] that is
    also a suffix of it.
    Returns (pi, number of character comparisons).
    Time O(m), space O(m).
    """
    m = len(pattern)
    pi = [0] * m
    comparisons = 0
    k = 0
    for q in range(1, m):
        while k > 0:
            comparisons += 1
            if pattern[k] == pattern[q]:
                break
            k = pi[k - 1]
        else:
            comparisons += 1
            if pattern[k] != pattern[q]:
                pi[q] = 0
                continue
        k += 1
        pi[q] = k
    return pi, comparisons


def kmp_search(text: str, pattern: str) -> tuple[list[int], int]:
    """Find every position where pattern occurs exactly in text using KMP.

    The prefix function lets the scan skip shifts that cannot match, so each
    text character is examined an amortised constant number of times.
    Returns (sorted 0-based match positions, character comparisons including
    the prefix-function build).
    Time O(n + m), space O(m).
    """
    n, m = len(text), len(pattern)
    positions: list[int] = []
    if m == 0 or m > n:
        return positions, 0
    pi, comparisons = prefix_function(pattern)
    q = 0  # number of pattern characters matched so far
    for i in range(n):
        while True:
            comparisons += 1
            if pattern[q] == text[i]:
                q += 1
                break
            if q == 0:
                break
            q = pi[q - 1]
        if q == m:
            positions.append(i - m + 1)
            q = pi[q - 1]
    return positions, comparisons
