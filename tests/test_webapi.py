"""The web dashboard's bridge returns the same answers as the algorithms it wraps."""

import json
from pathlib import Path

import pytest

from genomelens import webapi
from genomelens.assembly.debruijn import debruijn_assemble
from genomelens.assembly.greedy import greedy_assemble
from genomelens.mapping.kmp import kmp_search
from genomelens.mapping.naive import naive_search
from genomelens.mapping.smith_waterman import smith_waterman
from genomelens.simulate import n_reads_for_coverage, simulate_reads

FASTA = Path(__file__).resolve().parents[1] / "data" / "raw" / "phix174.fasta"


def call(fn, /, **kwargs):
    return json.loads(webapi.call_json(fn, json.dumps(kwargs)))


@pytest.fixture(scope="module", autouse=True)
def genome():
    assert call("set_genome", name="phix174", fasta=FASTA.read_text())["length"] == 5386
    return webapi._genomes["phix174"]


def test_web_package_needs_only_the_standard_library():
    # the browser has no numpy, pandas or matplotlib
    import subprocess
    import sys

    code = ("import sys; import genomelens.webapi; "
            "print([m for m in ('numpy', 'pandas', 'matplotlib', 'streamlit') if m in sys.modules])")
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True)
    assert out.stdout.strip() == "[]"


def test_exact_matches_real_functions():
    text, pattern = "ACACACAGTACACACACAGC", "ACACAG"
    r = call("exact", text=text, pattern=pattern)
    assert (r["naive"]["positions"], r["naive"]["comparisons"]) == naive_search(text, pattern)
    assert (r["kmp"]["positions"], r["kmp"]["comparisons"]) == kmp_search(text, pattern)
    assert call("prefix", pattern="ACACAG")["pi"] == [0, 0, 1, 2, 3, 0]


def test_reads_report_their_typos(genome):
    for r in call("reads", genome="phix174", n=50, sub=0.02):
        assert len(r["at"]) == r["errors"]
        assert all(r["seq"][i] != genome[r["start"] + i] for i in r["at"])


def test_align_matches_smith_waterman():
    r = call("align", a="ACGT", b="AGT", steps=True)
    assert (r["score"], r["aligned_a"], r["aligned_b"]) == (5, "ACGT", "A-GT")
    assert r["cells"] == smith_waterman("ACGT", "AGT").cells == len(r["fill"]) == 12
    assert max(v for row in r["rows"] for v in row) == 5


def test_window_banded_is_smaller_with_the_same_score(genome):
    read = genome[2000:2100]
    full = call("align_window", genome="phix174", read=read)
    band = call("align_window", genome="phix174", read=read, banded=True)
    assert full["cells"] == 12000 and band["cells"] < 2200
    assert full["score"] == band["score"] == 200


@pytest.mark.parametrize("copies", [1, 2, 3])
def test_repeat_demo_finds_every_copy(copies):
    r = call("repeat_demo", copies=copies)
    assert r["positions"] == [s + 10 for s in r["copies"]]
    assert r["length"] >= 600


def test_map_reads_outcomes():
    rs = call("reads", genome="phix174", n=20, sub=0.05)
    seed = call("map_reads", genome="phix174", batch=rs, method="seed")
    kmp = call("map_reads", genome="phix174", batch=rs, method="kmp")
    assert all(o == "correct" for o, _ in seed["results"])
    assert sum(o == "correct" for o, _ in kmp["results"]) == sum(not r["at"] for r in rs)


def test_toy_assembly_rebuilds_the_genome():
    g = "ATGGCGTGCAATTCCGATCAG"
    rs = [g[i:i + 8] for i in range(len(g) - 7)]
    assert call("greedy", reads=rs)["contigs"] == [g]
    d = call("debruijn", reads=rs, k=4, min_count=1)
    assert d["spelled"] == g and d["contigs"] == [g]
    assert d["walk"][-1]["used"] == len(d["kept"])


def test_assemble_matches_the_real_assemblers(genome):
    rs = [r.sequence for r in simulate_reads(genome, n_reads_for_coverage(10, len(genome), 100), 100, 0.01, 42)]
    g = call("assemble", genome="phix174", coverage=10, sub=0.01, method="greedy")
    d = call("assemble", genome="phix174", coverage=10, sub=0.01, method="debruijn")
    assert g["n_contigs"] == len(greedy_assemble(rs).contigs) == len(g["pieces"])
    assert d["n_contigs"] == len(debruijn_assemble(rs).contigs)


def test_superstrings():
    for k in (1, 4, 10):
        t = call("scs_trap", k=k)
        assert len(t["exact"]) == 2 * k + 4 and len(t["greedy"]) == 4 * k + 2
    for seed in range(5):
        r = call("scs_race", r=7, seed=seed)
        assert len(r["exact"]) <= len(r["greedy"])
        for sup, at in ((r["exact"], r["exact_at"]), (r["greedy"], r["greedy_at"])):
            assert all(sup[p:p + len(rd)] == rd for p, rd in zip(at, r["reads"]))
    with pytest.raises(ValueError):
        webapi.scs_race(20)
