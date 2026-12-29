"""Check the committed dashboard inputs without regenerating benchmarks."""

import csv

import pytest

from components.data import BENCH, FIGS

REQUIRED_COLUMNS = {
    "mapping": "genome method error_rate indel_rate n_reads total_ops seconds correct ambiguous wrong unmapped",
    "mapping_worst_case": "genome_length read_length method comparisons n_times_m",
    "assembly": "genome method k min_count coverage error_rate n_contigs longest n50 genome_fraction",
    "ecoli_ambiguous_check": "read_id true_start old_miss outcome tied_positions exact_copies",
    "scs_exact": "kind R k instance optimal_len greedy_len ratio exact_seconds greedy_seconds",
}


@pytest.mark.parametrize("stem", REQUIRED_COLUMNS)
def test_benchmark_has_required_columns_and_data(stem):
    with (BENCH / f"{stem}.csv").open(newline="") as source:
        rows = csv.DictReader(source)
        assert set(REQUIRED_COLUMNS[stem].split()) <= set(rows.fieldnames or [])
        assert next(rows, None) is not None


def test_mapping_outcomes_form_a_distribution():
    outcomes = ("correct", "ambiguous", "wrong", "unmapped")
    with (BENCH / "mapping.csv").open(newline="") as source:
        rows = [row for row in csv.DictReader(source) if row["method"] != "index_build"]
    assert rows
    for row in rows:
        shares = [float(row[key]) for key in outcomes]
        assert all(0 <= share <= 1 for share in shares), row
        # Each of four shares is rounded independently to four decimal places.
        assert sum(shares) == pytest.approx(1.0, abs=0.0002), row


@pytest.mark.parametrize("stem", [
    "assembly_effect_of_errors", "assembly_effect_of_k", "assembly_greedy_vs_debruijn",
    "mapping_accuracy_vs_error_rate", "mapping_accuracy_vs_indels", "mapping_banded_vs_full",
    "mapping_ops_vs_genome_size", "mapping_outcome_split", "mapping_worst_case",
    "scs_greedy_ratio", "scs_runtime_vs_reads",
])
def test_report_figure_exists(stem):
    figure = FIGS / f"{stem}.png"
    assert figure.is_file() and figure.stat().st_size > 0
