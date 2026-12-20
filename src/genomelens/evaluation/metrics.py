"""Evaluation metrics."""

from genomelens.mapping.kmer_index import build_kmer_index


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


def n50(lengths: list[int]) -> int:
    """N50: the largest length L such that contigs of length >= L hold at least half the total.

    Sort lengths from longest to shortest and add them up until the sum reaches
    half the total. Returns 0 for an empty list. Time O(c log c) for c contigs.
    """
    total = sum(lengths)
    running = 0
    for length in sorted(lengths, reverse=True):
        running += length
        if 2 * running >= total:
            return length
    return 0


def assembly_stats(contigs: list[str]) -> dict[str, int]:
    """Number of contigs, total length, longest contig and N50 (every contig counted)."""
    lengths = [len(c) for c in contigs]
    return {
        "n_contigs": len(lengths),
        "total_length": sum(lengths),
        "longest": max(lengths, default=0),
        "n50": n50(lengths),
    }


def genome_fraction(contigs: list[str], reference: str, k: int = 15) -> float:
    """Percentage of reference positions covered by exact k-mer hits from the contigs.

    Method: build the Phase 1 k-mer index of the reference; for every k-mer of
    every contig, mark reference positions [pos, pos + k) as covered for each
    position where that k-mer occurs. A k-mer in a repeat credits every copy,
    so repeats can be slightly over-counted. Contig k-mers that contain an error
    get no hit, so a wrong letter leaves a small gap.
    Time O(n) to index plus O(C * k) marking for C contig letters; space O(n).
    """
    if not reference:
        return 0.0
    index = build_kmer_index(reference, k)
    covered = bytearray(len(reference))
    for contig in contigs:
        for i in range(len(contig) - k + 1):
            for pos in index.get(contig[i : i + k], ()):
                covered[pos : pos + k] = b"\x01" * k
    return 100.0 * sum(covered) / len(reference)
