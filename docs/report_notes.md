# GenomeLens: report notes

Material for the written document. Every number comes from `results/benchmarks/*.csv` or from a run recorded in `CLAUDE.md` (Section 9). Figures are in `results/figures/`.

---

## 1. Problem and motivation

DNA is a long string over the letters A, C, G and T. A genome is the full DNA of an organism, from a few thousand to billions of letters. Sequencing machines cannot read a genome end to end. They produce many short random snippets called **reads** (here 100 letters each), and a small fraction of the letters in each read are wrong.

Two jobs follow:

1. **Read mapping.** A reference genome exists. For each read, find where it came from, even if it has a few errors. This is approximate string matching at scale.
2. **Genome assembly.** No reference exists. Rebuild the genome from the reads alone by stitching together their overlaps.

Both jobs are classic algorithm problems. Mapping is string matching and dynamic programming, made fast with hashing. Assembly is a graph problem whose general form (Shortest Common Superstring) is NP-hard. GenomeLens implements both families from scratch in Python, runs them on real genomes with simulated reads, and compares them on accuracy, run time and operation counts.

## 2. Background

- **Read:** a substring of the genome of fixed length L = 100, possibly with substitution errors.
- **Coverage:** how many reads cover each genome position on average: coverage = R·L / n for R reads and genome length n.
- **k-mer:** any substring of length k.
- **Mapping accuracy:** the fraction of reads whose reported start is within ±5 bp of the true start.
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

**Read simulator** (`src/genomelens/simulate.py`, written by us). Reads are 100 letters, forward strand only, with uniform random starts. Each letter is replaced by a different random letter with probability equal to the error rate. Every read is saved with its true start, so accuracy can be measured exactly. Grid: coverage 10x and 30x, error rates 0%, 1%, 2% and 5%, seed 42. For example SARS-CoV-2 at 10x has 2,991 reads. E. coli gets a fixed sample of 2,000 reads per error rate.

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

## 5. NP-hardness: repeats and Shortest Common Superstring

If reads are error-free and come from one genome, assembly can be stated as: find the shortest string that contains every read as a substring. This is the **Shortest Common Superstring (SCS)** problem, which is NP-hard (Gallant, Maier and Storer, 1980). It can be written as a graph problem: make each read a vertex and each overlap a weighted edge; the best merge order is a maximum-weight Hamiltonian path, a close relative of the Travelling Salesman Problem. No polynomial-time exact algorithm is known, so practical assemblers use heuristics; greedy is one, and it is known to give a superstring at most a constant factor longer than the optimum.

**Why repeats are the hard part.** Without repeats, each read has one clear best successor and the greedy choice is right. With a repeat longer than the overlap, several reads have equally good successors and the order through the repeat is ambiguous. Greedy then commits to one merge and cannot undo it, which can collapse two copies of a repeat into one or join the wrong flanks. The shortest superstring is not even guaranteed to be the true genome: SCS compresses repeats, while the real genome keeps both copies.

**The de Bruijn route.** Turning reads into k-mers and asking for a path that uses every edge once makes the problem an **Eulerian path**, which Hierholzer solves in linear time. But this only moves the difficulty: when a repeat is longer than k, the graph has several Eulerian paths and only one of them is the genome, and the graph cannot tell which. Our data shows this:

- **k = 21 repeat loop.** SARS-CoV-2 at 30x, error-free, k = 21: the graph has 29,866 nodes and 29,866 edges. A simple path would have one edge fewer than nodes, so one extra edge means a repeated 20-mer that closes a loop. Hierholzer still found an Eulerian path and the result covers 99.98% of the genome, but with a loop an Eulerian path is not guaranteed to go through it in the true order. At k = 31 and k = 41 the graph is a simple path (29,859 nodes, 29,858 edges at k = 31) and the output is one 29,888 bp sequence.
- **E. coli repeat misses in mapping.** The same issue hits mapping. On error-free E. coli reads seed-and-extend reaches 98.9%, not 100%. All 22 missed reads (of 2,000) occur several times in the genome: 3 reads occur 2 times, 11 reads 3 times, 2 reads 4 times, 3 reads 5 times, 1 read 7 times and 2 reads 8 times (repeats such as the rRNA operons). Every copy is an equally good answer, so the tie rule (lowest position) picks one and it is often the wrong one. No mapper can do better from the read alone.

## 6. Experimental setup

