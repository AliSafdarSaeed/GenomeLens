"""Why assembly is hard: the exact Shortest Common Superstring solver vs greedy."""

import random
import time

import streamlit as st

from components import charts, dna, findings, nav, style
from components.data import GENOME_LENGTHS, genome_available, load_genome
from components.glossary import term, words_on_this_page
from components.style import METHOD_COLORS, OUTCOME_COLORS
from genomelens.assembly.exact_scs import exact_scs, remove_contained
from genomelens.assembly.greedy import greedy_scs
from genomelens.mapping.kmp import kmp_search
from genomelens.simulate import n_reads_for_coverage

R_MIN, R_MAX = 4, 10

style.page_header(
    "Why assembly is hard",
    "Assembly asks for the shortest string that contains every read: the Shortest Common Superstring. It is "
    "NP-hard, so the exact answer costs exponential time. Greedy is fast, and usually, but not always, right.",
)
words_on_this_page(["superstring", "Shortest Common Superstring", "NP-hard", "Held-Karp", "greedy", "heuristic",
                    "Big-O"])
style.why_it_matters(
    "This is the course's NP-completeness topic in a real setting: a problem we can state in one line, solve "
    "exactly for 20 reads, and never solve exactly for a real genome's millions."
)

# ---------- live race ----------
st.subheader("Race: exact vs greedy")
st.markdown(
    f"Take R reads from a window of phiX174 (the same recipe as our benchmark). The exact solver ("
    f"{term('Held-Karp')} dynamic programming) tries every order of reads, cleverly: it remembers the best way to "
    "use each subset of reads, so it needs 2^R x R states instead of R! orders. Greedy just merges the biggest "
    "overlap first.", unsafe_allow_html=True)
c1, c2 = st.columns([3, 1], vertical_alignment="bottom")
r = c1.slider("Number of reads R", R_MIN, R_MAX, 8, key="np_r",
              help=f"Kept at {R_MAX} or fewer so it runs live; the benchmark went to 20.")
if c2.button("New reads", icon=":material/refresh:", key="np_new"):
    st.session_state["np_seed"] = st.session_state.get("np_seed", 0) + 1
seed = st.session_state.get("np_seed", 0)


