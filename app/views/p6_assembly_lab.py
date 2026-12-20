"""Assembly lab: greedy and de Bruijn side by side on a real genome."""

import time

import matplotlib.pyplot as plt
import plotly.graph_objects as go
import streamlit as st

from components import charts, findings, nav, style
from components.data import GENOME_NAMES, LIVE_GENOMES, READ_LEN, load_genome, load_index, require_genome
from components.glossary import term, words_on_this_page
from components.style import METHOD_COLORS
from genomelens.assembly.debruijn import build_graph, compress_paths, debruijn_assemble
from genomelens.assembly.greedy import greedy_assemble
from genomelens.evaluation.metrics import assembly_stats, genome_fraction
from genomelens.evaluation.plots import compacted_graph, plot_compacted_graph
from genomelens.simulate import n_reads_for_coverage, simulate_reads

PLACE_K = 15
MAX_GRAPH_NODES = 200
MAX_BARS = 300
METHODS = {"greedy": "Greedy", "debruijn": "de Bruijn"}

style.page_header(
    "Assembly lab",
    "Simulate reads from a real genome and rebuild it with both assemblers. Change the coverage, the typo rate, "
    "k and the min count, and see how many pieces come out.",
)
words_on_this_page(["coverage", "contig", "N50", "genome fraction", "k-mer", "min count", "de Bruijn graph",
                    "greedy"])
style.why_it_matters(
    "An assembly is judged by how few, how long and how correct its pieces are. Typos and coverage pull those in "
    "different directions, and the right settings are not obvious until you try."
)

c1, c2, c3 = st.columns(3)
label = c1.selectbox("Genome", list(LIVE_GENOMES), key="al_genome")
coverage = c1.select_slider("Coverage", [10, 20, 30], value=30, key="al_cov",
                            help="How many reads cover each letter on average.")
sub_pct = c2.select_slider("Typo rate (%)", [0.0, 0.5, 1.0, 2.0], value=1.0, key="al_sub")
k = c2.select_slider("k (de Bruijn)", [21, 31, 41], value=31, key="al_k",
                     help="Length of the k-mers. Longer k jumps over short repeats but breaks on typos more often.")
min_count = c3.radio("Min count (de Bruijn)", [2, 3], horizontal=True, key="al_mc",
                     help="Drop k-mers seen fewer times than this, to filter out typos.")
c3.caption("Greedy merges reads overlapping by at least 20 letters. Reads are 100 letters, seed 42.")

name = LIVE_GENOMES[label]
if not require_genome(name):
    st.stop()
genome = load_genome(name)


@st.cache_data(show_spinner=False)
def make_reads(name: str, coverage: int, sub: float) -> list[str]:
    g = load_genome(name)
    return [r.sequence for r in simulate_reads(g, n_reads_for_coverage(coverage, len(g), READ_LEN), READ_LEN,
                                               sub / 100, seed=42)]


@st.cache_data(show_spinner=False)
def assemble(name: str, coverage: int, sub: float, method: str, k: int, min_count: int):
    reads = make_reads(name, coverage, sub)
    t0 = time.perf_counter()
    if method == "greedy":
        contigs, extra = greedy_assemble(reads).contigs, {}
    else:
        res = debruijn_assemble(reads, k=k, min_count=min_count)
        contigs = res.contigs
        extra = {"nodes": res.n_nodes, "edges": res.n_edges, "eulerian": res.used_eulerian}
    secs = time.perf_counter() - t0
    return contigs, secs, assembly_stats(contigs), genome_fraction(contigs, load_genome(name)), extra


def place(contig: str, index: dict) -> int | None:
    """Genome position of the contig: its first 15-mer found in the genome, shifted back to the contig start."""
    for off in range(0, len(contig) - PLACE_K + 1, PLACE_K):
        hits = index.get(contig[off: off + PLACE_K])
        if hits:
            return max(0, hits[0] - off)
    return None


with st.spinner("Assembling..."):
    reads = make_reads(name, coverage, sub_pct)
    runs = {m: assemble(name, coverage, sub_pct, m, k, min_count) for m in METHODS}

st.caption(f"{len(reads):,} reads of {READ_LEN} letters from {GENOME_NAMES[name]} ({len(genome):,} letters).")
cols = st.columns(2)
for col, (m, title) in zip(cols, METHODS.items()):
    contigs, secs, stats, frac, extra = runs[m]
    with col.container(border=True):
        st.markdown(style.chip(title, METHOD_COLORS[m]), unsafe_allow_html=True)
        a, b, c = st.columns(3)
        a.metric("Contigs", f"{stats['n_contigs']:,}", help="Pieces the assembler could not join. 1 is perfect.")
        b.metric("N50", f"{stats['n50']:,}", help="Half of all assembled letters are in pieces at least this long. "
                                                  "Bigger is better.")
        c.metric("Longest", f"{stats['longest']:,}", help="The longest piece, in letters.")
        a.metric("Covered", f"{frac:.1f}%", help="Genome fraction: share of the genome covered by the pieces (exact 15-letter "
                                                         "matches).")
        b.metric("Total length", f"{stats['total_length']:,}", help="All pieces added up. Much more than the "
                                                                    "genome means overlapping or duplicated pieces.")
        c.metric("Time", f"{secs:.2f} s", help="Wall-clock time on this computer.")
        if extra:
            st.caption(f"Graph: {extra['nodes']:,} nodes, {extra['edges']:,} edges. "
                       + ("It has an Eulerian path, so the walk spelled one sequence." if extra["eulerian"] else
                          "No Eulerian path, so each unbranched stretch is a contig."))

