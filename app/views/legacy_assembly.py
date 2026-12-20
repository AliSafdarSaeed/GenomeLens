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


def page_assembly() -> None:
    st.title("Genome assembly")
    c1, c2, c3 = st.columns(3)
    label = c1.selectbox("Genome", list(GENOMES))
    method = c2.selectbox("Method", ["de Bruijn", "Greedy"])
    k = c3.select_slider("k (de Bruijn)", list(range(21, 42, 2)), value=31)
    coverage = c1.select_slider("Coverage", [10, 20, 30], value=30)
    error_pct = c2.select_slider("Error rate (%)", [0, 1, 2], value=1)
    name = GENOMES[label]
    if not genome_available(name):
        return
    genome = load_genome(name)
    reads = [r.sequence for r in simulate_reads(
        genome, n_reads_for_coverage(coverage, len(genome), READ_LEN), READ_LEN, error_pct / 100, seed=42)]

    t0 = time.perf_counter()
    if method == "Greedy":
        contigs = greedy_assemble(reads).contigs
        result = None
    else:
        result = debruijn_assemble(reads, k=k)
        contigs = result.contigs
    seconds = time.perf_counter() - t0
    stats = assembly_stats(contigs)

    m = st.columns(5)
    m[0].metric("Contigs", f"{stats['n_contigs']:,}")
    m[1].metric("Longest", f"{stats['longest']:,} bp")
    m[2].metric("N50", f"{stats['n50']:,} bp")
    m[3].metric("Genome fraction", f"{genome_fraction(contigs, genome):.1f}%")
    m[4].metric("Time", f"{seconds:.2f} s")
    st.caption(f"{len(reads):,} reads of {READ_LEN} bp. Genome length {len(genome):,} bp.")

    if result is None:
        return
    st.markdown(f"Graph: **{result.n_nodes:,}** nodes and **{result.n_edges:,}** edges. "
                + ("It has an Eulerian path, so Hierholzer's algorithm spelled one sequence."
                   if result.used_eulerian else
                   "No Eulerian path, so the output is the non-branching paths (contigs)."))
    unitigs = compress_paths(build_graph(reads, k))
    nodes, _ = compacted_graph(unitigs, k)
    if len(nodes) > MAX_GRAPH_NODES:
        st.info(f"The compacted graph has {len(nodes):,} nodes, too many to draw "
                f"(limit {MAX_GRAPH_NODES}). Try phiX174 with fewer errors.")
        return
    st.pyplot(plot_compacted_graph(unitigs, k, genome))
    st.caption("The full graph has one node per (k-1)-mer, thousands of them, so we draw the "
               "compacted graph: each non-branching path is one edge. Nodes are placed in "
               "genome order; orange edges are paths created by read errors (bubbles and tips). "
               "Pieces that share nothing with the reference sit at the far left.")


page_assembly()
