"""Every tracer gives exactly the real algorithm's answer, on many random small inputs."""

import random

import pytest

from genomelens.mapping.kmp import kmp_search, prefix_function
from genomelens.mapping.naive import naive_search
from genomelens.tracers.exact_search import kmp_trace, naive_trace, prefix_trace

N_RANDOM = 150


def random_pairs(seed: int, alphabet: str = "AC", max_n: int = 30, max_m: int = 6):
    """Small alphabets so matches, repeats and KMP fall-backs happen often."""
    rng = random.Random(seed)
    for _ in range(N_RANDOM):
        n = rng.randint(1, max_n)
        m = rng.randint(1, max_m)
        text = "".join(rng.choice(alphabet) for _ in range(n))
        pattern = "".join(rng.choice(alphabet) for _ in range(m))
        yield text, pattern


@pytest.mark.parametrize("alphabet", ["AC", "ACGT"])
def test_naive_trace_matches_naive_search(alphabet):
    for text, pattern in random_pairs(1, alphabet):
        frames, final = naive_trace(text, pattern)
        assert final == naive_search(text, pattern)
        assert len(frames) == final[1]  # one frame per comparison
        if frames:
            assert frames[-1]["found"] == final[0]


def test_naive_trace_worst_case_count():
    n, m = 40, 6
    frames, (_, comps) = naive_trace("A" * n, "A" * (m - 1) + "C")
    assert comps == (n - m + 1) * m == len(frames)


@pytest.mark.parametrize("alphabet", ["AC", "ACGT"])
def test_prefix_trace_matches_prefix_function(alphabet):
    for _, pattern in random_pairs(2, alphabet, max_m=12):
        frames, final = prefix_trace(pattern)
        assert final == prefix_function(pattern)
        if frames:
            assert frames[-1]["pi"] == final[0]


def test_prefix_table_of_ababac():
    frames, (pi, _) = prefix_trace("ABABAC")
    assert pi == [0, 0, 1, 2, 3, 0]
    assert any(f["action"] == "fallback" for f in frames)


@pytest.mark.parametrize("alphabet", ["AC", "ACGT"])
def test_kmp_trace_matches_kmp_search(alphabet):
    for text, pattern in random_pairs(3, alphabet):
        frames, final = kmp_trace(text, pattern)
        assert final == kmp_search(text, pattern)
        comparing = [f for f in frames if f.get("action") != "found"]
        assert len(comparing) == final[1]  # one frame per comparison, plus "found" frames
        if frames:
            assert frames[-1]["comparisons"] == final[1]
