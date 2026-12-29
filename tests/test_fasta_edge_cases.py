from genomelens.fasta import parse_fasta_text, write_fasta


def test_empty_input():
    assert parse_fasta_text("") == ("", "")


def test_blank_lines_and_surrounding_whitespace():
    text = "\n  >sample A  \r\n  AC\t\r\n \r\n GT \n"
    assert parse_fasta_text(text) == ("sample A", "ACGT")


def test_wrap_preserves_short_final_line(tmp_path):
    path = tmp_path / "wrapped.fasta"
    write_fasta(path, "sample", "ACGTACGTAC", width=4)
    assert path.read_text().splitlines() == [">sample", "ACGT", "ACGT", "AC"]
