"""Glossary: every term used anywhere in the app, in plain words."""

import streamlit as st

from components import nav, style
from components.glossary import TERMS

style.page_header("Glossary", "Every technical word in this app, in one or two plain sentences.")
style.why_it_matters("If a word on another page is unclear, it is defined here. Hovering over a dotted word "
                     "anywhere in the app shows the same definition.")

query = st.text_input("Search", placeholder="for example: N50, k-mer, coverage", key="glossary_q").strip().lower()
shown = [(t, d) for t, d in sorted(TERMS.items(), key=lambda kv: kv[0].lower())
         if not query or query in t.lower() or query in d.lower()]
if not shown:
    st.info("No term matches that search.")
left, right = st.columns(2, gap="large")
for i, (t, d) in enumerate(shown):
    (left if i < (len(shown) + 1) // 2 else right).markdown(f"**{t}**  \n{d}")

nav.prev_next(__file__)
