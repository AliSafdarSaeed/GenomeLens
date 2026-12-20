"""Run the assembly benchmarks, write results/benchmarks/assembly.csv and the assembly figures."""

import argparse
import time
from pathlib import Path

import pandas as pd

from genomelens.assembly.debruijn import debruijn_assemble
from genomelens.assembly.greedy import greedy_assemble
from genomelens.evaluation.metrics import assembly_stats, genome_fraction
from genomelens.evaluation.plots import plot_effect_of_errors, plot_effect_of_k, plot_greedy_vs_debruijn
from genomelens.fasta import read_fasta
from genomelens.simulate import load_reads

ROOT = Path(__file__).resolve().parents[1]
RAW, READS = ROOT / "data" / "raw", ROOT / "data" / "reads"
CSV = ROOT / "results" / "benchmarks" / "assembly.csv"
FIGS = ROOT / "results" / "figures"

ERROR_RATES = [0.0, 0.01]
# (method, genome, coverage, k); greedy is O(R^2 * L) worst case, so only the small inputs
RUNS = (
    [("greedy", g, c, None) for g, c in [("phix174", 10), ("phix174", 30), ("sarscov2", 10)]]
    + [("debruijn", g, c, 31) for g in ["phix174", "sarscov2", "lambda"] for c in [10, 30]]
    + [("debruijn", "sarscov2", 30, k) for k in [21, 41]]
)


def make_figures(df: pd.DataFrame) -> None:
    FIGS.mkdir(parents=True, exist_ok=True)
    plot_greedy_vs_debruijn(df, FIGS / "assembly_greedy_vs_debruijn.png")
    plot_effect_of_k(df, FIGS / "assembly_effect_of_k.png")
    plot_effect_of_errors(df, FIGS / "assembly_effect_of_errors.png")
    print(f"wrote figures to {FIGS}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plots-only", action="store_true", help="redraw the figures from the CSV")
    args = parser.parse_args()
    if args.plots_only:
        make_figures(pd.read_csv(CSV))
        return

    references = {g: read_fasta(RAW / f"{g}.fasta")[1] for g in ["phix174", "sarscov2", "lambda"]}
    rows = []
    for method, g, cov, k in RUNS:
        for err in ERROR_RATES:
            reads = [r.sequence for r in load_reads(READS / f"{g}_cov{cov}_err{err}.csv")]
            t0 = time.perf_counter()
            if method == "greedy":
                contigs = greedy_assemble(reads).contigs
                extra = ""
            else:
                res = debruijn_assemble(reads, k=k)
                contigs = res.contigs
                extra = f" nodes={res.n_nodes} edges={res.n_edges} eulerian={res.used_eulerian}"
            seconds = time.perf_counter() - t0
            stats = assembly_stats(contigs)
            frac = genome_fraction(contigs, references[g])
            rows.append(dict(genome=g, method=method, k=k if k else "NA", coverage=cov, error_rate=err,
                             n_reads=len(reads), n_contigs=stats["n_contigs"], longest=stats["longest"],
                             n50=stats["n50"], genome_fraction=round(frac, 2), seconds=round(seconds, 3)))
            print(f"{method} {g} {cov}x err={err} k={k}: contigs={stats['n_contigs']} "
                  f"longest={stats['longest']} n50={stats['n50']} frac={frac:.1f}% {seconds:.1f}s{extra}")

    CSV.parent.mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame(rows)
    df.to_csv(CSV, index=False)
    print(f"wrote {CSV}")
    make_figures(pd.read_csv(CSV))


if __name__ == "__main__":
    main()
