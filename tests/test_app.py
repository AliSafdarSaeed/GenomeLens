"""Every dashboard page runs without an exception (Streamlit AppTest)."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from components import nav, presets

ROOT = Path(__file__).resolve().parents[1]
APP = str(ROOT / "app" / "streamlit_app.py")
HAVE_DATA = (ROOT / "data" / "raw" / "phix174.fasta").exists()
needs_data = pytest.mark.skipif(not HAVE_DATA, reason="run scripts/download_genomes.py first")


def open_page(path: str) -> AppTest:
    at = AppTest.from_file(APP, default_timeout=120)
    at.run()
    at.switch_page(path).run()
    return at


@needs_data
@pytest.mark.parametrize("path", [p.path for p in nav.PAGES])
def test_page_loads(path):
    at = open_page(path)
    assert not at.exception, at.exception
    assert at.title[0].value


@needs_data
def test_assembly_lab_options():
    at = open_page("views/p6_assembly_lab.py")
    assert not at.exception, at.exception
    at.select_slider(key="al_cov").set_value(10)
    at.select_slider(key="al_sub").set_value(0.0).run()
    assert not at.exception, at.exception
    contigs = [m.value for m in at.metric if m.label == "Contigs"]
    assert contigs[0] == "1"  # greedy rebuilds error-free phiX174 at 10x in one piece
    at.radio(key="al_mc").set_value(3)
    at.select_slider(key="al_k").set_value(21).run()
    assert not at.exception, at.exception


def test_assembly_story_presets():
    at = open_page("views/p5_assembly_story.py")
    assert not at.exception, at.exception
    for preset in ("A repeat (ACGAT twice)", "A tandem repeat (GCTA GCTA)", "A read with a typo"):
        at.selectbox(key="as_preset").set_value(preset).run()
        assert not at.exception, at.exception
    at.radio(key="as_mc").set_value(2).run()
    at.toggle(key="as_truth").set_value(True).run()
    for _ in range(2):
        at.button(key="dbg_walk__btn_step").click().run()
    assert at.session_state["dbg_walk__step"] == 2
    assert not at.exception, at.exception


@needs_data
def test_alignment_sandbox_default_result():
    at = open_page("views/p3_seed_extend.py")
    assert not at.exception, at.exception
    assert next(m for m in at.metric if m.label == "Score").value == "5"
    assert any("A-GT" in c.value for c in at.code)


@needs_data
def test_seed_extend_page_widgets():
    at = open_page("views/p3_seed_extend.py")
    at.button(key="se_next").click().run()
    for _ in range(2):
        at.button(key="seeds__btn_step").click().run()
    assert at.session_state["seeds__step"] == 2
    at.toggle(key="se_banded").set_value(True).run()
    assert not at.exception, at.exception
    for mode in ("Short example, row by row", "Whole read (100 x 120), row by row"):
        at.radio(key="se_mode").set_value(mode).run()
        assert not at.exception, at.exception
    at.text_input(key="sb_a").set_value("GATTACA").run()
    assert not at.exception, at.exception


@needs_data
def test_mapping_lab_options():
    at = open_page("views/p4_mapping_lab.py")
    assert not at.exception, at.exception
    at.slider(key="ml_n").set_value(30)
    at.select_slider(key="ml_indel").set_value(1.0)
    at.radio(key="ml_table").set_value("Banded (w = 10)").run()
    assert not at.exception, at.exception
    assert sum(m.label == "Correct" for m in at.metric) == 3
    at.selectbox(key="ml_genome").set_value("SARS-CoV-2 (29,903 letters)").run()
    assert not at.exception, at.exception


@needs_data
def test_mapping_lab_exact_methods_fail_on_typos():
    at = open_page("views/p4_mapping_lab.py")
    at.slider(key="ml_n").set_value(50)
    at.slider(key="ml_sub").set_value(5.0).run()
    correct = [float(m.value.rstrip("%")) for m in at.metric if m.label == "Correct"]
    naive, kmp, seed = correct
    assert naive == kmp < 10 < 90 < seed


def test_presentation_mode_toggles():
    at = AppTest.from_file(APP, default_timeout=120).run()
    at.toggle(key="presentation").set_value(True).run()
    assert not at.exception, at.exception
    at.toggle(key="presentation").set_value(False).run()
    assert not at.exception, at.exception


@needs_data
def test_dna_page_widgets():
    at = open_page("views/p1_dna_basics.py")
    at.slider(key="dna_len").set_value(30).run()
    at.slider(key="dna_indel").set_value(3).run()
    at.button(key="dna_new").click().run()
    at.slider(key="dna_guess").set_value(5).run()
    at.button(key="dna_reveal").click().run()
    assert not at.exception, at.exception


@needs_data
def test_start_page_buttons_switch_page():
    at = open_page("views/p0_start.py")
    at.button(key="go_mapping").click().run()
    assert not at.exception, at.exception


def test_glossary_search():
    at = open_page("views/p9_glossary.py")
    at.text_input(key="glossary_q").set_value("N50").run()
    assert not at.exception, at.exception
    assert any("N50" in m.value for m in at.markdown)


def test_exact_search_stepper_and_presets():
    at = open_page("views/p2_exact_search.py")
    assert not at.exception, at.exception
    for preset in ("Worst case: A...A vs AAAAAC", "Repeats: ACACAG in a repetitive text"):
        at.selectbox(key="es_preset").set_value(preset).run()
        assert not at.exception, at.exception
    for _ in range(3):
        at.button(key="kmp__btn_step").click().run()
    assert at.session_state["kmp__step"] == 3
    at.slider(key="naive__step").set_value(10).run()
    at.button(key="naive__btn_reset").click().run()
    assert at.session_state["naive__step"] == 0
    at.text_input(key="es_pattern").set_value("ACACAGT").run()
    assert not at.exception, at.exception


def test_np_hard_page_widgets():
    at = open_page("views/p7_np_hard.py")
    assert not at.exception, at.exception
    at.slider(key="np_r").set_value(10).run()
    at.button(key="np_new").click().run()
    at.slider(key="np_k").set_value(10).run()
    assert not at.exception, at.exception
    assert any("Greedy is 1.75 times the shortest" in m.value for m in at.markdown)  # (4k + 2) / (2k + 4) at k = 10


def test_results_page_filters():
    at = open_page("views/p8_results.py")
    assert not at.exception, at.exception
    at.selectbox(key="rs_metric").set_value("n_contigs").run()
    assert not at.exception, at.exception


@needs_data
@pytest.mark.parametrize("index", range(len(presets.PRESETS)))
def test_demo_presets(index):
    name, (path, values, _) = list(presets.PRESETS.items())[index]
    at = AppTest.from_file(APP, default_timeout=120).run()
    at.button(key=f"preset_{index}").click().run()
    assert not at.exception, at.exception
    assert presets.PENDING not in at.session_state
    for key, value in values.items():
        assert at.session_state[key] == value, key
    assert any(name in t.value for t in at.toast)
    if name == "Mapping lab at 5% typos":
        naive = float(next(m for m in at.metric if m.label == "Correct").value.rstrip("%"))
        assert naive < 5
