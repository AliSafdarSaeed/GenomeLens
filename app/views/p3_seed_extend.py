"""Reads with typos: seeds, votes and Smith-Waterman, step by step."""

import streamlit as st

from components import charts, dna, findings, nav, render_align, style
from components.data import GENOME_NAMES, SEED_K, load_genome, load_index, require_genome
from components.glossary import term, words_on_this_page
from components.stepper import stepper
from genomelens.mapping.kmp import kmp_search
from genomelens.mapping.seed_extend import DEFAULT_BAND, PAD, seed_extend_map
from genomelens.mapping.smith_waterman import smith_waterman
from genomelens.simulate import simulate_reads
from genomelens.tracers.seeds import seed_trace
from genomelens.tracers.smith_waterman import sw_trace

GENOME = "phix174"
SHORT_A, SHORT_B, SHORT_W = 20, 25, 3
MODES = ["Short example (20 x 25), cell by cell", "Short example, row by row", "Whole read (100 x 120), row by row"]

style.page_header(
    "Reads with typos: seed-and-extend",
    "Exact search fails on a read with even one typo. Seed-and-extend finds it anyway: look up short exact "
    "pieces, vote on a place, then check that place with Smith-Waterman.",
)
words_on_this_page(["seed", "k-mer", "hash index", "vote", "Smith-Waterman", "dynamic programming", "traceback",
                    "gap", "band", "indel"])
_kmp1 = findings.exact_correct("kmp", 0.01)
style.why_it_matters(
    f"Real reads almost always have typos. With 1% typos, KMP placed only {100 * min(_kmp1.values()):.0f} to "
    f"{100 * max(_kmp1.values()):.0f}% of 100-letter reads in our benchmark: the perfect ones. A mapper that needs "
    "exact matches throws the rest away."
)
if not require_genome(GENOME):
    st.stop()
genome = load_genome(GENOME)
index = load_index(GENOME)


@st.cache_data(show_spinner=False)
def one_typo_reads() -> list[tuple[int, str, int]]:
    """(true start, read, typo position) for phiX174 reads with exactly one substitution."""
    out = []
    for r in simulate_reads(genome, 400, 100, 0.01, seed=42):
        if r.n_sub == 1:
            typo = next(i for i, ch in enumerate(r.sequence) if genome[r.true_start + i] != ch)
            out.append((r.true_start, r.sequence, typo))
    return out


@st.cache_data(show_spinner=False)
def trace_sw(a: str, b: str, band: tuple[int, int] | None):
    return sw_trace(a, b, band=band)


@st.cache_data(show_spinner=False)
def trace_seeds(read: str):
    return seed_trace(read, genome, index, SEED_K)


examples = one_typo_reads()
if st.session_state.get("se_read", 0) >= len(examples):
    st.session_state["se_read"] = 0
true_start, read, typo = examples[st.session_state.get("se_read", 0)]

# ---------- 1. exact search fails ----------
st.subheader("1. Exact search fails")
c1, c2 = st.columns([4, 1], vertical_alignment="bottom")
c1.markdown(f"This {term('read')} came from position **{true_start:,}** of phiX174. One letter (red) is a typo.",
            unsafe_allow_html=True)
if c2.button("Another read", icon=":material/refresh:", key="se_next"):
    st.session_state["se_read"] = (st.session_state.get("se_read", 0) + 1) % len(examples)
    st.rerun()
dna.show([dna.row_html(dna.seq_cells(genome[true_start:true_start + 100]), "genome"),
          dna.row_html(dna.seq_cells(read, {typo: "err"}), "read")], compact=True)
hits, comps = kmp_search(genome, read)
m1, m2 = st.columns(2)
m1.metric("Places KMP found", len(hits), help="Exact matches of the whole read in the genome.")
m2.metric("KMP comparisons spent", f"{comps:,}", help="Work done scanning all of phiX174 for nothing.")

# ---------- 2. seeds and votes ----------
st.subheader("2. Seeds and votes")
st.markdown(
    f"Cut the read into {term('seed', 'seeds')} of {SEED_K} letters and look each one up in a "
    f"{term('hash index')} of every {SEED_K}-letter piece of the genome. A lookup costs about the same however "
    f"big the genome is. Each hit casts a {term('vote')} for where the read starts.", unsafe_allow_html=True)
seed_frames, seed_final = trace_seeds(read)
stepper("seeds", len(seed_frames),
        lambda s: render_align.seed_frame(read, true_start, {typo}, seed_frames, s),
        signature=read, label="Seed")
