# GenomeLens: presentation outline

11 slides. Numbers come from `docs/report_notes.md`. "Demo" means a page of the Streamlit app (`streamlit run app/streamlit_app.py`).

---

### 1. GenomeLens: finding and rebuilding genomes with classic algorithms
- CS-251 Design and Analysis of Algorithms semester project
- 7 algorithms written from scratch in Python, tested on 4 real genomes
- Show: title only

### 2. The problem
- A genome is a string over A, C, G, T: 5,386 to 4.6 million letters in our data
- Sequencers give short reads (100 letters) with a few wrong letters
- Two jobs: **mapping** (reference known, find each read's place) and **assembly** (no reference, rebuild the genome)
- Show: demo, "How it works" page

### 3. Data and method
- 4 NCBI genomes: phiX174, SARS-CoV-2, lambda phage, E. coli
- Our own read simulator: we know every read's true start, so accuracy is exact
- Error rates 0 to 5%, coverage 10x and 30x; measured accuracy, time and operation counts
- Show: table of genomes (report Section 3)

### 4. Mapping with exact matching: naive and KMP
- Naive O(n·m) vs KMP O(n + m) using the prefix function
- Both exact: accuracy drops from 100% to about 35% at 1% errors, close to 0% at 5%
- Matches the chance of an error-free read: 0.99^100 = 37%
- Show: `mapping_accuracy_vs_error_rate.png`

### 5. Does KMP's guarantee matter?
- On real DNA naive is only 6 to 8% slower than KMP: mismatches come early
- On the worst case (A...A vs A...AC), naive needs (n-m+1)·m comparisons and KMP about 2n
- At n = 50,000, m = 100: 4,990,100 vs 100,098 comparisons, 50 times fewer
- Show: `mapping_worst_case.png`

### 6. Seed-and-extend: hashing plus dynamic programming
- k-mer index (hash table of every 12-mer), seeds vote on a position
- Smith-Waterman checks the best spot and absorbs errors
- 99.8% or higher accuracy up to 5% errors; about 12,000 ops per read whatever the genome size, even E. coli
- Show: `mapping_ops_vs_genome_size.png`, then demo "Alignment" page with ACGT vs AGT (score 5, `A-GT`)

### 7. Assembly is NP-hard
- Error-free assembly is Shortest Common Superstring, NP-hard
- Greedy: merge the biggest overlap first; a heuristic, it can't undo a bad merge in a repeat
- Our prefix index finds the same overlaps 5,000 to 30,000 times faster than all-pairs (O(R²·L) to about O(R·L)); the merge-order problem stays hard
- Show: greedy pseudocode and the overlap-check table (report Section 4.6)

### 8. de Bruijn graphs and Hierholzer
- Nodes are (k-1)-mers, edges are k-mers; the genome is an Eulerian path, found in linear time
- Error-free 30x: one sequence for every genome (SARS-CoV-2 29,888 of 29,903 bp)
- Repeats still bite: at k = 21 a repeated 20-mer makes a loop (29,866 nodes, 29,866 edges)
- Show: demo "Assembly" page, phiX174, de Bruijn, 30x, 0% then 1% errors (compacted graph)

### 9. Errors and the k-mer filter
- 1% errors break both assemblers: greedy N50 about 155, de Bruijn 165 to 448
- Surprise: de Bruijn is worse at 30x than 10x, because the same error shows up in two reads and passes the count-of-2 filter
- Min count 3 at 30x: N50 168 to 2,949 (phiX174), 193 to 5,299 (SARS-CoV-2), 165 to 7,831 (lambda)
- Show: `assembly_effect_of_errors.png`

### 10. Greedy vs de Bruijn, and the effect of k
- Error-free 10x: greedy holds together better (SARS-CoV-2 N50 19,059 vs 3,225)
- Larger k helps with errors: N50 124 / 193 / 269 for k = 21 / 31 / 41
- Every assembly run finished in under 1 second
- Show: `assembly_greedy_vs_debruijn.png` and `assembly_effect_of_k.png`

### 11. Conclusions and limitations
- Exact matching is not enough for real reads; hashing plus DP is fast and accurate
- Repeats are the core difficulty for both jobs: 22 of 2,000 E. coli reads sit in repeats and can't be placed for sure
- Limits: simulated substitution-only reads, forward strand only, pure Python speed
- Show: demo "Benchmarks" page
