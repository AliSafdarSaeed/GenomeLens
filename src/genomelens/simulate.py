"""Read simulator: fixed-length, forward-strand reads with random substitution errors."""

import csv
import math
import random
from dataclasses import dataclass
from pathlib import Path

BASES = "ACGT"


@dataclass
class Read:
    read_id: int
    true_start: int
    sequence: str
    n_errors: int


def n_reads_for_coverage(coverage: float, genome_length: int, read_len: int = 100) -> int:
    """Number of reads needed for the given coverage: ceil(coverage * G / L)."""
    return math.ceil(coverage * genome_length / read_len)


def simulate_reads(
    genome: str, n_reads: int, read_len: int = 100, error_rate: float = 0.0, seed: int = 42
) -> list[Read]:
    """Sample n_reads reads uniformly from the genome and add substitution errors.

    Each base is replaced by a different random base with probability error_rate.
    Starts are uniform in [0, len(genome) - read_len] (0-based).
    Time O(R * L), space O(R * L) for R reads of length L.
    """
    if read_len > len(genome):
        raise ValueError("read_len is longer than the genome")
    rng = random.Random(seed)
    reads = []
    for i in range(n_reads):
        start = rng.randint(0, len(genome) - read_len)
        letters = list(genome[start : start + read_len])
        errors = 0
        for j in range(read_len):
            if rng.random() < error_rate:
                letters[j] = rng.choice([b for b in BASES if b != letters[j]])
                errors += 1
        reads.append(Read(i, start, "".join(letters), errors))
    return reads


def save_reads(reads: list[Read], path: str | Path) -> None:
    """Write reads to CSV with columns read_id, true_start, sequence, n_errors."""
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["read_id", "true_start", "sequence", "n_errors"])
        for r in reads:
            w.writerow([r.read_id, r.true_start, r.sequence, r.n_errors])


def load_reads(path: str | Path) -> list[Read]:
    """Read a CSV written by save_reads."""
    with open(path, newline="") as f:
        return [
            Read(int(row["read_id"]), int(row["true_start"]), row["sequence"], int(row["n_errors"]))
            for row in csv.DictReader(f)
        ]
