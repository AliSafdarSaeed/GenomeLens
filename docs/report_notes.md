# GenomeLens: report notes

Material for the written document. Every number comes from `results/benchmarks/*.csv` or from a run recorded in `CLAUDE.md` (Section 9). Figures are in `results/figures/`.

---

## 1. Problem and motivation

DNA is a long string over the letters A, C, G and T. A genome is the full DNA of an organism, from a few thousand to billions of letters. Sequencing machines cannot read a genome end to end. They produce many short random snippets called **reads** (here 100 letters each), and a small fraction of the letters in each read are wrong.

Two jobs follow:

1. **Read mapping.** A reference genome exists. For each read, find where it came from, even if it has a few errors. This is approximate string matching at scale.
2. **Genome assembly.** No reference exists. Rebuild the genome from the reads alone by stitching together their overlaps.

Both jobs are classic algorithm problems. Mapping is string matching and dynamic programming, made fast with hashing. Assembly is a graph problem whose general form (Shortest Common Superstring) is NP-hard. GenomeLens implements both families from scratch in Python, runs them on real genomes with simulated reads, and compares them on how many reads they place correctly, assembly quality, run time and operation counts.

The project has two versions. Version 1 built the pipeline: data, five mapping methods, two assemblers, benchmarks and a demo app. Version 2 adds four improvements, each with tests, a benchmark and a figure: an exact Shortest Common Superstring solver to measure greedy against the true optimum (Section 4.10), banded Smith-Waterman (4.8), insertion and deletion errors in the simulated reads (Section 3), and repeat-aware mapping that reports ambiguous reads (4.9). With the new options switched off, every Version 1 number reproduces exactly.

## 2. Background

- **Read:** a string of fixed length L = 100 copied from the genome, possibly with substitution errors and (Version 2) inserted or deleted letters.
- **Coverage:** how many reads cover each genome position on average: coverage = R·L / n for R reads and genome length n.
- **k-mer:** any substring of length k.
- **Mapping outcome (the headline mapping metric):** each read is *correct* (one best place, within ±5 bp of the truth), *ambiguous* (two or more places tie for the best score and the truth is one of them), *wrong* (mapped, but the truth is not among the best places) or *unmapped* (no hit). The four shares add up to 100%, and "correct" is the main number we quote.
- **Version 1 metric:** Version 1 reported a single accuracy, the share of reads whose one reported start (the lowest of the top-voted candidates) is within ±5 bp of the truth. It is still in `mapping.csv` as the `accuracy` column, but it hides repeats: a read from a repeat counts as right or wrong depending on which copy the tie rule happened to pick. `correct` is usually equal to it or lower (lucky guesses become "ambiguous"), but it can be higher. On E. coli at 5% errors, `correct` is 97.75% against 97.05%: with errors, the lowest top-voted candidate is sometimes a weaker spot, and aligning every tied candidate finds a better-scoring place that is the true one.
- **Contig:** a contiguous piece of assembled sequence. **N50:** the largest length L such that contigs of length at least L contain at least half of the assembled letters. Higher is better.
- **Genome fraction:** the percentage of reference positions covered by exact 15-mer hits from the contigs.

## 3. Data

Four reference genomes downloaded from NCBI with the E-utilities `efetch` endpoint (`scripts/download_genomes.py`). All lengths matched the expected values exactly and no file contained letters other than A, C, G and T.

| Short name | Accession | Length (bp) | Used for |
|---|---|---|---|
| phiX174 | NC_001422.1 | 5,386 | every algorithm |
| SARS-CoV-2 | NC_045512.2 | 29,903 | main demo genome |
| lambda phage | NC_001416.1 | 48,502 | medium test |
| E. coli K-12 MG1655 | NC_000913.3 | 4,641,652 | mapping speed only |

**Read simulator** (`src/genomelens/simulate.py`, written by us). Reads are 100 letters, forward strand only, with uniform random starts. Each letter is replaced by a different random letter with probability equal to the error rate. Every read is saved with its true start, so every mapping outcome can be scored exactly. Grid: coverage 10x and 30x, error rates 0%, 1%, 2% and 5%, seed 42. For example SARS-CoV-2 at 10x has 2,991 reads. E. coli gets a fixed sample of 2,000 reads per error rate.

