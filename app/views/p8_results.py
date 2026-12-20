"""All benchmark results, interactive, with key findings and downloads."""

import streamlit as st

from components import charts, findings, nav, style
from components.data import BENCH, FIGS, GENOME_LENGTHS, GENOME_NAMES
from components.glossary import words_on_this_page

style.page_header(
    "Results",
    "Everything our benchmarks measured, on all four genomes. Every number on this page is read from "
    "results/benchmarks/*.csv when the page loads.",
)
words_on_this_page(["correct", "ambiguous read", "operation", "band", "N50", "genome fraction", "min count",
                    "Shortest Common Superstring"])
style.why_it_matters(
    "The live pages run small examples. These are the full runs: thousands of reads, E. coli included, with "
    "the same seed every time, so anyone can rerun the scripts and get the same numbers."
)

# ---------- key findings ----------
st.subheader("Key findings")
wc = findings.worst_case_speedup()
se5 = findings.seed_extend_correct(0.05)
bvf = findings.banded_vs_full()
ind = findings.indel_results(0.01)
amb = findings.ecoli_ambiguity()
mc = findings.min_count_gain()
growth = findings.scs_growth_per_read("phix", 10, 20)
cards = [
    ("KMP vs naive, worst case", f"{wc['ratio']:.0f}x fewer",
     f"comparisons on a {wc['n']:,}-letter all-A genome ({wc['naive']:,} vs {wc['kmp']:,})."),
    ("Seed-and-extend at 5% typos", f"{100 * min(se5.values()):.1f}% or more",
     "of reads placed correctly on every genome, where exact search places almost none."),
    ("Banded table", f"{bvf['ops_ratio']:.1f}x fewer cells",
     f"per read, {bvf['speed_min']:.1f} to {bvf['speed_max']:.1f}x faster, "
     + ("same outcomes in all " if bvf["same_outcomes"] else "outcomes differ in some of ")
     + f"{bvf['n_conditions']} conditions."),
    ("Reads with indels", f"{100 * min(ind['seed_extend'].values()):.0f}% vs {100 * max(ind['kmp'].values()):.0f}%",
     "correct at 1% typos plus 1% indels: seed-and-extend (worst genome) vs KMP (best genome)."),
    ("Repeats in E. coli", f"{amb['n_ambiguous']} ambiguous",
     f"of {amb['sample']:,} error-free reads; for {amb['tied_equals_copies']} of {amb['n_reads']} the tied "
     "places are exactly the genome's copies."),
    ("Min count 3 at 30x", f"{mc['n50_gain'].min():.0f} to {mc['n50_gain'].max():.0f}x longer",
     "N50 for de Bruijn with 1% typos, compared with min count 2."),
    ("Exact superstring", f"{growth:.1f}x per read",
     "growth in the exact solver's time from R = 10 to 20 reads; greedy stays in milliseconds."),
]
for row in (cards[:4], cards[4:]):
    cols = st.columns(4)
    for col, (title, big, text) in zip(cols, row):
        with col.container(border=True, height="stretch"):
            st.caption(title)
            st.markdown(f"#### {big}")
            st.caption(text)

# ---------- charts ----------
st.subheader("Explore")
tab_map, tab_asm, tab_scs = st.tabs(["Mapping", "Assembly", "Exact superstring"])
with tab_map:
    g = st.segmented_control("Genome", list(GENOME_NAMES), format_func=GENOME_NAMES.get, default="sarscov2",
                             key="rs_genome")
    left, right = st.columns(2)
    with left:
        charts.show(charts.correct_vs_typos_chart(g or "sarscov2"), key="rs_typos")
    with right:
        charts.show(charts.ops_vs_genome_chart(), key="rs_ops")
    st.caption("Naive's lines sit under KMP's on the left: both find exactly the same perfect matches. No naive or "
               f"KMP point for E. coli: scanning {GENOME_LENGTHS['ecoli'] / 1e6:.1f} million letters per read was skipped "
               "by design.")
    err = st.segmented_control("Typo rate for the outcome split", [0.0, 0.01, 0.02, 0.05], default=0.05,
                               format_func=lambda e: f"{100 * e:g}%", key="rs_err")
    charts.show(charts.outcome_split_chart(err if err is not None else 0.05), key="rs_split")
    left, right = st.columns(2)
    with left:
        charts.show(charts.banded_chart(), key="rs_band")
    with right:
        charts.show(charts.indel_chart(), key="rs_indel")
    charts.show(charts.worst_case_chart(), key="rs_worst")
