"""Colours, CSS and the layout blocks every page shares."""

from __future__ import annotations

import hashlib

import streamlit as st

ACCENT = "#4338CA"

METHOD_COLORS = {
    "naive": "#7A7F87",
    "kmp": "#2F6FDB",
    "smith_waterman": "#2E9D5B",
    "seed_extend": "#2E9D5B",
    "seed_extend_banded": "#139A9A",
    "greedy": "#E8822A",
    "debruijn": "#8250C4",
    "exact": "#D33F3F",
}
METHOD_LABELS = {
    "naive": "Naive",
    "kmp": "KMP",
    "smith_waterman": "Smith-Waterman",
    "seed_extend": "Seed-and-extend (full)",
    "seed_extend_banded": "Seed-and-extend (banded)",
    "greedy": "Greedy",
    "debruijn": "de Bruijn",
    "exact": "Exact solver",
}

OUTCOME_COLORS = {"correct": "#2E9D5B", "ambiguous": "#E0A526", "wrong": "#D33F3F", "unmapped": "#9AA0A6"}

# background, text colour for each DNA letter
DNA_COLORS = {
    "A": ("#D3EFDA", "#175C2E"),
    "C": ("#D5E5FB", "#1C4A99"),
    "G": ("#FBEFC6", "#7A5A00"),
    "T": ("#F9D8DE", "#8E1F35"),
}
ERROR_RED = "#D33F3F"

_DNA_CSS = "".join(
    f".gl-dna .{b}{{background:{bg};color:{fg};}}" for b, (bg, fg) in DNA_COLORS.items()
)

_COV_CSS = "".join(
    f".gl-dna span.cov{i}{{background: rgba(67,56,202,{0.08 + 0.09 * i:.2f}); color: {'white' if i >= 6 else '#1F2937'};"
    f"}}"
    for i in range(1, 10)
)

CSS = f"""
[data-testid="stAppDeployButton"] {{display: none;}}
.block-container {{padding-top: 2.2rem; max-width: 1250px;}}
.gl-summary {{font-size: 1.15rem; color: #4B5563; margin-top: -0.6rem; margin-bottom: 0.8rem;}}
[class*="st-key-gl-why"] {{background: #EEF0FD; border-left: 4px solid {ACCENT};
    border-radius: 6px; padding: 0.7rem 1rem 0.2rem 1rem;}}
[class*="st-key-gl-notice"] {{background: #FFF8E6; border-left: 4px solid #E0A526;
    border-radius: 6px; padding: 0.7rem 1rem 0.2rem 1rem;}}
[class*="st-key-gl-card"] {{background: #F7F8FC; border: 1px solid #E3E6F0;
    border-radius: 10px; padding: 0.8rem 1rem;}}
.gl-dna {{font-family: ui-monospace, Consolas, "Courier New", monospace; font-size: 1rem;
    line-height: 1.9; white-space: nowrap; overflow-x: auto;}}
.gl-dna span.b {{display: inline-block; width: 1.25rem; text-align: center; border-radius: 3px;
    margin: 0 1px; font-weight: 600;}}
.gl-dna span.gap {{display: inline-block; width: 1.25rem; margin: 0 1px; text-align: center; color: #9AA0A6;}}
.gl-dna span.dim {{opacity: 0.35;}}
.gl-dna span.err {{background: #FDE2E2 !important; color: #9B1C1C !important;
    outline: 2px solid {ERROR_RED}; outline-offset: -2px;}}
.gl-dna span.ok {{outline: 2px solid #2E9D5B; outline-offset: -2px;}}
.gl-dna span.bad {{outline: 2px solid {ERROR_RED}; outline-offset: -2px;}}
.gl-dna span.focus {{outline: 3px solid {ACCENT}; outline-offset: -2px;}}
.gl-dna .lbl {{display: inline-block; width: 4.4rem; color: #6B7280; font-family: sans-serif;
    font-size: 0.8rem;}}
.gl-dna span.ins {{display: inline-block; width: 4px; height: 1.35em; background: {ERROR_RED};
    margin: 0 -3px 0 -1px; vertical-align: middle; border-radius: 2px; position: relative; z-index: 2;}}
.gl-dna span.tick {{position: relative;}}
.gl-dna span.tick::after {{content: attr(data-n); position: absolute; left: 0; bottom: -0.1em;
    font-size: 0.68rem; color: #6B7280; font-family: sans-serif;}}
.gl-dna.compact {{font-size: 0.62rem; line-height: 1.7;}}
.gl-dna.compact span.b, .gl-dna.compact span.gap {{width: 0.6rem; margin: 0; border-radius: 0;}}
.gl-dna.compact span.ins {{margin: 0 -2px 0 -2px; width: 4px;}}
.gl-dna span.cov0 {{color: #C0C4CC;}}
{_COV_CSS}
{_DNA_CSS}
table.gl-grid {{border-collapse: collapse; font-family: ui-monospace, Consolas, monospace;
    font-size: 0.85rem; margin: 0.3rem 0;}}
table.gl-grid td, table.gl-grid th {{border: 1px solid #E3E6F0; min-width: 1.9em; height: 1.7em;
    text-align: center; padding: 0 2px;}}
table.gl-grid th {{background: #F4F5FA; color: #374151; font-weight: 600;}}
table.gl-grid td.cur {{background: {ACCENT}; color: white; font-weight: 700;}}
table.gl-grid td.src {{background: #C7CCF7;}}
table.gl-grid td.path {{background: #2E9D5B; color: white; font-weight: 700;}}
table.gl-grid td.off {{background: #ECEDEF; color: #B8BCC4;}}
table.gl-grid td.empty {{color: transparent;}}
.gl-chip {{display: inline-block; padding: 0.1rem 0.55rem; border-radius: 999px; font-size: 0.85rem;
    color: white; margin-right: 0.3rem;}}
abbr.gl-term {{text-decoration: underline dotted #6B7280; cursor: help;}}
"""

