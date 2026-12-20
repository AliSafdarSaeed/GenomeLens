"""Mapping lab: the three methods side by side on the same simulated reads."""

import time

import plotly.graph_objects as go
import streamlit as st

from components import charts, dna, findings, nav, style
from components.data import GENOME_NAMES, LIVE_GENOMES, READ_LEN, SEED_K, load_genome, load_index, require_genome
from components.glossary import term, words_on_this_page
from components.style import METHOD_COLORS, OUTCOME_COLORS
from genomelens.evaluation.metrics import OUTCOMES, classify_read, outcome_fractions
from genomelens.mapping.kmp import kmp_search
from genomelens.mapping.naive import naive_search
from genomelens.mapping.seed_extend import (DEFAULT_BAND, DEFAULT_MAX_CANDIDATES, merge_close_positions,
                                            seed_extend_map)
from genomelens.simulate import simulate_reads

METHODS = {"naive": "Naive", "kmp": "KMP", "seed_extend": "Seed-and-extend"}
OUTCOME_HELP = {
    "correct": "One best place, and it is the right one (within 5 letters).",
    "ambiguous": "Several places tie for the best score and the right one is among them: a repeat.",
    "wrong": "Mapped somewhere else.",
    "unmapped": "Nothing found.",
}

style.page_header(
    "Mapping lab",
    "Simulate reads from a real genome, then map every read with all three methods at once. Change the typo "
    "rates and watch which methods keep up.",
)
words_on_this_page(["mapping", "substitution", "indel", "correct", "ambiguous read", "wrong", "unmapped",
                    "operation", "band", "repeat"])
style.why_it_matters(
    "This is the whole mapping job at small scale: the same reads, the same genome, three algorithms. The "
    "differences you see here are the ones our benchmark measured on thousands of reads."
)

c1, c2, c3 = st.columns(3)
label = c1.selectbox("Genome", list(LIVE_GENOMES), key="ml_genome")
n_reads = c1.slider("Number of reads", 10, 200, 100, step=10, key="ml_n")
sub_pct = c2.slider("Typo rate (substitutions, %)", 0.0, 5.0, 1.0, step=0.5, key="ml_sub",
                    help="Chance that each letter of a read is swapped for another letter.")
indel_pct = c2.select_slider("Indel rate (%)", [0.0, 0.5, 1.0], value=0.0, key="ml_indel",
                             help="Chance per letter of an extra or missing letter, half insertions, half deletions.")
table = c3.radio("Seed-and-extend table", ["Full", f"Banded (w = {DEFAULT_BAND})"], key="ml_table",
                 help="Banded fills only the cells near the diagonal the seeds point at.")
c3.caption(f"Reads are {READ_LEN} letters, random seed 42, so the same settings always give the same reads.")

name = LIVE_GENOMES[label]
if not require_genome(name):
    st.stop()
genome = load_genome(name)
band = None if table == "Full" else DEFAULT_BAND


@st.cache_data(show_spinner=False)
def make_reads(name: str, n: int, sub: float, indel: float):
    reads = simulate_reads(load_genome(name), n, READ_LEN, sub / 100, seed=42,
                           ins_rate=indel / 200, del_rate=indel / 200)
    return [(r.true_start, r.sequence, r.n_errors - r.n_ins - r.n_del, r.n_ins, r.n_del) for r in reads]


@st.cache_data(show_spinner=False)
def run_method(name: str, method: str, n: int, sub: float, indel: float, band: int | None):
    genome = load_genome(name)
    reads = make_reads(name, n, sub, indel)
    positions, ops = [], 0
    t0 = time.perf_counter()
    if method == "seed_extend":
        index = load_index(name)
        for _, seq, *_ in reads:
            res = seed_extend_map(seq, genome, index, SEED_K, band=band, max_candidates=DEFAULT_MAX_CANDIDATES)
            positions.append(res.positions)
            ops += res.ops + res.extra_ops
    else:
        search = kmp_search if method == "kmp" else naive_search
        for _, seq, *_ in reads:
            hits, comps = search(genome, seq)
            positions.append(merge_close_positions(hits))
            ops += comps
    return positions, ops, time.perf_counter() - t0