with tab_asm:
    c1, c2, c3 = st.columns(3)
    metric = c1.selectbox("Measure", ["n50", "n_contigs", "genome_fraction", "seconds"], key="rs_metric",
                          format_func={"n50": "N50", "n_contigs": "Contigs", "genome_fraction": "Genome fraction",
                                       "seconds": "Time"}.get)
    cov = c2.segmented_control("Coverage", [10, 30], default=30, format_func=lambda c: f"{c}x", key="rs_cov")
    a_err = c3.segmented_control("Typo rate", [0.0, 0.01], default=0.01, format_func=lambda e: f"{100 * e:g}%",
                                 key="rs_aerr")
    charts.show(charts.assembly_chart(metric, cov or 30, a_err if a_err is not None else 0.01,
                                      log=metric in ("n50", "n_contigs")), key="rs_asm")
    st.caption("Greedy was run on phiX174 (10x and 30x) and SARS-CoV-2 (10x) only, and min count 3 only at 30x "
               "with 1% typos, so some bars are missing on purpose.")
    charts.show(charts.effect_of_k_chart(), key="rs_k")
with tab_scs:
    charts.show(charts.scs_runtime_chart(), key="rs_scs_time")
    left, right = st.columns(2)
    with left:
        charts.show(charts.scs_ratio_chart(), key="rs_scs_ratio")
    with right:
        charts.show(charts.adversarial_chart(), key="rs_scs_trap")

# ---------- downloads ----------
st.subheader("Download the data")
csvs = sorted(BENCH.glob("*.csv"))
cols = st.columns(len(csvs))
for col, path in zip(cols, csvs):
    col.download_button(path.name, path.read_bytes(), file_name=path.name, mime="text/csv",
                        icon=":material/download:", key=f"dl_{path.stem}", width="stretch")
with st.expander("Report figures (PNG)", icon=":material/image:"):
    pngs = sorted(FIGS.glob("*.png"))
    cols = st.columns(3)
    for i, path in enumerate(pngs):
        with cols[i % 3]:
            st.image(str(path), caption=path.stem.replace("_", " "))
            st.download_button("Download", path.read_bytes(), file_name=path.name, mime="image/png",
                               key=f"dl_png_{path.stem}", icon=":material/download:")

style.what_to_notice([
    "Mapping: exact search is fine for perfect reads and useless for real ones; seed-and-extend costs about the "
    "same per read on a genome of 5 thousand or 5 million letters.",
    "Assembly: typos, not genome size, are what break assemblies here; a filter that fits the coverage fixes most "
    "of it.",
    "Hardness: the exact superstring is out of reach beyond a couple of dozen reads, which is why every practical "
    "assembler is a heuristic.",
])
style.under_the_hood(
    """
python scripts/run_mapping_benchmarks.py      -> results/benchmarks/mapping.csv, ecoli_ambiguous_check.csv
python scripts/run_worst_case_benchmark.py    -> results/benchmarks/mapping_worst_case.csv
python scripts/run_assembly_benchmarks.py     -> results/benchmarks/assembly.csv
python scripts/run_scs_benchmark.py           -> results/benchmarks/scs_exact.csv
(each script also redraws its PNG figures in results/figures/)
""",
    "See each algorithm's page for its Big-O.",
    "Asymptotic analysis checked against measured operation counts.",
    "scripts/*.py, src/genomelens/evaluation/, app/components/findings.py and charts.py",
)
nav.prev_next(__file__)
