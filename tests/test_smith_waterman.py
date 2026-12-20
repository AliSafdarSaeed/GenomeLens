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
