"""GenomeLens demo: read mapping and genome assembly algorithms, written from scratch."""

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

ROOT = Path(__file__).resolve().parents[1]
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


def main() -> None:
    st.set_page_config(page_title="GenomeLens", layout="wide")
    page = st.sidebar.radio("Page", PAGES)
    st.sidebar.caption("CS-251 Design and Analysis of Algorithms, SEECS NUST")
    {
        "How it works": page_how_it_works,
        "Mapping": page_mapping,
        "Alignment": page_alignment,
        "Assembly": page_assembly,
        "Benchmarks": page_benchmarks,
    }[page]()


main()
