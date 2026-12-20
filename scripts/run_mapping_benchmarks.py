"""Run the mapping benchmarks, write results/benchmarks/mapping.csv and the mapping figures.

Version 1 rows (naive, kmp, seed_extend on the substitution grid) come out exactly
as before. Version 2 adds: banded seed-and-extend, reads with indels, the
correct / ambiguous / wrong / unmapped split, and the extra cost of aligning tied
candidates (extra_ops).
"""

import argparse
import random
import time
from pathlib import Path

import pandas as pd

from genomelens.evaluation.metrics import OUTCOMES, classify_read, mapping_accuracy, outcome_fractions
from genomelens.evaluation.plots import (
    plot_accuracy_vs_error_rate,
    plot_accuracy_vs_indels,
    plot_banded_vs_full,
    plot_ops_vs_genome_size,
    plot_outcome_split,
)
from genomelens.fasta import read_fasta
from genomelens.mapping.kmer_index import build_kmer_index
from genomelens.mapping.kmp import kmp_search
from genomelens.mapping.naive import naive_search
from genomelens.mapping.seed_extend import (
    DEFAULT_BAND,
    DEFAULT_MAX_CANDIDATES,
    merge_close_positions,
    seed_extend_map,
)
from genomelens.simulate import load_reads

ROOT = Path(__file__).resolve().parents[1]
RAW, READS = ROOT / "data" / "raw", ROOT / "data" / "reads"
BENCH, FIGS = ROOT / "results" / "benchmarks", ROOT / "results" / "figures"

GENOMES = ["phix174", "sarscov2", "lambda", "ecoli"]
ERROR_RATES = [0.0, 0.01, 0.02, 0.05]
INDEL_GENOMES = ["phix174", "sarscov2", "lambda"]
INDEL_SUB_RATE = 0.01
INDEL_RATES = [0.005, 0.01]  # the 0 point is the err0.01 file
COVERAGE = 10  # mapping uses the 10x read files; coverage does not change per-read cost
EXACT_SAMPLE = 200
K = 12
SEED = 42
TIME_LIMIT = 120  # seconds; runs estimated to take longer are skipped and logged
TRIAL_READS = 5


def reads_file(genome: str, err: float) -> Path:
    if genome == "ecoli":
        return READS / f"ecoli_n2000_err{err}.csv"
    return READS / f"{genome}_cov{COVERAGE}_err{err}.csv"


def indel_file(genome: str, indel: float) -> Path:
    return READS / f"{genome}_cov{COVERAGE}_sub{INDEL_SUB_RATE}_indel{indel}.csv"


def exact_mapper(search):
    """Exact search: mapped start is the lowest exact hit; positions are all hits (merged within 5 bp)."""
    def run(read, genome):
        hits, ops = search(genome, read)
        return (hits[0] if hits else None), ops, merge_close_positions(hits), 0
    return run


def seed_mapper(index, band=None):
    def run(read, genome):
        res = seed_extend_map(read, genome, index, K, band=band, max_candidates=DEFAULT_MAX_CANDIDATES)
        return res.start, res.ops, res.positions, res.extra_ops
    return run


def run_method(mapper, reads, genome):
    """Map all reads. Returns (seconds, result) where result is None if the run would be too slow."""
    t0 = time.perf_counter()
    for r in reads[:TRIAL_READS]:
        mapper(r.sequence, genome)
    estimate = (time.perf_counter() - t0) / min(TRIAL_READS, len(reads)) * len(reads)
    if estimate > TIME_LIMIT:
        return estimate, None

    starts, positions, total_ops, extra = [], [], 0, 0
    t0 = time.perf_counter()
    for r in reads:
        start, ops, pos, extra_ops = mapper(r.sequence, genome)
        starts.append(start)
        positions.append(pos)
        total_ops += ops
        extra += extra_ops
    seconds = time.perf_counter() - t0
    true = [r.true_start for r in reads]
    return seconds, dict(accuracy=mapping_accuracy(starts, true), total_ops=total_ops, extra_ops=extra,
                         outcomes=outcome_fractions(positions, true), starts=starts, positions=positions)


def make_row(genome, method, cov, err, indel, reads, seconds, res):
    row = dict(genome=genome, method=method, coverage=cov, error_rate=err, n_reads=len(reads),
               accuracy=round(res["accuracy"], 4), total_ops=res["total_ops"], seconds=round(seconds, 3),
               indel_rate=indel)
    row.update({o: round(res["outcomes"][o], 4) for o in OUTCOMES})
    row["extra_ops"] = res["extra_ops"]
    return row


def ecoli_cross_check(genome, reads, res) -> pd.DataFrame:
    """For every E. coli read that is ambiguous or was an old miss: tied positions vs real copies."""
    rows = []
    for r, start, pos in zip(reads, res["starts"], res["positions"]):
        outcome = classify_read(pos, r.true_start)
        old_miss = start is None or abs(start - r.true_start) > 5
        if outcome != "ambiguous" and not old_miss:
            continue
        copies = len(merge_close_positions(kmp_search(genome, r.sequence)[0]))
        rows.append(dict(read_id=r.read_id, true_start=r.true_start, old_miss=old_miss, outcome=outcome,
                         tied_positions=len(pos), exact_copies=copies))
    return pd.DataFrame(rows)


