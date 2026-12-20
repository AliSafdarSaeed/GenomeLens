import random

from genomelens.assembly.greedy import find_overlaps, greedy_assemble


def tiny_genome(length: int = 60, k: int = 20, seed: int = 5) -> str:
    """Random genome with no repeated k-mer."""
    rng = random.Random(seed)
    while True:
        g = "".join(rng.choice("ACGT") for _ in range(length))
        kmers = [g[i : i + k] for i in range(length - k + 1)]
        if len(set(kmers)) == len(kmers):
            return g


def tiled_reads(genome: str, read_len: int = 30) -> list[str]:
    """Every read start, each read twice (error-free, high coverage)."""
    reads = [genome[i : i + read_len] for i in range(len(genome) - read_len + 1)]
    return reads + reads


def test_rebuilds_tiny_genome():
    g = tiny_genome()
    assert greedy_assemble(tiled_reads(g), min_overlap=20).contigs == [g]


def test_rebuilds_with_shuffled_reads():
    g = tiny_genome()
    reads = tiled_reads(g)
    random.Random(1).shuffle(reads)
    assert greedy_assemble(reads, min_overlap=20).contigs == [g]


def test_three_reads_hand_made():
    reads = ["AAACCCGGG", "CCCGGGTTT", "GGGTTTAAA"]
    overlaps, _ = find_overlaps(reads, min_overlap=3)
    assert (6, 0, 1) in overlaps and (6, 1, 2) in overlaps and (3, 2, 0) in overlaps
    # the cycle 2 -> 0 must be refused
    assert greedy_assemble(reads, min_overlap=3).contigs == ["AAACCCGGGTTTAAA"]


def test_no_overlaps_gives_one_contig_per_read():
    reads = ["A" * 30, "C" * 30, "G" * 30]
    res = greedy_assemble(reads, min_overlap=20)
    assert sorted(res.contigs) == sorted(reads)
    assert res.comparisons == 0
