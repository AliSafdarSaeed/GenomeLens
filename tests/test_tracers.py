"""Every tracer gives exactly the real algorithm's answer, on many random small inputs."""

import random

import pytest

from genomelens.mapping.kmp import kmp_search, prefix_function
from genomelens.mapping.naive import naive_search
from genomelens.tracers.exact_search import kmp_trace, naive_trace, prefix_trace

N_RANDOM = 150


def random_pairs(seed: int, alphabet: str = "AC", max_n: int = 30, max_m: int = 6):
    """Small alphabets so matches, repeats and KMP fall-backs happen often."""
    rng = random.Random(seed)
    for _ in range(N_RANDOM):
        n = rng.randint(1, max_n)
        m = rng.randint(1, max_m)
        text = "".join(rng.choice(alphabet) for _ in range(n))
        pattern = "".join(rng.choice(alphabet) for _ in range(m))
        yield text, pattern


@pytest.mark.parametrize("alphabet", ["AC", "ACGT"])
def test_naive_trace_matches_naive_search(alphabet):
    for text, pattern in random_pairs(1, alphabet):
        frames, final = naive_trace(text, pattern)
        assert final == naive_search(text, pattern)
        assert len(frames) == final[1]  # one frame per comparison
        if frames:
            assert frames[-1]["found"] == final[0]


def test_naive_trace_worst_case_count():
    n, m = 40, 6
    frames, (_, comps) = naive_trace("A" * n, "A" * (m - 1) + "C")
    assert comps == (n - m + 1) * m == len(frames)


@pytest.mark.parametrize("alphabet", ["AC", "ACGT"])
def test_prefix_trace_matches_prefix_function(alphabet):
    for _, pattern in random_pairs(2, alphabet, max_m=12):
        frames, final = prefix_trace(pattern)
        assert final == prefix_function(pattern)
        if frames:
            assert frames[-1]["pi"] == final[0]


def test_prefix_table_of_ababac():
    frames, (pi, _) = prefix_trace("ABABAC")
    assert pi == [0, 0, 1, 2, 3, 0]
    assert any(f["action"] == "fallback" for f in frames)


@pytest.mark.parametrize("alphabet", ["AC", "ACGT"])
def test_kmp_trace_matches_kmp_search(alphabet):
    for text, pattern in random_pairs(3, alphabet):
        frames, final = kmp_trace(text, pattern)
        assert final == kmp_search(text, pattern)
        comparing = [f for f in frames if f.get("action") != "found"]
        assert len(comparing) == final[1]  # one frame per comparison, plus "found" frames
        if frames:
            assert frames[-1]["comparisons"] == final[1]


# ---- Smith-Waterman ----

from genomelens.mapping.smith_waterman import banded_smith_waterman, smith_waterman  # noqa: E402
from genomelens.tracers.smith_waterman import sw_trace  # noqa: E402


def random_seqs(seed: int, n: int = N_RANDOM, max_len: int = 14, alphabet: str = "ACGT"):
    rng = random.Random(seed)
    for _ in range(n):
        a = "".join(rng.choice(alphabet) for _ in range(rng.randint(1, max_len)))
        b = "".join(rng.choice(alphabet) for _ in range(rng.randint(1, max_len)))
        yield rng, a, b


def test_sw_trace_hand_case():
    _, final = sw_trace("ACGT", "AGT")
    assert final["score"] == 5
    assert (final["aligned_a"], final["aligned_b"]) == ("ACGT", "A-GT")


@pytest.mark.parametrize("alphabet", ["AC", "ACGT"])
def test_sw_trace_matches_full_table(alphabet):
    for _, a, b in random_seqs(4, alphabet=alphabet):
        frames, f = sw_trace(a, b)
        aln = smith_waterman(a, b)
        assert (f["score"], f["a_start"], f["a_end"], f["b_start"], f["b_end"]) == \
            (aln.score, aln.a_start, aln.a_end, aln.b_start, aln.b_end)
        assert (f["aligned_a"], f["aligned_b"], f["cells"], f["path"]) == \
            (aln.aligned_a, aln.aligned_b, aln.cells, aln.path)
        for i, row in enumerate(aln.matrix):
            for j, v in enumerate(row):
                if i and j:
                    assert f["H"][(i, j)] == v
        assert sum(1 for fr in frames if fr["phase"] == "fill") == aln.cells


@pytest.mark.parametrize("alphabet", ["AC", "ACGT"])
def test_sw_trace_matches_banded(alphabet):
    for rng, a, b in random_seqs(5, alphabet=alphabet):
        diag, w = rng.randint(-3, 5), rng.randint(0, 4)
        _, f = sw_trace(a, b, band=(diag, w))
        aln = banded_smith_waterman(a, b, diag=diag, w=w)
        assert (f["score"], f["a_start"], f["a_end"], f["b_start"], f["b_end"]) == \
            (aln.score, aln.a_start, aln.a_end, aln.b_start, aln.b_end)
        assert (f["aligned_a"], f["aligned_b"], f["cells"], f["path"]) == \
            (aln.aligned_a, aln.aligned_b, aln.cells, aln.path)
        assert all(abs((j - i) - diag) <= w for i, j in f["order"])


def test_sw_trace_wide_band_equals_full():
    _, banded = sw_trace("ACGTTGCA", "ACTTGGCA", band=(0, 20))
    _, full = sw_trace("ACGTTGCA", "ACTTGGCA")
    assert banded["score"] == full["score"] and banded["path"] == full["path"]


