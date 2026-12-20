import itertools
import random

from genomelens.assembly.exact_scs import exact_scs, overlap, remove_contained
from genomelens.assembly.greedy import greedy_scs
from genomelens.mapping.kmp import kmp_search


def naive_overlap(a: str, b: str) -> int:
    for olen in range(min(len(a), len(b)) - 1, 0, -1):
        if a[len(a) - olen:] == b[:olen]:
            return olen
    return 0


def brute_force_scs_length(reads: list[str]) -> int:
    reads = remove_contained(reads)
    best = None
    for perm in itertools.permutations(reads):
        length = len(perm[0]) + sum(len(b) - naive_overlap(a, b) for a, b in zip(perm, perm[1:]))
        best = length if best is None or length < best else best
    return best


def contains_all(superstring: str, reads: list[str]) -> bool:
    return all(kmp_search(superstring, r)[0] for r in reads)


def adversarial(k: int) -> list[str]:
    return ["c" + "ab" * k, "ba" * k, "ab" * k + "c"]


def test_overlap():
    assert overlap("ACGTT", "GTTAC") == 3
    assert overlap("AAAA", "AAAA") == 3  # proper overlap only
    assert overlap("ACG", "TTT") == 0


def test_remove_contained():
    assert remove_contained(["ACGTAC", "GTA", "ACGTAC", "TTT"]) == ["ACGTAC", "TTT"]


def test_exact_matches_brute_force_on_small_random_instances():
    rng = random.Random(42)
    for _ in range(60):
        r = rng.randint(1, 7)
        reads = ["".join(rng.choice("AC") for _ in range(rng.randint(3, 8))) for _ in range(r)]
        res = exact_scs(reads)
        assert res.length == brute_force_scs_length(reads)
        assert contains_all(res.superstring, reads)
        g = greedy_scs(reads)
        assert contains_all(g, reads)
        assert len(g) >= res.length


def test_adversarial_family_greedy_not_optimal():
    ratios = []
    for k in range(1, 7):
        reads = adversarial(k)
        exact = exact_scs(reads)
        greedy = greedy_scs(reads)
        assert exact.length == brute_force_scs_length(reads)
        assert contains_all(greedy, reads)
        if k >= 2:
            assert len(greedy) > exact.length
        ratios.append(len(greedy) / exact.length)
    assert all(b > a for a, b in zip(ratios[1:], ratios[2:]))  # rising with k
    assert 1.5 < ratios[-1] < 2.0


def test_states_count():
    reads = ["ACGTA", "GTACC", "ACCGG", "CGGTT"]
    assert exact_scs(reads).states == 4 * 2 ** 3