with st.spinner("Mapping..."):
    reads = make_reads(name, n_reads, sub_pct, indel_pct)
    truth = [r[0] for r in reads]
    runs = {m: run_method(name, m, n_reads, sub_pct, indel_pct, band if m == "seed_extend" else None)
            for m in METHODS}
outcomes = {m: [classify_read(p, t) for p, t in zip(runs[m][0], truth)] for m in METHODS}
splits = {m: outcome_fractions(runs[m][0], truth) for m in METHODS}

st.subheader("Results")
cols = st.columns(3)
for col, (m, title) in zip(cols, METHODS.items()):
    positions, ops, secs = runs[m]
    with col.container(border=True):
        st.markdown(style.chip(title, METHOD_COLORS[m if m != "seed_extend" or band is None else
                                                    "seed_extend_banded"]), unsafe_allow_html=True)
        st.metric("Correct", charts.pct(splits[m]["correct"]), help=OUTCOME_HELP["correct"])
        charts.show(charts.outcome_bar(splits[m], height=44), key=f"ml_bar_{m}")
        a, b = st.columns(2)
        a.metric("Ops per read", f"{ops / len(reads):,.0f}",
                 help="Letter comparisons for naive and KMP; index lookups plus table cells for seed-and-extend.")
        b.metric("Time", f"{secs:.2f} s", help="Wall-clock time on this computer for all reads. Noisy; trust "
                                               "operations more.")
st.markdown(" ".join(style.chip(o.capitalize(), OUTCOME_COLORS[o]) for o in OUTCOMES) + "&nbsp; "
            + " ".join(f"**{o.capitalize()}**: {OUTCOME_HELP[o].lower()}" for o in OUTCOMES),
            unsafe_allow_html=True)

# ---------- genome track ----------
st.subheader("Where each read landed")
fig = go.Figure()
in_legend = set()
for m, title in METHODS.items():
    for o in OUTCOMES:
        xs = [t for t, oc in zip(truth, outcomes[m]) if oc == o]
        if not xs:
            continue
        ids = [i for i, oc in enumerate(outcomes[m]) if oc == o]
        fig.add_trace(go.Scatter(
            x=xs, y=[title] * len(xs), mode="markers", name=o.capitalize(), legendgroup=o,
            showlegend=o not in in_legend,
            marker=dict(symbol="line-ns", size=22, color=OUTCOME_COLORS[o],
                        line=dict(width=2, color=OUTCOME_COLORS[o])),
            customdata=[[i, ", ".join(f"{p:,}" for p in runs[m][0][i]) or "none"] for i in ids],
            hovertemplate=(f"{title}<br>read %{{customdata[0]}} from %{{x:,}}<br>"
                           f"found at: %{{customdata[1]}}<br>{o}<extra></extra>"),
        ))
        in_legend.add(o)
fig.update_xaxes(range=[0, len(genome)], title=f"Position in {GENOME_NAMES[name]} (true start of each read)")
fig.update_yaxes(categoryorder="array", categoryarray=list(METHODS.values())[::-1])
charts.base_layout(fig, height=280)
charts.show(fig, key="ml_track")
st.caption("Each tick is one read, drawn at the place it really came from and coloured by what the method did "
           "with it. Hover a tick to see where the method put it.")

# ---------- one read up close ----------
with st.expander("Look at one read up close", icon=":material/zoom_in:"):
    interesting = [i for i in range(len(reads)) if len({outcomes[m][i] for m in METHODS}) > 1] or list(
        range(len(reads)))
    pick = st.selectbox("Read", interesting, key="ml_pick",
                        format_func=lambda i: f"read {i} (from {truth[i]:,}, {reads[i][2]} typos, "
                                              f"{reads[i][3] + reads[i][4]} indels)",
                        help="Listed first: reads where the methods disagree.")
    t_start, seq, n_sub, n_ins, n_del = reads[pick]
    col0, cells = dna.aligned_read_cells(seq, genome, t_start, has_indels=(n_ins + n_del) > 0)
    lo, hi = max(0, col0 - 2), min(len(genome), col0 + len(cells) + 2)
    dna.show([dna.row_html(dna.ruler_cells(hi - lo, start=lo), ""),
              dna.row_html(dna.seq_cells(genome[lo:hi]), "genome"),
              dna.row_html(cells, "read", offset=col0 - lo)], compact=True)
    st.markdown(" ".join(style.chip(f"{t}: {outcomes[m][pick]}", OUTCOME_COLORS[outcomes[m][pick]])
                         for m, t in METHODS.items()), unsafe_allow_html=True)
    st.caption("Red letters: typos. Red bar: an extra letter in the read. Red dash: a letter missing from the read.")

