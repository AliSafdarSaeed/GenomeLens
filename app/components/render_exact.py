"""Drawing one frame of the naive and KMP tracers."""

from __future__ import annotations

import html

import streamlit as st

from components import dna


def _pi_table(pattern: str, pi: list[int], upto: int | None, current: int | None) -> str:
    head = "".join(f"<th>{html.escape(ch)}</th>" for ch in pattern)
    idx = "".join(f"<th>{i}</th>" for i in range(len(pattern)))
    cells = []
    for q, v in enumerate(pi):
        if upto is not None and q > upto:
            cells.append('<td class="empty">.</td>')
        else:
            cls = ' class="cur"' if q == current else ""
            cells.append(f"<td{cls}>{v}</td>")
    return (f'<table class="gl-grid"><tr><th>q</th>{idx}</tr><tr><th>letter</th>{head}</tr>'
            f'<tr><th>pi[q]</th>{"".join(cells)}</tr></table>')


def naive_frame(text: str, pattern: str, f: dict) -> None:
    shift, j = f["shift"], f["j"]
    text_cls = {shift + j: "focus"}
    for p in f["found"]:
        for t in range(p, p + len(pattern)):
            text_cls.setdefault(t, "ok")
    pat_cls = {}
    for t in range(len(pattern)):
        if t < j:
            pat_cls[t] = "ok"
        elif t == j:
            pat_cls[t] = "ok" if f["match"] else "bad"
        else:
            pat_cls[t] = "dim"
    dna.show([dna.row_html(dna.ruler_cells(len(text), 10)),
              dna.row_html(dna.seq_cells(text, text_cls)),
              dna.row_html(dna.seq_cells(pattern, pat_cls), offset=shift)], compact=False)
    verdict = "match" if f["match"] else "mismatch"
    st.markdown(f"Try start **{shift}**: compare text[{shift + j}] = **{text[shift + j]}** with "
                f"pattern[{j}] = **{pattern[j]}**: {verdict}."
                + (" Whole pattern matched!" if f["match"] and j == len(pattern) - 1 else "")
                + (" Give up on this start and slide one step right." if not f["match"] else ""))
    c1, c2 = st.columns(2)
    c1.metric("Comparisons so far", f"{f['comparisons']:,}")
    c2.metric("Matches found", ", ".join(map(str, f["found"])) or "none")


def kmp_frame(text: str, pattern: str, f: dict) -> None:
    m = len(pattern)
    if f["phase"] == "build":
        q, k = f["q"], f["k"]
        top = {q: "focus"}
        below = {t: ("ok" if t < k else ("ok" if f["match"] else "bad") if t == k else "dim") for t in range(m)}
        dna.show([dna.row_html(dna.seq_cells(pattern, top), "pattern"),
                  dna.row_html(dna.seq_cells(pattern, below), "its prefix", offset=q - k)])
        st.markdown(_pi_table(pattern, f["pi"], q, q), unsafe_allow_html=True)
        if f["action"] == "extend":
            note = (f"pattern[{k}] = pattern[{q}]: the prefix of length {k + 1} is also a suffix here, "
                    f"so pi[{q}] = {k + 1}.")
        elif f["action"] == "fallback":
            note = (f"pattern[{k}] differs from pattern[{q}]. Fall back to a shorter prefix: "
                    f"k = pi[{k - 1}] = {f['new_k']}, then compare again.")
        else:
            note = f"pattern[0] differs from pattern[{q}]: no prefix fits, so pi[{q}] = 0."
        st.markdown(f"**Step 1, build the prefix table.** {note}")
    else:
        i, q = f["i"], f["q"]
        shift = i - q if f["action"] != "found" else i - m + 1
        text_cls = {i: "focus"}
        for p in f["found"]:
            for t in range(p, p + m):
                text_cls.setdefault(t, "ok")
        pat_cls = {}
        for t in range(m):
            if f["action"] == "found" or t < q:
                pat_cls[t] = "ok"
            elif t == q:
                pat_cls[t] = "ok" if f["match"] else "bad"
            else:
                pat_cls[t] = "dim"
        dna.show([dna.row_html(dna.ruler_cells(len(text), 10)),
                  dna.row_html(dna.seq_cells(text, text_cls)),
                  dna.row_html(dna.seq_cells(pattern, pat_cls), offset=shift)])
        st.markdown(_pi_table(pattern, f["pi"], None, (q - 1) if f["action"] == "jump" else None),
                    unsafe_allow_html=True)
        a = f["action"]
        if a == "advance":
            note = f"text[{i}] = pattern[{q}] = **{text[i]}**: one more letter matched ({q + 1} so far)."
        elif a == "move_on":
            note = f"text[{i}] = **{text[i]}** differs from pattern[0]: move on to the next text letter."
        elif a == "jump":
            note = (f"Mismatch after {q} matched letters. The table says pi[{q - 1}] = {f['new_q']}, so the first "
                    f"{f['new_q']} letters still match. **Jump**: slide the pattern to start {i - f['new_q']} "
                    "and compare again, without moving back in the text.")
        else:
            note = f"**Match at {i - m + 1}!** Keep going with q = pi[{m - 1}] = {f['new_q']}."
        st.markdown(f"**Step 2, scan the text.** {note}")
    c1, c2 = st.columns(2)
    c1.metric("Comparisons so far", f"{f['comparisons']:,}",
              help="Includes the comparisons used to build the prefix table.")
    c2.metric("Matches found", ", ".join(map(str, f.get("found", []))) or "none")
