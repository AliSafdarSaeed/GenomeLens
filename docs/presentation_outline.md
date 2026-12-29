# GenomeLens: presentation outline

14 slides: 1 to 10 cover Version 1, 11 to 13 the Version 2 improvements, 14 wraps up. Numbers come from `docs/report_notes.md`. "Show" is a figure or report table for the slide; "Dashboard" is the chapter and step to open in the web dashboard (`npm run dev` in `web/`). `docs/demo_script.md` has the full walkthrough.

---

### 1. GenomeLens: finding and rebuilding genomes with classic algorithms
- CS-251 Design and Analysis of Algorithms semester project
- 9 algorithms written from scratch in Python, tested on 4 real genomes
- Version 2: exact vs greedy superstring, banded alignment, indels, repeat-aware mapping
- Show: title only
- Dashboard: Home

### 2. The problem
- A genome is a string over A, C, G, T: 5,386 to 4.6 million letters in our data
- Sequencers give short reads (100 letters) with a few wrong letters
- Two jobs: **mapping** (reference known, find each read's place) and **assembly** (no reference, rebuild the genome)
- Dashboard: chapter 1, steps 1, 2 and 4

### 3. Data and method
- 4 NCBI genomes: phiX174, SARS-CoV-2, lambda phage, E. coli
- Our own read simulator: we know every read's true start, so each read is scored exactly as correct, ambiguous, wrong or unmapped
- Substitution rates 0 to 5%, plus 0.5% and 1% indels in Version 2; coverage 10x and 30x; measured that outcome split, time and operation counts
- Show: table of genomes (report Section 3)
- Dashboard: chapter 1, step 3 (drag the typo rate)

### 4. Mapping with exact matching: naive and KMP
- Naive O(n·m) vs KMP O(n + m) using the prefix function
- Both exact: correct reads drop from 100% to about 35% at 1% errors and close to 0% at 5%; every other read is unmapped
- Matches the chance of an error-free read: 0.99^100 = 37%
- Show: `mapping_accuracy_vs_error_rate.png`
- Dashboard: chapter 2, steps 1 to 3 and 5

### 5. Does KMP's guarantee matter?
- On real DNA naive is only 6 to 8% slower than KMP: mismatches come early
- On the worst case (A...A vs A...AC), naive needs (n-m+1)·m comparisons and KMP about 2n
- At n = 50,000, m = 100: 4,990,100 vs 100,098 comparisons, 50 times fewer
- Show: `mapping_worst_case.png`
- Dashboard: chapter 2, step 4 (let the audience guess first)

### 6. Seed-and-extend: hashing plus dynamic programming
- k-mer index (hash table of every 12-mer), seeds vote on a position
- Smith-Waterman checks the best spot and absorbs errors
- 99.77% or more of reads correct up to 5% errors on the small genomes, none wrong; about 12,000 ops per read whatever the genome size, even E. coli
- Show: `mapping_ops_vs_genome_size.png`
- Dashboard: chapter 3, steps 1 to 3, then step 6

### 7. Assembly is NP-hard
- Error-free assembly is Shortest Common Superstring, NP-hard
- Greedy: merge the biggest overlap first; a heuristic, it can't undo a bad merge in a repeat
- Our prefix index finds the same overlaps 5,000 to 30,000 times faster than all-pairs (O(R²·L) to about O(R·L)); the merge-order problem stays hard
- Show: greedy pseudocode and the overlap-check table (report Section 4.6)
- Dashboard: chapter 4 (let someone solve step 1 by hand)

### 8. de Bruijn graphs and Hierholzer
- Nodes are (k-1)-mers, edges are k-mers; the genome is an Eulerian path, found in linear time
- Error-free 30x: one sequence for every genome (SARS-CoV-2 29,888 of 29,903 bp)
- Repeats still bite: at k = 21 a repeated 20-mer makes a loop (29,866 nodes, 29,866 edges)
- Dashboard: chapter 5, steps 1 and 2

### 9. Errors and the k-mer filter
- 1% errors break both assemblers: greedy N50 about 155, de Bruijn 165 to 448
- Surprise: de Bruijn is worse at 30x than 10x, because the same error shows up in two reads and passes the count-of-2 filter
- Min count 3 at 30x: N50 168 to 2,949 (phiX174), 193 to 5,299 (SARS-CoV-2), 165 to 7,831 (lambda)
- Show: `assembly_effect_of_errors.png`
- Dashboard: chapter 5, step 3 (Once, then Twice), then step 4 (Twice, then 3 times)

### 10. Greedy vs de Bruijn, and the effect of k
- Error-free 10x: greedy holds together better (SARS-CoV-2 N50 19,059 vs 3,225)
- Larger k helps with errors: N50 124 / 193 / 269 for k = 21 / 31 / 41
- Every assembly run finished in under 1 second
- Show: `assembly_greedy_vs_debruijn.png` and `assembly_effect_of_k.png`
- Dashboard: chapter 5, step 4 (switch coverage and word length), then the Results charts

### 11. Exact vs greedy: what NP-hard costs
- Held-Karp DP over subsets finds the truly shortest superstring: O(2^R·R²)
- Median 0.015 s at R = 10, 3.0 s at R = 16, 70.6 s at R = 20; each extra read doubles it
- Greedy: optimal on all 290 phiX174 instances, optimal on 234 of 340 planted-repeat instances and at most 1.20 times longer, 1.75 times on an adversarial family whose ratio tends to 2
- Show: `scs_runtime_vs_reads.png`, then `scs_greedy_ratio.png`
- Dashboard: chapter 6, all four steps

### 12. Faster and tougher alignment: banding and indels
- Banded Smith-Waterman fills only cells within w = 10 of the seed's diagonal: O(m·w) instead of O(m²)
- 2,108 instead of 12,008 cells per read (5.7 times fewer), 2.7 to 4.2 times faster, same outcome split in all 22 conditions
- With 1% substitutions plus 1% indels, KMP gets 9 to 15% of reads correct, seed-and-extend 100% (gaps absorb indels)
- Show: `mapping_banded_vs_full.png`, `mapping_accuracy_vs_indels.png`
- Dashboard: chapter 3, step 4 (Whole table, then Only the band), then step 6 with extra or missing letters

### 13. Repeats: say "ambiguous" instead of guessing
- Align every candidate tied on the top vote (up to 10); keep all places with the best score
- E. coli error-free: all 22 old misses are ambiguous, 36 ambiguous reads in total, and for all 36 the tied places equal the exact copies in the genome
- Small genomes: 0 ambiguous reads; extra cost on E. coli about 4% more cells
- Version 1 reported one accuracy number that hid repeats; correct can even beat it (E. coli at 5% errors: 97.75% vs 97.05%), because aligning every tied candidate finds a better-scoring true place
- Show: `mapping_outcome_split.png`
- Dashboard: chapter 3, step 5

### 14. Conclusions and limitations
- Exact matching is not enough for real reads; hashing plus DP is fast and gets nearly every read correct, and a band makes it 5.7 times cheaper
- NP-hardness is real: exact SCS stops at about 20 reads, greedy is fast and usually optimal but up to about 2 times off
- Repeats are the core difficulty for both jobs: 36 of 2,000 E. coli reads can't be placed for sure, and we now say so
- Limits: simulated reads, forward strand only, uniform indel rates, pure Python speed
- Dashboard: Results (key findings)
