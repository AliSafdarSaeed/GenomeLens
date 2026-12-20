import random
from pathlib import Path

import pytest

from genomelens.fasta import read_fasta
from genomelens.mapping.kmer_index import build_kmer_index
from genomelens.mapping.seed_extend import seed_extend_map
from genomelens.simulate import simulate_reads

PHIX = Path(__file__).resolve().parents[1] / "data" / "raw" / "phix174.fasta"
_rng = random.Random(3)
RANDOM_GENOME = "".join(_rng.choice("ACGT") for _ in range(3000))


def test_maps_read_with_errors():
    index = build_kmer_index(RANDOM_GENOME, 12)
    read = list(RANDOM_GENOME[1000:1100])
    read[5] = "A" if read[5] != "A" else "C"
    read[50] = "A" if read[50] != "A" else "C"
    res = seed_extend_map("".join(read), RANDOM_GENOME, index, 12)
    assert res.start == 1000


def test_unmapped_when_no_seed_hits():
    index = build_kmer_index("A" * 500, 12)
    res = seed_extend_map("C" * 100, "A" * 500, index, 12)
    assert res.start is None


def test_read_at_genome_edges():
    index = build_kmer_index(RANDOM_GENOME, 12)
    assert seed_extend_map(RANDOM_GENOME[:100], RANDOM_GENOME, index).start == 0
    end = len(RANDOM_GENOME) - 100
    assert seed_extend_map(RANDOM_GENOME[end:], RANDOM_GENOME, index).start == end


@pytest.mark.skipif(not PHIX.exists(), reason="run scripts/download_genomes.py first")
def test_error_free_phix_reads_map_exactly():
    _, genome = read_fasta(PHIX)
    index = build_kmer_index(genome, 12)
    reads = simulate_reads(genome, 300, 100, 0.0, seed=42)
    for r in reads:
        assert seed_extend_map(r.sequence, genome, index, 12).start == r.true_start


# ---- Version 2: banded option ----

@pytest.mark.skipif(not PHIX.exists(), reason="run scripts/download_genomes.py first")
def test_banded_maps_error_free_phix_reads_exactly():
    _, genome = read_fasta(PHIX)
    index = build_kmer_index(genome, 12)
    for r in simulate_reads(genome, 300, 100, 0.0, seed=42):
        res = seed_extend_map(r.sequence, genome, index, 12, band=10)
        assert res.start == r.true_start
        assert res.ops <= 8 + 100 * 21


def test_band_none_is_the_old_full_alignment():
    index = build_kmer_index(RANDOM_GENOME, 12)
    res = seed_extend_map(RANDOM_GENOME[1000:1100], RANDOM_GENOME, index, 12)
    assert res.ops == 8 + 100 * 120


# ---- Version 2: repeat-aware mapping ----

def _genome_with_repeat() -> tuple[str, int, int]:
    """Random genome with a 150 bp segment copied to a second place."""
    rng = random.Random(11)
    g = [rng.choice("ACGT") for _ in range(3000)]
    g[2000:2150] = g[500:650]
    return "".join(g), 500, 2000


def test_read_in_repeat_is_ambiguous_with_both_positions():
    g, p1, p2 = _genome_with_repeat()
    index = build_kmer_index(g, 12)
    res = seed_extend_map(g[520:620], g, index, 12, max_candidates=10)
    assert res.ambiguous
    assert res.positions == [520, p2 + 20]
    assert res.extra_ops > 0


def test_unique_read_is_not_ambiguous():
    g, _, _ = _genome_with_repeat()
    index = build_kmer_index(g, 12)
    res = seed_extend_map(g[1200:1300], g, index, 12, max_candidates=10)
    assert not res.ambiguous and res.positions == [1200]


def test_repeat_aware_keeps_old_start_score_ops():
    g, _, _ = _genome_with_repeat()
    index = build_kmer_index(g, 12)
    for s in (0, 520, 1200, 2010, 2890):
        read = g[s : s + 100]
        old = seed_extend_map(read, g, index, 12)
        new = seed_extend_map(read, g, index, 12, max_candidates=10)
        assert (new.start, new.score, new.ops) == (old.start, old.score, old.ops)