n_hit = sum(1 for f in seed_frames if f["hits"])
st.caption(f"{n_hit} of {len(seed_frames)} seeds hit. Winner: start {seed_final['candidate']:,} with "
           f"{seed_final['best_votes']} votes (true start {true_start:,}).")

# ---------- 3. Smith-Waterman ----------
st.subheader("3. Check the place with Smith-Waterman")
st.markdown(
    f"Votes say *where*; {term('Smith-Waterman')} checks *how well* the read fits there, allowing typos and "
    f"{term('gap', 'gaps')}. It is {term('dynamic programming')}: every cell holds the best score of an alignment "
    "ending at that pair of letters, built from three neighbours already filled.", unsafe_allow_html=True)
c1, c2 = st.columns([3, 1.2], vertical_alignment="bottom")
mode = c1.radio("Table", MODES, key="se_mode", horizontal=True)
banded = c2.toggle("Banded", key="se_banded",
                   help="Fill only the cells near the expected diagonal. Grey cells are skipped.")

if mode == MODES[2]:
    w_start, w_end = seed_final["window"]
    a, b = read, genome[w_start:w_end]
    band = (seed_final["candidate"] - w_start, DEFAULT_BAND) if banded else None
else:
    seg = min(max(typo - 8, 0), len(read) - SHORT_A)
    a = read[seg:seg + SHORT_A]
    b_start = true_start + seg - 2
    b = genome[b_start:b_start + SHORT_B]
    band = (2, SHORT_W) if banded else None
sw_frames, sw_final = trace_sw(a, b, band)

if mode == MODES[0]:
    stepper("sw", len(sw_frames), lambda s: render_align.sw_frame(a, b, sw_frames, sw_final, s, band),
            signature=(a, b, band, mode), label="Step", default_speed="Fast")
elif mode == MODES[1]:
    steps = render_align.row_steps(sw_frames)
    stepper("sw", len(steps), lambda s: render_align.sw_frame(a, b, sw_frames, sw_final, steps[s], band),
            signature=(a, b, band, mode), label="Step")
else:
    steps = render_align.row_steps(sw_frames)

    def big(s: int) -> None:
        f = sw_frames[steps[s]]
        if f["phase"] == "fill":
            render_align.sw_heatmap(a, b, sw_final, f["i"], band=band)
            st.caption(f"Row {f['i']} of {len(a)} filled. Best score so far {f['best'][0]}.")
        else:
            render_align.sw_heatmap(a, b, sw_final, len(a), path=f["path"], band=band)
            st.caption(f"Traceback: {len(f['path'])} steps so far.")
            if steps[s] == len(sw_frames) - 1:
                dna.show(render_align.alignment_rows(sw_final["aligned_a"], sw_final["aligned_b"], "read",
                                                     "genome"), compact=True)
    stepper("sw_big", len(steps), big, signature=(a, b, band), label="Step")

_, full_final = trace_sw(a, b, None)
_, band_final = trace_sw(a, b, (2, SHORT_W) if mode != MODES[2] else
                         (seed_final["candidate"] - seed_final["window"][0], DEFAULT_BAND))
bvf = findings.banded_vs_full()
st.markdown("**Full vs banded.** The seeds already tell us roughly where the read lines up, so cells far from "
            "that diagonal can never be on the best path. The banded version skips them.")
b1, b2, b3 = st.columns(3)
b1.metric("Cells, full table (this example)", f"{full_final['cells']:,}", border=True)
b2.metric("Cells, banded (this example)", f"{band_final['cells']:,}", border=True,
          help="Same score and alignment here" if band_final["score"] == full_final["score"] else
          "Here the band was too narrow and the score dropped.")
b3.metric("Per read in our benchmark", f"{bvf['ops_full']:,.0f} to {bvf['ops_band']:,.0f}", border=True,
          help=f"Median operations per 100-letter read (lookups + cells), full vs band half-width "
               f"{DEFAULT_BAND}, over {bvf['n_conditions']} benchmark conditions in mapping.csv.")

# ---------- 4. indels ----------
st.subheader("4. A read with an extra letter")


@st.cache_data(show_spinner=False)
def insertion_example():
    for r in simulate_reads(genome, 300, 100, 0.0, seed=42, ins_rate=0.01, del_rate=0.0):
        if r.n_ins == 1 and r.n_sub == 0:
            res = seed_extend_map(r.sequence, genome, index, SEED_K)
            w0 = max(0, res.start - PAD)
            aln = smith_waterman(r.sequence, genome[w0:res.start + 100 + PAD])
            return r.true_start, r.sequence, res.start, aln.aligned_a, aln.aligned_b
    return None