**Indels (Version 2).** The simulator also takes an insertion rate and a deletion rate. The read is built letter by letter: at each step one random draw decides between a deletion (skip a genome letter), an insertion (add a random letter) or a copy (then the usual substitution draw), until the read has exactly 100 letters. The true start is the genome position of the first copied letter. When both indel rates are 0 the simulator makes exactly the same random draws as before, and all 28 old read files came out byte for byte identical. New files: phiX174, SARS-CoV-2 and lambda at 10x with 1% substitutions plus 0.5% or 1% indels, split evenly between insertions and deletions (for example SARS-CoV-2 at 1% indels: 1,477 insertions and 1,497 deletions over 2,991 reads). The 0% indel point is the existing 1% substitution file.

## 4. Algorithms

n = genome length, m = read length, R = number of reads, L = read length, k = k-mer length.

### 4.1 Naive exact search (string matching)

Try every shift of the read along the genome and compare letters until a mismatch.

```
for i in 0 .. n-m:
    j = 0
    while j < m and T[i+j] == P[j]: j += 1
    if j == m: report i
```

Time O(n·m) worst case, O(1) extra space. On random-looking DNA a mismatch usually comes within one or two letters, so in practice it behaves almost linearly (see Section 7.1).

### 4.2 Knuth-Morris-Pratt (string matching)

Precompute the prefix function π, where π[q] is the length of the longest proper prefix of P[0..q] that is also a suffix of it. During the scan, on a mismatch after q matched letters, fall back to π[q-1] instead of restarting, so the text pointer never moves backwards.

```
q = 0
for i in 0 .. n-1:
    while q > 0 and P[q] != T[i]: q = π[q-1]
    if P[q] == T[i]: q += 1
    if q == m: report i-m+1; q = π[q-1]
```

Time O(n + m) (amortised: q goes up at most n times in total, so it can only go down at most n times). Space O(m). Our comparison counts include building π.

### 4.3 Smith-Waterman local alignment (dynamic programming)

Best-scoring local alignment of strings a and b with match +2, mismatch -1, gap -1.

```
H[i][0] = H[0][j] = 0
H[i][j] = max(0, H[i-1][j-1] + s(a_i, b_j), H[i-1][j] - 1, H[i][j-1] - 1)
trace back from the highest cell until a 0 (prefer diagonal, then up, then left)
```

Time and space O(|a|·|b|). Check: `ACGT` vs `AGT` gives score 5 and the alignment `ACGT` / `A-GT`.

### 4.4 k-mer index (hashing)

A dictionary from every 12-mer of the genome to the list of positions where it occurs. Build time O(n) insertions (each hashes a k-letter key), space O(n). For E. coli: 4,641,641 k-mers, 3,478,960 distinct, built in 10.6 s.

### 4.5 Seed-and-extend (hashing + dynamic programming)

```
votes = {}
for each non-overlapping 12-letter seed of the read at offset o:
    for each position p of the seed in the index: votes[p - o] += 1
if no votes: unmapped
c = candidate with most votes (ties: lowest position)
align the read to genome[c-10 : c+m+10] with Smith-Waterman
start = window start + genome-side alignment start - read-side alignment start
```

Time per read: m/k = 8 lookups, plus the votes, plus a 100 × 120 Smith-Waterman table (12,000 cells), independent of genome size. Space O(m²) per read for the table, plus the index.

### 4.8 Banded Smith-Waterman (dynamic programming, Version 2)

The seed vote already says which diagonal the read should lie on: read letter i should line up with window letter i + d, where d is the candidate's offset in the window. A good alignment can only drift off that diagonal by the read's net number of insertions minus deletions. So we fill only the cells with |j - i - d| <= w and treat every cell outside the band as 0 (safe for local alignment, whose floor is 0 anyway).

```
for i in 1 .. |a|:
    for j in max(1, i+d-w) .. min(|b|, i+d+w):
        H[i][j] = max(0, H[i-1][j-1] + s(a_i, b_j), H[i-1][j] - 1, H[i][j-1] - 1)   # outside the band = 0
```

Each row is stored as an array of 2w + 1 cells. Time and space O(m·w) instead of O(m·(m + 20)). With w = 10 that is at most 100 × 21 = 2,100 cells per read instead of 12,000. w = 10 is enough because the window itself is the candidate ±10, and a read with indels drifts by its net indel count (usually 0 to 2 at 1% indels). Tests check that a band wider than the table gives exactly the full result on 100 random pairs, and that banded and full give the same score on reads with indels.