def make_figures(df: pd.DataFrame, lengths: dict[str, int]) -> None:
    num = df[df["method"] != "index_build"].copy()
    for col in ["error_rate", "accuracy", "indel_rate"] + list(OUTCOMES):
        num[col] = num[col].astype(float)
    v1 = num[(num["indel_rate"] == 0) & num["method"].isin(["naive", "kmp", "seed_extend"])]
    plot_ops_vs_genome_size(v1, lengths, FIGS / "mapping_ops_vs_genome_size.png")
    plot_accuracy_vs_error_rate(v1, FIGS / "mapping_accuracy_vs_error_rate.png")
    plot_outcome_split(num, FIGS / "mapping_outcome_split.png")
    plot_banded_vs_full(num, FIGS / "mapping_banded_vs_full.png")
    plot_accuracy_vs_indels(num, FIGS / "mapping_accuracy_vs_indels.png")
    print(f"wrote figures to {FIGS}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plots-only", action="store_true",
                        help="redraw the figures from the existing mapping.csv")
    args = parser.parse_args()
    BENCH.mkdir(parents=True, exist_ok=True)
    FIGS.mkdir(parents=True, exist_ok=True)
    if args.plots_only:
        lengths = {g: len(read_fasta(RAW / f"{g}.fasta")[1]) for g in GENOMES}
        make_figures(pd.read_csv(BENCH / "mapping.csv"), lengths)
        return
    rows, lengths = [], {}

    for g in GENOMES:
        _, genome = read_fasta(RAW / f"{g}.fasta")
        lengths[g] = len(genome)
        cov = "NA" if g == "ecoli" else COVERAGE
        print(f"== {g} ({len(genome)} bp)")

        t0 = time.perf_counter()
        index = build_kmer_index(genome, K)
        build_s = time.perf_counter() - t0
        rows.append(dict(genome=g, method="index_build", coverage=cov, error_rate="NA", n_reads=0,
                         accuracy="NA", total_ops=len(genome) - K + 1, seconds=round(build_s, 3),
                         indel_rate="NA", **{o: "NA" for o in OUTCOMES}, extra_ops="NA"))
        print(f"  index_build: {len(index)} distinct {K}-mers in {build_s:.1f}s")

        seed_methods = {"seed_extend": seed_mapper(index),
                        "seed_extend_banded": seed_mapper(index, band=DEFAULT_BAND)}
        methods = dict(seed_methods)
        if g == "ecoli":
            print("  naive and kmp skipped on ecoli: one full-genome scan per read is too slow "
                  "in pure Python, and they are only meant for the small genomes")
        else:
            methods = {"naive": exact_mapper(naive_search), "kmp": exact_mapper(kmp_search), **methods}

        jobs = [(err, 0.0, reads_file(g, err), methods) for err in ERROR_RATES]
        if g in INDEL_GENOMES:
            indel_methods = {"kmp": methods["kmp"], **seed_methods}
            jobs += [(INDEL_SUB_RATE, indel, indel_file(g, indel), indel_methods) for indel in INDEL_RATES]

        for err, indel, path, job_methods in jobs:
            all_reads = load_reads(path)
            sample = random.Random(SEED).sample(all_reads, min(EXACT_SAMPLE, len(all_reads)))
            for name, mapper in job_methods.items():
                reads = all_reads if name.startswith("seed_extend") else sample
                seconds, res = run_method(mapper, reads, genome)
                if res is None:
                    print(f"  {name} err={err} indel={indel}: skipped, estimated {seconds:.0f}s > {TIME_LIMIT}s")
                    continue
                rows.append(make_row(g, name, cov, err, indel, reads, seconds, res))
                o = res["outcomes"]
                print(f"  {name} err={err} indel={indel}: n={len(reads)} acc={res['accuracy']:.4f} "
                      f"correct={o['correct']:.4f} amb={o['ambiguous']:.4f} wrong={o['wrong']:.4f} "
                      f"unmapped={o['unmapped']:.4f} ops={res['total_ops']} extra={res['extra_ops']} {seconds:.1f}s")
                if g == "ecoli" and name == "seed_extend" and err == 0.0:
                    check = ecoli_cross_check(genome, reads, res)
                    check.to_csv(BENCH / "ecoli_ambiguous_check.csv", index=False)
                    print(f"  ecoli check: {int(check['old_miss'].sum())} old misses, "
                          f"{int((check['outcome'] == 'ambiguous').sum())} ambiguous reads, "
                          f"tied positions == exact copies for "
                          f"{int((check['tied_positions'] == check['exact_copies']).sum())} of {len(check)}")
        del index

    df = pd.DataFrame(rows)
    df.to_csv(BENCH / "mapping.csv", index=False)
    print(f"wrote {BENCH / 'mapping.csv'}")
    make_figures(pd.read_csv(BENCH / "mapping.csv"), lengths)


if __name__ == "__main__":
    main()
