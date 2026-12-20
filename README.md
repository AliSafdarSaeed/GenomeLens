# GenomeLens

GenomeLens compares classic algorithms for two jobs in genome analysis, all written from scratch in Python for CS-251 Design and Analysis of Algorithms (SEECS NUST, Fall 2026):

- **Read mapping:** find where each short DNA read belongs in a known genome (naive search, KMP, Smith-Waterman, k-mer index, seed-and-extend).
- **Genome assembly:** rebuild a genome from reads alone (greedy overlap and de Bruijn graph with Hierholzer's algorithm).

We download real genomes from NCBI, simulate reads with known true positions, and measure each algorithm's accuracy, run time and operation count. A Streamlit app demonstrates everything live.

## What's new in version 2

Version 1 (phases 1 to 3) built the pipeline above. Version 2 (phase 4) adds four improvements. With the new options off, every version 1 number comes out exactly the same.

- **Exact shortest common superstring.** A Held-Karp dynamic program (`assembly/exact_scs.py`, O(2^R·R²)) finds the truly shortest superstring for small read sets, so we can measure how far greedy is from optimal. Greedy was optimal on all 290 phiX174 instances (R = 4 to 20), on 234 of 340 instances with planted repeats (worst 1.20 times the optimum), and 1.75 times worse on an adversarial family whose ratio tends to 2. The exact DP takes a median 70.6 s at R = 20.
- **Banded Smith-Waterman.** Only cells within w = 10 of the expected diagonal are filled: 2,108 cells per read instead of 12,008 (5.7 times fewer), 2.7 to 4.2 times faster, with identical accuracy.
- **Indels in the simulator.** Reads can now have insertions and deletions as well as substitutions. With 1% substitutions plus 1% indels, KMP maps 9 to 15% of reads; seed-and-extend still maps 100%.
- **Repeat-aware mapping.** Seed-and-extend aligns up to 10 tied candidates and reports each read as correct, ambiguous, wrong or unmapped. On E. coli all 22 old error-free misses are now ambiguous, and for all 36 ambiguous reads the number of tied places equals the number of exact copies in the genome.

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
| 3. Mapping benchmark | `python scripts/run_mapping_benchmarks.py` | `results/benchmarks/mapping.csv`, `ecoli_ambiguous_check.csv`, 5 figures | 6 to 8 minutes |
| 4. Worst-case benchmark | `python scripts/run_worst_case_benchmark.py` | `mapping_worst_case.csv`, 1 figure | a few seconds |
| 5. Assembly benchmark | `python scripts/run_assembly_benchmarks.py` | `assembly.csv`, 3 figures | under a minute |
| 6. Exact superstring benchmark | `python scripts/run_scs_benchmark.py` | `scs_exact.csv`, 2 figures | 40 to 50 minutes |
| 7. Tests | `pytest` | 73 tests | about 20 seconds |
| 8. Demo app | `streamlit run app/streamlit_app.py` | opens in the browser | |

Notes:
- Step 1 skips genomes that are already downloaded; add `--force` to download again.
- Step 2 also writes reads with indels: `<genome>_cov10_sub0.01_indel<rate>.csv` for phiX174, SARS-CoV-2 and lambda.
- Steps 3 to 6 overwrite the committed results. Each takes `--plots-only` to redraw its figures from the existing CSV without rerunning.
- In step 6 no single instance took more than about 95 seconds on our laptop. Instance counts are fixed (40 per R up to R = 16; at R = 18 and 20, 7 and 3 for phiX174 and 30 for planted repeats), so a rerun gives the same rows on any machine. `--only-repeats` reruns just the planted-repeats part.
- Some tests and the app need the downloaded genomes; without them those tests are skipped.

## Demo app pages

- **How it works:** the problem in plain words and how each algorithm links to a course topic.
- **Mapping:** map up to 200 simulated reads live with naive, KMP or seed-and-extend, with optional indels and a full or banded alignment table, and see the correct / ambiguous / wrong / unmapped split.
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
