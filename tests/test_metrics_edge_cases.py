import pytest

from genomelens.evaluation.metrics import (
    assembly_stats,
    classify_read,
    genome_fraction,
    mapping_accuracy,
    outcome_fractions,
)


def test_accuracy_rejects_mismatched_lengths():
    with pytest.raises(ValueError, match="same length"):
        mapping_accuracy([0], [0, 1])


def test_empty_assembly():
    assert assembly_stats([]) == {"n_contigs": 0, "total_length": 0, "longest": 0, "n50": 0}
    assert genome_fraction([], "ACGT" * 4) == 0.0
    assert genome_fraction(["ACGT" * 4], "") == 0.0


def test_no_reads_have_zero_outcome_fractions():
    assert outcome_fractions([], []) == {
        "correct": 0.0, "ambiguous": 0.0, "wrong": 0.0, "unmapped": 0.0,
    }


@pytest.mark.parametrize("positions, expected", [
    ([95], "correct"),
    ([105], "correct"),
    ([94], "wrong"),
    ([106], "wrong"),
    ([105, 100], "correct"),
    ([106, 100], "ambiguous"),
])
def test_classification_includes_tolerance_boundary(positions, expected):
    assert classify_read(positions, true_start=100, tolerance=5) == expected
