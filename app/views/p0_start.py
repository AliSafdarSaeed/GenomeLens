"""Start here: the whole project in four panels, plus headline results."""

import streamlit as st

from components import dna, findings, nav, style
from components.data import GENOME_NAMES, genome_available, load_genome
from components.glossary import term
from genomelens.simulate import simulate_reads

style.page_header(
    "GenomeLens",
    "Two classic jobs in genome analysis, solved with algorithms from our course and compared on real data.",
)
style.why_it_matters(
    "Reading DNA is how doctors track viruses and how biologists compare species. The machines that read "
    "DNA only give us short, slightly wrong pieces. Turning those pieces back into something useful is a "
    "string-matching and graph problem, the same kind of problem we studied in CS-251."
)

name = "phix174"
if genome_available(name):
    genome = load_genome(name)
    strip = genome[1000:1024]
    length_note = f"The virus phiX174 has **{len(genome):,}** letters. A human has about 3 billion."
else:
    strip, length_note = "GAGTTTTATCGCTTCCATGACGCA", "A small virus has a few thousand letters."

reads = [r for r in simulate_reads(strip, 3, 10, 0.1, seed=5)]

top, bottom = st.columns(2, gap="medium"), st.columns(2, gap="medium")
c1, c2, c3, c4 = top[0], top[1], bottom[0], bottom[1]
with c1.container(border=True):
    st.markdown("##### 1. A genome is a long string")
    st.markdown(f"The {term('genome')} is the full {term('DNA')} of an organism: a string of A, C, G and T.",
                unsafe_allow_html=True)
    dna.show([dna.row_html(dna.seq_cells(strip))])
    st.markdown(length_note)
with c2.container(border=True):
    st.markdown("##### 2. Machines read it in pieces")
    st.markdown("No machine can read a whole genome from one end to the other. Instead it reads millions of "
                "short random pieces, each from an unknown place.")
    dna.show([dna.row_html(dna.seq_cells(strip[2:10])), dna.row_html(dna.seq_cells(strip[9:17]), offset=4),
              dna.row_html(dna.seq_cells(strip[14:22]), offset=1)])
with c3.container(border=True):
    st.markdown("##### 3. The pieces have typos")
    st.markdown(f"Each piece is a {term('read')}. A few of its letters are wrong: a {term('typo')}.",
                unsafe_allow_html=True)
    rows = []
    for r in reads:
        _, cells = dna.aligned_read_cells(r.sequence, strip, r.true_start, False)
        rows.append(dna.row_html(cells))
    dna.show(rows)
    st.caption("Red boxes are typos.")
with c4.container(border=True):
    st.markdown("##### 4. Two jobs")
    st.markdown(f"**Finding reads** ({term('mapping')}): a finished genome exists. Find where each piece "
                "belongs, typos and all.", unsafe_allow_html=True)
    st.markdown(f"**Rebuilding a genome** ({term('assembly')}): no genome yet. Glue the pieces back "
                "together using their overlaps.", unsafe_allow_html=True)

b1, b2 = st.columns(2, gap="medium")
if b1.button("Finding reads", icon=":material/search:", type="primary", width="stretch", key="go_mapping"):
    st.switch_page(nav.first_of("Finding reads").path)
if b2.button("Rebuilding a genome", icon=":material/extension:", type="primary", width="stretch",
             key="go_assembly"):
    st.switch_page(nav.first_of("Rebuilding genomes").path)

st.subheader("What we found, in four numbers")
correct = findings.seed_extend_correct(0.05)
small = {g: v for g, v in correct.items() if g in findings.SMALL_GENOMES}
worst = findings.worst_case_speedup()
rt = findings.scs_runtime()
r20 = rt[(rt["kind"] == "phix") & (rt["R"] == 20)].iloc[0]
gain = findings.min_count_gain()

m1, m2, m3, m4 = st.columns(4)
m1.metric("Correct at 5% typos", f"{100 * min(small.values()):.1f}%",
          help="Share of reads seed-and-extend puts in the right place when 1 letter in 20 is wrong; lowest of phiX174, SARS-CoV-2 and lambda. Exact search (naive or KMP) "
               "places almost none of these reads, because nearly every read has a typo.", border=True)
m2.metric("KMP speed-up, worst case", f"{worst['ratio']:.0f}x",
          help=f"KMP needs this many times fewer letter comparisons than naive on a genome of {worst['n']:,} A's and a read of A's ending in C: "
               f"naive {worst['naive']:,}, KMP {worst['kmp']:,}.", border=True)
m3.metric("Exact solver, 20 reads", f"{r20['exact_median']:.0f} s",
          help=f"Median time of the exact solver (Held-Karp) on phiX174 pieces. Greedy takes "
               f"{1000 * r20['greedy_median']:.1f} ms on the same input. The exact time multiplies by about "
               f"{findings.scs_growth_per_read():.1f} with every extra read.", border=True)
best = gain["n50_gain"].idxmax()
m4.metric("Smarter typo filter", f"{gain.loc[best, 'n50_gain']:.0f}x",
          help=f"Rebuilt pieces get this many times longer (N50). de Bruijn on {GENOME_NAMES[best]} at 30x with 1% typos: N50 goes from {int(gain.loc[best, 'n50_2']):,} to "
               f"{int(gain.loc[best, 'n50_3']):,} letters when k-mers must be seen 3 times instead of 2.",
          border=True)

st.info("**How to use this app.** Go down the sidebar from top to bottom. Every page has a short summary, a "
        "hands-on part to play with, and a *What to notice* box. Words with a dotted underline show their "
        "meaning when you hover over them.", icon=":material/lightbulb:")

style.what_to_notice([
    "Every number on this page is read from our benchmark files, not typed in.",
    "Mapping has an easy exact version (KMP) and a robust version that tolerates typos (seed-and-extend).",
    "Assembly is NP-hard in general, so we compare a fast greedy guess with an exact solver on small inputs.",
])
style.under_the_hood(
    """
for each genome in [phiX174, SARS-CoV-2, lambda, E. coli]:      # downloaded from NCBI
    reads = simulate(genome, typos)                            # we keep each read's true start
    for each mapping method: place every read, count operations
    for each assembly method: rebuild the genome, measure N50 and genome fraction
compare everything against the known truth
""",
    "Each page lists the Big-O of its own algorithm.",
    "String matching, dynamic programming, hashing, greedy algorithms, graphs, NP-completeness.",
    "scripts/ (benchmarks), src/genomelens/ (algorithms), app/ (this dashboard)",
)
nav.prev_next(__file__)
