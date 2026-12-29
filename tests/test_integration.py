"""Exercise module boundaries with small, local fixtures."""

import pytest

from genomelens.evaluation.metrics import mapping_accuracy, outcome_fractions
from genomelens.fasta import clean_sequence, read_fasta
from genomelens.mapping.kmp import kmp_search
from genomelens.mapping.naive import naive_search
from genomelens.simulate import load_reads, save_reads, simulate_reads


def test_fasta_to_saved_reads(tmp_path):
    source = tmp_path / "toy.fasta"
    source.write_text(">toy\nacgN\nttca\n>ignored\nAAAA\n")
    header, raw = read_fasta(source)
    sequence, replacements = clean_sequence(raw)
    assert (header, sequence, replacements) == ("toy", "ACGATTCA", 1)

    path = tmp_path / "reads.csv"
    save_reads(simulate_reads(sequence, n_reads=1, read_len=8), path)
    (read,) = load_reads(path)
    assert (read.sequence, read.true_start, read.n_errors) == ("ACGATTCA", 0, 0)


@pytest.mark.parametrize("search", [naive_search, kmp_search])
def test_saved_reads_to_mapping_metrics(tmp_path, search):
    path = tmp_path / "reads.csv"
    path.write_text(
        "read_id,true_start,sequence,n_errors\n"
        "0,4,TTGG,0\n"
        "1,8,ACGT,0\n"
        "2,0,GGGG,3\n"
        "3,0,TTGG,3\n"
    )
    reads = load_reads(path)
    starts = [read.true_start for read in reads]
    hits = [search("ACGTTTGGACGT", read.sequence)[0] for read in reads]
    assert hits == [[4], [0, 8], [], [4]]
    first_hits = [places[0] if places else None for places in hits]
    assert mapping_accuracy(first_hits, starts, tolerance=0) == 0.25
    # The default five-base tolerance also accepts the last read's hit at 4.
    assert outcome_fractions(hits, starts) == {
        "correct": 0.5, "ambiguous": 0.25, "wrong": 0.0, "unmapped": 0.25,
    }
