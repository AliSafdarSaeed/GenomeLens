import pytest

from genomelens.simulate import load_reads, save_reads, simulate_reads


@pytest.mark.parametrize("with_indels", [False, True])
def test_empty_collection_keeps_csv_header(tmp_path, with_indels):
    path = tmp_path / "empty.csv"
    save_reads([], path, with_indels=with_indels)
    header = "read_id,true_start,sequence,n_errors"
    if with_indels:
        header += ",n_sub,n_ins,n_del"
    assert path.read_text().splitlines() == [header]
    assert load_reads(path) == []


def test_read_longer_than_genome():
    with pytest.raises(ValueError, match="read_len is longer than the genome"):
        simulate_reads("ACGT", n_reads=1, read_len=5)