- Machine: a Windows 10 laptop, Python 3.12, pure Python (no NumPy in the algorithms). Times are wall-clock and noisy; operation counts are machine-independent and are the main measure.
- **Operation counts:** letter comparisons for naive and KMP (including KMP's prefix function), index lookups plus Smith-Waterman cells for seed-and-extend, k-mers inserted for the index build.
- **Mapping:** 10x read files. Naive and KMP run on a fixed sample of 200 reads per genome and error rate (seed 42); seed-and-extend on all reads. Naive and KMP are skipped on E. coli. A read's mapped start for an exact matcher is its lowest exact hit. Output: `results/benchmarks/mapping.csv`.
- **Worst case for naive vs KMP:** genome `A` × n, read `A` × (m-1) + `C`, n from 1,000 to 50,000, m in {25, 50, 100}. Output: `mapping_worst_case.csv`.
- **Assembly:** greedy on phiX174 10x and 30x and SARS-CoV-2 10x; de Bruijn (k = 31, min count 2) on phiX174, SARS-CoV-2 and lambda at 10x and 30x; error rates 0% and 1%; k in {21, 31, 41} on SARS-CoV-2 30x; and de Bruijn with min count 3 on the three 30x, 1% error runs. Output: `assembly.csv` (25 runs, each under 1 s).

## 7. Results

### 7.1 Mapping

Accuracy (% of reads within ±5 bp), from `mapping.csv` (figure `mapping_accuracy_vs_error_rate.png`):

| Genome | Method | 0% | 1% | 2% | 5% |
|---|---|---|---|---|---|
| phiX174 | naive = KMP | 100.0 | 37.0 | 14.5 | 0.0 |
| phiX174 | seed-and-extend | 100.0 | 100.0 | 100.0 | 100.0 |
| SARS-CoV-2 | naive = KMP | 100.0 | 32.0 | 13.5 | 0.5 |
| SARS-CoV-2 | seed-and-extend | 100.0 | 100.0 | 100.0 | 99.8 |
| lambda | naive = KMP | 100.0 | 36.5 | 14.5 | 0.0 |
| lambda | seed-and-extend | 100.0 | 100.0 | 100.0 | 99.9 |
| E. coli | seed-and-extend | 98.9 | 98.9 | 99.0 | 97.05 |

- Naive and KMP give identical answers (they are both exact). Their accuracy is close to the chance that a read has no errors at all: 0.99^100 = 36.6% at 1%, 0.98^100 = 13.3% at 2%, 0.95^100 = 0.6% at 5%.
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

## 8. Limitations

- **Simulated reads only:** substitution errors only, no insertions or deletions, forward strand only, uniform coverage. Real reads have indels, reverse-complement reads, quality scores and coverage bias.
- **Pure Python speed:** fine for genomes up to 50 kbp; E. coli was used only for mapping speed, and its k-mer index takes 10.6 s to build. Greedy assembly of E. coli was out of scope.
- **Simple error handling in de Bruijn:** only a k-mer count filter; no tip or bubble removal.
- **Repeats:** neither mapper nor assembler can resolve repeats longer than a read (or k); see Section 5.
- **Genome fraction** credits every copy of a repeated 15-mer, so it can slightly over-count on repetitive genomes. It measures coverage, not correctness of order.
- **Wall-clock times are noisy**; operation counts are the reliable comparison.

## 9. Conclusion

For mapping, exact matchers fail as soon as reads have errors: accuracy falls from 100% to about 35% at 1% errors and to near 0% at 5%. KMP's linear-time guarantee only pays off on adversarial input (50 times fewer comparisons on the worst case), while on real DNA naive is within 8% of KMP. Seed-and-extend combines hashing and dynamic programming to stay at 99.8% or higher on the small genomes up to 5% errors, at a cost of about 12,000 operations per read whatever the genome size.

For assembly, both methods rebuild the test genomes almost perfectly from error-free reads. Greedy is a heuristic for an NP-hard problem and breaks under errors because it needs exact overlaps. The de Bruijn graph turns assembly into a linear-time Eulerian path problem, but repeats and errors still break it. A coverage-aware filter matters a lot: raising the minimum k-mer count from 2 to 3 at 30x raised N50 18 to 47 times. Repeats remain the core difficulty for both jobs, which is exactly where the NP-hardness of Shortest Common Superstring comes from.
