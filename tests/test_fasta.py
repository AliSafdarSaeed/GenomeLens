from genomelens.fasta import clean_sequence, parse_fasta_text, read_fasta, write_fasta


def test_parse_multiline():
    header, seq = parse_fasta_text(">seq1 test\nACGT\nacgt\n\n")
    assert header == "seq1 test"
    assert seq == "ACGTacgt"


def test_only_first_record():
    assert parse_fasta_text(">a\nAC\n>b\nGT\n")[1] == "AC"


def test_clean_sequence():
    assert clean_sequence("acgtNRx") == ("ACGTAAA", 3)


def test_round_trip(tmp_path):
    path = tmp_path / "x.fasta"
    write_fasta(path, "x", "ACGT" * 50, width=60)
    assert read_fasta(path) == ("x", "ACGT" * 50)
