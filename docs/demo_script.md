# GenomeLens: demo script (7 to 8 minutes)

A walkthrough of the web dashboard for the presentation. Times are rough targets. Before you start:

- Run `npm run dev` in `web/` (or open the hosted build) and wait for the first chapter to load once. Python takes a few seconds to start the first time.
- Press the screen icon at the top right for **presenter mode**: larger text and full screen. Esc leaves it.
- Move with the **left and right arrow keys**. **Space** plays and pauses an animation. The numbered tabs jump to a chapter.
- Let people answer the "guess first" questions before you press an answer.

The site computes its numbers from our benchmark CSVs, so if a benchmark is rerun the site stays right even if this script goes out of date.

---

## 1. The problem (0:00 to 1:00), chapter 1

- Step 1: "A genome is a string over A, C, G and T. phiX174, our smallest, has 5,386 letters. E. coli has 4.6 million."
- Step 2: drag the number of reads up, then press **Shuffle them**. "This pile is all we get."
- Step 3: drag the typo rate up. The perfect reads disappear quickly.
- Step 4: "So there are two jobs: find where a read belongs, or rebuild the genome with nothing to compare to."

## 2. Find a perfect match (1:00 to 2:15), chapter 2

- Step 1, **Worst case**: press play. "The blocks count how often each letter is read. Red is repeat work."
- Step 2: same text, KMP. "The blue letters are already known to match."
- Step 4: ask the question, then press an answer. Naive made 4,990,100 comparisons, KMP 100,098. "On real DNA the gap is only 6 to 8%. What KMP gives us is a guarantee."
- Step 5: press one letter to break it. Exact search now finds nothing.

## 3. Find it despite typos (2:15 to 4:15), chapter 3

- Step 1: "A typo ruins one piece, not all of them."
- Step 2: play the votes. The true hits stack up on one place.
- Step 3: step a few cells and read one out: "the best of diagonal, up, left or zero".
- Step 4: the same table for a whole read, drawn as land. Switch to **Only the band**: 5.7 times less work, same answers in all 22 benchmark conditions.
- Step 6: all methods on the same 100 reads. Grey blocks are reads that exact search could not find.
- If someone asks about repeats, open step 5.

## 4. Rebuild it by overlaps (4:15 to 5:00), chapter 4

- Step 1: ask someone to solve the five-piece puzzle. They will do what greedy does.
- Step 2: play it, then switch to **Long repeat**. Greedy returns one neat piece that is too short.

## 5. Rebuild it as a graph (5:00 to 6:15), chapter 5

- Step 1: play it. "Nobody compared two scraps. They joined up because they share words."
- Step 2: walk every arrow once and the genome is spelled out.
- Step 3: one typo makes a detour. Switch from **Once** to **Twice** and it disappears.
- Step 4: a real virus with 1% typos. Switch from **Twice** to **3 times**. In the full benchmark this made pieces 18 to 47 times longer.

## 6. Why it is hard (6:15 to 7:30), chapter 6

- Step 1: drag the number of scraps and watch the red bar.
- Step 2: press **Deal new scraps** a few times. Greedy nearly always ties with the perfect answer.
- Step 3: the trap, where one good-looking first choice cannot be undone.
- Step 4: ask the question. 20 scraps took 71 seconds. 50 would take far more than a century.
- Close: "Exact is out of reach, greedy is usually right but has no guarantee, so real assemblers use graphs."

## If there is time left (up to 8:00), Results

- The seven cards sum up everything above. Each one links back to the step that explains it.
- **See the Python** (bottom of every chapter step) shows the real source that is running, with its Big-O and course topic.
