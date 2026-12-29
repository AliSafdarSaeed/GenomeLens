# GenomeLens: demo script (8 to 9 minutes)

A spoken walkthrough of the web dashboard for the presentation. **Do** is what to press, **Say** is what to say. Numbers in [brackets] are on the screen, so read them off the page rather than learning them.

Before you start:

- Run `npm run dev` in `web/` (or open the hosted build) and wait for the first step to load once. Python takes a few seconds to start the first time.
- Press the screen icon at the top right for **presenter mode**: larger text and full screen. Esc leaves it.
- Move with the **left and right arrow keys**. **Space** plays and pauses an animation. The numbered tabs jump to a chapter.
- Let people answer the "guess first" questions before you press an answer.
- Every step names its algorithm in a coloured badge at the top left, with its course topic and cost.

The site computes its numbers from our benchmark CSVs, so if a benchmark is rerun the site stays right even if this script goes out of date.

---

## 1. The problem (about 1 minute)

**Step 1, a genome is one long string**
- **Say:** "DNA is written with four letters: A, C, G, T. So a genome is just one very long string. This is a tiny virus, about 5,000 letters. E. coli has 4.6 million. Because it is a string, string algorithms from our course apply directly."

**Step 2, short scraps.** **Do:** press *Shuffle them*.
- **Say:** "No machine can read a genome from start to end. It copies short random pieces called reads and forgets where each came from. This shuffled pile is all we ever get."

**Step 3, typos.** **Do:** drag the typo rate up.
- **Say:** "The machine also misreads letters now and then. Watch the perfect reads disappear. At 1% typos only about a third of 100-letter reads are perfect."

**Step 4, two jobs**
- **Say:** "So there are two problems. If we already have a finished genome, we just need to *find* where each read belongs: that is mapping. If we do not, we must *rebuild* the genome from the scraps: that is assembly. Chapters 2 and 3 are finding, 4 to 6 are rebuilding."

## 2. Find a perfect match (about 1.5 minutes)

**Step 1, naive search.** **Do:** press play.
- **Say:** "Simplest idea: put the read under the genome and compare letter by letter. On a mismatch, slide one step and start again. The blocks count how often each letter was read. Red means read again, which is wasted work."

**Step 2, KMP.** **Do:** press play. It stops by itself at the first jump.
- **Say:** "KMP does the same thing, but it remembers what it has already matched. Here it matched ACACA, then failed. The end of that, ACA, is how the pattern starts, so KMP keeps those three letters (blue) and slides the pattern. The faded row is where naive would have restarted. KMP never goes back in the genome."

**Step 3, how far each one jumps**
- **Say:** "Same mismatch, two answers. KMP jumps 2 and finds the match. Naive jumps 1, fails at once, and keeps re-reading. KMP knows the 2 in advance from this small cheat sheet, the prefix table, which it builds from the pattern alone."

**Step 4, does it matter?** **Do:** ask the room, then press an answer.
- **Say:** "On the worst possible input, naive made about 5 million comparisons and KMP about 100,000, 50 times fewer. On real DNA the gap is only 6 to 8%, because mismatches come early. So what KMP really gives is a guarantee."

**Step 5, break one letter.** **Do:** press a letter in the read.
- **Say:** "But one typo, and exact search finds nothing at all. Real reads have typos, so we need something else."

## 3. Find it despite typos (about 2.5 minutes)

**Step 1, a typo ruins the read, not every part of it.** **Do:** press a few letters, then *5 random typos*.
- **Say:** "Cut the read into short pieces of 12 letters, called seeds. A typo spoils only the seed it lands in. The other seeds still match the genome exactly, and we only need one of them to find the read."
- **Point to:** the takeaway, "[x] of 8 seeds survive".

**Step 2, let the seeds vote.** **Do:** press play.
- **Say:** "Before searching, we build a hash index: a lookup table of where every 12-letter word appears in the genome. Each lookup is instant, however big the genome is. Each seed knows how far into the read it sits, because we cut it. The index tells us where it sits in the genome. Subtract the two and the seed votes for where the read starts. True seeds all agree, so their votes stack up in one spot. A seed with a typo is not in the genome, so it does not vote."
- **Optional:** drag *Seed length* down to 5. "Short seeds match by luck everywhere, so the votes scatter. Twelve is the balance."

**Step 3, check how well it fits.** **Do:** step through a few cells, then let it finish.
- **Say:** "The votes tell us where to look. Now Smith-Waterman checks the fit and allows typos and gaps. It fills a table: each cell is the best score for lining up the two strings ending at that point, built from three neighbours already filled. That is dynamic programming. Match +2, mismatch -1, gap -1, never below zero. At the end we start from the highest cell and walk back. A diagonal step pairs two letters, a straight step is a gap."

**Step 4, the answer is a ridge.** **Do:** switch *Cells to fill* to *Only the band*.
- **Say:** "This is the same table for a full 100-letter read, drawn as land: height is the score. Because the votes already told us where the read is, the right line-up runs along the diagonal, this ridge. The slopes never become part of the answer, so we fill only a narrow band around the ridge. Across [22] conditions that did [5.7] times less work, ran [2.7 to 4.2] times faster, and gave the same answers every time."

**Step 5, sometimes there is no right answer** (skip if short of time). **Do:** drag *Copies* to 3.
- **Say:** "Genomes repeat themselves. A read from a repeated stretch fits every copy equally well. Rather than guess, we report the tie and call the read ambiguous. In E. coli, [36] of [2,000] error-free reads were ambiguous, and every time the tied places were the genome's own copies."

