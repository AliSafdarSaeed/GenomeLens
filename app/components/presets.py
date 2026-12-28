"""Demo presets: one click sets a page's widgets to a prepared example and opens that page.

A sidebar button stores the preset name (in a callback); on the next run the app
switches to the preset's page and, before the page draws any widget, writes the
preset's values into session state.
"""

from __future__ import annotations

import streamlit as st

PENDING = "pending_preset"

# name: (page path, {widget key: value}, one-line description)
PRESETS: dict[str, tuple[str, dict, str]] = {
    "KMP worst case": (
        "views/p2_exact_search.py",
        {"es_preset": "Worst case: A...A vs AAAAAC", "es_text": "A" * 40, "es_pattern": "AAAAAC"},
        "A text of only A's and a pattern ending in C: naive redoes work, KMP never does.",
    ),
    "One typo breaks exact search": (
        "views/p3_seed_extend.py",
        {"se_read": 0, "se_mode": "Short example (20 x 25), cell by cell", "se_banded": False},
        "A phiX174 read with one typo: KMP finds nothing, the seeds still vote for the right place.",
    ),
    "The banded table": (
        "views/p3_seed_extend.py",
        {"se_read": 0, "se_mode": "Whole read (100 x 120), row by row", "se_banded": True},
        "The whole 100 x 120 table with only the band filled.",
    ),
    "Mapping lab at 5% typos": (
        "views/p4_mapping_lab.py",
        {"ml_genome": "phiX174 (5,386 letters)", "ml_n": 100, "ml_sub": 5.0, "ml_indel": 0.0, "ml_table": "Full"},
        "100 phiX174 reads with 5% typos: exact search collapses, seed-and-extend does not.",
    ),
    "30x, 1% typos: min count 2 then 3": (
        "views/p6_assembly_lab.py",
        {"al_genome": "phiX174 (5,386 letters)", "al_cov": 30, "al_sub": 1.0, "al_k": 31, "al_mc": 2},
        "Hundreds of contigs at min count 2. Switch to 3 to see them join up.",
    ),
    "The greedy trap": (
        "views/p7_np_hard.py",
        {"np_k": 10},
        "Three reads built so greedy's first, biggest merge is a mistake.",
    ),
}


def request(name: str) -> None:
    """Queue a preset by name so the destination page can apply it before drawing widgets."""
    st.session_state[PENDING] = name


def apply(current_path: str) -> None:
    """Call before the page runs. Switches page if needed, then sets the preset's widget values."""
    name = st.session_state.get(PENDING)
    if not name or name not in PRESETS:
        return
    path, values, _ = PRESETS[name]
    if current_path != path:
        st.switch_page(path)
    for key, value in values.items():
        st.session_state[key] = value
    del st.session_state[PENDING]
    st.toast(f"Demo preset: {name}", icon=":material/play_circle:")


def sidebar() -> None:
    """Register one button per preset, preserving the order in PRESETS."""
    with st.expander("Demo presets", icon=":material/slideshow:"):
        for i, (name, (_, _, desc)) in enumerate(PRESETS.items()):
            st.button(name, key=f"preset_{i}", on_click=request, args=(name,), help=desc, width="stretch")
