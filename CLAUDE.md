# CLAUDE.md: GenomeLens

This file is the single source of truth for this project. Read it fully at the start of every session before doing anything else. It tells you what the project is, what has been done, what to do next, and how to keep this file up to date.

**Versions.** GenomeLens has two versions. Version 1 (Phases 1 to 3) is the base project: data pipeline, five mapping methods, two assemblers, benchmarks, demo app and report material. Version 2 (Phase 4, extended) adds four improvements on top: exact Shortest Common Superstring vs greedy, banded Smith-Waterman, indels in the simulated reads, and repeat-aware mapping. With the Version 2 options off, every Version 1 number reproduces exactly. Phase 5 replaced the demo app with a dashboard for beginners (step-by-step animations, live labs, interactive results); it changed no algorithm and no result. Phase 6 replaced it with a React site (`web/`) that runs the same Python in the browser; again no algorithm and no result changed. Phase 7 made that site easier to follow and to present: algorithm names on every step, larger text, and a clearer KMP chapter.

---

## 0. How to work in this repo (read first)

1. **Check where we are.** Read Section 9 (Status) to see which phase is current. Work only on that phase.
2. **One phase per session.** Do every step of the current phase in order, then stop. Don't start the next phase until the user says so.
3. **Say your plan before coding.** At the start of a phase, tell the user in a few lines which files you will create, which data you will use, and any choice that differs from this file and why. Then start. Don't wait for approval unless something in this file is unclear or wrong.
4. **Build only what the phase lists.** Build exactly what the phase lists. No extra features, no extra algorithms, no refactors that weren't asked for. If you think something is missing, add it to "Ideas for later" in Section 10 instead of building it.
5. **Algorithms are written from scratch.** The point of the project is the algorithms. Don't use Biopython, scikit-bio, regex search, `str.find`, `in` on strings, or any library that does the matching, aligning or assembling for you. Standard Python data structures (dict, list, deque) are fine.
6. **Keep pieces separate.** One algorithm per file. Scripts in `scripts/` call code in `src/`. Downloaded files, generated files and results each have their own folder (Section 5).
7. **Test before committing.** Run `pytest` at the end of each phase. All tests must pass.
8. **End every phase the same way** (Section 8): update this file, commit, and give the user a short summary.
9. **Writing style for anything the user will read** (README, report notes, app text): plain, human, concise. Don't use em dashes.

---

## 1. Project context

**Course:** CS-251 Design and Analysis of Algorithms, Fall 2026, SEECS NUST (BSCS-13, instructor Maryam Sajjad). The semester project is 10% of the grade. The deliverables listed on the LMS are: a presentation, a document, and the code.

**Topics the course covered** (use these words in docs so the link to the course is obvious): asymptotic notation and recurrences, sorting, heaps and priority queues, graphs (BFS, DFS, shortest paths, Floyd-Warshall, Johnson), greedy algorithms, linear programming and simplex, string matching (naive, KMP), dynamic programming, NP-completeness.

**Other groups' proposals** follow one pattern: a real problem, 2 to 4 algorithms from the course, a comparison against a baseline with complexity analysis, real data, a visualization, and a small web demo. GenomeLens follows the same pattern.

**Unknowns:** the official project requirement document hasn't been seen, and the group size and final deadline are not confirmed. If the user gives these, record them in Section 9.

---

## 2. The problem in plain words

DNA is a long string over the letters A, C, G, T. A genome is the full DNA of an organism, from a few thousand to billions of letters. A sequencing machine can't read a genome end to end. It produces many short, random snippets called **reads** (here 100 letters each), and a small fraction of their letters are wrong.

Software has to do two jobs with reads:

1. **Mapping:** a finished reference genome exists. For each read, find where it belongs in the genome, even if the read has a few errors.
2. **Assembly:** no reference exists. Rebuild the genome by stitching reads together using their overlaps.

GenomeLens implements several algorithms for each job, runs them on real public genomes with simulated reads, and compares them on speed and accuracy. Because we simulate the reads, we know the true answer and can measure accuracy exactly.

---

## 3. Scope

### In scope

**Data**
- 4 public reference genomes downloaded from NCBI (Section 6).
- A read simulator written by us: fixed-length reads, forward strand only, random substitution errors and (Version 2) insertions and deletions, saved with each read's true start position.

**Mapping algorithms** (`src/genomelens/mapping/`)
| File | Algorithm | Course topic | Expected time per read |
|---|---|---|---|
| `naive.py` | Naive exact search | String matching | O(n·m) worst case |
| `kmp.py` | Knuth-Morris-Pratt exact search | String matching | O(n + m) |
| `smith_waterman.py` | Local alignment with traceback; banded version (Version 2) | Dynamic programming | O(a·b) for strings of length a and b; banded O(m·w) |
| `kmer_index.py` | Hash index from every k-mer to its positions | Hashing | O(n) to build once |
| `seed_extend.py` | Look up seeds in the index, vote on a start position, verify with Smith-Waterman on a small window | Hashing + DP | about O(m) lookups + small DP |

**Assembly algorithms** (`src/genomelens/assembly/`)
| File | Algorithm | Course topic | Expected time |
|---|---|---|---|
| `greedy.py` | Greedy overlap merging (merge the pair with the largest suffix-prefix overlap, repeat) | Greedy, approximation for the NP-hard Shortest Common Superstring | O(R²·L) |
| `debruijn.py` | Build the de Bruijn graph from k-mers, compress non-branching paths into contigs, and use Hierholzer's Eulerian path when the graph allows one | Graphs | O(R·L) to build, linear in edges to walk |
| `exact_scs.py` | Exact Shortest Common Superstring by Held-Karp DP over subsets (Version 2), compared with greedy | Dynamic programming, NP-completeness | O(2^R·R²) |

(n = genome length, m = read length, R = number of reads, L = read length.)

**Evaluation:** accuracy, runtime and operation counts; benchmark CSVs and PNG charts.

**Version 2 additions** (Phase 4)
- Exact Shortest Common Superstring (Held-Karp) vs greedy on small read sets, including planted repeats and an adversarial family.
- Banded Smith-Waterman (half-width w = 10) as an option in seed-and-extend.
- Insertions and deletions in the read simulator.
- Repeat-aware seed-and-extend: align up to 10 tied candidates and classify each read as correct, ambiguous, wrong or unmapped.

**Demo:** a React site in `web/` (Section 7, Phase 6). The Streamlit app from Phases 3 and 5 stays in `app/`.

**Docs:** README, report notes for the written document, presentation outline.

### Out of scope (don't build)
- Reverse-complement reads, paired-end reads, quality scores, FASTQ.
- Real reads from NCBI SRA.
- Graph error correction (tip or bubble removal) beyond the simple coverage filter in Phase 2.
- Assembling E. coli (too large for pure Python greedy assembly).
- Deployment, except the Streamlit dashboard on Streamlit Community Cloud (Section 10). Where to host `web/` is the user's decision.

---

## 4. Tech stack and conventions