**Step 6, all methods, same reads.** **Do:** drag *Typos* to 2% and then 5%.
- **Say:** "Everything at once on a real virus. Coloured marks are reads placed correctly, grey blocks are reads a method could not find. As typos rise, naive and KMP go grey, because they need a perfect match. Seed and extend keeps placing almost everything."
- **Close the chapter:** "Finding reads is solved: hashing to find candidates, dynamic programming to check them."

## 4. Rebuild it by overlaps (about 1 minute)

**Step 1, you try it first.** **Do:** invite someone to solve it, or do it yourself.
- **Say:** "Now there is no genome to compare against, only scraps. When the end of one scrap matches the start of another, they probably sat side by side. That is an overlap. Press the scrap that goes first, then the one that follows."
- **When solved:** "What rule did you use? Most people take the longest overlap first. That is exactly the greedy algorithm."

**Step 2, greedy takes the biggest overlap.** **Do:** play *No repeats*, then switch to *Long repeat* and play.
- **Say:** "Greedy lists every overlap, longest first, joins the top pair, and repeats. It never changes its mind, which is why it is fast. With no repeats it works perfectly. When a stretch repeats for longer than a scrap, several scraps look identical, greedy cannot tell how many copies there were, and it returns one neat piece that is too short."

## 5. Rebuild it as a graph (about 1.5 minutes)

**Step 1, turn scraps into arrows.** **Do:** press play.
- **Say:** "A different idea: do not compare scraps at all. Chop every scrap into 4-letter words. Each word becomes an arrow from its first three letters to its last three. Overlapping scraps contain the same words, so they land on the same arrows: 'already there, now seen twice'. Nobody compared two scraps, yet they joined up by themselves. This is a de Bruijn graph."
- **If asked:** "Like dominoes that connect only where the ends match. You never compare two dominoes, you place each one where its end fits."

**Step 2, walk every arrow once.** **Do:** press play on *No repeats*.
- **Say:** "Walk the graph using every arrow exactly once, writing one new letter per step. The letters spell the genome. That walk is an Eulerian path, and Hierholzer's algorithm finds it in linear time. Finding the shortest superstring is NP-hard, finding this walk is easy. Same goal, an easier question."
- **Optional:** switch to *GCTA loop*. "With a repeat there can be more than one way to walk, so the graph honestly splits into pieces instead."

**Step 3, a typo makes a detour.** **Do:** switch *Once* to *Twice*.
- **Say:** "One scrap has a typo. Every word covering it is wrong, so the graph grows a false side road. A typo is rare, so its words appear once, while true words appear in many scraps. Drop words seen fewer than twice and the detour disappears. The cost: the genome's two ends, also seen only once, get trimmed."

**Step 4, now a real genome.** **Do:** set *Typos* to 1%, then switch *Twice* to *3 times*.
- **Say:** "Both assemblers on a real virus, 100-letter reads. One long bar would be perfect. With 1% typos both break into pieces. Raising the filter to 3 helps the graph a lot: in our full benchmark, pieces got [18 to 47] times longer."
- **If asked about N50:** "A typical piece length: half the rebuilt letters are in pieces at least this long. Higher is better."

## 6. Why it is hard (about 1.5 minutes)

**Step 1, which order is best?** **Do:** drag *Scraps* from 2 up to 20.
- **Say:** "Underneath, rebuilding means finding the shortest string that contains every scrap, which comes down to choosing the right order. Watch the number of possible orders explode. The exact solver, Held-Karp, remembers the best answer for each set of scraps so it never redoes one, but even that doubles with every extra scrap. The problem is NP-hard."

**Step 2, perfect against quick.** **Do:** press *Deal new scraps* a few times.
- **Say:** "Real DNA scraps, solved both ways. Can we catch greedy being wrong? Almost never. In the benchmark greedy was perfect on [all 290] sets of real DNA. Only with repeats planted in did it slip, and even then it was at most [about 20%] too long."

**Step 3, a trap built for greedy.** **Do:** drag *Size of the trap* up.
- **Say:** "But we can build an input that fools it. The biggest overlap is between yellow and red, so greedy joins them at once. That buries both ends the blue scrap needed, so blue is stuck on the end. One good-looking choice, never undone. As the trap grows, greedy's answer heads towards twice the best length. Greedy has no guarantee."

**Step 4, how long would you wait?** **Do:** ask the question, let people guess, then press an answer.
- **Say:** "20 scraps took about [71] seconds. How long for 50?" (Over a century.) "And a tiny virus needs over 1,600 reads."
- **Close:** "That is the shape of the whole project. Exact is out of reach. Greedy is fast and usually right, but has no guarantee. Graphs avoid the hard question altogether, which is why real assemblers use them."

## Results (about 30 seconds, if there is time)

- **Do:** scroll through the sections.
- **Say:** "Everything we just showed, measured on four real genomes. Exact search collapses as typos rise, seed and extend stays near 100%, and exact search's work grows with the genome while seeds do not. Then piece length and the cost of exact against greedy. The last section maps each method to its course topic: string matching, hashing, dynamic programming, greedy, graphs, NP-completeness."
- If someone asks about the code, press **See the Python** at the bottom of any step. It shows the real source running in the browser, with its Big-O.

---

## Short version (about 5 minutes)

Skip these steps with the arrow keys; they stay available for questions:

- Chapter 1 step 3 (chapter 2 step 5 makes the same point).
- Chapter 2 step 4 (the race).
- Chapter 3 steps 4 and 5 (say the band in one line: "we fill only a band around the diagonal, 5.7 times less work, same answers").
- Chapter 4 step 1 (the puzzle).
- Chapter 5 step 4 (say the result: "filtering made pieces 18 to 47 times longer").
- Chapter 6 step 2.
- Results.