ex = insertion_example()
if ex:
    ins_start, ins_read, mapped, al_a, al_b = ex
    st.markdown(f"This read has one {term('indel', 'inserted letter')}, so every letter after it is shifted by "
                "one. Exact search fails again, but the alignment simply puts a gap in the genome row and carries "
                "on.", unsafe_allow_html=True)
    dna.show(render_align.alignment_rows(al_a, al_b, "read", "genome"), compact=True)
    st.caption(f"KMP finds it {len(kmp_search(genome, ins_read)[0])} times. Seed-and-extend maps it to "
               f"{mapped:,}; it came from {ins_start:,}.")

# ---------- 5. sandbox ----------
st.subheader("5. Try your own")
c1, c2 = st.columns(2)
sa = "".join(ch for ch in c1.text_input("Sequence A (rows, up to 30 letters)", "ACGT", key="sb_a").upper()
             if ch.isalpha())[:30]
sb = "".join(ch for ch in c2.text_input("Sequence B (columns, up to 30 letters)", "AGT", key="sb_b").upper()
             if ch.isalpha())[:30]
if sa and sb:
    sb_frames, sb_final = trace_sw(sa, sb, None)
    aln = smith_waterman(sa, sb)
    m1, m2 = st.columns(2)
    m1.metric("Score", aln.score, help="Match +2, mismatch -1, gap -1; the best local alignment's total.")
    m2.metric("Cells filled", aln.cells)
    stepper("sandbox", len(sb_frames),
            lambda s: render_align.sw_frame(sa, sb, sb_frames, sb_final, s, label_a="A", label_b="B"),
            signature=(sa, sb), label="Step", default_speed="Fast")
    st.code(f"A: {aln.aligned_a}\nB: {aln.aligned_b}", language=None)
else:
    st.warning("Enter two sequences.")

ind = findings.indel_results(0.01)
kmp_ind = ind.get("kmp", {})
se_ind = ind.get("seed_extend", {})
style.what_to_notice([
    f"{n_hit} of {len(seed_frames)} seeds hit: one typo spoils only the seed it falls in, and the other seeds still "
    "agree on the true start.",
    f"The banded table fills about {bvf['ops_ratio']:.1f} times fewer cells per read ({bvf['ops_full']:,.0f} vs "
    f"{bvf['ops_band']:,.0f}) and ran {bvf['speed_min']:.1f} to {bvf['speed_max']:.1f} times faster in our "
    "benchmark, with " + ("exactly the same outcomes in every condition." if bvf["same_outcomes"] else
                          "slightly different outcomes."),
    "With 1% typos plus 1% indels, KMP placed only "
    + ", ".join(f"{100 * v:.1f}%" for v in kmp_ind.values())
    + f" of reads ({', '.join(GENOME_NAMES[g] for g in kmp_ind)}), while seed-and-extend placed "
    + ", ".join(f"{100 * v:.0f}%" for v in se_ind.values()) + ": gaps absorb the shifted letters.",
])
style.under_the_hood(
    f"""
SEED-AND-EXTEND(read, genome, index):                 SMITH-WATERMAN(a, b):
  votes = empty dict                                    H[i][0] = H[0][j] = 0
  for offset in 0, k, 2k, ... (k = {SEED_K}):                     for i in 1..len(a), j in 1..len(b):
      for hit in index[read[offset : offset + k]]:          s = +2 if a[i] == b[j] else -1
          votes[hit - offset] += 1                          H[i][j] = max(H[i-1][j-1] + s,
  best = most votes (ties: lowest start)                                  H[i-1][j] - 1,
  window = genome[best - {PAD} : best + len(read) + {PAD}]                   H[i][j-1] - 1, 0)
  align read to window with SMITH-WATERMAN              trace back from the highest cell to a 0
  start = window start + alignment offset
BANDED: only fill cells with |(j - i) - diag| <= w (w = {DEFAULT_BAND})
""",
    "Seeds: about m/k index lookups, each O(1) on average. Smith-Waterman: O(a·b) time and space; for a "
    "100-letter read and a 120-letter window that is 12,000 cells. Banded: O(m·w), about 2,100 cells.",
    "Hashing (the k-mer index) and dynamic programming (Smith-Waterman).",
    "src/genomelens/mapping/seed_extend.py, smith_waterman.py, kmer_index.py; animations from "
    "src/genomelens/tracers/seeds.py and smith_waterman.py",
)
nav.prev_next(__file__)
