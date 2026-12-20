import pytest

from genomelens.mapping.kmer_index import build_kmer_index


def test_positions():
    genome = "ACGTACGTACGTACGTAAAA"
    index = build_kmer_index(genome, k=12)
    assert index["ACGTACGTACGT"] == [0, 4]
    assert sum(len(v) for v in index.values()) == len(genome) - 12 + 1


def test_k_range():
    with pytest.raises(ValueError):
        build_kmer_index("ACGT" * 10, k=10)
    with pytest.raises(ValueError):
        build_kmer_index("ACGT" * 10, k=16)
    build_kmer_index("ACGT" * 10, k=15)
