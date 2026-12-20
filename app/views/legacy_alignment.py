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


def page_alignment() -> None:
    st.title("Smith-Waterman local alignment")
    st.markdown("Scores: match +2, mismatch -1, gap -1. Up to 30 letters each.")
    c1, c2 = st.columns(2)
    a = "".join(ch for ch in c1.text_input("Sequence A (rows)", "ACGT").upper() if ch.isalpha())[:30]
    b = "".join(ch for ch in c2.text_input("Sequence B (columns)", "AGT").upper() if ch.isalpha())[:30]
    if not a or not b:
        st.warning("Enter two sequences.")
        return
    aln = smith_waterman(a, b)
    rows = ["0 -"] + [f"{i + 1} {ch}" for i, ch in enumerate(a)]
    cols = ["0 -"] + [f"{j + 1} {ch}" for j, ch in enumerate(b)]
    table = pd.DataFrame(aln.matrix, index=rows, columns=cols)
    path = set(aln.path)

    def highlight(df: pd.DataFrame) -> pd.DataFrame:
        return pd.DataFrame(
            [["background-color: #257de0; color: white" if (i, j) in path else ""
              for j in range(df.shape[1])] for i in range(df.shape[0])],
            index=df.index, columns=df.columns,
        )

    m1, m2 = st.columns(2)
    m1.metric("Score", aln.score)
    m2.metric("Cells filled", aln.cells)
    st.dataframe(table.style.apply(highlight, axis=None))
    st.caption("Blue cells are the traceback path, from the highest cell back to a zero.")
    st.code(f"A: {aln.aligned_a}\nB: {aln.aligned_b}", language=None)


page_alignment()
