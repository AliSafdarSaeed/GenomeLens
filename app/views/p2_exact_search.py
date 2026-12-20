"""Finding a read, exact search: naive vs KMP, step by step."""

import streamlit as st

from components import charts, findings, nav, render_exact, style
from components.data import GENOME_NAMES, genome_available, load_genome
from components.glossary import term, words_on_this_page
from components.stepper import stepper
from genomelens.mapping.kmp import kmp_search
from genomelens.mapping.naive import naive_search
from genomelens.tracers.exact_search import kmp_trace, naive_trace

MAX_TEXT, MAX_PATTERN = 60, 10


def _phix_example() -> tuple[str, str]:
    if genome_available("phix174"):
        text = load_genome("phix174")[2000:2040]
    else:
        text = "GTCAAAAATTACGTGCGGAAGGAGTGATGTAATGTCTAAA"
    return text, text[25:31]


PRESETS = {
    "Random DNA (40 letters of phiX174)": _phix_example,
    "Worst case: A...A vs AAAAAC": lambda: ("A" * 40, "AAAAAC"),
    "Repeats: ACACAG in a repetitive text": lambda: ("ACACACAGTACACACACAGCACACAGACACACACACAGTA", "ACACAG"),
}


def _apply_preset() -> None:
    text, pattern = PRESETS[st.session_state["es_preset"]]()
    st.session_state["es_text"], st.session_state["es_pattern"] = text, pattern


def _clean(s: str, limit: int) -> str:
    return "".join(ch for ch in s.upper() if ch in "ACGT")[:limit]


@st.cache_data(show_spinner=False)
def traces(text: str, pattern: str):
    return naive_trace(text, pattern), kmp_trace(text, pattern)


style.page_header(
    "Finding a read: exact search",
    "Slide a short pattern along a text and look for a perfect match. Two ways to do it: naive and KMP.",
)
words_on_this_page(["exact match", "comparison", "prefix table", "Big-O"])
style.why_it_matters(
    "Mapping starts here: if a read has no typos, finding it is plain string matching. Naive search can waste "
    "a lot of work on repetitive DNA; KMP promises never to look at a text letter more than a couple of times."
)

if "es_text" not in st.session_state:
    st.session_state["es_preset"] = list(PRESETS)[0]
    _apply_preset()
c1, c2, c3 = st.columns([1.6, 2.4, 1])
c1.selectbox("Example", list(PRESETS), key="es_preset", on_change=_apply_preset)
text = _clean(c2.text_input(f"Text (up to {MAX_TEXT} letters of A, C, G, T)", key="es_text"), MAX_TEXT)
pattern = _clean(c3.text_input(f"Pattern (up to {MAX_PATTERN})", key="es_pattern"), MAX_PATTERN)
if not text or not pattern or len(pattern) > len(text):
    st.warning("Enter a text and a shorter pattern, using only A, C, G and T.")
    st.stop()

(naive_frames, _), (kmp_frames, _) = traces(text, pattern)
n, m = len(text), len(pattern)

st.markdown(f"#### {style.chip('Naive', style.METHOD_COLORS['naive'])} try every start, compare left to right",
            unsafe_allow_html=True)
st.caption("Green outline: letters that matched. Red outline: the mismatch. On a mismatch naive gives up and "
           "moves the pattern one step right, then starts comparing again from its first letter.")
stepper("naive", len(naive_frames), lambda s: render_exact.naive_frame(text, pattern, naive_frames[s]),
        signature=(text, pattern), label="Comparison")

st.markdown(f"#### {style.chip('KMP', style.METHOD_COLORS['kmp'])} build a table first, then never go back",
            unsafe_allow_html=True)
st.caption(f"First KMP builds the {term('prefix table')} from the pattern alone. Then it scans the text once: "
           "after a mismatch, the table says how many letters still match, so the pattern jumps ahead and the "
           "text pointer (blue outline) never moves back.", unsafe_allow_html=True)
stepper("kmp", len(kmp_frames), lambda s: render_exact.kmp_frame(text, pattern, kmp_frames[s]),
        signature=(text, pattern), label="Step")

naive_pos, naive_comps = naive_search(text, pattern)
kmp_pos, kmp_comps = kmp_search(text, pattern)
st.subheader("Totals for this example")
t1, t2, t3, t4 = st.columns(4)
t1.metric("Naive comparisons", f"{naive_comps:,}", border=True,
          help="Letter comparisons made by our naive_search on this text and pattern.")
t2.metric("KMP comparisons", f"{kmp_comps:,}", border=True,
          help="Letter comparisons made by our kmp_search, including building the prefix table.")
t3.metric("n · m (naive's worst case)", f"{n * m:,}", border=True,
          help=f"Text length n = {n} times pattern length m = {m}. Naive can need about this many.")
t4.metric("n + m (KMP's bound scale)", f"{n + m:,}", border=True,
          help="KMP needs at most about 2n + 2m comparisons, whatever the text looks like.")
st.caption(f"Both found the pattern at: {', '.join(map(str, naive_pos)) or 'nowhere'}."
           + (" (Same answer, as it must be.)" if naive_pos == kmp_pos else ""))

st.subheader("At scale")
left, right = st.columns(2, gap="large")
with left:
    charts.show(charts.worst_case_chart())
with right:
    charts.show(charts.real_genome_ops_chart())
worst = findings.worst_case_speedup()
extra = findings.naive_extra_on_real_dna()
lo, hi = min(extra.values()), max(extra.values())
style.what_to_notice([
    f"On the nasty all-A input, naive needs n·m comparisons: {worst['naive']:,} for a genome of "
    f"{worst['n']:,} letters and a read of {worst['m']}, while KMP needs {worst['kmp']:,}, about "
    f"{worst['ratio']:.0f} times fewer. KMP's line stays flat as the read gets longer; naive's moves up.",
    f"On real DNA, naive does only {100 * lo:.0f} to {100 * hi:.0f}% more work than KMP "
    f"({', '.join(GENOME_NAMES[g] for g in extra)}), because real letters usually mismatch at once.",
    "So KMP's real value is the guarantee: it is never slow, even on input made to hurt it. But neither method "
    "can find a read with a single typo. That is the next page.",
])
style.under_the_hood(
    """
NAIVE(text, pattern):                      KMP(text, pattern):
  for s in 0 .. n - m:                       pi = PREFIX-TABLE(pattern)
      j = 0                                  q = 0                      # letters matched
      while j < m and text[s+j] == pat[j]:   for i in 0 .. n - 1:
          j = j + 1                              while q > 0 and pat[q] != text[i]:
      if j == m: report s                            q = pi[q - 1]      # jump, i stays
                                                 if pat[q] == text[i]: q = q + 1
PREFIX-TABLE(pattern):                           if q == m:
  pi[0] = 0; k = 0                                   report i - m + 1
  for q in 1 .. m - 1:                               q = pi[q - 1]
      while k > 0 and pat[k] != pat[q]: k = pi[k - 1]
      if pat[k] == pat[q]: k = k + 1
      pi[q] = k
""",
    "Naive: O(n·m) time in the worst case, O(1) extra space. KMP: O(n + m) time, O(m) space for the table.",
    "String matching (naive and Knuth-Morris-Pratt), CLRS chapter 32.",
    "src/genomelens/mapping/naive.py, src/genomelens/mapping/kmp.py; animation from "
    "src/genomelens/tracers/exact_search.py",
)
nav.prev_next(__file__)
