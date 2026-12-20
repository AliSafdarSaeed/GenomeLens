"""Rebuilding a genome: greedy merging and the de Bruijn graph, step by step on a toy genome."""

import random

import streamlit as st

from components import charts, dna, graphs, nav, style
from components.glossary import term, words_on_this_page
from components.stepper import stepper
from components.style import OUTCOME_COLORS
from genomelens.assembly.debruijn import compress_paths, eulerian_start
from genomelens.tracers.debruijn import build_trace, hierholzer_trace
from genomelens.tracers.greedy import greedy_trace

K, READ_LEN, MIN_OVERLAP = 4, 8, 4
PRESETS = {
    "No repeats": ("ATGGCGTGCAATTCCGATCAG", None),
    "A repeat (ACGAT twice)": ("CTTGACGATTACGATCCGTA", None),
    "A tandem repeat (GCTA GCTA)": ("GTCCATGAGCTAGCTAGCATTGCA", None),
    "A read with a typo": ("ATGGCGTGCAATTCCGATCAG", (6, 4)),
}

style.page_header(
    "Rebuilding a genome",
    "With no reference, the genome has to be rebuilt from the reads alone, like a jigsaw with no picture on the "
    "box. Two classic ideas: merge the reads that overlap most (greedy), or turn the reads into a graph and walk "
    "it (de Bruijn).",
)
words_on_this_page(["assembly", "overlap", "contig", "greedy", "heuristic", "k-mer", "de Bruijn graph",
                    "Eulerian path", "Hierholzer's algorithm", "min count", "repeat"])
style.why_it_matters(
    "The first genome of every new species is assembled this way. Repeats and typos are what make it hard, and "
    "this toy example shows both."
)

c1, c2 = st.columns([2, 1])
preset = c1.selectbox("Toy genome", list(PRESETS), key="as_preset")
min_count = c2.radio("Min count (de Bruijn)", [1, 2], horizontal=True, key="as_mc",
                     help="Drop k-mers seen fewer times than this. 2 removes most typo k-mers.")
genome, typo = PRESETS[preset]


@st.cache_data(show_spinner=False)
def make_reads(genome: str, typo: tuple[int, int] | None):
    """Every 8-letter piece of the toy genome (one per start), shuffled, optionally with one typo."""
    reads = [genome[i: i + READ_LEN] for i in range(len(genome) - READ_LEN + 1)]
    starts = list(range(len(reads)))
    bad = None
    if typo:
        r, p = typo
        ch = "A" if reads[r][p] != "A" else "T"
        reads[r] = reads[r][:p] + ch + reads[r][p + 1:]
        bad = r
    order = list(range(len(reads)))
    random.Random(7).shuffle(order)
    return [reads[i] for i in order], [starts[i] for i in order], (order.index(bad) if bad is not None else None)


reads, starts, bad_read = make_reads(genome, typo)

# ---------- the puzzle ----------
st.subheader("The puzzle")
st.markdown(f"A genome of {len(genome)} letters was cut into {len(reads)} {term('read', 'reads')} of {READ_LEN} "
            "letters (shuffled, as a sequencer gives them). Can you put it back together?", unsafe_allow_html=True)
show_truth = st.toggle("Show where each read came from", key="as_truth")
rows = []
if show_truth:
    rows.append(dna.row_html(dna.seq_cells(genome), "genome"))
for i, (r, s) in enumerate(zip(reads, starts)):
    err = {typo[1]: "err"} if i == bad_read else None
    rows.append(dna.row_html(dna.seq_cells(r, err), f"read {i}", offset=s if show_truth else 0))
dna.show(rows)


def same(contigs: list[str]) -> bool:
    return len(contigs) == 1 and contigs[0] == genome


def verdict(contigs: list[str]) -> None:
    if same(contigs):
        st.markdown(style.chip("Rebuilt exactly", OUTCOME_COLORS["correct"]), unsafe_allow_html=True)
    else:
        lens = ", ".join(str(len(c)) for c in contigs)
        st.markdown(style.chip(f"{len(contigs)} contig(s), lengths {lens}; genome is {len(genome)}",
                               OUTCOME_COLORS["ambiguous"]), unsafe_allow_html=True)


