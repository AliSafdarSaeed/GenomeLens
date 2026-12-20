"""Exact shortest common superstring (Held-Karp DP) vs greedy on small inputs.

Writes results/benchmarks/scs_exact.csv and the figures scs_runtime_vs_reads.png and
scs_greedy_ratio.png. Three kinds of instance:
- phix: reads from a window of phiX174,
- repeats: reads from a random genome with 2 or 3 planted exact repeats longer than a read,
- adversarial: the family c(ab)^k, (ba)^k, (ab)^k c where greedy approaches 2x the optimum.
"""

import argparse
import random
import time
from pathlib import Path

import pandas as pd

from genomelens.assembly.exact_scs import exact_scs, remove_contained
from genomelens.assembly.greedy import greedy_scs
from genomelens.evaluation.plots import plot_scs_ratio, plot_scs_runtime
from genomelens.fasta import read_fasta

ROOT = Path(__file__).resolve().parents[1]
PHIX = ROOT / "data" / "raw" / "phix174.fasta"
CSV = ROOT / "results" / "benchmarks" / "scs_exact.csv"
FIGS = ROOT / "results" / "figures"

SEED = 42
R_GRID = [4, 6, 8, 10, 12, 14, 16, 18, 20]
MAX_R = 20  # memory: the two DP tables at R = 22 would need about 1.4 GB
FULL_INSTANCES = 40  # for R <= 12
# Fixed instance counts, so a rerun gives the same rows whatever the machine speed.
# phix at R = 18 and 20: the counts that fitted in about 2 minutes per R on the first run.
PHIX_LARGE_R_INSTANCES = {18: 7, 20: 3}
REPEATS_SEED = SEED + 1  # the repeats kind has its own random stream, so it can be rerun alone


def instance_count(kind: str, r: int) -> int:
    """Number of instances for one (kind, R); no timing involved, so reruns give the same rows."""
    if r <= 16:
        return FULL_INSTANCES
    return PHIX_LARGE_R_INSTANCES[r] if kind == "phix" else 30
TIME_LIMIT = 120.0  # skip an R (and all larger) if one instance is estimated above this
READ_LEN = (40, 60)
ADVERSARIAL_K = range(1, 11)