# ---------- contig positions ----------
st.subheader("Where the pieces fall on the genome")
index = load_index(name, PLACE_K)
fig = go.Figure()
lane_base = 0
ticks = []
unplaced = {}
for m, title in METHODS.items():
    contigs = sorted(runs[m][0], key=len, reverse=True)[:MAX_BARS]
    lanes: list[int] = []  # end of the last piece in each lane
    xs, bases, ys, texts = [], [], [], []
    missing = 0
    for ctg in contigs:
        p = place(ctg, index)
        if p is None:
            missing += 1
            continue
        lane = next((i for i, end in enumerate(lanes) if end < p), None)  # first lane that is free here
        if lane is None:
            lanes.append(0)
            lane = len(lanes) - 1
        lanes[lane] = p + len(ctg)
        xs.append(len(ctg))
        bases.append(p)
        ys.append(lane_base + lane)
        texts.append(f"{title}: {len(ctg):,} letters at {p:,}")
    unplaced[m] = missing
    fig.add_trace(go.Bar(x=xs, base=bases, y=ys, orientation="h", marker_color=METHOD_COLORS[m], name=title,
                         hovertext=texts, hovertemplate="%{hovertext}<extra></extra>", width=0.8))
    ticks.append((lane_base + max(0, len(lanes) - 1) / 2, title))
    lane_base += max(1, len(lanes)) + 2
fig.update_xaxes(range=[0, len(genome)], title=f"Position in {GENOME_NAMES[name]}")
fig.update_yaxes(tickvals=[t for t, _ in ticks], ticktext=[n for _, n in ticks], autorange="reversed",
                 showgrid=False)
charts.base_layout(fig, height=min(600, 140 + 9 * lane_base), showlegend=False, bargap=0.1)
charts.show(fig, key="al_bars")
note = "Each bar is one contig, drawn where it matches the genome. One long bar per method is a perfect assembly."
if any(len(runs[m][0]) > MAX_BARS for m in METHODS):
    note += f" Only the {MAX_BARS} longest contigs per method are drawn."
if any(unplaced.values()):
    note += " Not drawn (no exact 15-letter match): " + ", ".join(
        f"{METHODS[m]} {n}" for m, n in unplaced.items() if n) + "."
st.caption(note)

# ---------- graph ----------
with st.expander("The de Bruijn graph, compacted", icon=":material/hub:"):
    unitigs = compress_paths(build_graph(reads, k, min_count))
    nodes, _ = compacted_graph(unitigs, k)
    if len(nodes) > MAX_GRAPH_NODES:
        st.info(f"The compacted graph has {len(nodes):,} nodes, too many to draw (limit {MAX_GRAPH_NODES}). "
                "Try phiX174, fewer typos or min count 3.")
    else:
        g_fig = plot_compacted_graph(unitigs, k, genome)
        st.pyplot(g_fig)
        plt.close(g_fig)
        st.caption("The full graph has one node per (k-1)-letter piece, thousands of them, so each unbranched path "
                   "is drawn as one edge. Nodes are in genome order; orange edges are detours made by typos.")

# ---------- min count ----------
st.subheader("The min count fix, measured")
mc = findings.min_count_gain()
fig = go.Figure()
for col_name, txt, color in (("n50_2", "Min count 2", "#B9A3E0"), ("n50_3", "Min count 3", METHOD_COLORS["debruijn"])):
    fig.add_trace(go.Bar(x=[GENOME_NAMES[g] for g in mc.index], y=mc[col_name], name=txt, marker_color=color,
                         hovertemplate=f"{txt}<br>%{{x}}: N50 %{{y:,}}<extra></extra>"))
fig.update_yaxes(title="N50 (letters)")
charts.base_layout(fig, "de Bruijn, k = 31, 30x coverage, 1% typos", barmode="group", height=330)
left, right = st.columns([1.3, 1])
with left:
    charts.show(fig, key="al_mc_chart")
with right:
    st.markdown(
        f"At 30x coverage the same typo often shows up in two reads, so a {term('min count')} of 2 lets it through "
        f"and the graph breaks into many short pieces. Raising it to 3 multiplied N50 by "
        f"**{mc['n50_gain'].min():.0f} to {mc['n50_gain'].max():.0f} times** on the three small genomes, with genome "
        f"fraction still {mc['genome_fraction_3'].min():.2f}% or more.", unsafe_allow_html=True)

gd, db = runs["greedy"], runs["debruijn"]
style.what_to_notice([
    f"Here greedy made {gd[2]['n_contigs']:,} contigs (N50 {gd[2]['n50']:,}) and de Bruijn {db[2]['n_contigs']:,} "
    f"(N50 {db[2]['n50']:,}). With no typos both usually rebuild a small genome in one piece; typos split them.",
    "Genome fraction stays near 100% even when there are hundreds of contigs: typos break the assembly into pieces, "
    "but the pieces still cover the genome.",
    "Try 30x with 1% typos, then switch min count from 2 to 3: the contig count drops sharply.",
])
style.under_the_hood(
    """
N50(lengths):  sort lengths from longest; add them up until the sum reaches half the total;
               N50 is the length that got you there
GENOME FRACTION: index every 15-letter piece of the genome; mark the genome positions hit by
               every 15-letter piece of every contig; report the share marked
""",
    "Greedy O(R²·L) worst case, about O(R·L) here. de Bruijn O(R·L) to build plus O(V + E) to walk.",
    "Greedy algorithms; graphs (Euler tours); hashing (placing contigs with a 15-mer index).",
    "src/genomelens/assembly/greedy.py, debruijn.py, src/genomelens/evaluation/metrics.py (n50, genome_fraction), "
    "evaluation/plots.py (compacted graph)",
)
nav.prev_next(__file__)
