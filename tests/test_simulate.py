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


# ---- Version 2: insertions and deletions ----

from pathlib import Path

import pytest

from genomelens.fasta import read_fasta
from genomelens.mapping.smith_waterman import smith_waterman

ROOT = Path(__file__).resolve().parents[1]
PHIX = ROOT / "data" / "raw" / "phix174.fasta"
OLD_FILE = ROOT / "data" / "reads" / "phix174_cov10_err0.01.csv"


@pytest.mark.skipif(not (PHIX.exists() and OLD_FILE.exists()), reason="run the download and simulate scripts first")
def test_no_indels_is_byte_identical_to_existing_file(tmp_path):
    _, genome = read_fasta(PHIX)
    reads = simulate_reads(genome, 539, 100, 0.01, 42, ins_rate=0.0, del_rate=0.0)
    save_reads(reads, tmp_path / "new.csv")
    assert (tmp_path / "new.csv").read_bytes() == OLD_FILE.read_bytes()


def test_indel_reads_have_fixed_length_and_counts():
    reads = simulate_reads(GENOME, 200, 100, 0.01, ins_rate=0.02, del_rate=0.02)
    assert all(len(r.sequence) == 100 for r in reads)
    assert all(r.n_errors == r.n_sub + r.n_ins + r.n_del for r in reads)
    assert sum(r.n_ins for r in reads) > 0 and sum(r.n_del for r in reads) > 0


def test_indel_reads_align_back_to_true_start():
    for r in simulate_reads(GENOME, 50, 100, 0.0, ins_rate=0.01, del_rate=0.01):
        lo = max(0, r.true_start - 10)
        aln = smith_waterman(r.sequence, GENOME[lo : r.true_start + 160])
        assert abs(lo + aln.b_start - aln.a_start - r.true_start) <= 3


def test_indels_reproducible_and_csv_round_trip(tmp_path):
    a = simulate_reads(GENOME, 30, 100, 0.01, seed=3, ins_rate=0.005, del_rate=0.005)
    assert a == simulate_reads(GENOME, 30, 100, 0.01, seed=3, ins_rate=0.005, del_rate=0.005)
    save_reads(a, tmp_path / "i.csv", with_indels=True)
    assert load_reads(tmp_path / "i.csv") == a
