import random

from genomelens.evaluation.metrics import assembly_stats, genome_fraction, mapping_accuracy, n50


def test_mapping_accuracy():
    assert mapping_accuracy([10, 16, None, 0], [10, 10, 5, 5]) == 0.5
    assert mapping_accuracy([], []) == 0.0


_rng = random.Random(9)
REF = "".join(_rng.choice("ACGT") for _ in range(2000))


def test_n50_hand_made():
    # total 54; 10 + 9 + 8 = 27 is the first running sum reaching half
    assert n50([2, 3, 4, 5, 6, 7, 8, 9, 10]) == 8
    assert n50([100]) == 100
    assert n50([]) == 0


def test_assembly_stats():
    assert assembly_stats(["AAAA", "CC", "GGGGGG"]) == {
        "n_contigs": 3, "total_length": 12, "longest": 6, "n50": 6}
    assert assembly_stats([])["n50"] == 0


def test_genome_fraction():
    assert genome_fraction([REF], REF) == 100.0
    assert genome_fraction([REF[:1000]], REF) == 50.0
    assert genome_fraction(["A" * 15 + "C" * 15], "G" * 100) == 0.0


# ---- Version 2: correct / ambiguous / wrong / unmapped ----

from genomelens.evaluation.metrics import classify_read, outcome_fractions


def test_classify_read():
    assert classify_read([], 100) == "unmapped"
    assert classify_read([103], 100) == "correct"
    assert classify_read([300], 100) == "wrong"
    assert classify_read([100, 900], 100) == "ambiguous"
    assert classify_read([500, 900], 100) == "wrong"
    assert classify_read([100, 103], 100) == "correct"  # within 5 bp: one place


def test_outcome_fractions_sum_to_one():
    f = outcome_fractions([[10], [10, 500], [], [999]], [10, 500, 5, 10])
    assert f == {"correct": 0.25, "ambiguous": 0.25, "wrong": 0.25, "unmapped": 0.25}
