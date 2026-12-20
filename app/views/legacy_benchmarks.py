"""Version 1 page, kept until the Phase 5 redesign replaces it."""

import time
from pathlib import Path

import pandas as pd
import streamlit as st

from genomelens.assembly.debruijn import build_graph, compress_paths, debruijn_assemble
from genomelens.assembly.greedy import greedy_assemble
from genomelens.evaluation.metrics import (
    OUTCOMES,
    assembly_stats,
    genome_fraction,
    mapping_accuracy,
    outcome_fractions,
)
from genomelens.evaluation.plots import compacted_graph, plot_compacted_graph, plot_mapping_track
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
from genomelens.mapping.smith_waterman import smith_waterman
from genomelens.simulate import n_reads_for_coverage, simulate_reads

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
FIGS = ROOT / "results" / "figures"
GENOMES = {"phiX174 (5,386 bp)": "phix174", "SARS-CoV-2 (29,903 bp)": "sarscov2"}
SEED_K = 12
READ_LEN = 100
MAX_GRAPH_NODES = 200
PAGES = ["How it works", "Mapping", "Alignment", "Assembly", "Benchmarks"]


@st.cache_data
def load_genome(name: str) -> str:
    return read_fasta(RAW / f"{name}.fasta")[1]


@st.cache_resource
def load_index(name: str) -> dict[str, list[int]]:
    return build_kmer_index(load_genome(name), SEED_K)


def genome_available(name: str) -> bool:
    if (RAW / f"{name}.fasta").exists():
        return True
    st.error(f"data/raw/{name}.fasta is missing. Run `python scripts/download_genomes.py` first.")
    return False


BENCHMARK_FIGURES = [
    ("mapping_ops_vs_genome_size.png",
     "KMP comparisons per read grow in step with genome size (6,835 on phiX174 to 60,524 on "
     "lambda), while seed-and-extend stays at about 12,000 operations per read, even on the "
     "4.6 million bp E. coli genome."),
    ("mapping_accuracy_vs_error_rate.png",
     "Naive and KMP only find exact matches, so their accuracy falls from 100% to about 35% at "
     "1% errors and close to 0% at 5%; seed-and-extend stays at 99.8% or higher on the three "
     "small genomes."),
    ("mapping_worst_case.png",
     "On a genome of only A's and a read A...AC, naive needs (n-m+1)·m comparisons "
     "(4,990,100 at n = 50,000, m = 100) while KMP needs about 2n (100,098)."),
    ("assembly_greedy_vs_debruijn.png",
     "Without errors both assemblers rebuild phiX174 as one contig at 30x; at 10x greedy holds "
     "together better (SARS-CoV-2 N50 19,059 vs 3,225), and every run takes under a second."),
    ("assembly_effect_of_k.png",
     "Without errors, k = 21, 31 and 41 all give one sequence for SARS-CoV-2 at 30x; with 1% "
     "errors a larger k helps, and N50 rises from 124 to 269."),
    ("assembly_effect_of_errors.png",
     "1% errors break both assemblers into hundreds of contigs; raising de Bruijn's k-mer "
     "filter from 2 to 3 at 30x brings N50 back up from 165 to 193 bp to 2,949 to 7,831 bp."),
    ("mapping_banded_vs_full.png",
     "Version 2: the banded Smith-Waterman table fills 2,108 cells per read instead of 12,008 "
     "(5.7 times fewer) and runs 2.7 to 4.2 times faster, with exactly the same accuracy in "
     "all 22 conditions."),
    ("mapping_accuracy_vs_indels.png",
     "Version 2: with 1% substitutions plus 1% indels, KMP maps only 9 to 15% of reads, while "
     "seed-and-extend (full or banded) still maps 100%, because gaps in the alignment absorb "
     "insertions and deletions."),
    ("mapping_outcome_split.png",
     "Version 2: on E. coli 1.45 to 2.05% of reads are ambiguous (repeats); every one of the 22 "
     "old error-free misses is now reported as ambiguous instead of silently placed at the "
     "lowest copy."),
    ("scs_runtime_vs_reads.png",
     "Version 2: the exact shortest common superstring (Held-Karp DP) grows as 2^R: a median "
     "70.6 s per instance at R = 20 on phiX174, while greedy takes under 0.01 s."),
    ("scs_greedy_ratio.png",
     "Version 2: greedy was optimal on all 290 phiX174 instances and 234 of 340 planted-repeat "
     "instances (worst 1.20 times the optimum); on the adversarial family its ratio climbs "
     "toward 2 (1.75 at k = 10)."),
]


def page_benchmarks() -> None:
    st.title("Benchmarks")
    st.markdown("Figures made by the benchmark scripts from `results/benchmarks/*.csv`.")
    for filename, sentence in BENCHMARK_FIGURES:
        path = FIGS / filename
        if path.exists():
            st.image(str(path))
            st.caption(sentence)
        else:
            st.warning(f"{filename} not found. Run the benchmark scripts first.")


page_benchmarks()
