import random

import pytest

from genomelens.assembly.debruijn import (
    build_graph,
    compress_paths,
    debruijn_assemble,
    eulerian_start,
    hierholzer,
)


def tiny_genome(length: int = 60, k: int = 20, seed: int = 5) -> str:
    rng = random.Random(seed)
    while True:
        g = "".join(rng.choice("ACGT") for _ in range(length))
        kmers = [g[i : i + k] for i in range(length - k + 1)]
        if len(set(kmers)) == len(kmers):
            return g


def test_rebuilds_tiny_genome():
    g = tiny_genome()
    reads = [g[i : i + 30] for i in range(len(g) - 30 + 1)] * 2
    res = debruijn_assemble(reads, k=21)
    assert res.contigs == [g]
    assert res.used_eulerian
    assert res.n_edges == len(g) - 21 + 1
    assert res.n_nodes == len(g) - 20 + 1


def test_compress_single_path_gives_genome():
    g = tiny_genome()
    reads = [g[i : i + 30] for i in range(len(g) - 30 + 1)] * 2
    assert compress_paths(build_graph(reads, k=21)) == [g]


def test_count_filter_drops_singletons():
    graph = build_graph(["ACGTA", "ACGTA", "ACGTC"], k=3, min_count=2)
    assert set(graph.edge_counts) == {"ACG", "CGT", "GTA"}
    assert graph.edge_counts["ACG"] == 3


def test_compress_with_branch():
    graph = build_graph(["ACGTC", "ACGTA"], k=3, min_count=1)
    assert sorted(compress_paths(graph)) == ["ACGT", "GTA", "GTC"]
    assert eulerian_start(graph) is None  # GT has two ways out: no Eulerian path


def test_isolated_cycle():
    graph = build_graph(["ACGACG"], k=3, min_count=1)  # AC -> CG -> GA -> AC
    contigs = compress_paths(graph)
    assert len(contigs) == 1 and len(contigs[0]) == 5


def test_hierholzer_with_detour():
    # node CG is visited twice; the walk must use all 5 edges
    graph = build_graph(["ACGTCGA"], k=3, min_count=1)
    start = eulerian_start(graph)
    assert start == "AC"
    path = hierholzer(graph, start)
    assert path[0] + "".join(p[-1] for p in path[1:]) == "ACGTCGA"


def test_k_range():
    with pytest.raises(ValueError):
        debruijn_assemble(["A" * 50], k=19)
