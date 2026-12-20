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


def page_how_it_works() -> None:
    st.title("GenomeLens")
    st.markdown(
        """
DNA is a long string over the letters A, C, G and T. A genome is the full DNA of an
organism, from a few thousand to billions of letters. A sequencing machine can't read a
genome end to end. It produces many short, random snippets called **reads** (here 100
letters each), and a small fraction of their letters are wrong.

Software has to do two jobs with reads:

1. **Mapping:** a finished reference genome exists. For each read, find where it belongs,
   even if the read has a few errors.
2. **Assembly:** no reference exists. Rebuild the genome by stitching reads together
   using their overlaps.

GenomeLens implements several algorithms for each job from scratch, runs them on real
genomes from NCBI with simulated reads, and compares them. Because we simulate the reads,
we know each read's true position and can measure accuracy exactly.
"""
    )
    st.subheader("Algorithms and course topics")
    st.table(pd.DataFrame(
        [
            ["Naive search", "Mapping", "String matching", "O(n·m) worst case"],
            ["Knuth-Morris-Pratt", "Mapping", "String matching", "O(n + m)"],
            ["Smith-Waterman", "Mapping (verify)", "Dynamic programming", "O(a·b)"],
            ["Banded Smith-Waterman", "Mapping (verify)", "Dynamic programming", "O(m·w), band half-width w"],
            ["k-mer index", "Mapping (seeds)", "Hashing", "O(n) to build"],
            ["Seed-and-extend", "Mapping", "Hashing + dynamic programming", "about O(m) lookups + small DP"],
            ["Greedy overlap", "Assembly", "Greedy, NP-hard Shortest Common Superstring",
             "O(R²·L) all-pairs; about O(R·L) with our prefix index"],
            ["de Bruijn graph + Hierholzer", "Assembly", "Graphs, Eulerian path", "O(R·L) build, O(V + E) walk"],
            ["Exact superstring (Held-Karp)", "Assembly (small inputs)", "Dynamic programming, NP-hardness",
             "O(2^R·R²)"],
        ],
        columns=["Algorithm", "Job", "Course topic", "Time"],
    ))
    st.caption("n = genome length, m = read length, R = number of reads, L = read length, "
               "V and E = graph nodes and edges.")


page_how_it_works()
