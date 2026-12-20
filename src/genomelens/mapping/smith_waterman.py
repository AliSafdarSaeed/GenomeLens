"""Smith-Waterman local alignment with traceback (dynamic programming)."""

from dataclasses import dataclass, field


@dataclass
class Alignment:
    score: int
    a_start: int  # 0-based, inclusive
    a_end: int  # 0-based, exclusive
    b_start: int
    b_end: int
    aligned_a: str
    aligned_b: str
    cells: int  # DP cells filled
    matrix: list[list[int]] = field(repr=False)
    path: list[tuple[int, int]] = field(repr=False)  # traceback cells (matrix coordinates)


def smith_waterman(a: str, b: str, match: int = 2, mismatch: int = -1, gap: int = -1) -> Alignment:
    """Best local alignment of a and b.

    Fills H[i][j] = max(0, H[i-1][j-1] + s(a_i, b_j), H[i-1][j] + gap, H[i][j-1] + gap),
    then traces back from the highest cell (first one in row order on ties) until
    a zero cell. Traceback prefers diagonal, then up (gap in b), then left (gap in a).
    Returns an Alignment with the score, the aligned region in both strings
    (0-based, end exclusive), the aligned strings with '-' for gaps, the number of
    cells filled, the matrix and the traceback path.
    Time O(len(a) * len(b)), space O(len(a) * len(b)).
    """
    rows, cols = len(a) + 1, len(b) + 1
    H = [[0] * cols for _ in range(rows)]
    best, bi, bj = 0, 0, 0
    for i in range(1, rows):
        ai = a[i - 1]
        prev, cur = H[i - 1], H[i]
        for j in range(1, cols):
            diag = prev[j - 1] + (match if ai == b[j - 1] else mismatch)
            up = prev[j] + gap
            left = cur[j - 1] + gap
            v = diag
            if up > v:
                v = up
            if left > v:
                v = left
            if v < 0:
                v = 0
            cur[j] = v
            if v > best:
                best, bi, bj = v, i, j

    out_a: list[str] = []
    out_b: list[str] = []
    path: list[tuple[int, int]] = []
    i, j = bi, bj
    while i > 0 and j > 0 and H[i][j] > 0:
        path.append((i, j))
        s = match if a[i - 1] == b[j - 1] else mismatch
        if H[i][j] == H[i - 1][j - 1] + s:
            out_a.append(a[i - 1])
            out_b.append(b[j - 1])
            i, j = i - 1, j - 1
        elif H[i][j] == H[i - 1][j] + gap:
            out_a.append(a[i - 1])
            out_b.append("-")
            i -= 1
        else:
            out_a.append("-")
            out_b.append(b[j - 1])
            j -= 1
    path.reverse()
    return Alignment(
        score=best,
        a_start=i,
        a_end=bi,
        b_start=j,
        b_end=bj,
        aligned_a="".join(reversed(out_a)),
        aligned_b="".join(reversed(out_b)),
        cells=(rows - 1) * (cols - 1),
        matrix=H,
        path=path,
    )
