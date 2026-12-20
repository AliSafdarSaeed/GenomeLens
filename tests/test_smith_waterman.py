from genomelens.mapping.smith_waterman import smith_waterman


def test_acgt_vs_agt():
    aln = smith_waterman("ACGT", "AGT")
    assert aln.score == 5
    assert (aln.aligned_a, aln.aligned_b) == ("ACGT", "A-GT")
    assert (aln.a_start, aln.a_end, aln.b_start, aln.b_end) == (0, 4, 0, 3)
    assert aln.cells == 12


def test_local_region_inside_longer_string():
    aln = smith_waterman("GATTACA", "TTTGATTACATTT")
    assert aln.score == 14
    assert (aln.b_start, aln.b_end) == (3, 10)
    assert aln.aligned_a == aln.aligned_b == "GATTACA"


def test_no_similarity():
    aln = smith_waterman("AAAA", "CCCC")
    assert aln.score == 0
    assert aln.aligned_a == ""


def test_mismatch_inside():
    aln = smith_waterman("ACGTTACG", "ACGATACG")
    assert aln.score == 7 * 2 - 1
    assert aln.aligned_b == "ACGATACG"


def test_path_ends_at_best_cell():
    aln = smith_waterman("ACGT", "AGT")
    assert aln.path[-1] == (4, 3)
    assert aln.matrix[4][3] == 5


# ---- Version 2: banded Smith-Waterman ----

import random

from genomelens.mapping.smith_waterman import banded_smith_waterman


def _mutate(seq: str, rng: random.Random, n_indels: int) -> str:
    s = list(seq)
    for _ in range(n_indels):
        p = rng.randrange(10, len(s) - 10)
        if rng.random() < 0.5:
            s.insert(p, rng.choice("ACGT"))
        else:
            del s[p]
    return "".join(s)


def test_wide_band_equals_full():
    rng = random.Random(42)
    for _ in range(100):
        a = "".join(rng.choice("ACGT") for _ in range(rng.randint(1, 25)))
        b = "".join(rng.choice("ACGT") for _ in range(rng.randint(1, 25)))
        full = smith_waterman(a, b)
        band = banded_smith_waterman(a, b, diag=0, w=60)
        assert (band.score, band.a_start, band.a_end, band.b_start, band.b_end) == \
               (full.score, full.a_start, full.a_end, full.b_start, full.b_end)
        assert (band.aligned_a, band.aligned_b) == (full.aligned_a, full.aligned_b)
        assert band.path == full.path


def test_band_matches_full_on_reads_with_indels():
    rng = random.Random(7)
    for _ in range(30):
        genome = "".join(rng.choice("ACGT") for _ in range(120))
        read = _mutate(genome[10:110], rng, rng.randint(2, 3))
        full = smith_waterman(read, genome)
        band = banded_smith_waterman(read, genome, diag=10, w=10)
        assert band.score == full.score
        assert band.cells < full.cells


def test_band_cell_count():
    band = banded_smith_waterman("A" * 100, "A" * 120, diag=10, w=10)
    assert band.cells == 100 * 21
    assert band.score == 200
