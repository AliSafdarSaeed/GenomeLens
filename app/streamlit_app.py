"""GenomeLens dashboard: entry point. Page config, theme, sidebar and navigation.

Run from the repo root (so .streamlit/config.toml is picked up):
    streamlit run app/streamlit_app.py
"""

import sys
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent
if str(APP_DIR) not in sys.path:  # AppTest does not add the script folder, streamlit run does
    sys.path.insert(0, str(APP_DIR))
SRC_DIR = APP_DIR.parent / "src"
if str(SRC_DIR) not in sys.path:  # Streamlit Cloud installs requirements.txt only, not our package
    sys.path.insert(0, str(SRC_DIR))

import streamlit as st  # noqa: E402

from components import nav, presets, style  # noqa: E402

st.set_page_config(page_title="GenomeLens", page_icon=":material/genetics:", layout="wide",
                   initial_sidebar_state="expanded")

pages: dict[str, list] = {}
for p in nav.PAGES:
    pages.setdefault(p.section, []).append(
        st.Page(p.path, title=p.title, icon=p.icon, url_path=p.url, default=p is nav.PAGES[0]))
current = st.navigation({s: pages[s] for s in nav.SECTIONS if s in pages})
current_path = next(p.path for p in nav.PAGES if p.url == current.url_path or (p is nav.PAGES[0] and not current.url_path))
presets.apply(current_path)

with st.sidebar:
    where = nav.progress(current.title)
    if where:
        st.progress(where[0] / where[1], text=f"Page {where[0]} of {where[1]}")
    st.toggle("Presentation mode", key="presentation",
              help="Hides the 'Under the hood' details and uses bigger text, for the live demo.")
    presets.sidebar()
    st.caption("CS-251 Design and Analysis of Algorithms, SEECS NUST, Fall 2026")

style.inject_css()
current.run()