### 4.9 Repeat-aware seed-and-extend (hashing + dynamic programming, Version 2)

Version 1 took the single top-voted candidate (lowest position on a tie). A read from a repeat then gets one of its copies silently, and is counted wrong when that copy is not the true one. Version 2 aligns every candidate tied on the top vote count (lowest first, at most N = 10) and keeps every place that reaches the best alignment score:

```
tied = candidates with the top vote count, sorted, first 10
for c in tied: align the read around c (full or banded)
positions = starts whose score equals the best score, merged when within 5 bp
ambiguous = len(positions) >= 2
```

The reported start, score and op count still come from the lowest top-voted candidate, exactly as in Version 1, so Version 1 results cannot change; the extra alignments are counted separately as `extra_ops`. N = 10 covers every repeat in our E. coli sample (at most 8 copies) and bounds the extra cost at 10 alignments per read. For naive and KMP the list of exact hits gives the positions for free.

### 4.10 Exact Shortest Common Superstring by dynamic programming (Held-Karp, Version 2)

To measure how good greedy really is we need the true optimum. First drop duplicate reads and reads contained in another read (checked with our KMP). Then compute ov[i][j], the longest suffix of read i that is a prefix of read j (with a prefix function on b + separator + a). The shortest superstring of an ordering is the total length minus the overlaps between neighbours, so we want the ordering with the largest total overlap: a maximum-weight Hamiltonian path, solved with the Held-Karp subset DP.

```
dp[{i}][i] = 0 for every read i
for each subset S, for each last read i in S with dp[S][i] defined:
    for each read j not in S:
        dp[S + {j}][j] = max(dp[S + {j}][j], dp[S][i] + ov[i][j])    # remember the parent
best = max over i of dp[all][i]; follow parents back to get the order
superstring length = sum of read lengths - best
```

Time O(2^R·R²), space O(2^R·R): there are R·2^(R-1) reachable (subset, last) states (10,485,760 at R = 20), and each tries up to R next reads. The tables are flat integer arrays indexed by subset·R + last, about 168 MB at R = 20. Greedy (Section 4.6 with minimum overlap 1, after the same containment step) is the comparison.

### 4.6 Greedy overlap assembly (greedy, approximation for an NP-hard problem)

Merge the two reads with the largest suffix-prefix overlap (at least 20 letters), repeat until no overlap of 20 or more is left. We do it on reads:

```
drop duplicate reads
find every overlap a -> b of length >= 20
sort overlaps from largest to smallest
for each overlap a -> b in that order:
    if a has no successor, b has no predecessor and a, b are not already in one chain (union-find):
        link a -> b
spell each chain into a contig
```

**Complexity, both ways.** The two versions find exactly the same overlaps, so they produce the same contigs. They differ only in how overlaps are found.

- **Naive all-pairs version.** Check all R·(R-1) ordered pairs. For one pair, testing every offset letter by letter costs O(L²); with a KMP-style prefix-function test on b + a it costs O(L). So finding overlaps takes **O(R²·L)** (O(R²·L²) if done letter by letter), then O(E log E) to sort E overlaps.
- **Prefix-indexed version (what we ran).** Any overlap of 20 or more letters must begin with the other read's first 20 letters. So we put every read's 20-letter prefix in a dictionary, and for each read a and each of its L-20 offsets we look up `a[o:o+20]` and verify only the reads that come back. That is R·(L-20) lookups plus one check per candidate, about **O(R·L·c)**, where c is the average number of reads sharing a 20-letter prefix (around the coverage on a genome without long repeats). In the worst case, for example when all reads are equal, every lookup returns every read and it is O(R²·L) again.

Measured (error-free reads, after dropping duplicates):

| Reads | Unique reads | All-pairs offset checks R·(R-1)·(L-20) | Checks done with the index | Ratio | Time to find overlaps |
|---|---|---|---|---|---|
| phiX174 10x | 508 | 20,604,480 | 3,934 | 5,238 × fewer | 0.03 s |
| phiX174 30x | 1,372 | 150,480,960 | 28,237 | 5,329 × fewer | 0.16 s |
| SARS-CoV-2 10x | 2,839 | 644,566,560 | 21,604 | 29,836 × fewer | 0.19 s |