@st.cache_data(show_spinner=False)
def race(r: int, seed: int):
    rng = random.Random(1000 + seed)
    genome = load_genome("phix174") if genome_available("phix174") else "".join(
        random.Random(1).choice("ACGT") for _ in range(5386))
    read_len = rng.randint(40, 60)
    window = max(r * read_len // 4, read_len + 2 * r)
    w0 = rng.randrange(len(genome) - window)
    text = genome[w0: w0 + window]
    starts = rng.sample(range(window - read_len + 1), r)
    reads = [text[s: s + read_len] for s in starts]
    t0 = time.perf_counter()
    ex = exact_scs(reads)
    t1 = time.perf_counter()
    gr = greedy_scs(reads)
    t2 = time.perf_counter()
    return reads, ex.superstring, ex.states, t1 - t0, gr, t2 - t1, len(remove_contained(reads))


reads, best, states, t_exact, greedy, t_greedy, r_eff = race(r, seed)
ratio = len(greedy) / len(best)
m = st.columns(4)
m[0].metric("Shortest (exact)", f"{len(best)} letters", help="The true minimum length, found by Held-Karp.")
m[1].metric("Greedy", f"{len(greedy)} letters", delta=f"+{len(greedy) - len(best)}" if ratio > 1 else None,
            delta_color="inverse", help="Length of greedy's superstring.")
m[2].metric("Exact solver work", f"{states:,} states", help="(subset, last read) pairs the DP filled.")
m[3].metric("Time, exact vs greedy", f"{t_exact * 1000:.0f} vs {t_greedy * 1000:.1f} ms",
            help="Wall-clock time on this computer.")
if r_eff < r:
    st.caption(f"{r - r_eff} read(s) sat entirely inside another and were dropped first: they never change "
               "the answer.")


def placed_rows(sup: str, label: str) -> list[str]:
    rows = [dna.row_html(dna.seq_cells(sup), label)]
    placed = sorted((kmp_search(sup, rd)[0][0], i) for i, rd in enumerate(reads))
    for p, i in placed:
        rows.append(dna.row_html(dna.seq_cells(reads[i]), f"read {i}", offset=p))
    return rows


t1, t2 = st.tabs(["Exact superstring", "Greedy superstring"])
with t1:
    dna.show(placed_rows(best, "exact"), compact=True)
with t2:
    dna.show(placed_rows(greedy, "greedy"), compact=True)
    if ratio == 1:
        st.markdown(style.chip("Greedy found a shortest superstring here too", OUTCOME_COLORS["correct"]),
                    unsafe_allow_html=True)

# ---------- growth ----------
st.subheader("What happens as R grows")
rt = findings.scs_runtime()
phix = rt[rt.kind == "phix"].set_index("R")
growth = findings.scs_growth_per_read("phix", 10, 20)
r_top = int(phix.index.max())
t_top = float(phix.loc[r_top, "exact_median"])
left, right = st.columns([1.6, 1])
with left:
    charts.show(charts.scs_runtime_chart(), key="np_runtime")
with right:
    st.markdown(f"From R = 10 to R = {r_top} the exact solver's median time grew about **{growth:.1f} times per "
                f"extra read** (median {phix.loc[10, 'exact_median']:.3f} s at R = 10, {t_top:.1f} s at R = "
                f"{r_top}). Going on at that rate:")

    def human(sec: float) -> str:
        for unit, size in (("years", 31_557_600), ("days", 86_400), ("hours", 3_600), ("minutes", 60)):
            if sec >= size:
                n = round(sec / size)
                return f"about {n:,} {unit if n != 1 else unit[:-1]}"
        return f"about {sec:.0f} seconds"

    st.table({"Reads": [f"R = {x}" for x in (25, 30, 40, 50)],
              "Estimated exact time": [human(t_top * growth ** (x - r_top)) for x in (25, 30, 40, 50)]})
    st.caption(f"Estimates, not measurements: the benchmark stopped at R = {r_top}. Assembling phiX174 at 30x "
               f"means {n_reads_for_coverage(30, GENOME_LENGTHS['phix174']):,} reads.")

summary = findings.scs_ratio_summary().set_index("kind")
st.markdown(f"**Is greedy right?** On {int(summary.loc['phix', 'n'])} phiX174 instances it found a shortest "
            f"superstring {int(summary.loc['phix', 'optimal'])} times. With planted repeats it was optimal "
            f"{int(summary.loc['repeats', 'optimal'])} of {int(summary.loc['repeats', 'n'])} times, on average "
            f"{100 * (summary.loc['repeats', 'mean_ratio'] - 1):.1f}% too long and at worst "
            f"{100 * (summary.loc['repeats', 'worst'] - 1):.0f}% too long.")
charts.show(charts.scs_ratio_chart(), key="np_ratio")

# ---------- adversarial ----------
st.subheader("A trap for greedy")
st.markdown("Three reads built to fool greedy: `c(ab)^k`, `(ba)^k`, `(ab)^k c`. The biggest overlap is between the "
            "first and last read, so greedy grabs it, and that choice leaves the middle read with nothing to join.")
k = st.slider("k", 1, 10, 4, key="np_k")
trap = ["c" + "ab" * k, "ba" * k, "ab" * k + "c"]
t_best = exact_scs(trap).superstring
t_greedy = greedy_scs(trap)
a, b = st.columns([1.3, 1])
with a:
    st.code("reads:  " + "   ".join(trap) + f"\nexact:  {t_best}  ({len(t_best)} letters)\n"
            f"greedy: {t_greedy}  ({len(t_greedy)} letters)", language=None)
    st.markdown(style.chip(f"Greedy is {len(t_greedy) / len(t_best):.2f} times the shortest",
                           METHOD_COLORS["greedy"]), unsafe_allow_html=True)
with b:
    charts.show(charts.adversarial_chart(k), key="np_trap")

style.what_to_notice([
    f"Each extra read multiplied the exact solver's time by about {growth:.1f}: that is what exponential means in "
    "practice. Greedy's time hardly changes.",
    f"On real DNA windows greedy was optimal {int(summary.loc['phix', 'optimal'])} of "
    f"{int(summary.loc['phix', 'n'])} times, so in practice the cheap heuristic is very good.",
    "But it has no guarantee: on the trap its answer heads towards twice the shortest. That is why real "
    "assemblers use graphs and accept that the answer may be in pieces.",
])
style.under_the_hood(
    """
HELD-KARP SCS(reads):
  drop reads contained in another read
  ov[i][j] = longest suffix of read i that is a prefix of read j      (KMP prefix function)
  dp[{i}][i] = 0 for every read i
  for every subset S, every last read i in S with dp[S][i] set:
      for every read j not in S:
          dp[S + {j}][j] = max(dp[S + {j}][j], dp[S][i] + ov[i][j])
  best order = follow parent pointers back from the best dp[all][i]
  shortest length = total read length - best total overlap
""",
    "Exact: O(2^R · R²) time and O(2^R · R) memory (plus O(R² · L) for the overlap table). Greedy: about "
    "O(R² · L). Trying every order directly would be O(R! · R).",
    "NP-completeness (Shortest Common Superstring is NP-hard), dynamic programming over subsets "
    "(the same idea as Held-Karp for the travelling salesman), greedy algorithms.",
    "src/genomelens/assembly/exact_scs.py, greedy.py (greedy_scs); results/benchmarks/scs_exact.csv",
)
nav.prev_next(__file__)
