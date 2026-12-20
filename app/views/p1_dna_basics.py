"""DNA and reads: cut reads out of a real genome live, with typos, and see coverage."""

import streamlit as st

from components import dna, nav, style
from components.data import load_genome, require_genome
from components.glossary import term, words_on_this_page
from genomelens.simulate import simulate_reads


style.page_header(
    "DNA and reads",
    "Cut short reads out of a real genome, add typos, and see why the two jobs are hard.",
)
words_on_this_page(["genome", "base pair", "read", "typo", "substitution", "indel", "coverage"])
style.why_it_matters(
    "Everything else in this app works on reads like these. Once you see how short and messy they are, it is "
    "clear why we need more than a plain text search."
)
if not require_genome("phix174"):
    st.stop()
STRIP_LEN = st.segmented_control("Letters of genome shown", [60, 90, 120], default=90, key="dna_strip",
                                 help="Fewer letters fit a narrow screen; more letters show more reads.") or 90
strip = load_genome("phix174")[:STRIP_LEN]

st.markdown(
    f"Below are the first letters of the {term('genome')} of phiX174, a small virus. Each letter is "
    f"one {term('base pair')}. The sequencing machine gives us {term('read', 'reads')}: short copies of random "
    f"places, with the odd {term('typo')}.",
    unsafe_allow_html=True,
)


@st.fragment
def reads_demo() -> None:
    c1, c2, c3, c4, c5 = st.columns([1, 1, 1, 1, 0.8], vertical_alignment="bottom")
    read_len = c1.slider("Read length", 10, 40, 20, key="dna_len")
    n_reads = c2.slider("Number of reads", 1, 20, 8, key="dna_n")
    sub_pct = c3.slider("Typo rate (%)", 0, 10, 2, key="dna_sub",
                        help="Chance that each letter is swapped for a different one (a substitution).")
    indel_pct = c4.slider("Indel rate (%)", 0, 5, 0, key="dna_indel",
                          help="Chance of an extra or a missing letter at each position, half each.")
    if c5.button("New reads", icon=":material/refresh:", key="dna_new"):
        st.session_state["dna_seed"] = st.session_state.get("dna_seed", 42) + 1
    seed = st.session_state.get("dna_seed", 42)

    reads = simulate_reads(strip, n_reads, read_len, sub_pct / 100, seed=seed,
                           ins_rate=indel_pct / 200, del_rate=indel_pct / 200)
    placed = sorted(((r, *dna.aligned_read_cells(r.sequence, strip, r.true_start, r.n_ins + r.n_del > 0)) for r in reads),
                    key=lambda t: t[0].true_start)
    spans = [(r.true_start, r.true_start + read_len) for r in reads]
    cov_cells, depth = dna.coverage_cells(STRIP_LEN, spans)

    rows = [dna.row_html(dna.ruler_cells(STRIP_LEN), "position"),
            dna.row_html(dna.seq_cells(strip), "genome")]
    for r, col0, cells in placed:
        rows.append(dna.row_html(cells, f"read {r.read_id}", offset=col0))
    rows.append(dna.row_html(cov_cells, "coverage"))
    dna.show(rows, compact=True)
    st.markdown(dna.LEGEND, unsafe_allow_html=True)

    coverage = n_reads * read_len / STRIP_LEN
    n_sub = sum(r.n_sub for r in reads)
    n_indel = sum(r.n_ins + r.n_del for r in reads)
    clean = sum(1 for r in reads if r.n_errors == 0)
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Coverage", f"{coverage:.1f}x",
              help="Total letters in all reads divided by the genome length. It is how many reads cover each "
                   "letter on average. The bottom row counts it letter by letter.")
    m2.metric("Typos (swapped letters)", n_sub, help="Substitutions: a letter read as a different letter.")
    m3.metric("Extra or missing letters", n_indel, help="Indels: insertions plus deletions.")
    m4.metric("Reads with no typo at all", f"{clean} of {n_reads}",
              help="Only these could be found by an exact text search.")

    uncovered = sum(1 for d in depth if d == 0)
    points = [
        f"Coverage is {coverage:.1f}x, but it is uneven: the bottom row goes from {min(depth)} to {max(depth)} "
        "reads per letter, because reads land at random places.",
        f"{n_reads - clean} of {n_reads} reads have at least one typo or indel. An exact search would find "
        "none of those.",
    ]
    if uncovered:
        points.append(f"{uncovered} letters are not covered by any read. Nobody could rebuild those from these "
                      "reads alone; more coverage fixes that.")
    style.what_to_notice(points)


reads_demo()

st.subheader("Find this read yourself")


@st.fragment
def guess_game() -> None:
    reads = simulate_reads(strip, 1, 15, 0.0, seed=st.session_state.get("dna_seed", 42) + 1000)
    r = reads[0]
    st.markdown("Where in the genome does this read start? Slide it along until the letters match.")
    dna.show([dna.row_html(dna.seq_cells(r.sequence), "the read")])
    guess = st.slider("Your guess: start position", 0, STRIP_LEN - len(r.sequence), 0, key="dna_guess")
    marks = {i: ("ok" if strip[guess + i] == ch else "bad") for i, ch in enumerate(r.sequence)}
    matches = sum(1 for v in marks.values() if v == "ok")
    dna.show([dna.row_html(dna.ruler_cells(STRIP_LEN), "position"),
              dna.row_html(dna.seq_cells(strip), "genome"),
              dna.row_html(dna.seq_cells(r.sequence, marks), "your guess", offset=guess)], compact=True)
    st.caption(f"{matches} of {len(r.sequence)} letters match here (green outline = match, red = mismatch).")
    if st.button("Reveal the answer", key="dna_reveal"):
        if guess == r.true_start:
            st.success(f"Spot on: the read starts at position {r.true_start}.")
        else:
            st.warning(f"The read starts at position {r.true_start}; you were {abs(guess - r.true_start)} "
                       "letters away.")
        st.markdown("You just did a naive search: try every start, compare letter by letter. The next pages "
                    "make that fast (KMP) and robust to typos (seed-and-extend).")


guess_game()

style.under_the_hood(
    """
simulate_reads(genome, n_reads, read_len, sub_rate, seed, ins_rate, del_rate):
    for each read:
        pos = random start in the genome
        until the read has read_len letters, one random choice per step:
            with probability del_rate: skip genome[pos]          (deletion)
            else with probability ins_rate: add a random letter  (insertion)
            else: copy genome[pos]; with probability sub_rate swap it
                  for a different letter                         (substitution)
        true_start = position of the first copied letter
        (kept with the read, so accuracy can be measured exactly)
""",
    "O(read_len) per read, O(n_reads · read_len) in total.",
    "Not an algorithm from the course; it creates test data with a known right answer.",
    "src/genomelens/simulate.py",
)
nav.prev_next(__file__)