Every check done with the index was a real overlap (3,934 checks gave 3,934 overlaps, and so on), because on error-free reads a matching 20-letter prefix almost always extends to a full overlap. All-pairs on SARS-CoV-2 10x would be 8,057,082 ordered pairs; in pure Python that is tens of minutes per run, against under a second here. The point for the report: the index makes overlap finding fast, but it does not make the problem easier. The hard part of Shortest Common Superstring is choosing the merge order (Section 5), and greedy still makes that choice heuristically.

### 4.7 de Bruijn graph assembly with Hierholzer's algorithm (graphs)

```
count every k-mer in the reads; drop k-mers seen fewer than min_count times (default 2)
nodes = (k-1)-mers; each kept k-mer is an edge prefix -> suffix
if the graph has an Eulerian path (degree check + weak connectivity):
    walk it with Hierholzer's algorithm and spell one sequence
else:
    spell every maximal non-branching path as a contig
```

Hierholzer: follow unused edges until stuck, then back up and splice in detours. Every edge is pushed and popped once, so it is O(V + E). Building the graph is O(R·L) k-mer insertions; space O(V + E). Default k = 31 (21 to 41 tested).

## 5. NP-hardness: exact vs greedy Shortest Common Superstring

If reads are error-free and come from one genome, assembly can be stated as: find the shortest string that contains every read as a substring. This is the **Shortest Common Superstring (SCS)** problem, which is NP-hard (Gallant, Maier and Storer, 1980). In graph form each read is a vertex and each overlap a weighted edge, and the best merge order is a maximum-weight Hamiltonian path, a close relative of the Travelling Salesman Problem. No polynomial-time exact algorithm is known.

**What exact costs.** We solved SCS exactly with the Held-Karp DP (Section 4.10) on read sets cut from phiX174. The time grows as 2^R, as the analysis predicts (figure `scs_runtime_vs_reads.png`):

| Reads R | DP states | Median exact time | Median greedy time |
|---|---|---|---|
| 10 | 5,120 | 0.015 s | 0.002 s |
| 12 | 24,576 | 0.084 s | 0.003 s |
| 14 | 114,688 | 0.44 s | 0.004 s |
| 16 | 524,288 | 3.0 s | 0.005 s |
| 18 | 2,359,296 | 14.6 s | 0.006 s |
| 20 | 10,485,760 | 70.6 s | 0.009 s |

Each extra read roughly doubles the work, so R = 22 would take about 6 minutes per instance and R = 30 about 2 days. A real genome has thousands to millions of reads, so exact SCS is out of the question and assemblers must use heuristics.

**How good greedy is** (figure `scs_greedy_ratio.png`, ratio = greedy length / optimal length):

- **phiX174 windows:** greedy found the optimal length on **all 290 instances** (R = 4 to 20). phiX174 has almost no repeats longer than a few letters, so the largest overlap is always a safe merge. This is the honest finding: on repeat-free data greedy is as good as exact.
- **Random genome with planted repeats** (2 or 3 exact copies of a segment 10 letters longer than the read): greedy was optimal on 234 of 340 instances; the mean ratio was 1.020 and the worst 1.201 (R = 16). The gap grows with R: greedy was optimal on 39 of 40 instances at R = 4 but only 13 of 30 at R = 20, and the mean ratio rose from 1.002 to about 1.04. The repeat makes several merges look equally good, greedy commits to one and cannot undo it. To fit three repeat copies at every R, these genomes are at least 4·(L + 10) letters (200 to 300), so at small R the reads cover the genome less than once and leave little to get wrong.
- **Adversarial family** c(ab)^k, (ba)^k, (ab)^k c: greedy first merges the two (ab)-rich reads on their big overlap and then cannot use the c's. Its length is 4k + 2 against an optimum of 2k + 4, so the ratio is 1.00, 1.25, 1.40, 1.50 ... 1.75 for k = 1 to 10 and tends to 2. Both lengths were checked against brute force over all orderings.

So greedy has no constant-factor-1 guarantee: it can be up to about 2 times worse (the best proven bound for greedy is 3.5, and it is conjectured to be 2), but on realistic reads it is usually optimal and thousands of times faster.

