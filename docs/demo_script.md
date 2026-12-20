# GenomeLens: demo script (7 to 8 minutes)

A walkthrough of the dashboard for the presentation. Times are rough targets. Before you start:

- Run `streamlit run app/streamlit_app.py` from the repo root and open the Start page once, so the caches are warm.
- Turn on **Presentation mode** in the sidebar (bigger text, "Under the hood" hidden).
- Keep the sidebar's **Demo presets** list open. Each preset opens a page with its settings ready.

The numbers below come from our benchmark CSVs. The app computes them itself, so if a benchmark is rerun the app stays right even if this script goes out of date.

---

## 1. The problem (0:00 to 1:00), page "Start here"

- "A genome is a long string over A, C, G and T. phiX174, our smallest, has 5,386 letters."
- Point at the four panels: a genome is a string, machines read it in short pieces, the pieces have typos, and there are two jobs: finding reads (a reference exists) and rebuilding a genome (no reference).
- Point at the four numbers at the bottom as a preview: 99.8% of reads correct at 5% typos, KMP 50 times faster in the worst case, 71 seconds for the exact solver on 20 reads, and a typo filter that made pieces 47 times longer.

## 2. Exact search (1:00 to 2:15), preset "KMP worst case"

- The text is 40 A's and the pattern is AAAAAC. Press **Play** on the naive stepper: at every start it matches five A's, fails on the C, and starts again one step to the right.
- Press **Play** on KMP: it builds the prefix table first, then the text pointer never moves back.
- Scroll to the totals and the chart: on a 50,000-letter genome naive did 4,990,100 comparisons and KMP 100,098, 50 times fewer.
- "On real DNA the difference is only 6 to 8%, because mismatches come early. KMP's value is the guarantee."

## 3. A read with a typo (2:15 to 3:45), preset "One typo breaks exact search", then "The banded table"

- Section 1 shows one red letter. KMP finds the read 0 times.
- Step through the seeds: 7 of the 8 seeds hit, and they all vote for the true start. The one seed holding the typo finds nothing.
- In section 3, step a few cells of the Smith-Waterman table and read out one cell: "the best of diagonal plus match, up minus one, left minus one, or zero".
- Click the **banded table** preset: the whole read, 100 x 120, with only the band filled. Drag the slider to the end to show the traceback. "12,000 cells for the full table, about 2,100 banded, the same answers in all 22 benchmark conditions."

## 4. The mapping lab (3:45 to 4:45), preset "Mapping lab at 5% typos"

- 100 phiX174 reads with 5% typos, mapped by all three methods at once.
- Naive and KMP place almost none correctly (every other read is unmapped); seed-and-extend places them all.
- Point at the genome track: grey ticks are reads the exact methods could not place.
- Optionally drag the typo rate to 0 and back: at 0% all three agree.
- "With repeats, as in E. coli, some reads are honestly ambiguous: 36 of 2,000, and for every one of them the tied places are exactly the genome's copies."

## 5. Rebuilding a genome (4:45 to 6:00), page "Rebuilding a genome"

- Toy genome "No repeats": play the greedy stepper for a few merges (biggest overlap first), then jump to the end: rebuilt exactly.
- Play the de Bruijn build for a few k-mers, jump to the end, then play Hierholzer's walk: every arrow used once spells the genome.
- Switch to "A tandem repeat (GCTA GCTA)": the walk is valid but too short, because the graph cannot count how many times it went round the loop.

## 6. The typo filter (6:00 to 6:45), preset "30x, 1% typos: min count 2 then 3"

- phiX174 at 30x with 1% typos. de Bruijn gives 83 contigs with min count 2.
- Switch **Min count** to 3: the pieces join up into a handful. The chart below shows the same effect in the full benchmark: N50 18 to 47 times longer.
- "At 30x the same typo often appears in two reads, so a filter of 2 is too weak."

## 7. Why assembly is hard (6:45 to 7:45), page "Why assembly is hard", then preset "The greedy trap"

- Set R to 10 and press **New reads** once or twice: the exact solver and greedy usually agree, and greedy takes a fraction of the time.
- Point at the growth chart: the exact solver's time grows about 2.3 times per extra read; at R = 20 it took 71 seconds; the estimates table shows years by R = 50.
- Click **The greedy trap**: three reads where greedy's biggest first merge is wrong. At k = 10 greedy's answer is 1.75 times the shortest, heading towards 2.
- Close: "Exact is out of reach, greedy is usually right but has no guarantee, so real assemblers use graphs."

## If there is time left (up to 8:00), page "Results"

- The seven key-finding cards summarise everything above. The CSVs and figures can be downloaded from the bottom of the page.