PRESENTATION_CSS = """
.stMarkdown p, .stMarkdown li, .gl-summary {font-size: 1.3rem !important;}
h1 {font-size: 3rem !important;}
[data-testid="stMetricValue"] {font-size: 2.6rem !important;}
.gl-dna:not(.compact) {font-size: 1.2rem;}
table.gl-grid {font-size: 1.05rem;}
"""


def presentation_mode() -> bool:
    return bool(st.session_state.get("presentation", False))


def inject_css() -> None:
    extra = PRESENTATION_CSS if presentation_mode() else ""
    st.markdown(f"<style>{CSS}{extra}</style>", unsafe_allow_html=True)


def _key(prefix: str, text: str) -> str:
    return f"{prefix}-{hashlib.md5(text.encode()).hexdigest()[:10]}"


def page_header(title: str, summary: str) -> None:
    st.title(title)
    st.markdown(f'<p class="gl-summary">{summary}</p>', unsafe_allow_html=True)


def why_it_matters(text: str) -> None:
    with st.container(key=_key("gl-why", text)):
        st.markdown(f"**Why it matters.** {text}")


def what_to_notice(points: list[str]) -> None:
    with st.container(key=_key("gl-notice", "".join(points))):
        st.markdown("**What to notice**\n\n" + "\n".join(f"- {p}" for p in points))


def under_the_hood(pseudocode: str, big_o: str, topic: str, source: str) -> None:
    """Collapsed details for the curious; hidden in presentation mode."""
    if presentation_mode():
        return
    with st.expander("Under the hood", expanded=False):
        st.code(pseudocode.strip("\n"), language=None)
        st.markdown(f"**Time and space:** {big_o}  \n**Course topic:** {topic}  \n**Source:** `{source}`")


def chip(text: str, color: str) -> str:
    return f'<span class="gl-chip" style="background:{color}">{text}</span>'
