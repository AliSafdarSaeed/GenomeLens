# GenomeLens

GenomeLens compares classic algorithms for two jobs in genome analysis, all written from scratch in Python for CS-251 Design and Analysis of Algorithms (SEECS NUST, Fall 2026):

- **Read mapping:** find where each short DNA read belongs in a known genome (naive search, KMP, Smith-Waterman, k-mer index, seed-and-extend).
- **Genome assembly:** rebuild a genome from reads alone (greedy overlap and de Bruijn graph with Hierholzer's algorithm).

We download real genomes from NCBI, simulate reads with known true positions, and measure each algorithm's accuracy, run time and operation count. A Streamlit dashboard explains every algorithm step by step and runs it live.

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
| 7. Tests | `pytest` | 128 tests | about 1.5 minutes |
| 8. Dashboard | `streamlit run app/streamlit_app.py` (from the repo root) | opens in the browser | |

Notes:
- Step 1 skips genomes that are already downloaded; add `--force` to download again.
- Step 2 also writes reads with indels: `<genome>_cov10_sub0.01_indel<rate>.csv` for phiX174, SARS-CoV-2 and lambda.
- Steps 3 to 6 overwrite the committed results. Each takes `--plots-only` to redraw its figures from the existing CSV without rerunning.
- In step 6 no single instance took more than about 95 seconds on our laptop. Instance counts are fixed (40 per R up to R = 16; at R = 18 and 20, 7 and 3 for phiX174 and 30 for planted repeats), so a rerun gives the same rows on any machine. `--only-repeats` reruns just the planted-repeats part.
- Some tests and the app need the downloaded genomes; without them those tests are skipped.

## Dashboard

Version 2 comes with a dashboard written for someone who has never seen these algorithms. Run it from the repo root (so the theme in `.streamlit/config.toml` is used):

```
streamlit run app/streamlit_app.py
```

![Start page](docs/screenshots/start.png)

The sidebar follows a learning path. Every page has the same shape: a short summary, a "Why it matters" note, the interactive part, a "What to notice" box with 1 to 3 takeaways, and a collapsed "Under the hood" section with pseudocode, Big-O, the course topic and the source file.

| Section | Page | What you can do |
|---|---|---|
| Start | Start here | The whole project in four pictures and four numbers |
| | DNA and reads | Cut a piece of phiX174 into reads, add typos and indels, watch the coverage |
| Finding reads | Exact search: naive vs KMP | Step through both searches letter by letter, including KMP's prefix table |
| | Reads with typos: seed-and-extend | Seeds and votes, then the Smith-Waterman table filled cell by cell, full or banded |
| | Mapping lab | Map up to 200 reads with all three methods at once on phiX174 or SARS-CoV-2 |
| Rebuilding genomes | Rebuilding a genome | Greedy merging and the de Bruijn graph with Hierholzer's walk, on a toy genome |
| | Assembly lab | Greedy and de Bruijn side by side, with contig positions and the compacted graph |
| | Why assembly is hard | Exact superstring vs greedy live for up to 10 reads, and the trap where greedy fails |
| Results | Results | Key findings and every benchmark as an interactive chart, with CSV and PNG downloads |
| Reference | Glossary, About | Every term in plain words; algorithms, data and versions |

![Mapping lab](docs/screenshots/mapping_lab.png)

The animations come from small tracers in `src/genomelens/tracers/` that copy each algorithm's loop step by step. Tests check on hundreds of random inputs that every tracer ends with exactly the real function's answer. Every number in the app's text is computed from `results/benchmarks/*.csv` when the page loads.

For a live demo, turn on **Presentation mode** in the sidebar (bigger text, no "Under the hood" sections) and use the **Demo presets**, which open a page with prepared settings: the KMP worst case, a read with one typo, the banded table, the mapping lab at 5% typos, 30x with 1% typos (min count 2 then 3), and the greedy trap. `docs/demo_script.md` is a 7 to 8 minute walkthrough.

![Results](docs/screenshots/results.png)

## Layout

- `src/genomelens/`: the algorithms (one per file under `mapping/` and `assembly/`), the FASTA reader, read simulator, metrics and plots, and the step-by-step tracers used by the dashboard (`tracers/`)
- `scripts/`: command-line entry points (no algorithm code)
- `tests/`: pytest tests
- `app/`: the Streamlit dashboard (`streamlit_app.py`, pages in `app/views/`, shared parts in `app/components/`)
- `data/`: downloaded genomes and simulated reads (not committed; `data/MANIFEST.md` lists the sources)
- `results/`: benchmark CSVs and figures
- `docs/`: report notes, presentation outline, demo script and dashboard screenshots
