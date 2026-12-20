"""About: the course, the algorithms and their course topics, the data, versions, how to run, team."""

import pandas as pd
import streamlit as st

from components import nav, style
from components.data import MANIFEST

style.page_header("About GenomeLens",
                  "A semester project for CS-251 Design and Analysis of Algorithms, SEECS NUST, Fall 2026.")
style.why_it_matters("The project takes a real problem, solves it with algorithms from the course, and compares "
                     "them against baselines on real data, with complexity analysis and a live demo.")

st.subheader("Algorithms and course topics")
st.dataframe(pd.DataFrame(
    [
        ["Naive search", "Finding reads", "String matching", "O(n·m) worst case"],
        ["Knuth-Morris-Pratt (KMP)", "Finding reads", "String matching", "O(n + m)"],
        ["Smith-Waterman", "Finding reads (check)", "Dynamic programming", "O(a·b)"],
        ["Banded Smith-Waterman", "Finding reads (check)", "Dynamic programming", "O(m·w), band half-width w"],
        ["k-mer index", "Finding reads (seeds)", "Hashing", "O(n) to build"],
        ["Seed-and-extend", "Finding reads", "Hashing + dynamic programming", "about O(m) lookups + small DP"],
        ["Greedy overlap", "Rebuilding", "Greedy, NP-hard Shortest Common Superstring",
         "O(R²·L) all pairs; about O(R·L) with our prefix index"],
        ["de Bruijn graph + Hierholzer", "Rebuilding", "Graphs, Eulerian path", "O(R·L) build, O(V + E) walk"],
        ["Exact superstring (Held-Karp)", "Rebuilding (small inputs)", "Dynamic programming, NP-completeness",
         "O(2^R·R²)"],
    ],
    columns=["Algorithm", "Job", "Course topic", "Time"],
), hide_index=True, width="stretch")
st.caption("n = genome length, m = read length, R = number of reads, L = read length, "
           "V and E = graph nodes and edges.")

st.subheader("Data")
rows = []
if MANIFEST.exists():
    for line in MANIFEST.read_text().splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) == 5 and cells[1].startswith("NC_"):
            rows.append({"Genome": cells[0], "NCBI accession": cells[1], "Length (letters)": f"{int(cells[3]):,}",
                         "Downloaded": cells[4]})
if rows:
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
st.markdown("All four genomes are public reference genomes from NCBI. Reads are simulated by our own code, so "
            "the true position of every read is known and accuracy can be measured exactly.")

st.subheader("Versions")
st.markdown(
    "- **Version 1:** five mapping methods, two assemblers, benchmarks on four genomes and a first demo app.\n"
    "- **Version 2:** an exact superstring solver vs greedy, banded Smith-Waterman, reads with insertions and "
    "deletions, and repeat-aware mapping that reports ambiguous reads instead of guessing.\n"
    "- **This dashboard:** a beginner-first redesign with step-by-step animations (Phase 5)."
)

st.subheader("How to run")
st.code(
    "python -m venv .venv\n.venv\\Scripts\\activate\npip install -r requirements.txt\npip install -e .\n"
    "python scripts/download_genomes.py\npython scripts/simulate_reads.py\n"
    "streamlit run app/streamlit_app.py",
    language="bash",
)
st.caption("Run the last command from the repository folder, so the theme in .streamlit/config.toml is used.")

st.subheader("Team")
st.warning("TEAM MEMBERS: names to be added.", icon=":material/edit:")

nav.prev_next(__file__)
