"""Naive vs KMP on their worst-case input: genome 'A' * n, read 'A' * (m - 1) + 'C'.

Writes results/benchmarks/mapping_worst_case.csv and results/figures/mapping_worst_case.png.
"""

import argparse
import time
from pathlib import Path

import pandas as pd

from genomelens.evaluation.plots import plot_worst_case
from genomelens.mapping.kmp import kmp_search
from genomelens.mapping.naive import naive_search

ROOT = Path(__file__).resolve().parents[1]
CSV = ROOT / "results" / "benchmarks" / "mapping_worst_case.csv"
FIG = ROOT / "results" / "figures" / "mapping_worst_case.png"

GENOME_LENGTHS = [1_000, 2_000, 5_000, 10_000, 20_000, 50_000]
READ_LENGTHS = [25, 50, 100]
METHODS = {"naive": naive_search, "kmp": kmp_search}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plots-only", action="store_true", help="redraw the figure from the CSV")
    args = parser.parse_args()
    if not args.plots_only:
        rows = []
        for n in GENOME_LENGTHS:
            genome = "A" * n
            for m in READ_LENGTHS:
                read = "A" * (m - 1) + "C"
                for name, search in METHODS.items():
                    t0 = time.perf_counter()
                    positions, comps = search(genome, read)
                    seconds = time.perf_counter() - t0
                    assert positions == []
                    rows.append(dict(genome_length=n, read_length=m, method=name, comparisons=comps,
                                     n_times_m=n * m, seconds=round(seconds, 4)))
                    print(f"n={n} m={m} {name}: {comps} comparisons, {seconds:.2f}s")
        CSV.parent.mkdir(parents=True, exist_ok=True)
        pd.DataFrame(rows).to_csv(CSV, index=False)
        print(f"wrote {CSV}")
    FIG.parent.mkdir(parents=True, exist_ok=True)
    plot_worst_case(pd.read_csv(CSV), FIG)
    print(f"wrote {FIG}")


if __name__ == "__main__":
    main()
