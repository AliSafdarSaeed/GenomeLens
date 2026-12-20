"""Every technical word used in the app, in plain language.

Pages call term("N50") to show the word with a hover definition, and
words_on_this_page([...]) to list the words a page uses with a link to the glossary.
"""

from __future__ import annotations

import html

import streamlit as st

TERMS: dict[str, str] = {
    "DNA": "The molecule that stores an organism's instructions. We treat it as a long string over four "
           "letters: A, C, G and T.",
    "genome": "The full DNA of an organism, written as one long string of A, C, G and T. A small virus has a few "
              "thousand letters; a human has about 3 billion.",
    "base pair": "One letter of a genome. Genome lengths are counted in base pairs (bp), so 5,386 bp means "
                 "5,386 letters.",
    "read": "A short piece of the genome that a sequencing machine reads in one go. Ours are 100 letters long.",
    "typo": "A letter in a read that differs from the genome. The machine misread it. We also call it an error.",
    "substitution": "A typo where one letter is swapped for another, for example A read as G. The read keeps "
                    "its length.",
    "indel": "An insertion (an extra letter in the read) or a deletion (a letter missing from the read). Indels "
             "shift every letter after them, which breaks exact search.",
    "coverage": "How many reads cover each letter of the genome, on average. 30x means each letter appears in "
                "about 30 reads.",
    "reference": "A finished genome that we already trust. Mapping compares reads against it.",
    "mapping": "Finding where each read belongs in a known reference genome.",
    "assembly": "Rebuilding a genome from reads alone, with no reference, by gluing overlapping reads together.",
    "exact match": "A place where the pattern appears letter for letter, with no typos at all.",
    "comparison": "One check of two letters against each other. We count comparisons to measure work in a way "
                  "that does not depend on how fast the computer is.",
    "operation": "One unit of work: a letter comparison, a table cell filled or an index lookup, depending on "
                 "the method.",
    "prefix table": "KMP's helper table. For each position of the pattern it stores how much of the pattern can "
                    "be kept after a mismatch, so the search never goes backwards in the text. Also called the "
                    "failure function.",
    "k-mer": "Any piece of exactly k letters. ACGTA is a 5-mer. A genome of length n has n - k + 1 k-mers.",
    "hash index": "A lookup table (a Python dict) from every k-mer in the genome to the positions where it "
                  "occurs. Looking up a k-mer takes about the same time however big the genome is.",
    "seed": "A short exact piece of a read (here 12 letters) that is looked up in the index to guess where the "
            "read might belong.",
    "vote": "Each seed hit suggests a start position for the read. The position with the most votes wins.",
    "alignment": "Lining up two strings letter by letter, allowing mismatches and gaps, to show how similar "
                 "they are.",
    "local alignment": "The best-scoring alignment of any part of one string with any part of the other. "
                       "Smith-Waterman finds it.",
    "Smith-Waterman": "A dynamic programming algorithm for local alignment. It fills a table where each cell is "
                      "the best score of an alignment ending there: match +2, mismatch -1, gap -1, never below 0.",
    "dynamic programming": "Solving a problem by filling a table of smaller subproblems, each built from ones "
                           "already solved, so nothing is computed twice.",
    "traceback": "Following the Smith-Waterman table backwards from the best cell to read off the alignment.",
    "gap": "A dash in an alignment: one string has a letter where the other has none. Gaps absorb indels.",
    "band": "A narrow strip of the alignment table around the expected diagonal. The banded version fills only "
            "the strip, which is much faster when we already know roughly where the read lines up.",
    "repeat": "A piece of genome that occurs more than once. A read from a repeat fits equally well in every "
              "copy.",
    "correct": "The read was placed at exactly one best place, and it is the true one (within 5 letters).",
    "ambiguous read": "A read that fits equally well in two or more places, one of them the true one. Usually "
                      "the read comes from a repeat, so no method could tell the copies apart.",
    "wrong": "The read was placed somewhere other than where it came from.",
    "unmapped": "No place was found for the read at all. Exact search leaves every read with a typo unmapped.",
    "overlap": "When the end of one read is the same as the start of another, they probably came from "
               "neighbouring parts of the genome.",
    "contig": "A continuous piece of rebuilt genome. A perfect assembly is one contig; typos and repeats break "
              "it into many.",
    "N50": "Sort the contigs from longest to shortest and add up their lengths. N50 is the length of the contig "
           "where the sum passes half the total. Higher is better: half the rebuilt genome is in pieces at "
           "least this long.",
    "genome fraction": "The share of the real genome covered by the rebuilt contigs. 99% means almost every "
                       "letter is in some piece, even if the pieces are short.",
    "de Bruijn graph": "A graph made from the reads' k-mers: each k-mer is an edge from its first k-1 letters "
                       "to its last k-1 letters. Walking the graph spells the genome.",
    "min count": "The de Bruijn filter: k-mers seen in fewer reads than this are thrown away as probable "
                 "typos. Our default is 2.",
    "Eulerian path": "A walk through a graph that uses every edge exactly once. Finding one is easy (linear "
                     "time), unlike visiting every node once.",
    "Hierholzer's algorithm": "A linear-time way to find an Eulerian path: walk until stuck, then back up and "
                              "splice in the loops you skipped.",
    "superstring": "A string that contains every read. The shortest one is the most compact explanation of the "
                   "reads.",
    "Shortest Common Superstring": "The problem of finding the shortest string that contains every read. It is "
                                   "NP-hard.",
    "NP-hard": "A problem for which no fast (polynomial-time) exact algorithm is known, and finding one would "
               "solve thousands of other hard problems too. Exact solutions take exponential time.",
    "greedy": "An algorithm that always takes the choice that looks best right now and never undoes it.",
    "heuristic": "A method that is fast and usually good, but not guaranteed to give the best answer.",
    "Held-Karp": "A dynamic programming method over subsets of reads. It finds the exact shortest superstring "
                 "in O(2^R · R²) time, which is fine for 10 reads and hopeless for 100.",
    "Big-O": "How the running time grows with the input size, ignoring constant factors. O(n + m) grows in "
             "step with the input; O(2^R) doubles with every extra item.",
}


def _lookup(word: str) -> str | None:
    if word in TERMS:
        return TERMS[word]
    lower = {k.lower(): v for k, v in TERMS.items()}
    return lower.get(word.lower())


def term(word: str, label: str | None = None) -> str:
    """HTML for a word with its definition on hover (dotted underline)."""
    definition = _lookup(word)
    text = html.escape(label or word)
    if definition is None:
        return text
    return f'<abbr class="gl-term" title="{html.escape(definition)}">{text}</abbr>'


def words_on_this_page(words: list[str]) -> None:
    """A small popover with the definitions of the words a page uses, plus a glossary link."""
    with st.popover("Words on this page", icon=":material/menu_book:"):
        for w in words:
            d = _lookup(w)
            if d:
                st.markdown(f"**{w}**: {d}")
        st.page_link("views/p9_glossary.py", label="Open the full glossary", icon=":material/menu_book:")
