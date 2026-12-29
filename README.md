# GenomeLens

GenomeLens compares classic algorithms for two jobs in genome analysis, all written from scratch in Python for CS-251 Design and Analysis of Algorithms (SEECS NUST, Fall 2026):

- **Read mapping:** find where each short DNA read belongs in a known genome (naive search, KMP, Smith-Waterman, k-mer index, seed-and-extend).
- **Genome assembly:** rebuild a genome from reads alone (greedy overlap and de Bruijn graph with Hierholzer's algorithm).

We download real genomes from NCBI, simulate reads with known true positions, and measure each algorithm's accuracy, run time and operation count. A web dashboard explains every algorithm step by step and runs our Python live in the browser.

## What's new in version 2

Version 1 (phases 1 to 3) built the pipeline above. Version 2 (phase 4) adds four improvements. With the new options off, every version 1 number comes out exactly the same.

- **Exact shortest common superstring.** A Held-Karp dynamic program (`assembly/exact_scs.py`, O(2^R·R²)) finds the truly shortest superstring for small read sets, so we can measure how far greedy is from optimal. Greedy was optimal on all 290 phiX174 instances (R = 4 to 20), on 234 of 340 instances with planted repeats (worst 1.20 times the optimum), and 1.75 times worse on an adversarial family whose ratio tends to 2. The exact DP takes a median 70.6 s at R = 20.
- **Banded Smith-Waterman.** Only cells within w = 10 of the expected diagonal are filled: 2,108 cells per read instead of 12,008 (5.7 times fewer), 2.7 to 4.2 times faster, with identical accuracy.
- **Indels in the simulator.** Reads can now have insertions and deletions as well as substitutions. With 1% substitutions plus 1% indels, KMP maps 9 to 15% of reads; seed-and-extend still maps 100%.
- **Repeat-aware mapping.** Seed-and-extend aligns up to 10 tied candidates and reports each read as correct, ambiguous, wrong or unmapped. On E. coli all 22 old error-free misses are now ambiguous, and for all 36 ambiguous reads the number of tied places equals the number of exact copies in the genome.

## Quick start

Use Python 3.10 or newer. Run these commands from the repository root, where `pyproject.toml` lives.
The dashboard can use the two bundled genomes, benchmark CSVs and figures immediately after installation.
You can skip the download, simulation and benchmark scripts for a demo.
These commands open the earlier Streamlit dashboard. For the new web dashboard, see [Dashboard](#dashboard).

### Windows PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip install -e .
python -m streamlit run app/streamlit_app.py
```

### macOS and Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip install -e .
python -m streamlit run app/streamlit_app.py
```

## How the components fit together

```mermaid
flowchart LR
    F[FASTA files] --> S[Read simulation]
    S --> A[Mapping and assembly]
    A --> M[Evaluation metrics]
    M --> B[Benchmark CSVs]
    B --> P[Report figures]
    B --> D[Streamlit dashboard]
    P --> D
    A --> D
    T[Step-by-step tracers] --> D
```

The scripts save results for later use. The dashboard reads those files for charts and downloads.
Its interactive labs call the Python algorithms directly. The walkthroughs use tracers whose results
are checked against the algorithms in `tests/test_tracers.py`.

## Reproduce the full pipeline

The download step needs internet access and updates `data/MANIFEST.md` for newly fetched files.
Simulation writes to `data/reads/`. **Steps 3–6 overwrite tracked benchmark CSVs and figures.**
To run tests alone, see the [testing guide](tests/README.md).

| Step | Command | Output | Time |
|---|---|---|---|
| 1. Download genomes | `python scripts/download_genomes.py` | `data/raw/*.fasta`, `data/MANIFEST.md` | under a minute |
| 2. Simulate reads | `python scripts/simulate_reads.py` | `data/reads/*.csv` | under a minute |
| 3. Mapping benchmark | `python scripts/run_mapping_benchmarks.py` | `results/benchmarks/mapping.csv`, `ecoli_ambiguous_check.csv`, 5 figures | 6 to 8 minutes |
| 4. Worst-case benchmark | `python scripts/run_worst_case_benchmark.py` | `mapping_worst_case.csv`, 1 figure | a few seconds |
| 5. Assembly benchmark | `python scripts/run_assembly_benchmarks.py` | `assembly.csv`, 3 figures | under a minute |
| 6. Exact superstring benchmark | `python scripts/run_scs_benchmark.py` | `scs_exact.csv`, 2 figures | 40 to 50 minutes |
| 7. Tests | `python -m pytest -rs` | Test results and skip reasons | varies by machine |
| 8. Dashboard | `npm install`, then `npm run dev` (both in `web/`) | prints a local address to open | under a minute |

Notes:
- Step 1 skips genomes that are already downloaded; add `--force` to download again.
- Step 2 also writes reads with indels: `<genome>_cov10_sub0.01_indel<rate>.csv` for phiX174, SARS-CoV-2 and lambda.
- Steps 3 to 6 overwrite the committed results. Each takes `--plots-only` to redraw its figures from the existing CSV without rerunning.
- In step 6 no single instance took more than about 95 seconds on our laptop. Instance counts are fixed (40 per R up to R = 16; at R = 18 and 20, 7 and 3 for phiX174 and 30 for planted repeats), so a rerun gives the same rows on any machine. `--only-repeats` reruns just the planted-repeats part.
- Some tests require local data. The bundled FASTA files cover the dashboard demos. One simulation regression test also requires a generated reads CSV.

## Troubleshooting

- **PowerShell blocks activation** — Use `.\.venv\Scripts\python.exe` in place of `python` for the install, test and launch commands. This leaves the shell policy unchanged.
- **Python cannot import genomelens** — Run `python -m pip install -e .` from the repository root using the same interpreter that runs pytest.
- **Dashboard tests report missing widgets or a fragment error** — Streamlit 1.51.0 rejected the `key` argument to `st.fragment` during testing. The suite passed with 1.69.0 on Python 3.13. Check your environment with `python -m pip show streamlit`. To reproduce the tested version in your virtual environment, run `python -m pip install streamlit==1.69.0`.

## Dashboard

The dashboard is a React site in `web/`, written for someone who has never seen these algorithms. It needs Node.js 22 or newer to build, but no server: the project's own Python files run inside the browser (through Pyodide), so what you see is the real code, not a copy.

```
cd web
npm install
npm run dev
```

![Home page](docs/screenshots/web_home.png)

It is a short story in six chapters. Each step shows one idea: a few words on the left, something to try on the right.

| Chapter | The question it answers | What you can do |
|---|---|---|
| 1. The problem | What do you get from a sequencing machine? | Cut a genome into reads, shuffle them, add typos |
| 2. Find a perfect match | How do you find 100 letters without wasting work? | Step through naive search and KMP, then break one letter |
| 3. Find it despite typos | What if nothing matches exactly? | Watch seeds vote, fill the Smith-Waterman table, race all the methods |
| 4. Rebuild it by overlaps | How do you solve a jigsaw with no picture? | Solve one by hand, then watch greedy do it |
| 5. Rebuild it as a graph | Can the pieces join themselves up? | Build a de Bruijn graph and walk it, then try a real virus |
| 6. Why it is hard | Why not compute the perfect answer? | Race exact against greedy, and set a trap for greedy |

After the chapters, **Results** has the key findings, every benchmark as an interactive chart, and the CSV files.

![The Smith-Waterman table drawn as a landscape](docs/screenshots/web_ridge.png)

- **Colours always mean the same thing:** yellow is where to look now, green is a match or a correct read, red is a mismatch, blue is KMP, orange is greedy, purple is de Bruijn. Anything with a thick bottom edge can be pressed or is a quantity piling up.
- **See the Python**, under every step, shows the source that is running with its Big-O and course topic.
- **Keyboard:** left and right arrows change step, Space plays and pauses.
- **Presenter mode** (screen icon, top right) makes the text larger and goes full screen. `docs/demo_script.md` is a 7 to 8 minute walkthrough.

![Building a de Bruijn graph](docs/screenshots/web_graph.png)

To put it online, run `npm run build` in `web/` and upload `web/dist/` to any static host. It also works from a subfolder, as on GitHub Pages. `npm test` checks the numbers shown on the site and that each toy example behaves as its caption says.

The earlier Streamlit dashboard is still in `app/` and still works: `streamlit run app/streamlit_app.py` from the repo root.

## Layout

- `src/genomelens/`: the algorithms (one per file under `mapping/` and `assembly/`), the FASTA reader, read simulator, metrics and plots, and the step-by-step tracers used by the dashboard (`tracers/`)
- `scripts/`: command-line entry points (no algorithm code)
- `tests/`: pytest tests
- `web/`: the web dashboard (chapters in `web/src/chapters/`, shared parts in `web/src/ui/`, the Python worker in `web/src/py/`); it calls the algorithms through `src/genomelens/webapi.py`
- `app/`: the earlier Streamlit dashboard (`streamlit_app.py`, pages in `app/views/`, shared parts in `app/components/`)
- `data/` includes `raw/phix174.fasta` and `raw/sarscov2.fasta`. Git ignores the other downloaded genomes and generated reads. See [the manifest](data/MANIFEST.md) for sources.
- `results/`: benchmark CSVs and figures
- `docs/`: report notes, presentation outline, demo script and dashboard screenshots
