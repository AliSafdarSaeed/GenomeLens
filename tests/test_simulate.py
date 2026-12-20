import random

from genomelens.simulate import load_reads, n_reads_for_coverage, save_reads, simulate_reads

_rng = random.Random(1)
GENOME = "".join(_rng.choice("ACGT") for _ in range(2000))


def test_n_reads_rounds_up():
    assert n_reads_for_coverage(10, 5386, 100) == 539


def test_error_free_reads_match_genome():
    for r in simulate_reads(GENOME, 50, 100, 0.0):
        assert r.sequence == GENOME[r.true_start : r.true_start + 100]
        assert r.n_errors == 0


def test_error_count_matches_differences():
    for r in simulate_reads(GENOME, 50, 100, 0.05):
        true = GENOME[r.true_start : r.true_start + 100]
        diffs = sum(1 for a, b in zip(r.sequence, true) if a != b)
        assert diffs == r.n_errors


def test_reproducible_with_seed():
    assert simulate_reads(GENOME, 20, 100, 0.02, seed=7) == simulate_reads(GENOME, 20, 100, 0.02, seed=7)
    assert simulate_reads(GENOME, 20, 100, 0.02, seed=7) != simulate_reads(GENOME, 20, 100, 0.02, seed=8)


def test_csv_round_trip(tmp_path):
    reads = simulate_reads(GENOME, 10, 100, 0.01)
    save_reads(reads, tmp_path / "r.csv")
    assert load_reads(tmp_path / "r.csv") == reads