# ---------- repeats ----------
st.subheader("Why some reads are ambiguous")
amb = findings.ecoli_ambiguity()
r1, r2 = st.columns([1, 1.4])
with r1:
    st.markdown(
        f"In our benchmark the small genomes gave **{amb['small_max_ambiguous']:.0%}** ambiguous reads under every "
        f"setting: they have no long {term('repeat', 'repeats')}. E. coli has several. In our benchmark {amb['n_ambiguous']} of the {amb['sample']:,} error-free E. coli "
        f"reads came from a stretch that appears 2 to {amb['max_copies']} times in the genome. For **{amb['tied_equals_copies']} of "
        f"{amb['n_reads']}** of them the places seed-and-extend reported tie exactly with the true copies, so no "
        "mapper could pick the right one from the read alone.", unsafe_allow_html=True)
    st.metric("Ambiguous E. coli reads", f"{amb['n_ambiguous']}", border=True,
              help="From results/benchmarks/ecoli_ambiguous_check.csv: error-free reads that tie at 2 or more places.")
with r2:
    df = findings.load_csv("ecoli_ambiguous_check")
    counts = df["exact_copies"].value_counts().sort_index()
    fig = go.Figure(go.Bar(x=[f"{c} copies" for c in counts.index], y=counts.values,
                           marker_color=OUTCOME_COLORS["ambiguous"],
                           hovertemplate="%{x}: %{y} reads<extra></extra>"))
    fig.update_yaxes(title="Reads")
    charts.base_layout(fig, "How many times each ambiguous read's text occurs in E. coli", height=280)
    charts.show(fig, key="ml_repeats")

se5 = findings.seed_extend_correct(0.05)
k1 = findings.exact_correct("kmp", 0.01)
lab = splits["seed_extend"]["correct"] - splits["kmp"]["correct"]
style.what_to_notice([
    f"With these settings seed-and-extend placed {charts.pct(splits['seed_extend']['correct'])} correctly, KMP "
    f"{charts.pct(splits['kmp']['correct'])}: a gap of {100 * lab:.0f} points. Naive and KMP always agree, "
    "because both find exactly the same perfect matches.",
    "Naive and KMP cost about one genome scan per read, so their operations grow with the genome; "
    "seed-and-extend costs about the same per read on any genome.",
    f"In the benchmark, at 1% typos KMP placed {charts.pct(min(k1.values()))} to {charts.pct(max(k1.values()))} "
    f"of reads; at 5% seed-and-extend still placed {charts.pct(min(se5.values()))} to "
    f"{charts.pct(max(se5.values()))}.",
])
style.under_the_hood(
    f"""
for each read:
    naive, KMP:       hits = every exact match of the read in the genome
    seed-and-extend:  hits = best-scoring places among up to {DEFAULT_MAX_CANDIDATES} top-voted candidates
    merge hits closer than 5 letters
    correct   if hits == [one place within 5 of the true start]
    ambiguous if 2+ hits and one is within 5 of the true start
    wrong     if hits but none near the true start
    unmapped  if no hits
""",
    "Naive O(n·m) per read worst case, KMP O(n + m), seed-and-extend about m/k lookups plus O(m·window) cells "
    f"(O(m·w) banded, w = {DEFAULT_BAND}). n = genome length, m = {READ_LEN}, k = {SEED_K}.",
    "String matching, hashing, dynamic programming.",
    "src/genomelens/mapping/*.py, src/genomelens/evaluation/metrics.py (classify_read, outcome_fractions), "
    "src/genomelens/simulate.py",
)
nav.prev_next(__file__)
