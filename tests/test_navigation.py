from pathlib import Path

from components import nav, presets

APP = Path(__file__).resolve().parents[1] / "app"


def test_registered_pages():
    assert nav.PAGES
    for page in nav.PAGES:
        assert (APP / page.path).is_file(), page.path
        assert page.section in nav.SECTIONS
    assert len({page.title for page in nav.PAGES}) == len(nav.PAGES)
    assert len({page.url for page in nav.PAGES}) == len(nav.PAGES)


def test_demo_presets_target_registered_pages():
    paths = {page.path for page in nav.PAGES}
    for name, (target, _, _) in presets.PRESETS.items():
        assert target in paths, name


def test_progress_counts_only_learning_pages():
    total = sum(page.on_path for page in nav.PAGES)
    position = 0
    for page in nav.PAGES:
        if page.on_path:
            position += 1
            assert nav.progress(page.title) == (position, total)
        else:
            assert nav.progress(page.title) is None