# ---- seeds and votes ----

from genomelens.mapping.kmer_index import build_kmer_index  # noqa: E402
from genomelens.mapping.seed_extend import seed_extend_map  # noqa: E402
from genomelens.simulate import simulate_reads  # noqa: E402
from genomelens.tracers.seeds import seed_trace  # noqa: E402


def random_genome(seed: int, n: int, alphabet: str = "ACGT") -> str:
    rng = random.Random(seed)
    return "".join(rng.choice(alphabet) for _ in range(n))


@pytest.mark.parametrize("band", [None, 10])
def test_seed_trace_matches_seed_extend(band):
    rng = random.Random(6)
    checked = 0
    for trial in range(N_RANDOM // 3):
        # a small genome with a planted repeat, so ties and ambiguous reads happen
        g = random_genome(trial, 600)
        rep = g[100:220]
        g = g[:400] + rep + g[400 + len(rep):]
        index = build_kmer_index(g, 12)
        reads = simulate_reads(g, 4, 60, rng.choice([0.0, 0.02, 0.08]), seed=trial,
                               ins_rate=rng.choice([0.0, 0.01]), del_rate=0.0)
        for r in reads:
            frames, f = seed_trace(r.sequence, g, index, 12, band=band, max_candidates=10)
            real = seed_extend_map(r.sequence, g, index, 12, band=band, max_candidates=10)
            assert f["start"] == real.start
            assert f["positions"] == real.positions
            assert f["lookups"] == len(frames)
            checked += 1
    assert checked >= 100


def test_seed_trace_typo_seed_misses():
    g = random_genome(9, 500)
    index = build_kmer_index(g, 12)
    read = list(g[200:260])
    read[30] = "A" if read[30] != "A" else "C"  # one typo, inside the seed at offset 24
    frames, f = seed_trace("".join(read), g, index, 12)
    assert frames[2]["hits"] == []
    assert f["candidate"] == 200 and f["start"] == 200


# ---- greedy assembly ----

from genomelens.assembly.debruijn import build_graph, eulerian_start, hierholzer  # noqa: E402
from genomelens.assembly.greedy import greedy_assemble  # noqa: E402
from genomelens.tracers.debruijn import build_trace, hierholzer_trace  # noqa: E402
from genomelens.tracers.greedy import greedy_trace  # noqa: E402


def random_reads(seed: int, alphabet: str = "ACGT"):
    rng = random.Random(seed)
    g = "".join(rng.choice(alphabet) for _ in range(rng.randint(20, 60)))
    L = rng.randint(6, 12)
    reads = [g[s: s + L] for s in (rng.randint(0, len(g) - L) for _ in range(rng.randint(3, 20)))]
    return rng, g, reads


@pytest.mark.parametrize("alphabet", ["AC", "ACGT"])
def test_greedy_trace_matches_greedy_assemble(alphabet):
    for t in range(N_RANDOM):
        rng, _, reads = random_reads(100 + t, alphabet)
        min_ov = rng.randint(2, 5)
        frames, f = greedy_trace(reads, min_ov)
        real = greedy_assemble(reads, min_ov)
        assert f["contigs"] == real.contigs and f["checks"] == real.comparisons
        assert len(frames) == len(f["overlaps"])
        for c in f["chains"]:  # every read sits in its contig at the recorded offset
            for rid, off in zip(c["reads"], c["offsets"]):
                read = f["unique"][rid]
                assert c["contig"][off: off + len(read)] == read


def test_greedy_trace_hand_case():
    frames, f = greedy_trace(["ACGTAC", "GTACGG", "ACGGTT"], 2)
    assert f["contigs"] == ["ACGTACGGTT"]
    assert [fr["decision"] for fr in frames].count("merge") == 2


# ---- de Bruijn ----

@pytest.mark.parametrize("alphabet", ["AC", "ACGT"])
def test_build_trace_matches_build_graph(alphabet):
    for t in range(N_RANDOM):
        rng, _, reads = random_reads(300 + t, alphabet)
        k, mc = rng.randint(3, 6), rng.randint(1, 3)
        frames, f = build_trace(reads, k, mc)
        real = build_graph(reads, k, mc)
        assert set(frames[-1]["kept"]) == set(real.edge_counts)
        assert f["graph"].out_edges == real.out_edges
        assert len(frames) - 1 == sum(max(0, len(r) - k + 1) for r in reads)


@pytest.mark.parametrize("alphabet", ["AC", "ACGT"])
def test_hierholzer_trace_matches_hierholzer(alphabet):
    walked = 0
    for t in range(N_RANDOM * 8):
        rng, _, reads = random_reads(500 + t, alphabet)
        graph = build_graph(reads, rng.randint(3, 6), 1)
        start = eulerian_start(graph)
        if start is None:
            continue
        frames, path = hierholzer_trace(graph, start)
        assert path == hierholzer(graph, start)
        assert sum(fr["action"] == "walk" for fr in frames) == len(graph.edge_counts)
        walked += 1
    assert walked >= 100


def test_debruijn_toy_rebuilds_genome():
    g = "ATGGCGTGCAATTCCGAT"
    reads = [g[i: i + 8] for i in range(0, len(g) - 7)]
    graph = build_graph(reads, 4, 1)
    _, path = hierholzer_trace(graph, eulerian_start(graph))
    assert path[0] + "".join(n[-1] for n in path[1:]) == g
