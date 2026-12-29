"""The page list: one place for titles, sidebar groups, order and URLs."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import streamlit as st


@dataclass(frozen=True)
class PageSpec:
    path: str  # relative to app/streamlit_app.py
    title: str
    section: str
    url: str
    icon: str
    on_path: bool = True  # counts toward the "page x of y" progress hint


PAGES = [
    PageSpec("views/p0_start.py", "Start here", "Start", "start", ":material/home:"),
    PageSpec("views/p1_dna_basics.py", "DNA and reads", "Start", "dna-and-reads", ":material/genetics:"),
    PageSpec("views/p2_exact_search.py", "Exact search: naive vs KMP", "Finding reads", "exact-search",
             ":material/manage_search:"),
    PageSpec("views/p3_seed_extend.py", "Reads with typos: seed-and-extend", "Finding reads", "seed-and-extend",
             ":material/grid_on:"),
    PageSpec("views/p4_mapping_lab.py", "Mapping lab", "Finding reads", "mapping-lab", ":material/science:"),
    PageSpec("views/p5_assembly_story.py", "Rebuilding a genome", "Rebuilding genomes", "rebuilding",
             ":material/extension:"),
    PageSpec("views/p6_assembly_lab.py", "Assembly lab", "Rebuilding genomes", "assembly-lab", ":material/biotech:"),
    PageSpec("views/p7_np_hard.py", "Why assembly is hard", "Rebuilding genomes", "np-hard",
             ":material/timer:"),
    PageSpec("views/p8_results.py", "Results", "Results", "results", ":material/bar_chart:"),
    PageSpec("views/p9_glossary.py", "Glossary", "Reference", "glossary", ":material/menu_book:", on_path=False),
    PageSpec("views/p10_about.py", "About", "Reference", "about", ":material/info:", on_path=False),
]

SECTIONS = ["Start", "Finding reads", "Rebuilding genomes", "Results", "Reference"]
LEARNING_PATH = [p for p in PAGES if p.on_path]


def spec(path: str) -> PageSpec:
    """Look up a registered view by its path relative to the app directory."""
    return next(p for p in PAGES if p.path == path)


def first_of(section: str) -> PageSpec:
    """Return the first registered page in a sidebar section, in navigation order."""
    return next(p for p in PAGES if p.section == section)


def progress(title: str) -> tuple[int, int] | None:
    """(position, total) of the page on the learning path, or None for reference pages."""
    for i, p in enumerate(LEARNING_PATH, start=1):
        if p.title == title:
            return i, len(LEARNING_PATH)
    return None


def prev_next(path: str) -> None:
    """Previous and Next links at the bottom of a page. path may be the page's __file__."""
    name = Path(path).name
    i = next(i for i, p in enumerate(PAGES) if Path(p.path).name == name)
    st.divider()
    left, _, right = st.columns([2, 3, 2])
    if i > 0:
        prev = PAGES[i - 1]
        left.page_link(prev.path, label=f"Previous: {prev.title}", icon=":material/arrow_back:")
    if i < len(PAGES) - 1:
        nxt = PAGES[i + 1]
        right.page_link(nxt.path, label=f"Next: {nxt.title}", icon=":material/arrow_forward:")
