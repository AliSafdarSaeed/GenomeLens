import random

from genomelens.mapping.kmp import kmp_search, prefix_function
from genomelens.mapping.naive import naive_search


def test_prefix_function():
    assert prefix_function("ABABACA")[0] == [0, 0, 1, 2, 3, 0, 1]
    assert prefix_function("AAAA")[0] == [0, 1, 2, 3]


def test_known_matches():
    assert kmp_search("ACGTACGG", "TACG")[0] == [3]
    assert kmp_search("AAAAAA", "AAAA")[0] == [0, 1, 2]
    assert kmp_search("ACGTACGT", "GGG")[0] == []
    assert kmp_search("ACG", "ACGT") == ([], 0)


def test_matches_naive_on_random_strings():
    rng = random.Random(42)
    for _ in range(200):
        text = "".join(rng.choice("AC") for _ in range(rng.randint(1, 200)))
        pattern = "".join(rng.choice("AC") for _ in range(rng.randint(1, 6)))
        assert kmp_search(text, pattern)[0] == naive_search(text, pattern)[0]


def test_linear_comparisons():
    # at most 2n comparisons for the scan plus 2m for the prefix function
    text, pattern = "A" * 1000, "A" * 9 + "C"
    _, comps = kmp_search(text, pattern)
    assert comps <= 2 * len(text) + 2 * len(pattern)


def test_worst_case_input_stays_linear():
    n, m = 500, 20
    positions, comps = kmp_search("A" * n, "A" * (m - 1) + "C")
    assert positions == []
    assert comps <= 2 * n + 2 * m