**Why repeats are the hard part.** Without repeats, each read has one clear best successor and the greedy choice is right. With a repeat longer than the overlap, several reads have equally good successors and the order through the repeat is ambiguous. The shortest superstring is not even guaranteed to be the true genome: SCS compresses repeats, while the real genome keeps both copies.

**The de Bruijn route.** Turning reads into k-mers and asking for a path that uses every edge once makes the problem an **Eulerian path**, which Hierholzer solves in linear time. But this only moves the difficulty: when a repeat is longer than k, the graph has several Eulerian paths and only one of them is the genome. Our data shows this:

- **k = 21 repeat loop.** SARS-CoV-2 at 30x, error-free, k = 21: the graph has 29,866 nodes and 29,866 edges. A simple path would have one edge fewer than nodes, so one extra edge means a repeated 20-mer that closes a loop. Hierholzer still found an Eulerian path and the result covers 99.98% of the genome, but with a loop an Eulerian path is not guaranteed to go through it in the true order. At k = 31 and k = 41 the graph is a simple path (29,859 nodes, 29,858 edges at k = 31) and the output is one 29,888 bp sequence.
- **Repeats in mapping.** On error-free E. coli reads, Version 1 seed-and-extend placed 22 of 2,000 reads at the wrong spot. All 22 occur several times in the genome (repeats such as the rRNA operons), so every copy is an equally good answer. Version 2 reports these reads as ambiguous instead of guessing (Section 7.3).

## 6. Experimental setup