- **Python 3.10+**, virtual environment in `.venv/`.
- `requirements.txt`: `requests`, `numpy`, `pandas`, `matplotlib`, `streamlit` (1.45 or newer), `plotly`, `pytest`. Nothing else unless a phase needs it; if you add one, note why in Section 10.
- **Web dashboard** (`web/`, Phase 6): React, TypeScript, Vite, `motion` for animation, `pyodide` to run Python in the browser, `vitest` for tests. No chart or component library.
- Package code lives under `src/genomelens/`. Add a small `pyproject.toml` so `pip install -e .` works and imports look like `from genomelens.mapping.kmp import kmp_search`.
- **Reproducibility:** every random process takes a `seed` argument. Default seed is `42`.
- **Operation counting:** each search or alignment function returns its result plus an operation count (number of character comparisons, or DP cells filled for Smith-Waterman, or index lookups for seed-and-extend). Benchmarks plot these counts as well as wall-clock time, because counts are machine-independent and line up with the complexity analysis.
- **Docstrings:** every algorithm function gets a short docstring stating what it does, its inputs and outputs, and its time and space complexity.
- **Positions are 0-based** everywhere.
- Type hints on public functions. Keep functions small and readable; this code will be shown in a presentation.

---

## 5. Folder structure

Create this at the start of Phase 1. Every folder gets a one-line `README.md` saying what goes in it (except `src/` subpackages, which get `__init__.py`).

```
genomelens/
├── CLAUDE.md                  # this file
├── README.md                  # how to install, run, and what the project is
├── requirements.txt
├── pyproject.toml
├── .gitignore
│
├── data/
│   ├── MANIFEST.md            # every downloaded file: source URL, accession, length, date
│   ├── raw/                   # downloaded FASTA genomes (gitignored)
│   └── reads/                 # simulated reads as CSV (gitignored)
│
├── src/genomelens/
│   ├── __init__.py
│   ├── fasta.py               # FASTA reader (our own, a few lines)
│   ├── simulate.py            # read simulator
│   ├── mapping/
│   │   ├── naive.py
│   │   ├── kmp.py
│   │   ├── smith_waterman.py   # full and banded
│   │   ├── kmer_index.py
│   │   └── seed_extend.py
│   ├── assembly/
│   │   ├── greedy.py           # also greedy_scs (Version 2)
│   │   ├── debruijn.py
│   │   └── exact_scs.py        # exact SCS, Held-Karp (Version 2)
│   ├── evaluation/
│   │   ├── metrics.py         # mapping accuracy and outcomes, assembly stats (N50, genome fraction)
│   │   └── plots.py           # all benchmark figures
│   ├── webapi.py              # the calls the web dashboard makes; standard library only (Phase 6)
│   └── tracers/               # step-by-step copies of the algorithms for the dashboard (Phase 5)
│       ├── exact_search.py    # naive, KMP prefix table, KMP scan
│       ├── smith_waterman.py  # full and banded table fill and traceback
│       ├── seeds.py           # seed lookups and votes
│       ├── greedy.py          # overlaps considered, merges, chains
│       └── debruijn.py        # k-mer counting and Hierholzer's walk
│
├── scripts/                   # thin command-line entry points, no algorithm code here
│   ├── download_genomes.py
│   ├── simulate_reads.py
│   ├── run_mapping_benchmarks.py
│   ├── run_worst_case_benchmark.py
│   ├── run_assembly_benchmarks.py
│   └── run_scs_benchmark.py   # Version 2
│
├── tests/                     # pytest, one test file per algorithm file
│
├── results/
│   ├── benchmarks/            # CSV outputs (committed, they are small)
│   └── figures/               # PNG charts (committed)
│
├── .streamlit/config.toml     # dashboard theme (Phase 5); read from the folder streamlit is run in
│
├── web/                       # React dashboard (Phase 6)
│   ├── src/chapters/          # the story: problem, exact, seeds, greedy, graph, hard; index.ts lists them
│   ├── src/ui/                # shared parts: Beat (one step), kit (buttons, sliders, playback), algos (name badges), charts, Landscape, Code
│   ├── src/py/                # worker that runs src/genomelens in the browser, and its client
│   ├── src/data/              # findings computed from the CSVs, toy genome reads
│   ├── src/content/           # glossary
│   ├── src/Home.tsx, Results.tsx, app.tsx, styles.css
│   └── tests/                 # vitest
│
├── app/                       # Streamlit dashboard (Phases 3 and 5), kept
│   ├── streamlit_app.py       # entry point: navigation, sidebar, presets (Phase 5)
│   ├── views/                 # one file per page: p0_start ... p8_results, p9_glossary, p10_about
│   └── components/            # shared parts: style, nav, stepper, dna strips, charts, graphs, findings, presets, glossary
│
└── docs/
    ├── report_notes.md        # material for the written document (Phase 3)
    ├── presentation_outline.md
    ├── demo_script.md         # 7 to 8 minute dashboard walkthrough (Phase 5)
    └── screenshots/           # dashboard screenshots for the README (Phase 5)
```

**.gitignore** must include: `.venv/`, `__pycache__/`, `*.pyc`, `.pytest_cache/`, `data/raw/*`, `data/reads/*`, but keep `data/raw/.gitkeep` and `data/reads/.gitkeep` (use `!` rules). Downloaded and generated data are not committed; the scripts recreate them. Exception: `phix174.fasta` and `sarscov2.fasta` are committed because the deployed dashboard needs them (Section 10).

---

## 6. Data sources

### Reference genomes

Download with `scripts/download_genomes.py` from the NCBI E-utilities efetch endpoint, one request per accession, with a short pause between requests:

```
https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db=nuccore&id=<ACCESSION>&rettype=fasta&retmode=text
```

| Short name | Accession | Expected length | Role |
|---|---|---|---|
| `phix174` | NC_001422.1 | 5,386 bp | Tiny test genome; every algorithm runs on it |
| `sarscov2` | NC_045512.2 | 29,903 bp | Main demo genome |
| `lambda` | NC_001416.1 | 48,502 bp | Medium test |
| `ecoli` | NC_000913.3 | 4,641,652 bp | Mapping speed test only (no naive or assembly) |