# ---------- greedy ----------
st.subheader("Idea 1: greedy, merge the biggest overlap first")
st.markdown(f"List every {term('overlap')} (the end of one read equals the start of another, at least "
            f"{MIN_OVERLAP} letters). Take the biggest; merge those two reads; repeat. Never undo a choice: that "
            f"is what {term('greedy')} means.", unsafe_allow_html=True)
g_frames, g_final = greedy_trace(reads, MIN_OVERLAP)
DECISIONS = {
    "merge": "**Merge**: the last {o} letters of read {a} equal the first {o} of read {b}.",
    "a_has_next": "**Skip**: read {a} already has a read after it.",
    "b_has_prev": "**Skip**: read {b} already has a read before it.",
    "same_chain": "**Skip**: reads {a} and {b} are already in one contig; joining them would make a loop.",
}


def greedy_frame(t: int) -> None:
    f = g_frames[t]
    st.markdown(f"Overlap {t + 1} of {len(g_frames)} (largest first), length **{f['olen']}**. "
                + DECISIONS[f["decision"]].format(o=f["olen"], a=f["a"], b=f["b"]))
    rows = []
    for n, c in enumerate(sorted(f["chains"], key=lambda c: -len(c["contig"]))):
        here = f["a"] in c["reads"] or f["b"] in c["reads"]
        rows.append(dna.row_html(dna.seq_cells(c["contig"], {i: "ok" for i in range(len(c["contig"]))}
                                               if here and f["decision"] == "merge" else None),
                                 f"contig {n + 1}"))
    dna.show(rows)
    st.caption(f"{len(f['chains'])} contigs so far. Highlighted: the contig that just grew.")


stepper("greedy", len(g_frames), greedy_frame, signature=(genome, typo), label="Overlap")
verdict(g_final["contigs"])

# ---------- de Bruijn ----------
st.subheader("Idea 2: the de Bruijn graph")
st.markdown(
    f"Cut every read into {term('k-mer', 'k-mers')} of k = {K} letters. Each k-mer becomes an arrow from its first "
    f"{K - 1} letters to its last {K - 1} letters. Reads that overlap share k-mers, so the arrows join up into the "
    f"genome's path: a {term('de Bruijn graph')}.", unsafe_allow_html=True)
b_frames, b_final = build_trace(reads, K, min_count)
graph = b_final["graph"]
all_nodes = list(dict.fromkeys(n for km in b_final["counts"] for n in (km[:-1], km[1:])))
pos = graphs.circle_layout(all_nodes, genome)
first_seen = [t for t, f in enumerate(b_frames) if f["phase"] == "count" and f["new"]]
edge_of = {t: (b_frames[t]["kmer"][:-1], b_frames[t]["kmer"][1:]) for t in first_seen}


def build_frame(t: int) -> None:
    f = b_frames[t]
    if f["phase"] == "count":
        edges = [edge_of[s] for s in first_seen if s <= t]
        cur = (f["kmer"][:-1], f["kmer"][1:])
        cls = {i: "focus" for i in range(f["offset"], f["offset"] + K)}
        if f["read"] == bad_read:
            cls[typo[1]] = "err"
        dna.show([dna.row_html(dna.seq_cells(reads[f["read"]], cls), f"read {f['read']}")])
        st.markdown(f"k-mer `{f['kmer']}`: arrow `{cur[0]}` to `{cur[1]}`. "
                    + ("New arrow." if f["new"] else f"Seen before ({f['count']} times now), no new arrow."))
        charts.show(graphs.graph_figure(edges, pos, current=cur, focus_nodes=set(cur)), key="dbg_b")
    else:
        dropped = {(km[:-1], km[1:]) for km in f["dropped"]}
        edges = [(km[:-1], km[1:]) for km in b_final["counts"]]
        st.markdown(f"**Filter**: keep k-mers seen at least {min_count} time(s). "
                    + (f"{len(dropped)} arrows dropped (red)." if dropped else "Nothing dropped."))
        charts.show(graphs.graph_figure(edges, pos, dropped=dropped), key="dbg_b")


stepper("dbg_build", len(b_frames), build_frame, signature=(genome, typo, min_count), label="Step")

st.markdown(f"**Walk the graph.** A path that uses every arrow exactly once is an {term('Eulerian path')}; "
            f"spelling it out gives the genome. {term("Hierholzer's algorithm")} finds one: "
            "walk until stuck, then back up and splice in the arrows you missed.", unsafe_allow_html=True)
