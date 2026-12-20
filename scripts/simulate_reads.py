"""Simulate the default read grid into data/reads/."""

import argparse
from pathlib import Path

from genomelens.fasta import read_fasta
from genomelens.simulate import n_reads_for_coverage, save_reads, simulate_reads

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
READS = ROOT / "data" / "reads"

COVERAGE_GENOMES = ["phix174", "sarscov2", "lambda"]
COVERAGES = [10, 30]
ERROR_RATES = [0.0, 0.01, 0.02, 0.05]
ECOLI_READS = 2000
READ_LEN = 100
# Version 2: 1% substitutions plus indels, split evenly between insertions and deletions.
# The indel-0 point of this grid is the existing <genome>_cov10_err0.01.csv file.
INDEL_SUB_RATE = 0.01
INDEL_RATES = [0.005, 0.01]
INDEL_COVERAGE = 10


def indel_file_name(genome: str, coverage: int, sub_rate: float, indel_rate: float) -> str:
    return f"{genome}_cov{coverage}_sub{sub_rate}_indel{indel_rate}.csv"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    READS.mkdir(parents=True, exist_ok=True)

    for name in COVERAGE_GENOMES:
        _, genome = read_fasta(RAW / f"{name}.fasta")
        for cov in COVERAGES:
            n = n_reads_for_coverage(cov, len(genome), READ_LEN)
            for err in ERROR_RATES:
                reads = simulate_reads(genome, n, READ_LEN, err, args.seed)
                out = READS / f"{name}_cov{cov}_err{err}.csv"
                save_reads(reads, out)
                print(f"{out.name}: {n} reads")

    _, genome = read_fasta(RAW / "ecoli.fasta")
    for err in ERROR_RATES:
        reads = simulate_reads(genome, ECOLI_READS, READ_LEN, err, args.seed)
        out = READS / f"ecoli_n{ECOLI_READS}_err{err}.csv"
        save_reads(reads, out)
        print(f"{out.name}: {ECOLI_READS} reads")

    for name in COVERAGE_GENOMES:
        _, genome = read_fasta(RAW / f"{name}.fasta")
        n = n_reads_for_coverage(INDEL_COVERAGE, len(genome), READ_LEN)
        for indel in INDEL_RATES:
            reads = simulate_reads(genome, n, READ_LEN, INDEL_SUB_RATE, args.seed,
                                   ins_rate=indel / 2, del_rate=indel / 2)
            out = READS / indel_file_name(name, INDEL_COVERAGE, INDEL_SUB_RATE, indel)
            save_reads(reads, out, with_indels=True)
            print(f"{out.name}: {n} reads, {sum(r.n_ins for r in reads)} insertions, "
                  f"{sum(r.n_del for r in reads)} deletions")


if __name__ == "__main__":
    main()
