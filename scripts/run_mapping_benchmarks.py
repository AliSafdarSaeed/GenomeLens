"""Run the mapping benchmarks, write results/benchmarks/mapping.csv and the mapping figures."""

import argparse
import random
import time
from pathlib import Path

import pandas as pd

from genomelens.evaluation.metrics import mapping_accuracy
from genomelens.evaluation.plots import plot_accuracy_vs_error_rate, plot_ops_vs_genome_size
from genomelens.fasta import read_fasta
from genomelens.mapping.kmer_index import build_kmer_index
from genomelens.mapping.kmp import kmp_search
from genomelens.mapping.naive import naive_search
from genomelens.mapping.seed_extend import seed_extend_map
from genomelens.simulate import load_reads

ROOT = Path(__file__).resolve().parents[1]
RAW, READS = ROOT / "data" / "raw", ROOT / "data" / "reads"
BENCH, FIGS = ROOT / "results" / "benchmarks", ROOT / "results" / "figures"

GENOMES = ["phix174", "sarscov2", "lambda", "ecoli"]
ERROR_RATES = [0.0, 0.01, 0.02, 0.05]
COVERAGE = 10  # mapping uses the 10x read files; coverage does not change per-read cost
EXACT_SAMPLE = 200
K = 12
SEED = 42
TIME_LIMIT = 300  # seconds; runs estimated to take longer are skipped
TRIAL_READS = 5


def reads_file(genome: str, err: float) -> Path:
    if genome == "ecoli":
        return READS / f"ecoli_n2000_err{err}.csv"
    return READS / f"{genome}_cov{COVERAGE}_err{err}.csv"


def exact_mapper(search):
    """Wrap an exact search: mapped start is the lowest exact hit, or None."""
    def run(read, genome):
        positions, ops = search(genome, read)
        return (positions[0] if positions else None), ops
    return run


def seed_mapper(index):
    def run(read, genome):
        res = seed_extend_map(read, genome, index, K)
        return res.start, res.ops
    return run


def run_method(mapper, reads, genome):
    """Map all reads; returns (accuracy, total ops, seconds) or None if too slow."""
    t0 = time.perf_counter()
    for r in reads[:TRIAL_READS]:
        mapper(r.sequence, genome)
    estimate = (time.perf_counter() - t0) / min(TRIAL_READS, len(reads)) * len(reads)
    if estimate > TIME_LIMIT:
        return estimate, None

    mapped, total_ops = [], 0
    t0 = time.perf_counter()
    for r in reads:
        start, ops = mapper(r.sequence, genome)
        mapped.append(start)
        total_ops += ops
    seconds = time.perf_counter() - t0
    return seconds, (mapping_accuracy(mapped, [r.true_start for r in reads]), total_ops)


def make_figures(df: pd.DataFrame, lengths: dict[str, int]) -> None:
    num = df[df["method"] != "index_build"].copy()
    num["error_rate"] = num["error_rate"].astype(float)
    num["accuracy"] = num["accuracy"].astype(float)
    plot_ops_vs_genome_size(num, lengths, FIGS / "mapping_ops_vs_genome_size.png")
    plot_accuracy_vs_error_rate(num, FIGS / "mapping_accuracy_vs_error_rate.png")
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
                         accuracy="NA", total_ops=len(genome) - K + 1, seconds=round(build_s, 3)))
        print(f"  index_build: {len(index)} distinct {K}-mers in {build_s:.1f}s")

        methods = {"seed_extend": seed_mapper(index)}
        if g == "ecoli":
            print("  naive and kmp skipped on ecoli: one full-genome scan per read is too slow "
                  "in pure Python, and they are only meant for the small genomes")
        else:
            methods = {"naive": exact_mapper(naive_search), "kmp": exact_mapper(kmp_search), **methods}

        for err in ERROR_RATES:
            all_reads = load_reads(reads_file(g, err))
            sample = random.Random(SEED).sample(all_reads, min(EXACT_SAMPLE, len(all_reads)))
            for name, mapper in methods.items():
                reads = all_reads if name == "seed_extend" else sample
                seconds, result = run_method(mapper, reads, genome)
                if result is None:
                    print(f"  {name} err={err}: skipped, estimated {seconds:.0f}s > {TIME_LIMIT}s")
                    continue
                acc, ops = result
                rows.append(dict(genome=g, method=name, coverage=cov, error_rate=err,
                                 n_reads=len(reads), accuracy=round(acc, 4), total_ops=ops,
                                 seconds=round(seconds, 3)))
                print(f"  {name} err={err}: n={len(reads)} acc={acc:.3f} ops={ops} {seconds:.1f}s")
        del index

    df = pd.DataFrame(rows)
    df.to_csv(BENCH / "mapping.csv", index=False)
    print(f"wrote {BENCH / 'mapping.csv'}")
    make_figures(df, lengths)


if __name__ == "__main__":
    main()
