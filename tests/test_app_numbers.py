"""The dashboard's computed headline numbers agree with the raw benchmark CSVs."""

from pathlib import Path

import pandas as pd
import pytest

from components import findings

BENCH = Path(__file__).resolve().parents[1] / "results" / "benchmarks"


def csv(stem: str) -> pd.DataFrame:
    return pd.read_csv(BENCH / f"{stem}.csv")


def test_worst_case_speedup_matches_csv():
    df = csv("mapping_worst_case")
    big = df[(df.genome_length == df.genome_length.max()) & (df.read_length == 100)].set_index("method")
    w = findings.worst_case_speedup()
    assert w["naive"] == big.loc["naive", "comparisons"]
    assert w["kmp"] == big.loc["kmp", "comparisons"]
    assert w["naive"] == (w["n"] - w["m"] + 1) * w["m"]  # naive's exact worst case


def test_seed_extend_correct_at_5_percent():
    df = csv("mapping")
    row = df[(df.genome == "sarscov2") & (df.method == "seed_extend") & (df.error_rate == 0.05)
             & (df.indel_rate == 0)]
    assert findings.seed_extend_correct(0.05)["sarscov2"] == pytest.approx(row.correct.iloc[0])


def test_naive_extra_work_on_real_dna_is_small():
    extra = findings.naive_extra_on_real_dna()
    assert set(extra) == {"phix174", "sarscov2", "lambda"}
    assert all(0.0 < v < 0.1 for v in extra.values())


def test_banded_vs_full():
    b = findings.banded_vs_full()
    assert b["ops_full"] > 5 * b["ops_band"]
    assert b["same_outcomes"]
    assert b["n_conditions"] == 22


def test_ecoli_ambiguity_check():
    a = findings.ecoli_ambiguity()
    assert a["sample"] == 2000
    assert a["small_max_ambiguous"] == 0
    df = csv("ecoli_ambiguous_check")
    assert a["n_reads"] == len(df)
    assert a["tied_equals_copies"] == a["n_reads"]
    assert a["old_misses"] == a["old_misses_ambiguous"] == int(df.old_miss.sum())


def test_min_count_gain():
    g = findings.min_count_gain()
    df = csv("assembly")
    row3 = df[(df.genome == "sarscov2") & (pd.to_numeric(df.min_count, errors="coerce") == 3)]
    assert g.loc["sarscov2", "n50_3"] == row3.n50.iloc[0]
    assert (g["n50_gain"] > 1).all()


def test_scs_growth_and_adversarial():
    assert findings.scs_growth_per_read() > 1.5
    adv = findings.adversarial()
    assert list(adv.k) == list(range(1, 11))
    assert (adv.optimal_len == 2 * adv.k + 4).all() and (adv.greedy_len == 4 * adv.k + 2).all()


def test_genome_lengths_match_manifest():
    from components.data import GENOME_LENGTHS, LIVE_GENOMES, MANIFEST

    rows = [line.split("|") for line in MANIFEST.read_text().splitlines() if line.startswith("| ") and "NC_" in line]
    manifest = {r[1].strip(): int(r[4].strip()) for r in rows}
    assert manifest == GENOME_LENGTHS
    for label, name in LIVE_GENOMES.items():
        assert f"{GENOME_LENGTHS[name]:,}" in label
