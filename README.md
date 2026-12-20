# GenomeLens

GenomeLens compares classic algorithms for two jobs in genome analysis, all written from scratch in Python for CS-251 Design and Analysis of Algorithms (SEECS NUST, Fall 2026):

- **Read mapping:** find where each short DNA read belongs in a known genome (naive search, KMP, Smith-Waterman, k-mer index, seed-and-extend).
- **Genome assembly:** rebuild a genome from reads alone (greedy overlap and de Bruijn graph).

We download real genomes from NCBI, simulate reads with known true positions, and measure each algorithm's accuracy, run time and operation count.

## Install

Needs Python 3.10 or newer.

```
python -m venv .venv
.venv\Scripts\activate        # Windows
source .venv/bin/activate     # macOS / Linux
pip install -r requirements.txt
pip install -e .
```

## Run

```
python scripts/download_genomes.py         # 4 genomes into data/raw/ (skips existing; --force to redo)
python scripts/simulate_reads.py           # simulated reads into data/reads/
python scripts/run_mapping_benchmarks.py   # results/benchmarks/mapping.csv and results/figures/
python scripts/run_worst_case_benchmark.py # naive vs KMP on their worst-case input
python scripts/run_assembly_benchmarks.py  # results/benchmarks/assembly.csv and figures
pytest                                     # run the tests
```

`run_mapping_benchmarks.py` takes about 5 minutes; the other two take under a minute. Each takes `--plots-only` to redraw its figures from the existing CSV.

## Layout

- `src/genomelens/`: the algorithms (one per file) and helpers
- `scripts/`: command-line entry points
- `tests/`: pytest tests
- `data/`: downloaded genomes and simulated reads (not committed; `data/MANIFEST.md` lists the sources)
- `results/`: benchmark CSVs and figures