Save each as `data/raw/<short_name>.fasta`. After download:
- check that the sequence length matches the table (warn, don't crash, if E. coli differs slightly; record the actual length),
- uppercase the sequence and replace any letter that isn't A, C, G or T with `A` (log how many were replaced, expected 0),
- append a row to `data/MANIFEST.md` with short name, accession, URL, actual length and download date.

If the network request fails, retry twice. If it still fails, stop and tell the user which accession failed. Don't invent or hand-write sequences. As a fallback the user can download the FASTA manually from `https://www.ncbi.nlm.nih.gov/nuccore/<ACCESSION>` (Send to, File, FASTA) into `data/raw/`.

The script must skip files that already exist unless `--force` is passed.

### Simulated reads

`scripts/simulate_reads.py` writes `data/reads/<genome>_cov<C>_err<E>.csv` with columns `read_id, true_start, sequence, n_errors`.

- Read length: 100.
- Number of reads: `coverage × genome_length / read_length`, rounded up.
- Errors: each base is replaced with a different random base with probability `error_rate`.
- Default grid: coverage 10 and 30; error rates 0.0, 0.01, 0.02, 0.05.
- For E. coli, only generate a fixed sample of 2,000 reads (it's for mapping speed, not coverage).
- Version 2 indel files: `data/reads/<genome>_cov10_sub0.01_indel<r>.csv` for phiX174, SARS-CoV-2 and lambda, r in {0.005, 0.01}, split evenly between insertions and deletions, with extra columns `n_sub, n_ins, n_del`. The 0% indel point is the existing `<genome>_cov10_err0.01.csv`.

---

## 7. Phases

There are **7 phases**. Phases 1 to 3 built Version 1, Phase 4 built Version 2, Phase 5 redesigned the Streamlit dashboard, Phase 6 replaced it with a React site, Phase 7 made that site visual-first. Each ends with the end-of-phase routine in Section 8.

### Phase 1: Setup, data and mapping

Goal: the repo exists, data is downloaded, and all mapping algorithms work and are tested.

1. `git init` if needed. Create the folder structure, `.gitignore`, `requirements.txt`, `pyproject.toml`, folder READMEs and a short top-level `README.md` (what it is, how to install, how to run the scripts). Create `.venv` and install.
2. Write `fasta.py` and `scripts/download_genomes.py`. Download all 4 genomes. Fill `data/MANIFEST.md`.
3. Write `simulate.py` and `scripts/simulate_reads.py`. Generate the default read grid.
4. Write the mapping algorithms in this order, each with its tests before moving on:
   - `naive.py`: returns all exact match positions + comparison count.
   - `kmp.py`: prefix function + search; returns all exact match positions + comparison count.
   - `smith_waterman.py`: scores match +2, mismatch -1, gap -1; returns score, start and end in both strings, the aligned strings, and cells filled. Test it on `ACGT` vs `AGT`, which must give score 5 and alignment `ACGT` / `A-GT`.
   - `kmer_index.py`: dict from k-mer to list of positions; default k = 12 (allow 11 to 15).
   - `seed_extend.py`: take non-overlapping seeds from the read, look them up, vote on candidate start = hit position minus seed offset, take the best candidate (ties: lowest position), run Smith-Waterman between the read and the genome window `[candidate - 10, candidate + read_len + 10]`, and return the mapped start, alignment score and op count. Return "unmapped" if no seed hits.
5. Tests (`tests/`): small hand-made strings with known answers; naive and KMP must return identical positions on random strings; seed-and-extend must map error-free reads from phiX174 to their true positions 100% of the time.
6. `evaluation/metrics.py`: mapping accuracy = fraction of reads whose mapped start is within ±5 of `true_start`.
7. `scripts/run_mapping_benchmarks.py`, writing `results/benchmarks/mapping.csv` with columns `genome, method, coverage, error_rate, n_reads, accuracy, total_ops, seconds`:
   - Use a fixed sample of 200 reads per (genome, error rate) for naive and KMP; use all sampled reads for seed-and-extend.
   - Skip naive and KMP on E. coli (log that they were skipped and why). Skip any run estimated to exceed about 5 minutes and log it.
   - Report seed-and-extend index build time separately as its own row (`method = index_build`).
8. Produce figures in `results/figures/`:
   - `mapping_ops_vs_genome_size.png` (log scale on y),
   - `mapping_accuracy_vs_error_rate.png`.
9. Run the end-of-phase routine. Commit message: `phase 1: data pipeline and mapping algorithms`.

**Expected findings to check, not to force:** naive and KMP accuracy should drop sharply as error rate rises, because they only find exact matches; seed-and-extend should stay high. KMP op count should grow roughly linearly with genome size. If results disagree with these expectations, report the actual numbers honestly and note it in Section 10.

### Phase 2: Assembly and evaluation

Goal: both assemblers work, are tested, and are benchmarked on the small genomes.

1. `greedy.py`: compute suffix-prefix overlaps (minimum overlap 20), repeatedly merge the pair with the largest overlap, stop when no overlap is above the minimum. Return the contigs and the number of overlap comparisons. Note in the docstring that this is a heuristic for the NP-hard Shortest Common Superstring problem. Only run it on phiX174 at 10x and 30x, and on SARS-CoV-2 at 10x (it is O(R²) and slow on bigger inputs).
2. `debruijn.py`:
   - build the graph: nodes are (k-1)-mers, edges are k-mers with a count; default k = 31 (allow 21 to 41),
   - drop edges seen fewer than 2 times (a simple filter for sequencing errors),
   - compress maximal non-branching paths into contigs (this is the main output),
   - also implement Hierholzer's algorithm and use it to produce one sequence when the graph has an Eulerian path; otherwise return the contigs.
   - Return contigs plus node count, edge count and time.
3. Add to `metrics.py`:
   - number of contigs, total length, longest contig, N50,
   - genome fraction: percentage of the reference covered by contigs, computed by mapping each contig back with the Phase 1 k-mer index (exact k-mer hits are enough; describe the method in the docstring).
4. Tests: a tiny genome (around 60 letters, no repeats) with error-free reads at high coverage must be rebuilt exactly by both assemblers; N50 on a hand-made list of lengths.
5. `scripts/run_assembly_benchmarks.py`, writing `results/benchmarks/assembly.csv` with columns `genome, method, k, coverage, error_rate, n_reads, n_contigs, longest, n50, genome_fraction, seconds`. Grid: phiX174, SARS-CoV-2 and lambda (de Bruijn only for lambda), coverage 10 and 30, error rates 0.0 and 0.01, and for de Bruijn k in {21, 31, 41} on SARS-CoV-2 at 30x.
6. Figures:
   - `assembly_greedy_vs_debruijn.png` (N50 and time side by side),
   - `assembly_effect_of_k.png`,
   - `assembly_effect_of_errors.png`.
7. Run the end-of-phase routine. Commit message: `phase 2: assembly algorithms and benchmarks`.

### Phase 3: Demo app and report material

Goal: a working Streamlit demo and written material the user can turn into the document and the slides.

1. `app/streamlit_app.py` with a sidebar to pick the page. Keep everything fast: use phiX174 or SARS-CoV-2 and small read counts for anything that runs live; load benchmark CSVs and figures for the rest. Cache with `st.cache_data`.
   - **How it works:** the problem in plain words (reuse Section 2), the two jobs, and a table linking each algorithm to its course topic.
   - **Mapping:** choose genome, method, number of reads (max 200 live) and error rate. Show accuracy, op count and time, plus a simple plot of the genome as a line with read start positions as ticks (correct in one colour, wrong or unmapped in another).
   - **Alignment:** two text inputs (defaults `ACGT` and `AGT`). Show the filled Smith-Waterman table as a dataframe with the traceback cells highlighted, the score and the aligned strings.
   - **Assembly:** choose genome (phiX174 or SARS-CoV-2), method, k, coverage and error rate. Show contig stats and genome fraction. For phiX174 at small settings, draw the de Bruijn graph (matplotlib, only if under about 200 nodes; otherwise say it's too large to draw).
   - **Benchmarks:** show the figures from `results/figures/` with one plain-English sentence under each saying what it shows.
2. `docs/report_notes.md`: sections the user can paste into the document: problem and motivation, background, data, each algorithm (idea, pseudocode, time and space complexity, link to course topic), the NP-hardness discussion (Shortest Common Superstring), experimental setup, results with the real numbers from the CSVs and references to the figures, limitations (simulated substitution-only reads, forward strand only, pure Python speed), and conclusion. Use real numbers only; never invent results.
3. `docs/presentation_outline.md`: 10 to 12 slides, each with a title, 2 to 4 bullet points and which figure or demo page to show.
4. Update `README.md` with full run instructions: install, download, simulate, run benchmarks, launch the app (`streamlit run app/streamlit_app.py`), run tests.
5. Final check: from a fresh clone, the README steps must work in order. Run all tests and launch the app once to confirm each page loads without errors.
6. Run the end-of-phase routine. Commit message: `phase 3: streamlit demo and report material`.

### Phase 4: Version 2 improvements

Goal: four improvements, each with tests, a benchmark, a figure and a write-up. Ground rules: everything from scratch, seed 42, real numbers only. With the new options off the old benchmark numbers must come out identical; if any changes, stop, find out why and record it in Section 10. Keep each benchmark run under about 2 minutes; skip and log anything bigger. Minimal app changes only (the redesign is Phase 5).

1. **Indels in the simulator.** `simulate_reads(..., sub_rate, seed, *, ins_rate, del_rate)`; reads stay exactly 100 letters; the indel code path only runs when an indel rate is above 0, so old read files stay byte-identical. Indel grid: phiX174, SARS-CoV-2, lambda at 10x, 1% substitutions plus 0, 0.5 and 1% indels.
2. **Banded Smith-Waterman.** `banded_smith_waterman(a, b, diag, w)`, O(m·w); `seed_extend_map(..., band=None)` with default band w = 10 when used. Compare cells, time and accuracy against the full table.
3. **Repeat-aware mapping.** `seed_extend_map(..., max_candidates=1)`: align all candidates tied on the top vote (up to 10), report every start with the best score; classify reads as correct / ambiguous / wrong / unmapped (`metrics.classify_read`). Old start, score and ops unchanged. Cross-check E. coli ambiguous reads against their exact copy counts.
4. **Exact SCS vs greedy.** `assembly/exact_scs.py` (Held-Karp, O(2^R·R²)) and `greedy_scs`; `scripts/run_scs_benchmark.py` writes `scs_exact.csv` with phiX174 windows, a random genome with planted repeats, and the adversarial family c(ab)^k, (ba)^k, (ab)^k c (optimum 2k + 4, greedy 4k + 2, checked by brute force).
5. Figures: `mapping_banded_vs_full.png`, `mapping_accuracy_vs_indels.png`, `mapping_outcome_split.png`, `scs_runtime_vs_reads.png`, `scs_greedy_ratio.png`.
6. App: Mapping page gets indel and band options and the outcome split; Benchmarks page shows the new figures. Docs: README "What's new in version 2", report notes, presentation (about 14 slides).
7. Commits: `phase 4: indels in read simulator`, `phase 4: banded smith-waterman and seed-and-extend band option`, `phase 4: repeat-aware mapping (ambiguous reads)`, `phase 4: exact shortest common superstring vs greedy`, `phase 4: benchmarks and figures`, `phase 4: docs, app updates and version 2 context`. Don't push.

### Phase 5: Dashboard redesign for beginners

Goal: replace the Version 1 demo app with a dashboard a beginner can follow on their own, and that works for the live presentation. Owner: Hamid. Ground rules: Streamlit only (Plotly allowed); no change to the algorithms, the simulator, `evaluation/metrics.py` or anything in `results/`; existing tests keep passing (the 7 Version 1 app tests are replaced); real numbers only, computed from the CSVs at runtime; live runs only on phiX174 and SARS-CoV-2, exact SCS live only for R up to 10; pages load in about 2 s.

1. **Structure and theme.** `st.navigation` with sections Start / Finding reads / Rebuilding genomes / Results / Reference, a progress hint, a Presentation mode toggle and Demo presets in the sidebar. Light theme, fixed colours per method (naive grey, KMP blue, seed-and-extend green, banded teal, greedy orange, de Bruijn purple, exact red) and per outcome (correct green, ambiguous amber, wrong red, unmapped grey). Every page: title and summary, "Why it matters", the interactive part, "What to notice" (1 to 3 takeaways), a collapsed "Under the hood" (pseudocode, Big-O, course topic, source file), Prev/Next. Every metric has a help text; terms link to a glossary.
2. **Tracers.** `src/genomelens/tracers/` records each algorithm step by step; tests compare the tracer's final answer with the real function on at least 100 random inputs plus hand cases.
3. **Pages.** Start here; DNA and reads; Exact search (naive and KMP steppers); Reads with typos (seeds, votes, Smith-Waterman table cell by cell or row by row, full or banded, sandbox ACGT vs AGT); Mapping lab (three methods side by side, genome track, repeats panel); Rebuilding a genome (greedy and de Bruijn steppers on a toy genome with repeat and typo presets); Assembly lab (both assemblers, contig positions, compacted graph, min count panel); Why assembly is hard (exact vs greedy live, growth chart, adversarial trap); Results (key findings, filterable charts, CSV and PNG downloads); Glossary; About.
4. **Demo presets:** KMP worst case; one typo breaks exact search; the banded table; mapping lab at 5% typos; 30x with 1% typos, min count 2 then 3; the greedy trap.
5. Docs: README "Dashboard" section with screenshots, `docs/demo_script.md`, one dashboard line per slide in `docs/presentation_outline.md`.
6. Commits on branch `phase-5-dashboard`, pushed after each: `phase 5: app structure, theme and shared components`, `phase 5: start page, dna basics and glossary`, `phase 5: exact search stepper (naive vs kmp)`, `phase 5: seed-and-extend and smith-waterman steppers`, `phase 5: mapping lab with side-by-side methods`, `phase 5: assembly story and assembly lab`, `phase 5: np-hardness page and interactive results`, `phase 5: presentation mode, demo presets, polish and docs`. Fast-forwarded into master by Hamid on 2026-12-20 (no pull request).

### Phase 6: React dashboard

Goal: a front end that looks good, is easy to follow, and leaves a visitor understanding what the algorithms do. Asked for by the user on seeing the limits of Streamlit.

1. **The real Python, in the browser.** `web/src/py/worker.ts` loads Pyodide and the files in `src/genomelens`; `webapi.py` is the only entry point (JSON in, JSON out). Genomes, CSVs and source are imported from the repo, never copied by hand.
2. **A story, not pages.** Six chapters of short steps (`Beat`): one idea each, words on the left, something to do on the right, then Results. Numbers in the text come from the CSVs through `web/src/data/results.ts`.
3. **Look.** Cream background, black outlines, blocks of colour. Depth (a thick lower edge) means "you can press this" or "a quantity that piles up"; everything else is flat. Colour meanings are fixed: sun = look here, mint = match, correct, seed-and-extend, coral = mismatch, typo, exact solver, sky = KMP, tanger = greedy, grape = de Bruijn, teal = banded, stone = naive, not found.
4. **Extras:** guess-first questions, press a letter to break it, the Smith-Waterman table as a landscape, a puzzle to solve by hand, "See the Python", glossary, presenter mode, keyboard control.

### Phase 7: Visual-first pass

Goal: a newcomer can follow each step from the picture alone, and the site reads well on a projector. Asked for by the user after a page-by-page review. Same ground rules as Phase 6: no algorithm, result or Streamlit file changes.

1. **Name the algorithm.** Every step that runs an algorithm shows a coloured badge (name, course topic, cost) above its title, in the algorithm's fixed colour.
2. **Bigger.** Larger text and letter tiles; text size shrinks a little on short screens so every step still fits without scrolling.
3. **KMP chapter.** Shorter examples, a pattern that glides instead of jumping, a faded row where naive would restart, playback that pauses at KMP's first jump, captions in plain words, and a step comparing how far KMP and naive jump, with the prefix table as KMP's cheat sheet.
4. **Fewer controls.** Less important settings on the two lab steps fold under "More options".
5. **Docs.** The demo script follows the new order and has a short version.

---

## 8. End-of-phase routine (do this every time)

1. Run `pytest`. Fix failures before going on. If something can't be fixed, record it in Section 10 under "Known issues" and tell the user.
2. Update this file:
   - **Section 9 Status:** tick the finished phase, set the next phase as current.
   - **Section 9 Phase log:** add an entry with the date, what was built (file list), key results (a few real numbers from the CSVs), anything skipped and why.
   - **Section 10:** add any decisions that changed from this file and why, known issues, and ideas for later.
   - Don't rewrite or delete earlier log entries. Keep the rest of this file as it is unless a decision changed it; if so, edit that section and mention the change in Section 10.
3. Commit:
   - `git add -A` (the `.gitignore` keeps data out), then commit with the message given in the phase.
   - Never commit `.venv/`, downloaded genomes (except `phix174.fasta` and `sarscov2.fasta`) or simulated reads.
   - Don't push to a remote unless the user asks.
4. Tell the user, in a few short lines: what was built, the headline results, anything skipped or broken, and that the next phase is ready when they are.

**Commit as you go:** make 3 to 6 commits per phase, one after each meaningful mini-step (for example one algorithm and its tests), using the form `phase N: <what>`. Every commit must contain working code with passing tests. The last commit of the phase is the end-of-phase commit, with the message given in Section 7.

---

## 9. Status

**Current phase:** Phase 7 (visual-first pass): the first slice, built on branch `phase-7-visual-first`, is merged into master; the remaining visual fixes are listed in its log entry. Phases 1 to 6 are done and merged.

- [x] Phase 1: Setup, data and mapping
- [x] Phase 2: Assembly and evaluation
- [x] Phase 3: Demo app and report material
- [x] Phase 4: Version 2 improvements
- [x] Phase 5: Dashboard redesign for beginners
- [x] Phase 6: React dashboard
- [ ] Phase 7: Visual-first pass (first slice done)

**Confirmed project facts** (fill in when the user provides them)
- Group members: Ali Safdar Saeed, M. Hamid Sarfraz, Saqib Mehmood
- Deadline: not confirmed
- Official requirements: not seen

### Phase log

_Add one at the end of each phase, newest at the bottom._

**Phase 1, 2026-12-20: Setup, data and mapping**
- Built: repo skeleton (`README.md`, `requirements.txt`, `pyproject.toml`, `.gitignore`, folder READMEs), `src/genomelens/fasta.py`, `simulate.py`, `mapping/{naive,kmp,smith_waterman,kmer_index,seed_extend}.py`, `evaluation/metrics.py`, `evaluation/plots.py`, `scripts/{download_genomes,simulate_reads,run_mapping_benchmarks}.py`, 8 test files (30 tests, all passing).
- Data: all 4 genomes downloaded with exactly the expected lengths (5,386 / 29,903 / 48,502 / 4,641,652 bp), 0 non-ACGT letters. 24 coverage read files + 4 E. coli files of 2,000 reads.
- Results (`results/benchmarks/mapping.csv`, cov10 reads):
  - Naive and KMP give identical accuracy: 100% at 0% errors, about 32 to 37% at 1%, 13.5 to 14.5% at 2%, 0 to 0.5% at 5%. This matches the expectation (exact matchers fail on any error; a 100-letter read is error-free with probability 0.99^100 = 37% at 1%).
  - Seed-and-extend: 100% on phiX174, SARS-CoV-2 and lambda at 0 to 2% errors, 99.8% (SARS-CoV-2) and 99.9% (lambda) at 5%. On E. coli 98.9% at 0% and 97.1% at 5%.
  - KMP comparisons per read grow linearly with genome size: 6,835 (phiX174), 37,905 (SARS-CoV-2), 60,524 (lambda). Naive is only about 6 to 8% higher than KMP on real DNA because mismatches come early; its O(n·m) worst case does not show up on this data.
  - Seed-and-extend costs about 12,000 ops per read regardless of genome size (almost all of it the 100 x 120 Smith-Waterman table). E. coli index build: 4.64M k-mers, 3.48M distinct, 10.6 s.
- Skipped: naive and KMP on E. coli, by design. No run hit the 5-minute limit.

**Phase 2, 2026-12-20: Assembly and evaluation**
- Built: `src/genomelens/assembly/greedy.py`, `assembly/debruijn.py`, assembly metrics in `evaluation/metrics.py` (`n50`, `assembly_stats`, `genome_fraction`), new plot functions in `evaluation/plots.py`, `scripts/run_assembly_benchmarks.py`, `scripts/run_worst_case_benchmark.py`, tests `test_greedy.py`, `test_debruijn.py` and additions to `test_metrics.py`, `test_naive.py`, `test_kmp.py` (46 tests, all passing). 5 commits.
- Worst-case mapping (`results/benchmarks/mapping_worst_case.csv`, genome `A...A`, read `A...AC`): naive does exactly (n-m+1)·m comparisons, KMP about 2n for every m. At n = 50,000, m = 100: naive 4,990,100 comparisons (1.02 s), KMP 100,098 (0.02 s), about 50 times fewer.
- Assembly (`results/benchmarks/assembly.csv`, 22 runs, each under 1 s):
  - Error-free: greedy rebuilds phiX174 as one contig at 10x (5,376 bp) and 30x (5,379 bp); SARS-CoV-2 10x gives 3 contigs, N50 19,059. de Bruijn (k = 31) at 30x gives one Eulerian sequence for all three genomes: phiX174 5,376 bp, SARS-CoV-2 29,888 bp, lambda 48,496 bp. At 10x de Bruijn fragments more than greedy (phiX174 5 contigs, SARS-CoV-2 21, lambda 41), because some k-mers are seen fewer than 2 times and get filtered.
  - 1% errors: both break up. Greedy N50 falls to 153 to 160 (239 to 1,335 contigs). de Bruijn N50 is 400 to 448 at 10x but only 165 to 193 at 30x. Unexpected: 30x is worse than 10x, because at 30x the same wrong letter at the same position shows up in 2 or more reads often enough to pass the count filter and form bubbles.
  - Effect of k (SARS-CoV-2 30x, 1% errors): N50 124 / 193 / 269 and 676 / 480 / 343 contigs for k = 21 / 31 / 41. Error-free, every k gives one sequence.
  - Genome fraction stays 98.6 to 100% everywhere, even for fragmented assemblies: errors break contiguity but the contigs still cover the genome.
- Skipped: nothing. Greedy only on phiX174 10x/30x and SARS-CoV-2 10x, as specified.

**Phase 3, 2026-12-20: Demo app and report material**
- Built: `app/streamlit_app.py` (5 pages: How it works, Mapping, Alignment, Assembly, Benchmarks), `plot_mapping_track`, `compacted_graph` and `plot_compacted_graph` in `evaluation/plots.py`, `tests/test_app.py` (Streamlit AppTest, 7 tests), `docs/report_notes.md`, `docs/presentation_outline.md` (11 slides), full `README.md`. Extra experiment: `min_count` column and 3 new runs in `run_assembly_benchmarks.py`, third bar in `assembly_effect_of_errors.png`. 53 tests, all passing. 4 commits.
- Min count 3 experiment (de Bruijn, k = 31, 30x, 1% errors): N50 168 -> 2,949 (phiX174, 83 -> 3 contigs), 193 -> 5,299 (SARS-CoV-2, 480 -> 11), 165 -> 7,831 (lambda, 841 -> 18); genome fraction 99.16 to 99.96%. So the 30x problem from Phase 2 is the fixed threshold, not de Bruijn itself.
- Greedy overlap finding, measured for the report: phiX174 30x has 1,372 unique reads; all-pairs would be 150,480,960 offset checks, the prefix index did 28,237 (5,329 times fewer, 0.16 s). SARS-CoV-2 10x: 644,566,560 vs 21,604 (29,836 times fewer, 0.19 s).
- E. coli repeat misses rechecked on all 22: they occur 2 times (3 reads), 3 (11), 4 (2), 5 (3), 7 (1) and 8 (2) in the genome.
- Checks: fresh clone ran every README step in order (download, simulate, 3 benchmarks, pytest); app launched headless and answered its health check; every page loads in AppTest.
- Skipped: nothing.

**Phase 4, 2026-12-20: Version 2 improvements**
- Built: indels in `simulate.py` (+ `scripts/simulate_reads.py`, 6 new read files), `banded_smith_waterman` in `mapping/smith_waterman.py`, `band` and `max_candidates` options and `MapResult.positions / extra_ops / ambiguous` in `mapping/seed_extend.py`, `classify_read` and `outcome_fractions` in `evaluation/metrics.py`, `assembly/exact_scs.py`, `greedy_scs` in `assembly/greedy.py`, 5 new plot functions, `scripts/run_scs_benchmark.py`, extended `scripts/run_mapping_benchmarks.py`, app Mapping and Benchmarks pages, new `tests/test_exact_scs.py` and additions to 5 test files (73 tests, all passing). 6 commits.
- Identity check: all 28 old read files byte-identical; every old row of `mapping.csv` (44), `assembly.csv` (25) and `mapping_worst_case.csv` (36) identical in every column except `seconds`.
- Banded (w = 10): 2,108 instead of 12,008 cells per read (5.7 times fewer), 2.7 to 4.2 times faster, accuracy and outcome split identical in all 22 conditions.
- Indels (1% substitutions + 1% indels): KMP 9.0 / 11.5 / 15.0% on phiX174 / SARS-CoV-2 / lambda; seed-and-extend 100% full and banded.
- Repeats: E. coli error-free 98.2% correct, 1.8% ambiguous, 0 wrong; all 22 old misses are ambiguous; for all 36 ambiguous reads the tied places equal the exact copies. Small genomes: 0 ambiguous. At 5% errors E. coli `correct` is 97.75%, above the old accuracy of 97.05% (aligning all tied candidates sometimes finds a better-scoring, true place).
- Exact SCS: median 0.015 s at R = 10, 3.0 s at R = 16, 70.6 s at R = 20 (2^R growth). Greedy optimal on all 290 phiX174 instances; with planted repeats optimal on 82 of 136 (mean ratio 1.047, worst 1.243); adversarial ratio 1.00 to 1.75 for k = 1 to 10.
- Skipped: R above 20 for exact SCS (about 6 minutes per instance at R = 22); the planted-repeats kind for R = 4 to 8 (two copies longer than a read do not fit) and 39 of 40 windows at R = 10.

**Phase 4 cleanup, 2026-12-20: before Phase 5 (tag `v2.0`)**
- Built: `scripts/run_scs_benchmark.py` (planted-repeats genome of max(R·L/4, 4·(L + 10)) letters, own random stream seed 43, fixed instance counts for every (kind, R), `--only-repeats` that keeps the other rows byte for byte); report notes and presentation now lead with the correct / ambiguous / wrong / unmapped split, and mention the Version 1 `accuracy` once. 2 commits.
- Planted repeats rerun: 40 instances for R = 4 to 16 and 30 at R = 18 and 20 (340 in total, was 136). Greedy optimal on 234 of 340, mean ratio 1.020, worst 1.201 (R = 16); optimal on 39 of 40 at R = 4 but 13 of 30 at R = 20. phiX174 and adversarial rows unchanged.
- Fresh clone: every README step ran in order (download 14 s, simulate 4 s, mapping 352 s, worst case 5 s, assembly 11 s, exact SCS 2,751 s), 73 tests passed, and all 5 app pages open in AppTest with no exceptions, errors or warnings. All 34 read files byte-identical; `mapping.csv`, `assembly.csv`, `mapping_worst_case.csv`, `ecoli_ambiguous_check.csv` identical except `seconds`; `scs_exact.csv` repeats and adversarial rows identical.
- Found and fixed: the phiX174 SCS instance count at R = 18 and 20 depended on measured speed (the slower clone run fitted 12 instead of 7 at R = 18, which also shifted R = 20). Counts are now fixed at 7 and 3; a replay of the random draws gives exactly the committed instance plan (630 instances).
- The first clone run was stopped by Claude Code during the SCS step because the laptop ran low on memory (not the script's own use, about 170 MB at R = 20); the step was rerun on its own and finished.
- Skipped: nothing.

**Phase 5, 2026-12-20: Dashboard redesign for beginners (owner: Hamid)**
- Built: `app/streamlit_app.py` (rewritten: navigation, sidebar, presets), 11 pages in `app/views/` (`p0_start`, `p1_dna_basics`, `p2_exact_search`, `p3_seed_extend`, `p4_mapping_lab`, `p5_assembly_story`, `p6_assembly_lab`, `p7_np_hard`, `p8_results`, `p9_glossary`, `p10_about`), shared parts in `app/components/` (`style`, `nav`, `stepper`, `dna`, `charts`, `graphs`, `render_exact`, `render_align`, `findings`, `presets`, `glossary`, `data`), tracers in `src/genomelens/tracers/` (`exact_search`, `smith_waterman`, `seeds`, `greedy`, `debruijn`), `.streamlit/config.toml`, tests `test_tracers.py`, `test_app_numbers.py` and a rewritten `test_app.py`, `docs/demo_script.md`, `docs/screenshots/` (3), README "Dashboard" section, a dashboard line on every slide of the presentation outline. 8 commits on `phase-5-dashboard`, plus one docs follow-up; all fast-forwarded into master.
- Tests: 128, all passing. The 66 non-app tests from Version 2 are untouched; the 7 Version 1 app tests were replaced by dashboard tests (every page loads, widgets, steppers, all 6 presets); the tracer tests check each tracer against the real function on 100 to 1,200 random inputs plus hand cases; `test_app_numbers.py` checks the app's headline numbers against the raw CSVs.
- Checks: no file in `mapping/`, `assembly/`, `simulate.py`, `evaluation/metrics.py` or `results/` changed (`git diff master` is empty for them). In the browser every page opened with no exception, in 0.5 to 2.2 s; the slowest live interaction (all three mappers on 200 SARS-CoV-2 reads) takes about 2.4 s the first time and is cached after. Live numbers match the CSVs (for example phiX174 30x 1%: greedy 574 contigs, N50 160; de Bruijn 83, N50 168).
- Skipped: nothing from the plan.
- Follow-up: team names added to the About page; the presentation outline's "Show" lines no longer point at the removed Version 1 pages.

<!--
Template:
#### Phase N: <name> (YYYY-MM-DD)
- Built: <files>
- Results: <2 to 4 real numbers>
- Skipped: <what and why>
- Notes: <anything the next session must know>
-->

**Phase 6, 2026-12-29: React dashboard**
- Built: `web/` (six chapters with 25 steps, Home, Results, glossary, code drawer), `src/genomelens/webapi.py`, `tests/test_webapi.py`, `web/tests/content.test.ts`; README, demo script and the dashboard lines of the presentation outline rewritten; 3 new screenshots.
- Tests: 140 pytest tests (12 new) and 8 vitest tests, all passing. The vitest ones compare the numbers on the site with the report and check that each toy genome behaves as its caption says.
- Checks on the built site, served from a subfolder: every step fits at 1280 x 720 and, in presenter mode, at 1920 x 1080; the main steps fit at phone width; no console errors; no request leaves the site, so it works offline once loaded. Live numbers match the CSVs (phiX174 30x 1%: greedy 574 contigs, de Bruijn 83).
- Not checked: Firefox and Safari, a real phone, a screen reader.
- No algorithm, tracer, result or Streamlit file changed.
- Follow-up: merged Saqib's 5 commits from `origin/master` (edge-case, integration, navigation and benchmark tests, Streamlit docstrings, README setup guide) into the branch. Only `README.md` conflicted. 178 pytest tests and 8 vitest tests, all passing.

**Phase 7, 2026-12-29: Visual-first pass, first slice (owner: Hamid)**
- Built: `web/src/ui/algos.tsx` (algorithm list and badge), a badge on 21 of 25 steps (the 4 problem steps run no algorithm), `More` (folded options) and auto-pause stops in `useSteps` in `web/src/ui/kit.tsx`, larger text in `web/src/styles.css` (18 px, shrinking to 16 px on short screens; presenter mode 27 px at 1080p, was about 22 px), the KMP chapter reworked in `web/src/chapters/exact.tsx`, extra lab controls folded in `seeds.tsx` and `graph.tsx`, `docs/demo_script.md` rewritten.
- KMP chapter order is now naive, KMP run, "How far does each one jump?", the race, break one letter. Examples are about 20 letters (were 32 to 36), so tiles are about three times bigger.
- Checks: every step fits without scrolling at 1280 x 720 and, in presenter mode, at 1920 x 1080; no console errors; TypeScript compiles; 8 vitest tests pass. No Python, tracer, result or Streamlit file changed.
- Not done yet (proposed in the review): Smith-Waterman shown as lining two strings up, a flat banded grid instead of the 3D ridge, a greedy overlap leaderboard, the de Bruijn "already here, joined" moment, a simpler real-genome step, and a picture of the order count exploding.

---

## 10. Decisions, known issues and ideas for later

### Decisions
- Reads are forward-strand and 100 letters, to keep the project small and the accuracy measurement exact. Version 1 reads are substitution-only; Version 2 adds indels.
- Streamlit instead of a custom front end, for speed of building.
- Own FASTA reader instead of Biopython, so no algorithm library is imported.
- (Phase 1) The repo root is the project folder itself (`D:\Projects\DAA`), not a nested `genomelens/` folder as drawn in Section 5.
- (Phase 1) Mapping benchmarks use only the cov10 read files. Coverage does not change per-read cost or accuracy; cov30 would only triple run time.
- (Phase 1) E. coli reads are named `ecoli_n2000_err<E>.csv`, since they are a fixed sample and not a coverage level. Their `coverage` column in `mapping.csv` is `NA`.
- (Phase 1) When an exact matcher finds several hits, the read is mapped to the lowest position.
- (Phase 1) Added `src/genomelens/evaluation/plots.py` (not in Section 5) so the benchmark script stays thin. `run_mapping_benchmarks.py --plots-only` redraws the figures from the CSV.
- (Phase 1) `smith_waterman` also returns the full matrix and the traceback path, for the Phase 3 alignment page. Traceback tie order: diagonal, up, left.
- (Phase 1) Seed-and-extend mapped start = window start + genome-side alignment start - read-side alignment start, so a locally clipped read start does not shift the answer. Its op count is index lookups + DP cells.
- (Phase 1) KMP comparison counts include building the prefix function.
- (Phase 2) Section 8 changed at the user's request: 3 to 4 commits per phase, each with passing tests, instead of one end-of-phase commit. Phase 2 used 5 because the worst-case benchmark got its own commit.
- (Phase 2) Greedy finds overlaps with an index of each read's first 20 letters instead of checking all R² pairs. It finds exactly the same overlaps (any overlap of 20 or more starts with the other read's first 20 letters), so the greedy result is unchanged. Reason: all-pairs on SARS-CoV-2 10x is about 8 million pairs, tens of minutes in pure Python. Worst case is still O(R²·L); on real data it is about O(R·L).
- (Phase 2) Greedy merging is done on reads: sort overlaps largest first, accept a -> b if a has no successor, b has no predecessor and no cycle forms (union-find), then spell the chains. This is the standard read-level form of "merge the pair with the largest overlap". Duplicate reads are dropped first. Its op count is the number of (read, read, offset) overlap checks.
- (Phase 2) de Bruijn exposes `build_graph`, `compress_paths`, `eulerian_start` and `hierholzer` separately (Phase 3 can draw the graph). `min_overlap` and `min_count` are parameters (defaults 20 and 2). The k range 21 to 41 is checked in `debruijn_assemble` only, so tests can use small k on hand-made graphs.
- (Phase 2) Assembly stats count every contig, with no minimum length.
- (Phase 2) Genome fraction uses the k-mer index with k = 15 (the largest Phase 1 allows) to keep random hits rare.
- (Phase 2) New script `scripts/run_worst_case_benchmark.py` (not in Section 5). Both benchmark scripts take `--plots-only`. New figures use the validated default palette from the dataviz skill; the Phase 1 figures keep their colours.

- (Phase 3) The app draws the **compacted** de Bruijn graph (each non-branching path is one edge, nodes placed in genome order, error paths in orange) instead of the raw graph, because the raw phiX174 graph always has over 5,000 nodes and the "under about 200 nodes" rule in Section 7 would never allow a drawing. Same 200-node limit applies to the compacted graph. Built from `compress_paths`, no networkx.
- (Phase 3) `assembly.csv` has a `min_count` column (not in the Section 7 column list): 2 for the original de Bruijn runs, 3 for the new experiment, `NA` for greedy. The other assembly figures use min count 2 only.
- (Phase 3) `tests/test_app.py` uses Streamlit's `AppTest` so "every page loads" is part of pytest.
- (Phase 3) The live Mapping and Assembly pages use phiX174 and SARS-CoV-2 only; the Alignment page caps inputs at 30 letters. The Benchmarks page shows all 6 figures.
- (Phase 3) Corrections to earlier notes: the E. coli misses occur 2 to 8 times (not 3 to 8; Phase 1 had checked only 6 of the 22), and E. coli accuracy at 5% errors is 97.05% (0.9705 in `mapping.csv`; the Phase 1 log rounds it to 97.1%).

- (Phase 4) Band half-width w = 10: the window is the candidate ±10, so a wider band adds nothing at the edges, and reads with indels drift by their net indel count (usually 0 to 2). Banded scored lower than full on 0 of 539 phiX174 reads with 1% indels.
- (Phase 4) Repeat-aware mapping aligns at most N = 10 tied candidates (E. coli repeats in our sample have at most 8 copies). Places within 5 bp are merged. Start, score and `ops` still come from the lowest top-voted candidate, so old accuracy and op counts cannot change; the extra alignments go in `extra_ops`. `ambiguous` is a property of `MapResult` (2 or more positions), not a stored field. All seed-and-extend rows in `mapping.csv` now use `max_candidates = 10`; naive and KMP get their positions from their exact hit list.
- (Phase 4) The simulator's 4th positional parameter is renamed `error_rate` -> `sub_rate` (all callers pass it by position); `ins_rate` and `del_rate` are keyword-only. Indel reads draw their start from [0, n - L - L/2] to leave room for deletions. Indel files are named `<genome>_cov10_sub0.01_indel<r>.csv`; the 0% point reuses the err0.01 file.
- (Phase 4) `mapping.csv` gains columns `indel_rate, correct, ambiguous, wrong, unmapped, extra_ops` and methods `seed_extend_banded`; new file `ecoli_ambiguous_check.csv`. The two Version 1 mapping figures filter to `indel_rate == 0` and the old methods and came out byte-identical. The per-run time limit in the mapping script is now 120 s (was 300 s); no run hit it.
- (Phase 4) Exact SCS instances: read length random in 40 to 60, R distinct starts, window max(R·L/4, L + 2R) letters (the user's R·L/4, with a floor so small R still has R distinct starts). Planted repeats: 2 or 3 copies of L + 10 letters, one per equal slot of the window. 40 instances for R up to 16; R = 18 and 20 run as many as fit in about 2 minutes (at least 3). (Cleanup: now fixed counts, phiX174 7 and 3, planted repeats 30 and 30; the repeats genome is at least 4·(L + 10) letters so three copies always fit, and the repeats kind has its own random stream, seed 43.) R is capped at 20: R = 22 is estimated at about 6 minutes per instance and about 740 MB of tables. The DP tables are `array('i')` (4 bytes per entry) instead of lists.
- (Phase 4) `greedy_scs` = remove contained reads, then the Phase 2 `greedy_assemble` with minimum overlap 1, then concatenate the contigs. Phase 2 `greedy_assemble` is unchanged.
- (Phase 4) The app's Mapping page shows `ops + extra_ops` as "Operations", since it runs with `max_candidates = 10`.
- (Phase 4) Section 8 changed: 3 to 6 commits per phase (Phase 4 used 6, as the user asked). Section 0 rule 4 and Section 3 reworded ("MVP" wording removed); indels moved out of "Out of scope".

- (Cleanup) Report notes and presentation use the correct / ambiguous / wrong / unmapped split as the headline mapping metric; the Version 1 `accuracy` column stays in `mapping.csv` and is mentioned once. The app's Mapping page still shows "Accuracy" first; that is left for the Phase 5 redesign.

- (Phase 5) Plotly added to `requirements.txt`: interactive charts with hover values and the de Bruijn toy graph; matplotlib stays for the benchmark figures and the compacted graph. Streamlit must be 1.45 or newer (`st.navigation` sections, fragments with `run_every`, `width="stretch"`).
- (Phase 5) Pages live in `app/views/`, not `app/pages/`: Streamlit treats a `pages/` folder as an old-style multipage app and would list every file twice.
- (Phase 5) Tracers are in `src/genomelens/tracers/`, not in `app/`, so they are importable and tested like the algorithms. They copy each algorithm's loop rather than add hooks to it, so the algorithm files stay untouched; the seed tracer and the toy pages call the real `smith_waterman`, `find_overlaps` and `build_graph` where no step-by-step view is needed.
- (Phase 5) The 7 Version 1 app tests are replaced (the pages they tested are gone); their checks moved to the new pages, including the ACGT vs AGT sandbox (score 5, `A-GT`).
- (Phase 5) Naive and KMP steppers are stacked, not side by side: 40 or more letter cells do not fit in half the screen.
- (Phase 5) DNA and reads page: a 60, 90 or 120 letter strip (default 90) instead of a fixed 120, so the reads fit on a laptop screen.
- (Phase 5) `.streamlit/config.toml` is at the repo root, because Streamlit reads it from the folder it is started in; the README says to run from the repo root. It also turns off the log warning for widget values set by the demo presets, which is intended.
- (Phase 5) Demo presets: a sidebar button stores the preset name; the app switches to the page and writes the values into session state before any widget is drawn.
- (Phase 5) The assembly lab runs greedy on every setting (also SARS-CoV-2 at 30x, which the Phase 2 benchmark grid left out): the slowest case takes 1.8 s and is cached.
- (Phase 5) The default page is served at `/`, not `/start`.
- (Phase 5) The dev-server launch file used with Claude Code (`.claude/launch.json`) is kept outside the repo.
- (Deployment, 2026-12-23) At the user's request the dashboard is prepared for Streamlit Community Cloud (branch `master`, main file `app/streamlit_app.py`, Python 3.12). The two genomes that run live, phiX174 and SARS-CoV-2 (about 36 KB together), are committed, and `app/streamlit_app.py` adds `src/` to the import path because the cloud installs only `requirements.txt`.

- (Phase 6) React replaces "Streamlit only" at the user's request. The Streamlit app is kept because its cloud deployment depends on it.
- (Phase 6) Python runs in the browser through Pyodide instead of behind a server, so the site can be hosted anywhere for free and shows the project's own code. Cost: about 14 MB of files and a few seconds the first time. Runs are slower than desktop Python; the site shows operation counts next to times.
- (Phase 6) `web/public/pyodide/` is copied from the npm package at build time by a small plugin in `vite.config.ts` and is not committed.
- (Phase 6) The greedy toy uses a read every 2 letters, not every letter, so all pieces fit on the screen.
- (Phase 6) Colours checked with a colour-blindness validator; charts also have direct labels and a table view.
- (Phase 6) Commits go without a Claude co-author line, as the user prefers. Stage files by name: `GenomeLens_Project_Report.pdf` in the root is the user's and is not committed.

- (Phase 7) A step called "How do you know how far to jump?" was tried with three buttons (slide 1, 2, or past) and replaced at the user's request by a plain comparison of KMP's jump and naive's.
- (Phase 7) Text size uses clamp(16px, 2.3vh, 18px), so 1280 x 720 still fits every step after the size increase.
- (Phase 7) The old tag `streamlit-dashboard-v5` (local only) marks the Phase 5 master, kept so the Streamlit version can be checked out.

### Known issues
- E. coli seed-and-extend accuracy is 98.9% even on error-free reads. Checked: the 22 misses are reads that occur 2 to 8 times exactly in the genome (repeats such as rRNA operons), so the true position cannot be told apart; the tie rule picks the lowest. This is expected, not a bug. Since Phase 4 these reads are reported as ambiguous.
- Wall-clock times in `mapping.csv` are noisy (pure Python on a laptop, other programs running). Use `total_ops` for comparisons between methods.

- de Bruijn with 1% errors gives N50 of only 165 to 448, and is worse at 30x than at 10x (see Phase 2 log). The fixed count-of-2 filter lets repeated errors through at high coverage; bubble removal is out of scope.
- With k = 21 on SARS-CoV-2 30x the graph has one more edge than a simple path (29,866 nodes, 29,866 edges), so a 20-mer repeats. Hierholzer still finds an Eulerian path; it covers the genome (100% genome fraction), but with repeats an Eulerian path is not guaranteed to be in the true order.

- (Phase 4) The mapping benchmark takes 6 to 8 minutes in total and the exact SCS benchmark 40 to 50 minutes (after the cleanup's larger repeats grid). The slowest single SCS instance took 95 s on the fresh-clone run. Every single run stays under about 2 minutes; the longest exact SCS instance took 74.5 s.
- (Phase 4, fixed in the cleanup) The planted-repeats SCS kind had only 1 instance at R = 10 and none below; its genome is now long enough for 3 copies at every R.

- (Phase 5) `pytest` now takes about 1.5 minutes, most of it the dashboard tests that run the whole app (presets).

### Ideas for later (not built yet)
- Reverse-complement handling.
- Affine gap penalties, and a band that widens automatically when the banded score looks too low.
- Assembly on reads with indels.
- Branch and bound for exact SCS, to go past R = 20.
- Real SRA reads.
- Tip and bubble removal in the de Bruijn graph.
- A coverage-aware k-mer filter (for example a minimum count that scales with coverage). Phase 3 showed min count 3 at 30x raises N50 18 to 47 times; choosing the threshold from coverage automatically is the next step.
- A minimum contig length (for example 200 bp) when reporting stats, as real assemblers do.
- A guided tour mode that plays the demo presets in order.
- Let visitors paste their own short genome and follow it through all six chapters.
- A race view: two methods on the same input, playing side by side in step.
- Links that carry the settings, so a demo state can be shared or bookmarked.
- A short quiz at the end of each chapter.
