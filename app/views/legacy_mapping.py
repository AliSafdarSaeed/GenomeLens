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


def page_mapping() -> None:
    st.title("Read mapping")
    c1, c2 = st.columns(2)
    label = c1.selectbox("Genome", list(GENOMES))
    method = c2.selectbox("Method", ["Seed-and-extend", "KMP", "Naive"])
    n_reads = c1.slider("Number of reads", 10, 200, 100, step=10)
    error_pct = c2.slider("Substitution error rate (%)", 0.0, 5.0, 1.0, step=0.5)
    indel_pct = c1.select_slider("Indel rate (%), half insertions, half deletions", [0.0, 0.5, 1.0], value=0.0)
    alignment = c2.radio("Smith-Waterman table (seed-and-extend)",
                         ["Full", f"Banded (w = {DEFAULT_BAND})"], horizontal=True)
    name = GENOMES[label]
    if not genome_available(name):
        return
    genome = load_genome(name)
    reads = simulate_reads(genome, n_reads, READ_LEN, error_pct / 100, seed=42,
                           ins_rate=indel_pct / 200, del_rate=indel_pct / 200)

    mapped, positions, ops, extra = [], [], 0, 0
    t0 = time.perf_counter()
    if method == "Seed-and-extend":
        index = load_index(name)
        band = None if alignment == "Full" else DEFAULT_BAND
        for r in reads:
            res = seed_extend_map(r.sequence, genome, index, SEED_K, band=band,
                                  max_candidates=DEFAULT_MAX_CANDIDATES)
            mapped.append(res.start)
            positions.append(res.positions)
            ops += res.ops
            extra += res.extra_ops
    else:
        search = kmp_search if method == "KMP" else naive_search
        for r in reads:
            hits, comps = search(genome, r.sequence)
            mapped.append(hits[0] if hits else None)
            positions.append(merge_close_positions(hits))
            ops += comps
    seconds = time.perf_counter() - t0
    true_starts = [r.true_start for r in reads]

    m1, m2, m3 = st.columns(3)
    m1.metric("Accuracy (within ±5 bp)", f"{100 * mapping_accuracy(mapped, true_starts):.1f}%")
    m2.metric("Operations", f"{ops + extra:,}")
    m3.metric("Time", f"{seconds:.2f} s")
    split = outcome_fractions(positions, true_starts)
    cols = st.columns(4)
    for col, o in zip(cols, OUTCOMES):
        col.metric(o.capitalize(), f"{100 * split[o]:.1f}%")
    st.caption("Correct: one best place, the right one. Ambiguous: several places tie for the best "
               "score and the right one is among them (a repeat). Wrong: mapped somewhere else. "
               "Unmapped: nothing found.")
    st.pyplot(plot_mapping_track(len(genome), true_starts, mapped))
    st.caption("Naive and KMP only find exact matches, so a read with even one error is "
               "unmapped. Seed-and-extend looks up 12-letter seeds and checks the best spot "
               "with Smith-Waterman, whose gap moves also absorb insertions and deletions. "
               f"The banded table only fills cells within {DEFAULT_BAND} of the expected diagonal.")


page_mapping()
