from genomelens.mapping.naive import naive_search


def test_single_match():
    assert naive_search("ACGTACGG", "TACG")[0] == [3]


def test_overlapping_matches():
    assert naive_search("AAAAAA", "AAAA")[0] == [0, 1, 2]


def test_no_match():
    assert naive_search("ACGTACGT", "GGG")[0] == []


def test_pattern_longer_than_text():
    assert naive_search("ACG", "ACGT") == ([], 0)


def test_comparison_count_worst_case():
    # every shift compares all m characters: (n - m + 1) * m
    _, comps = naive_search("A" * 10, "AAA")
    assert comps == 8 * 3


def test_worst_case_is_n_times_m():
    n, m = 500, 20
    _, comps = naive_search("A" * n, "A" * (m - 1) + "C")
    assert comps == (n - m + 1) * m
