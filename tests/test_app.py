"""Every page of the Streamlit app runs without an exception (Streamlit's AppTest)."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
APP = str(ROOT / "app" / "streamlit_app.py")
HAVE_DATA = (ROOT / "data" / "raw" / "phix174.fasta").exists()
PAGES = ["How it works", "Mapping", "Alignment", "Assembly", "Benchmarks"]


def open_page(page: str) -> AppTest:
    at = AppTest.from_file(APP, default_timeout=120)
    at.run()
    at.sidebar.radio[0].set_value(page).run()
    return at


@pytest.mark.skipif(not HAVE_DATA, reason="run scripts/download_genomes.py first")
@pytest.mark.parametrize("page", PAGES)
def test_page_loads(page):
    at = open_page(page)
    assert not at.exception, at.exception
    assert at.title[0].value


@pytest.mark.skipif(not HAVE_DATA, reason="run scripts/download_genomes.py first")
def test_mapping_naive_and_greedy_assembly():
    at = open_page("Mapping")
    at.selectbox[1].set_value("Naive").run()
    assert not at.exception, at.exception
    at = open_page("Assembly")
    at.selectbox[1].set_value("Greedy").run()
    assert not at.exception, at.exception


def test_alignment_page_default_result():
    at = open_page("Alignment")
    assert not at.exception
    assert at.metric[0].value == "5"
    assert "A-GT" in at.code[0].value


@pytest.mark.skipif(not HAVE_DATA, reason="run scripts/download_genomes.py first")
def test_mapping_page_version2_options():
    at = open_page("Mapping")
    next(w for w in at.select_slider if w.label.startswith("Indel")).set_value(1.0)
    next(w for w in at.radio if w.label.startswith("Smith-Waterman")).set_value("Banded (w = 10)").run()
    assert not at.exception, at.exception
    labels = [m.label for m in at.metric]
    for outcome in ("Correct", "Ambiguous", "Wrong", "Unmapped"):
        assert outcome in labels
