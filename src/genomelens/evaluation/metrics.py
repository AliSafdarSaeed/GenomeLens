"""Evaluation metrics."""


def mapping_accuracy(mapped: list[int | None], true: list[int], tolerance: int = 5) -> float:
    """Fraction of reads whose mapped start is within +-tolerance of the true start.

    Unmapped reads (None) count as wrong. Time O(R).
    """
    if len(mapped) != len(true):
        raise ValueError("mapped and true must have the same length")
    if not true:
        return 0.0
    correct = sum(1 for p, t in zip(mapped, true) if p is not None and abs(p - t) <= tolerance)
    return correct / len(true)