def window_length(r: int, read_len: int) -> int:
    """About 4x coverage, but always room for R distinct read starts."""
    return max(r * read_len // 4, read_len + 2 * r)


def repeats_length(r: int, read_len: int) -> int:
    """Genome length for the repeats kind: the usual window, but always room for 3 repeat copies."""
    return max(window_length(r, read_len), 4 * (read_len + 10))


def repeats_genome(rng: random.Random, length: int, read_len: int) -> str | None:
    """Random ACGT genome with 2 or 3 exact copies of a segment of read_len + 10 letters.

    Copies go one per equal slot of the genome, at a random offset. Returns None
    when not even 2 copies fit (cannot happen with repeats_length).
    """
    rep_len = read_len + 10
    copies = rng.choice([2, 3])
    while copies >= 2 and length // copies < rep_len + 5:
        copies -= 1
    if copies < 2:
        return None
    g = [rng.choice("ACGT") for _ in range(length)]
    segment = [rng.choice("ACGT") for _ in range(rep_len)]
    slot = length // copies
    for c in range(copies):
        off = c * slot + rng.randint(0, slot - rep_len)
        g[off : off + rep_len] = segment
    return "".join(g)


def sample_reads(rng: random.Random, genome: str, r: int, read_len: int) -> list[str]:
    starts = rng.sample(range(len(genome) - read_len + 1), r)
    return [genome[s : s + read_len] for s in starts]


def solve(reads: list[str]) -> dict:
    t0 = time.perf_counter()
    exact = exact_scs(reads)
    t1 = time.perf_counter()
    greedy = greedy_scs(reads)
    t2 = time.perf_counter()
    return dict(r_effective=len(remove_contained(reads)), optimal_len=exact.length, greedy_len=len(greedy),
                ratio=round(len(greedy) / exact.length, 4), exact_seconds=round(t1 - t0, 5),
                dp_states=exact.states, greedy_seconds=round(t2 - t1, 5))


def run_kind(kind: str, phix: str, rng: random.Random) -> list[dict]:
    rows = []
    last_r, last_t = None, None
    for r in R_GRID:
        if r > MAX_R:
            print(f"{kind} R={r}: skipped, above the memory cap R={MAX_R}")
            break
        if last_t is not None and r > 12:
            estimate = last_t * 4 * (r / last_r) ** 2
            if estimate > TIME_LIMIT:
                print(f"{kind} R={r} and above: skipped, one instance estimated at {estimate:.0f}s > {TIME_LIMIT:.0f}s")
                break
        n_inst = instance_count(kind, r)
        done, times = 0, []
        for inst in range(n_inst):
            read_len = rng.randint(*READ_LEN)
            wlen = window_length(r, read_len) if kind == "phix" else repeats_length(r, read_len)
            if kind == "phix":
                start = rng.randint(0, len(phix) - wlen)
                genome = phix[start : start + wlen]
            else:
                genome = repeats_genome(rng, wlen, read_len)
                if genome is None:
                    continue
            reads = sample_reads(rng, genome, r, read_len)
            res = solve(reads)
            rows.append(dict(kind=kind, R=r, k="NA", instance=inst, window_len=wlen, read_len=read_len, **res))
            times.append(res["exact_seconds"])
            done += 1
        if done == 0:
            print(f"{kind} R={r}: skipped, two repeat copies longer than a read do not fit in the window")
            continue
        times.sort()
        last_r, last_t = r, times[len(times) // 2]
        sub = [x for x in rows if x["kind"] == kind and x["R"] == r]
        print(f"{kind} R={r}: {done} instances, median exact {last_t:.3f}s, "
              f"greedy optimal in {sum(x['ratio'] == 1 for x in sub)}/{done}, max ratio {max(x['ratio'] for x in sub)}")
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plots-only", action="store_true", help="redraw the figures from the CSV")
    parser.add_argument("--only-repeats", action="store_true",
                        help="rerun only the repeats kind and replace its rows in the existing CSV")
    args = parser.parse_args()
    if args.only_repeats:
        _, phix = read_fasta(PHIX)
        # work on text lines so the other kinds' rows stay byte for byte as they were
        old = CSV.read_text().splitlines()
        new = pd.DataFrame(run_kind("repeats", phix, random.Random(REPEATS_SEED)))
        new_lines = new.to_csv(index=False, header=False).splitlines()
        keep = lambda kind: [line for line in old[1:] if line.startswith(kind + ",")]
        CSV.write_text("\n".join([old[0], *keep("phix"), *new_lines, *keep("adversarial")]) + "\n")
        print(f"replaced the repeats rows in {CSV}")
    elif not args.plots_only:
        _, phix = read_fasta(PHIX)
        rows = run_kind("phix", phix, random.Random(SEED)) + run_kind("repeats", phix, random.Random(REPEATS_SEED))
        for k in ADVERSARIAL_K:
            reads = ["c" + "ab" * k, "ba" * k, "ab" * k + "c"]
            res = solve(reads)
            rows.append(dict(kind="adversarial", R=3, k=k, instance=0, window_len="NA", read_len=2 * k + 1, **res))
            print(f"adversarial k={k}: greedy {res['greedy_len']} vs optimal {res['optimal_len']}, ratio {res['ratio']}")
        CSV.parent.mkdir(parents=True, exist_ok=True)
        pd.DataFrame(rows).to_csv(CSV, index=False)
        print(f"wrote {CSV}")
    df = pd.read_csv(CSV)
    FIGS.mkdir(parents=True, exist_ok=True)
    plot_scs_runtime(df, FIGS / "scs_runtime_vs_reads.png")
    plot_scs_ratio(df, FIGS / "scs_greedy_ratio.png")
    print(f"wrote figures to {FIGS}")


if __name__ == "__main__":
    main()
