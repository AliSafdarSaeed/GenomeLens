"""Tracers for naive search and KMP (prefix table build, then scan).

Each mirrors the loop in mapping/naive.py or mapping/kmp.py, comparison for
comparison, so the counts match the real functions exactly.
"""

from __future__ import annotations


def naive_trace(text: str, pattern: str) -> tuple[list[dict], tuple[list[int], int]]:
    """One frame per letter comparison of naive_search.

    Frame: shift (pattern start in text), j (pattern index compared), match,
    comparisons so far, found (positions so far), done_shift (True when this
    comparison ends the shift, by a mismatch or a full match).
    Returns (frames, (positions, comparisons)) like naive_search.
    """
    n, m = len(text), len(pattern)
    frames: list[dict] = []
    positions: list[int] = []
    comparisons = 0
    if m == 0 or m > n:
        return frames, (positions, comparisons)
    for i in range(n - m + 1):
        j = 0
        while j < m:
            comparisons += 1
            match = text[i + j] == pattern[j]
            full = match and j == m - 1
            if full:
                positions.append(i)
            frames.append({"shift": i, "j": j, "match": match, "comparisons": comparisons,
                           "found": positions[:], "done_shift": (not match) or full})
            if not match:
                break
            j += 1
    return frames, (positions, comparisons)


def prefix_trace(pattern: str) -> tuple[list[dict], tuple[list[int], int]]:
    """One frame per comparison of prefix_function.

    Frame: phase "build", q (position being filled), k (pattern index compared
    with pattern[q]), match, pi (table after this step), comparisons, and
    action: "extend" (pi[q] = k + 1), "fallback" (k jumps to pi[k - 1]) or
    "zero" (pi[q] = 0).
    Returns (frames, (pi, comparisons)) like prefix_function.
    """
    m = len(pattern)
    pi = [0] * m
    comparisons = 0
    frames: list[dict] = []
    k = 0
    for q in range(1, m):
        while k > 0:
            comparisons += 1
            if pattern[k] == pattern[q]:
                break
            new_k = pi[k - 1]
            frames.append({"phase": "build", "q": q, "k": k, "match": False, "action": "fallback",
                           "new_k": new_k, "pi": pi[:], "comparisons": comparisons})
            k = new_k
        else:
            comparisons += 1
            if pattern[k] != pattern[q]:
                pi[q] = 0
                frames.append({"phase": "build", "q": q, "k": k, "match": False, "action": "zero",
                               "new_k": 0, "pi": pi[:], "comparisons": comparisons})
                continue
        k += 1
        pi[q] = k
        frames.append({"phase": "build", "q": q, "k": k - 1, "match": True, "action": "extend",
                       "new_k": k, "pi": pi[:], "comparisons": comparisons})
    return frames, (pi, comparisons)


def kmp_trace(text: str, pattern: str) -> tuple[list[dict], tuple[list[int], int]]:
    """Frames for the whole of kmp_search: the prefix table build, then the scan.

    Scan frame: phase "scan", i (text index), q (pattern letters matched before
    this comparison, so pattern[q] is compared with text[i]), match, action:
    "advance" (q + 1), "jump" (mismatch, q falls back to pi[q - 1] without moving
    i back), "move_on" (mismatch with q = 0) or "found" (a full match, no
    comparison; q falls back to pi[m - 1]); new_q, found, comparisons.
    Returns (frames, (positions, comparisons)) like kmp_search.
    """
    n, m = len(text), len(pattern)
    positions: list[int] = []
    if m == 0 or m > n:
        return [], (positions, 0)
    frames, (pi, comparisons) = prefix_trace(pattern)
    q = 0
    for i in range(n):
        while True:
            comparisons += 1
            if pattern[q] == text[i]:
                frames.append({"phase": "scan", "i": i, "q": q, "match": True, "action": "advance",
                               "new_q": q + 1, "found": positions[:], "comparisons": comparisons, "pi": pi})
                q += 1
                break
            if q == 0:
                frames.append({"phase": "scan", "i": i, "q": 0, "match": False, "action": "move_on",
                               "new_q": 0, "found": positions[:], "comparisons": comparisons, "pi": pi})
                break
            new_q = pi[q - 1]
            frames.append({"phase": "scan", "i": i, "q": q, "match": False, "action": "jump",
                           "new_q": new_q, "found": positions[:], "comparisons": comparisons, "pi": pi})
            q = new_q
        if q == m:
            positions.append(i - m + 1)
            new_q = pi[q - 1]
            frames.append({"phase": "scan", "i": i, "q": q, "match": True, "action": "found",
                           "new_q": new_q, "found": positions[:], "comparisons": comparisons, "pi": pi})
            q = new_q
    return frames, (positions, comparisons)
