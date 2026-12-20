"""Read simulator: fixed-length, forward-strand reads with substitution, insertion and deletion errors."""

import csv
import math
import random
from dataclasses import dataclass
from pathlib import Path

BASES = "ACGT"


@dataclass
class Read:
    read_id: int
    true_start: int  # 0-based genome position of the first letter copied from the genome
    sequence: str
    n_errors: int  # n_sub + n_ins + n_del
    n_sub: int = 0
    n_ins: int = 0
    n_del: int = 0


def n_reads_for_coverage(coverage: float, genome_length: int, read_len: int = 100) -> int:
    """Number of reads needed for the given coverage: ceil(coverage * G / L)."""
    return math.ceil(coverage * genome_length / read_len)


def _substitute(rng: random.Random, base: str) -> str:
    return rng.choice([b for b in BASES if b != base])


def _read_with_indels(rng: random.Random, genome: str, read_len: int, sub_rate: float,
                      ins_rate: float, del_rate: float) -> tuple[int, str, int, int, int]:
    """Walk the genome from a random start, making one random choice per step.

    Each step is a deletion (skip a genome letter) with probability del_rate, an
    insertion (add a random letter) with probability ins_rate, or else a copy of
    the next genome letter, which is then substituted with probability sub_rate.
    Stops at exactly read_len letters. Returns (true_start, sequence, n_sub, n_ins, n_del).
    """
    start = rng.randint(0, len(genome) - read_len - read_len // 2)  # room for deletions
    pos = start
    out: list[str] = []
    first = None
    n_sub = n_ins = n_del = 0
    while len(out) < read_len:
        r = rng.random()
        if r < del_rate:
            pos += 1
            n_del += 1
            continue
        if r < del_rate + ins_rate:
            out.append(rng.choice(BASES))
            n_ins += 1
            continue
        if first is None:
            first = pos
        base = genome[pos]
        pos += 1
        if rng.random() < sub_rate:
            base = _substitute(rng, base)
            n_sub += 1
        out.append(base)
    return (first if first is not None else start), "".join(out), n_sub, n_ins, n_del


def simulate_reads(
    genome: str, n_reads: int, read_len: int = 100, sub_rate: float = 0.0, seed: int = 42,
    *, ins_rate: float = 0.0, del_rate: float = 0.0,
) -> list[Read]:
    """Sample n_reads reads uniformly from the genome and add errors.

    Substitutions: each copied letter is replaced by a different random letter with
    probability sub_rate. Insertions and deletions (ins_rate, del_rate) are added
    per step while the read is built, and the read is still exactly read_len long.
    With ins_rate = del_rate = 0 the random numbers are drawn in exactly the same
    order as the substitution-only simulator, so the reads are identical to it.
    Starts are uniform in [0, len(genome) - read_len] without indels (0-based).
    Time O(R * L), space O(R * L) for R reads of length L.
    """
    if read_len > len(genome):
        raise ValueError("read_len is longer than the genome")
    rng = random.Random(seed)
    reads = []
    indels = ins_rate + del_rate > 0
    for i in range(n_reads):
        if indels:
            start, seq, n_sub, n_ins, n_del = _read_with_indels(rng, genome, read_len, sub_rate,
                                                                ins_rate, del_rate)
            reads.append(Read(i, start, seq, n_sub + n_ins + n_del, n_sub, n_ins, n_del))
            continue
        start = rng.randint(0, len(genome) - read_len)
        letters = list(genome[start : start + read_len])
        errors = 0
        for j in range(read_len):
            if rng.random() < sub_rate:
                letters[j] = _substitute(rng, letters[j])
                errors += 1
        reads.append(Read(i, start, "".join(letters), errors, errors))
    return reads


def save_reads(reads: list[Read], path: str | Path, with_indels: bool = False) -> None:
    """Write reads to CSV: read_id, true_start, sequence, n_errors (plus n_sub, n_ins, n_del if with_indels)."""
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        header = ["read_id", "true_start", "sequence", "n_errors"]
        w.writerow(header + (["n_sub", "n_ins", "n_del"] if with_indels else []))
        for r in reads:
            row = [r.read_id, r.true_start, r.sequence, r.n_errors]
            w.writerow(row + ([r.n_sub, r.n_ins, r.n_del] if with_indels else []))


def load_reads(path: str | Path) -> list[Read]:
    """Read a CSV written by save_reads (either column layout)."""
    reads = []
    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            n_errors = int(row["n_errors"])
            if "n_sub" in row:
                subs, ins, dels = int(row["n_sub"]), int(row["n_ins"]), int(row["n_del"])
            else:
                subs, ins, dels = n_errors, 0, 0
            reads.append(Read(int(row["read_id"]), int(row["true_start"]), row["sequence"],
                              n_errors, subs, ins, dels))
    return reads
