from genomelens.evaluation.metrics import mapping_accuracy


def test_mapping_accuracy():
    assert mapping_accuracy([10, 16, None, 0], [10, 10, 5, 5]) == 0.5
    assert mapping_accuracy([], []) == 0.0
