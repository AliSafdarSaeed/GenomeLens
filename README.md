# GenomeLens

GenomeLens compares classic algorithms for two jobs in genome analysis, all written from scratch in Python for CS-251 Design and Analysis of Algorithms (SEECS NUST, Fall 2026):

- **Read mapping:** find where each short DNA read belongs in a known genome (naive search, KMP, Smith-Waterman, k-mer index, seed-and-extend).
- **Genome assembly:** rebuild a genome from reads alone (greedy overlap and de Bruijn graph with Hierholzer's algorithm).

We download real genomes from NCBI, simulate reads with known true positions, and measure each algorithm's accuracy, run time and operation count. A Streamlit app demonstrates everything live.

## Install

Needs Python 3.10 or newer and an internet connection for the download step.

```
python -m venv .venv
.venv\Scripts\activate        # Windows
source .venv/bin/activate     # macOS / Linux
pip install -r requirements.txt
pip install -e .
```

## Run, in this order

| Step | Command | Output | Time |
|---|---|---|---|
| 1. Download genomes | `python scripts/download_genomes.py` | `data/raw/*.fasta`, `data/MANIFEST.md` | under a minute |
| 2. Simulate reads | `python scripts/simulate_reads.py` | `data/reads/*.csv` | under a minute |
| 3. Mapping benchmark | `python scripts/run_mapping_benchmarks.py` | `results/benchmarks/mapping.csv`, 2 figures | about 5 minutes |
| 4. Worst-case benchmark | `python scripts/run_worst_case_benchmark.py` | `mapping_worst_case.csv`, 1 figure | a few seconds |
| 5. Assembly benchmark | `python scripts/run_assembly_benchmarks.py` | `assembly.csv`, 3 figures | under a minute |
| 6. Tests | `pytest` | 53 tests | about 15 seconds |
| 7. Demo app | `streamlit run app/streamlit_app.py` | opens in the browser | |

Notes:
- Step 1 skips genomes that are already downloaded; add `--force` to download again.
- Steps 3 to 5 overwrite the committed results. Each takes `--plots-only` to redraw its figures from the existing CSV without rerunning.
- Some tests and the app need the downloaded genomes; without them those tests are skipped.

## Demo app pages

- **How it works:** the problem in plain words and how each algorithm links to a course topic.
- **Mapping:** map up to 200 simulated reads live with naive, KMP or seed-and-extend.
- **Alignment:** the Smith-Waterman table for two sequences, with the traceback highlighted.
- **Assembly:** assemble phiX174 or SARS-CoV-2 live and see the compacted de Bruijn graph.
- **Benchmarks:** all figures, each with a one-line summary.

## Layout

- `src/genomelens/`: the algorithms (one per file under `mapping/` and `assembly/`), the FASTA reader, read simulator, metrics and plots
- `scripts/`: command-line entry points (no algorithm code)
- `tests/`: pytest tests
- `app/`: the Streamlit demo
- `data/`: downloaded genomes and simulated reads (not committed; `data/MANIFEST.md` lists the sources)
- `results/`: benchmark CSVs and figures
- `docs/`: report notes and presentation outline