- Machine: a Windows 10 laptop, Python 3.12, pure Python (no NumPy in the algorithms). Times are wall-clock and noisy; operation counts are machine-independent and are the main measure.
- **Operation counts:** letter comparisons for naive and KMP (including KMP's prefix function), index lookups plus Smith-Waterman cells for seed-and-extend, k-mers inserted for the index build.
- **Mapping:** 10x read files. Naive and KMP run on a fixed sample of 200 reads per genome and error rate (seed 42); seed-and-extend on all reads. Naive and KMP are skipped on E. coli. A read's mapped start for an exact matcher is its lowest exact hit. Output: `results/benchmarks/mapping.csv`.
- **Worst case for naive vs KMP:** genome `A` × n, read `A` × (m-1) + `C`, n from 1,000 to 50,000, m in {25, 50, 100}. Output: `mapping_worst_case.csv`.
- **Assembly:** greedy on phiX174 10x and 30x and SARS-CoV-2 10x; de Bruijn (k = 31, min count 2) on phiX174, SARS-CoV-2 and lambda at 10x and 30x; error rates 0% and 1%; k in {21, 31, 41} on SARS-CoV-2 30x; and de Bruijn with min count 3 on the three 30x, 1% error runs. Output: `assembly.csv` (25 runs, each under 1 s).
- **Version 2 mapping:** every seed-and-extend run aligns up to 10 tied candidates. `seed_extend_banded` (w = 10) runs on the same 16 files as `seed_extend`. On the indel files (phiX174, SARS-CoV-2, lambda; 1% substitutions plus 0.5% or 1% indels) we run KMP (200-read sample), seed-and-extend and banded seed-and-extend. New columns in `mapping.csv`: `indel_rate`, `correct`, `ambiguous`, `wrong`, `unmapped`, `extra_ops`. For every ambiguous or previously missed E. coli read, `ecoli_ambiguous_check.csv` compares the number of tied places with the number of exact copies found by KMP.
- **Version 2 exact SCS:** read length 40 to 60 (random per instance), R distinct starts in a window of R·L/4 letters (about 4x coverage), seed 42. R = 4 to 16 with 40 instances each. For phiX174, R = 18 and 20 use 7 and 3 instances (what fitted in about 2 minutes per R on the first run, now fixed so reruns give the same rows). The planted-repeats kind uses a genome of max(R·L/4, 4·(L + 10)) letters, its own random stream (seed 43) and a fixed 40 instances up to R = 16 and 30 at R = 18 and 20. Plus the adversarial family for k = 1 to 10. Output: `scs_exact.csv`.

## 7. Results

### 7.1 Mapping

Share of reads **correct** (%), from `mapping.csv`, by substitution error rate; in brackets what the rest of the reads are (figures `mapping_outcome_split.png` and `mapping_accuracy_vs_error_rate.png`):

| Genome | Method | 0% | 1% | 2% | 5% |
|---|---|---|---|---|---|
| phiX174 | naive = KMP | 100.0 | 37.0 (rest unmapped) | 14.5 (rest unmapped) | 0.0 (all unmapped) |
| phiX174 | seed-and-extend | 100.0 | 100.0 | 100.0 | 100.0 |
| SARS-CoV-2 | naive = KMP | 100.0 | 32.0 (rest unmapped) | 13.5 (rest unmapped) | 0.5 (rest unmapped) |
| SARS-CoV-2 | seed-and-extend | 100.0 | 100.0 | 99.97 (0.03 unmapped) | 99.77 (0.23 unmapped) |
| lambda | naive = KMP | 100.0 | 36.5 (rest unmapped) | 14.5 (rest unmapped) | 0.0 (all unmapped) |
| lambda | seed-and-extend | 100.0 | 100.0 | 100.0 | 99.90 (0.10 unmapped) |
| E. coli | seed-and-extend | 98.20 (1.80 ambiguous) | 98.10 (1.90 ambiguous) | 98.55 (1.45 ambiguous) | 97.75 (2.05 ambiguous, 0.15 wrong, 0.05 unmapped) |

- No method put a read in the wrong place on the three small genomes, and no read there was ambiguous: every read that is not correct is unmapped.
- Naive and KMP give identical answers (they are both exact). Their share of correct reads is close to the chance that a read has no errors at all: 0.99^100 = 36.6% at 1%, 0.98^100 = 13.3% at 2%, 0.95^100 = 0.6% at 5%.
- Seed-and-extend tolerates errors because only one of its eight 12-letter seeds needs to be error-free to find the right place, and Smith-Waterman then handles the mismatches.

Operations per read on error-free reads (figure `mapping_ops_vs_genome_size.png`):

| Genome | Naive | KMP | Seed-and-extend |
|---|---|---|---|
| phiX174 (5,386) | 7,227 | 6,835 | 12,005 |
| SARS-CoV-2 (29,903) | 40,846 | 37,905 | 12,008 |
| lambda (48,502) | 64,854 | 60,524 | 12,008 |
| E. coli (4,641,652) | skipped | skipped | 12,008 |

KMP grows linearly with genome size (about 1.27 comparisons per genome letter on all three genomes), as O(n + m) predicts. Seed-and-extend is flat: its cost depends on the read, not the genome, once the index is built. On real DNA naive is only 6 to 8% more expensive than KMP, because mismatches come early.

**Worst case** (figure `mapping_worst_case.png`, `mapping_worst_case.csv`): on genome `A...A` with read `A...AC`, naive does exactly (n-m+1)·m comparisons and KMP does about 2n for every m. At n = 50,000, m = 100: naive 4,990,100 comparisons (1.02 s), KMP 100,098 (0.02 s), about 50 times fewer. This is the input where the O(n·m) vs O(n + m) gap in the textbook analysis actually shows; on real genomes the gap is small.

### 7.2 Assembly

From `assembly.csv` (figures `assembly_greedy_vs_debruijn.png`, `assembly_effect_of_k.png`, `assembly_effect_of_errors.png`):

| Genome, coverage | Errors | Greedy: contigs / N50 | de Bruijn k = 31: contigs / N50 |
|---|---|---|---|
| phiX174 10x | 0% | 1 / 5,376 | 5 / 3,514 |
| phiX174 10x | 1% | 239 / 153 | 30 / 448 |
| phiX174 30x | 0% | 1 / 5,379 | 1 / 5,376 (Eulerian) |
| phiX174 30x | 1% | 574 / 160 | 83 / 168 |
| SARS-CoV-2 10x | 0% | 3 / 19,059 | 21 / 3,225 |
| SARS-CoV-2 10x | 1% | 1,335 / 155 | 156 / 423 |
| SARS-CoV-2 30x | 0% | not run | 1 / 29,888 (Eulerian) |
| SARS-CoV-2 30x | 1% | not run | 480 / 193 |
| lambda 10x | 0% | not run | 41 / 2,282 |
| lambda 10x | 1% | not run | 274 / 400 |
| lambda 30x | 0% | not run | 1 / 48,496 (Eulerian) |
| lambda 30x | 1% | not run | 841 / 165 |

- **Error-free:** at 30x de Bruijn rebuilds each genome as one sequence through Hierholzer's algorithm (a few bp short at the ends, because the first and last k-mers are seen by fewer reads). At 10x greedy holds together better than de Bruijn, because a 20-letter overlap between two reads is enough for greedy, while de Bruijn needs every 31-mer to be seen at least twice.
- **1% errors, greedy:** greedy needs exact overlaps, so every error breaks a chain. N50 drops to 153 to 160.
- **Genome fraction** stays between 98.63% and 99.99% in every run. Errors break contiguity, but the pieces still cover the genome.
- All runs take under 1 s (greedy 0.02 to 0.25 s, de Bruijn 0.02 to 0.85 s).

**The 30x error effect.** With 1% errors and the default filter (min count 2), de Bruijn does *worse* at 30x than at 10x: N50 is 400 to 448 at 10x but 165 to 193 at 30x, and the number of contigs grows (phiX174 30 at 10x, 83 at 30x). The reason: an error k-mer passes the filter if two reads carry the same wrong letter at the same place. At 30x each position is covered by about 30 reads, so about 0.3 errors land on it, and the same wrong letter appearing twice becomes common enough to leave dozens of bubbles in the graph. At 10x (about 0.1 errors per position) it is roughly ten times rarer.

**Min count 3 experiment.** Raising the filter to 3 on the same 30x, 1% error reads:

| Genome 30x, 1% errors | min count 2: contigs / N50 | min count 3: contigs / N50 | Genome fraction (count 3) |
|---|---|---|---|
| phiX174 | 83 / 168 | 3 / 2,949 | 99.16% |
| SARS-CoV-2 | 480 / 193 | 11 / 5,299 | 99.93% |
| lambda | 841 / 165 | 18 / 7,831 | 99.96% |

N50 goes up 18 to 47 times while genome fraction barely moves. At 30x a true 31-mer is seen about 21 times (30 × 70 / 100), so a threshold of 3 removes almost no true k-mers while removing most repeated errors. The lesson: the right threshold depends on coverage.

**Effect of k** (SARS-CoV-2 30x): error-free, k = 21, 31 and 41 all give one sequence (29,886 / 29,888 / 29,888 bp). With 1% errors a larger k helps: N50 124 / 193 / 269 and contigs 676 / 480 / 343 for k = 21 / 31 / 41. A longer k-mer is less likely to repeat by chance, but more likely to contain an error, so on low-coverage data the trade-off would go the other way.

### 7.3 Version 2 results

**Banded Smith-Waterman** (figure `mapping_banded_vs_full.png`). Over all 22 seed-and-extend conditions (4 genomes × 4 substitution rates, plus 3 genomes × 2 indel rates):

| | Full table | Banded, w = 10 |
|---|---|---|
| Operations per read | 11,979 to 12,008 | 2,103 to 2,108 |
| Time per read | 3.0 to 5.3 ms | 1.0 to 1.9 ms |
| Outcome split (correct / ambiguous / wrong / unmapped) | | identical in all 22 conditions |

That is 5.7 times fewer cells and 2.7 to 4.2 times less time (median 3.2 times); the time gain is smaller than the cell gain because seed lookup, voting and the per-read setup cost the same in both, and a banded cell needs a little more index arithmetic. In an earlier check on 539 phiX174 reads with 1% substitutions and 1% indels, the banded score was lower than the full score on 0 reads.

**Indels** (figure `mapping_accuracy_vs_indels.png`), % of reads correct, all with 1% substitutions (every other read is unmapped; none is ambiguous or wrong):

| Genome | Method | 0% indels | 0.5% indels | 1% indels |
|---|---|---|---|---|
| phiX174 | KMP | 37.0 | 21.0 | 9.0 |
| SARS-CoV-2 | KMP | 32.0 | 25.0 | 11.5 |
| lambda | KMP | 36.5 | 26.0 | 15.0 |
| all three | seed-and-extend, full or banded | 100.0 | 100.0 | 100.0 |

An exact matcher needs a read with no error of any kind, so indels push it down further. Seed-and-extend is unaffected: a 100-letter read still has error-free 12-letter seeds, and the alignment's gap moves absorb inserted and missing letters.

**Repeat-aware mapping** (figure `mapping_outcome_split.png`). On phiX174, SARS-CoV-2 and lambda no read was ambiguous at any error rate; the few non-correct reads are unmapped at 5% errors (0.23% on SARS-CoV-2, 0.10% on lambda). On E. coli:

| Errors | Correct | Ambiguous | Wrong | Unmapped |
|---|---|---|---|---|---|
| 0% | 98.20 | 1.80 | 0.00 | 0.00 |
| 1% | 98.10 | 1.90 | 0.00 | 0.00 |
| 2% | 98.55 | 1.45 | 0.00 | 0.00 |
| 5% | 97.75 | 2.05 | 0.15 | 0.05 |

- On error-free reads all **22 old misses are now ambiguous**: none was really wrong. 14 more reads, which the old lowest-position rule got right by luck, are also ambiguous, 36 in total. For **all 36** the number of tied places equals the number of exact copies of the read in the genome (2 copies: 12 reads, 3: 14, 4: 4, 5: 3, 7: 1, 8: 2).
- At 0 to 2% errors no read is wrong or unmapped: every read that is not correct is an honest "ambiguous" (1.45 to 1.90%).
- At 5% errors 0.15% of reads are wrong and 0.05% unmapped; errors can make another place score as well as or better than the true one.
- The extra cost: for example 1,044,000 extra cells on the 2,000 error-free E. coli reads (522 per read on average, a 4.3% increase).

**Exact vs greedy SCS:** see Section 5.

## 8. Limitations

- **Simulated reads only:** substitutions plus (Version 2) insertions and deletions at uniform rates, forward strand only, uniform coverage. Real reads also have reverse-complement reads, quality scores, error rates that change along the read, and coverage bias. The assemblers were run on substitution-only reads.
- **Pure Python speed:** fine for genomes up to 50 kbp; E. coli was used only for mapping speed, and its k-mer index takes 10.6 s to build. Greedy assembly of E. coli was out of scope.
- **Simple error handling in de Bruijn:** only a k-mer count filter; no tip or bubble removal.
- **Repeats:** neither mapper nor assembler can resolve repeats longer than a read (or k); see Section 5. Version 2 mapping now flags such reads as ambiguous, but still cannot tell which copy is right. It aligns at most 10 tied candidates.
- **Exact SCS** only runs up to R = 20 reads (a median 70.6 s per instance, 168 MB of tables), and on small windows, not whole genomes.
- **Genome fraction** credits every copy of a repeated 15-mer, so it can slightly over-count on repetitive genomes. It measures coverage, not correctness of order.
- **Wall-clock times are noisy**; operation counts are the reliable comparison.

## 9. Conclusion

For mapping, exact matchers fail as soon as reads have errors: the share of correct reads falls from 100% to about 35% at 1% errors and to near 0% at 5%, and every other read is unmapped. KMP's linear-time guarantee only pays off on adversarial input (50 times fewer comparisons on the worst case), while on real DNA naive is within 8% of KMP. Seed-and-extend combines hashing and dynamic programming to keep 99.77% or more of reads correct on the small genomes up to 5% errors, with no wrong placements, at a cost of about 12,000 operations per read whatever the genome size.

For assembly, both methods rebuild the test genomes almost perfectly from error-free reads. Greedy is a heuristic for an NP-hard problem and breaks under errors because it needs exact overlaps. The de Bruijn graph turns assembly into a linear-time Eulerian path problem, but repeats and errors still break it. A coverage-aware filter matters a lot: raising the minimum k-mer count from 2 to 3 at 30x raised N50 18 to 47 times. Repeats remain the core difficulty for both jobs, which is exactly where the NP-hardness of Shortest Common Superstring comes from.

Version 2 made these points measurable. The exact Held-Karp solver shows the price of optimality: 70.6 s at only 20 reads, doubling with every read. Greedy matched the optimum on all 290 repeat-free instances, fell behind on 106 of 340 instances once repeats were planted (by up to 20%), and reaches 1.75 times the optimum on the adversarial family, whose ratio tends to 2. On the mapping side, a band of w = 10 cut the alignment work 5.7 times with an identical outcome split, seed-and-extend kept 100% of reads correct with 1% indels where KMP fell to 9 to 15%, and reporting ambiguous reads showed that every E. coli read Version 1 missed was a repeat, not a mapping error.