start = eulerian_start(graph)
kept_edges = [(km[:-1], km[1:]) for km in graph.edge_counts]
if start is not None:
    w_frames, path = hierholzer_trace(graph, start)
    spelled = path[0] + "".join(n[-1] for n in path[1:])

    def walk_frame(t: int) -> None:
        f = w_frames[t]
        walked = {(u, v) for u, v, _ in f["used"]}
        if f["action"] == "walk":
            st.markdown(f"Walk `{f['u']}` to `{f['v']}` ({len(f['used'])} of {len(kept_edges)} arrows used).")
        else:
            st.markdown(f"`{f['u']}` has no unused arrow left: move it from the stack to the path.")
        a, b = st.columns(2)
        a.markdown("Stack: " + " ".join(f"`{n}`" for n in f["stack"][-8:]) + (" ..." if len(f["stack"]) > 8 else ""))
        b.markdown("Path (back to front): " + " ".join(f"`{n}`" for n in f["path"][-8:]))
        charts.show(graphs.graph_figure(kept_edges, pos, walked=walked,
                                               current=(f["u"], f["v"]) if f["v"] else None,
                                               focus_nodes={f["u"]}), key="dbg_w")
        if t == len(w_frames) - 1:
            dna.show([dna.row_html(dna.seq_cells(genome), "genome"),
                      dna.row_html(dna.seq_cells(spelled), "walk")])

    stepper("dbg_walk", len(w_frames), walk_frame, signature=(genome, typo, min_count), label="Step")
    db_contigs = [spelled]
else:
    db_contigs = compress_paths(graph)
    st.info("This graph has **no Eulerian path**: some nodes have two arrows out (or in), so the walk "
            "cannot know which way the genome went. Instead we report each unbranched stretch as a contig.")
    charts.show(graphs.graph_figure(kept_edges, pos), key="dbg_w")
    dna.show([dna.row_html(dna.seq_cells(c), f"contig {i + 1}") for i, c in enumerate(db_contigs)])
verdict(db_contigs)

notes = {
    "No repeats": "With no repeats both methods rebuild the genome exactly, and the de Bruijn graph is one simple "
                  "loop-free path.",
    "A repeat (ACGAT twice)": "ACGAT appears twice, so the graph branches where the copies end. De Bruijn can "
                              "only report the unbranched pieces; greedy gets it right because a whole read "
                              f"({READ_LEN} letters) spans the 5-letter repeat.",
    "A tandem repeat (GCTA GCTA)": "The walk is valid but too short: each k-mer is one arrow no matter how often it "
                                   "occurs, so the graph forgot how many times the genome went round the GCTA loop.",
    "A read with a typo": "One typo makes up to k wrong k-mers, a detour (bubble) in the graph. With min count 2 they "
                          "are seen only once and dropped, at the price of trimming the genome's two ends, which are "
                          "also seen only once.",
}
style.what_to_notice([
    notes[preset],
    f"Greedy compared {len(g_final['overlaps'])} overlaps and made {sum(f['decision'] == 'merge' for f in g_frames)} "
    f"merges. It never goes back, so in a long repeat one wrong early merge cannot be fixed.",
    "Real genomes give the same picture at a much bigger scale: try the assembly lab next.",
])
style.under_the_hood(
    """
GREEDY(reads, min_overlap):                 DE BRUIJN(reads, k, min_count):
  overlaps = all (len, a, b) with suffix(a)    count every k-mer of every read
             = prefix(b), len >= min_overlap   keep k-mers seen >= min_count times
  for (len, a, b) from largest:               edge prefix(k-1) -> suffix(k-1) per k-mer
      skip if a has a next read, b has a      if an Eulerian path exists:
      previous read, or same contig (loop)        HIERHOLZER: walk unused edges until stuck,
      else link a -> b                            pop onto path; reverse; spell it
  spell each chain as a contig                else: spell each unbranched path as a contig
""",
    "Greedy O(R²·L) worst case (about O(R·L) with the prefix index we use). De Bruijn O(R·L) to build, "
    "O(V + E) to walk. R reads of length L, V nodes, E edges.",
    "Greedy algorithms (and union-find, as in Kruskal); graphs (Euler tours).",
    "src/genomelens/assembly/greedy.py, debruijn.py; animations from src/genomelens/tracers/greedy.py and "
    "debruijn.py",
)
nav.prev_next(__file__)
