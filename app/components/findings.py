"""Headline numbers, computed from results/benchmarks/*.csv every time (never typed in)."""

from __future__ import annotations

import pandas as pd

from components.data import load_csv

SMALL_GENOMES = ["phix174", "sarscov2", "lambda"]


def _mapping() -> pd.DataFrame:
    """Exclude index construction rows because they have no read outcomes."""
    df = load_csv("mapping")
    return df[df["method"] != "index_build"].copy()


def seed_extend_correct(error_rate: float = 0.05) -> dict[str, float]:
    """Correct share (0..1) of full seed-and-extend per genome at the given substitution rate, no indels."""
    df = _mapping()
    rows = df[(df["method"] == "seed_extend") & (df["error_rate"] == error_rate) & (df["indel_rate"] == 0)]
    return dict(zip(rows["genome"], rows["correct"]))


def exact_correct(method: str, error_rate: float) -> dict[str, float]:
    """Return correct fractions by genome for one exact method without indels."""
    df = _mapping()
    rows = df[(df["method"] == method) & (df["error_rate"] == error_rate) & (df["indel_rate"] == 0)]
    return dict(zip(rows["genome"], rows["correct"]))


def worst_case_speedup() -> dict[str, float]:
    """Naive vs KMP comparisons on the worst case at the largest genome, read length 100."""
    df = load_csv("mapping_worst_case")
    n = df["genome_length"].max()
    rows = df[(df["genome_length"] == n) & (df["read_length"] == 100)].set_index("method")
    naive, kmp = int(rows.loc["naive", "comparisons"]), int(rows.loc["kmp", "comparisons"])
    return {"n": int(n), "m": 100, "naive": naive, "kmp": kmp, "ratio": naive / kmp}


def naive_extra_on_real_dna() -> dict[str, float]:
    """How many more comparisons naive does than KMP on real genomes, error-free reads (fraction)."""
    df = _mapping()
    rows = df[(df["error_rate"] == 0) & (df["indel_rate"] == 0) & df["method"].isin(["naive", "kmp"])]
    ops = rows.pivot(index="genome", columns="method", values="total_ops")
    return {g: ops.loc[g, "naive"] / ops.loc[g, "kmp"] - 1 for g in ops.index}


def banded_vs_full() -> dict[str, float]:
    """Operations per read (lookups + table cells) full vs banded, and the range of speedups."""
    df = _mapping()
    full = df[df["method"] == "seed_extend"].set_index(["genome", "error_rate", "indel_rate"])
    band = df[df["method"] == "seed_extend_banded"].set_index(["genome", "error_rate", "indel_rate"])
    joined = full.add_suffix("_full").join(band.add_suffix("_band"))
    per_full = (joined["total_ops_full"] / joined["n_reads_full"]).median()
    per_band = (joined["total_ops_band"] / joined["n_reads_band"]).median()
    speed = joined["seconds_full"] / joined["seconds_band"]
    same = bool((joined["correct_full"] == joined["correct_band"]).all())
    return {"ops_full": per_full, "ops_band": per_band, "ops_ratio": per_full / per_band,
            "speed_min": speed.min(), "speed_max": speed.max(), "same_outcomes": same,
            "n_conditions": len(joined)}


def indel_results(indel_rate: float = 0.01) -> dict[str, dict[str, float]]:
    """Correct share per genome and method with 1% substitutions plus the given indel rate."""
    df = _mapping()
    rows = df[df["indel_rate"] == indel_rate]
    return {m: dict(zip(g["genome"], g["correct"])) for m, g in rows.groupby("method")}


def ecoli_ambiguity() -> dict[str, int]:
    """Summarize tied positions, exact copies and previous misses in the E. coli check."""
    df = load_csv("ecoli_ambiguous_check")
    m = _mapping()
    sample = m[(m["genome"] == "ecoli") & (m["method"] == "seed_extend") & (m["error_rate"] == 0)
               & (m["indel_rate"] == 0)]["n_reads"]
    small = m[m["genome"].isin(SMALL_GENOMES) & m["method"].str.startswith("seed_extend")]
    return {"sample": int(sample.iloc[0]),
            "small_max_ambiguous": float(small["ambiguous"].max()),
            "n_ambiguous": int((df["outcome"] == "ambiguous").sum()),
            "n_reads": len(df),
            "tied_equals_copies": int((df["tied_positions"] == df["exact_copies"]).sum()),
            "old_misses": int(df["old_miss"].sum()),
            "old_misses_ambiguous": int(((df["old_miss"]) & (df["outcome"] == "ambiguous")).sum()),
            "max_copies": int(df["exact_copies"].max())}


def min_count_gain() -> pd.DataFrame:
    """de Bruijn k = 31, 30x, 1% errors: contigs and N50 with min count 2 vs 3, per genome."""
    df = load_csv("assembly")
    rows = df[(df["method"] == "debruijn") & (pd.to_numeric(df["k"], errors="coerce") == 31) & (df["coverage"] == 30)
              & (df["error_rate"] == 0.01)]
    out = rows.pivot(index="genome", columns="min_count", values=["n50", "n_contigs", "genome_fraction"])
    out.columns = [f"{a}_{int(float(b))}" for a, b in out.columns]
    out["n50_gain"] = out["n50_3"] / out["n50_2"]
    return out.reindex([g for g in SMALL_GENOMES if g in out.index])


def scs_runtime() -> pd.DataFrame:
    """Exact solver seconds per R (median, min, max) and greedy median, per instance kind."""
    df = load_csv("scs_exact")
    df = df[df["kind"] != "adversarial"]
    return (df.groupby(["kind", "R"])
              .agg(exact_median=("exact_seconds", "median"), exact_min=("exact_seconds", "min"),
                   exact_max=("exact_seconds", "max"), greedy_median=("greedy_seconds", "median"),
                   n=("exact_seconds", "size"))
              .reset_index())


def scs_growth_per_read(kind: str = "phix", r_lo: int = 10, r_hi: int = 20) -> float:
    """How much the median exact time multiplies per extra read, between r_lo and r_hi."""
    rt = scs_runtime()
    rt = rt[rt["kind"] == kind].set_index("R")
    return float((rt.loc[r_hi, "exact_median"] / rt.loc[r_lo, "exact_median"]) ** (1 / (r_hi - r_lo)))


def scs_ratio_summary() -> pd.DataFrame:
    """Summarize greedy-to-optimal length ratios by dataset, excluding adversarial cases."""
    df = load_csv("scs_exact")
    df = df[df["kind"] != "adversarial"]
    return (df.groupby("kind")
              .agg(n=("ratio", "size"), optimal=("ratio", lambda r: int((r == 1).sum())),
                   mean_ratio=("ratio", "mean"), worst=("ratio", "max"))
              .reset_index())


def adversarial() -> pd.DataFrame:
    """Return optimal and greedy lengths and their ratio in increasing order of k."""
    df = load_csv("scs_exact")
    df = df[df["kind"] == "adversarial"].copy()
    df["k"] = df["k"].astype(int)
    return df.sort_values("k")[["k", "optimal_len", "greedy_len", "ratio"]]
