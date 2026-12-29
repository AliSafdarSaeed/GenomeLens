"""Bridge between the web dashboard and the algorithms.

The React app in web/ runs this package inside the browser (Pyodide) and calls
the functions below by name through call_json. Each one runs the real algorithm
or its tracer and returns plain dicts and lists. No algorithm lives here.
"""

from __future__ import annotations

import json
import random
import time

from genomelens.assembly.debruijn import compress_paths, debruijn_assemble, eulerian_start
from genomelens.assembly.exact_scs import exact_scs
from genomelens.assembly.greedy import greedy_assemble, greedy_scs
from genomelens.evaluation.metrics import assembly_stats, classify_read, genome_fraction
from genomelens.mapping.kmer_index import build_kmer_index
from genomelens.mapping.kmp import kmp_search
from genomelens.mapping.naive import naive_search
from genomelens.mapping.seed_extend import DEFAULT_BAND, DEFAULT_MAX_CANDIDATES, seed_extend_map
from genomelens.simulate import n_reads_for_coverage, simulate_reads
from genomelens.tracers.debruijn import build_trace, hierholzer_trace
from genomelens.tracers.exact_search import kmp_trace, naive_trace, prefix_trace
from genomelens.tracers.greedy import greedy_trace
from genomelens.tracers.seeds import seed_trace
from genomelens.tracers.smith_waterman import sw_trace

READ_LEN = 100
SEED_K = 12
PLACE_K = 15
MAX_EXACT_READS = 12  # the exact solver runs live, so keep 2^R small

_genomes: dict[str, str] = {}
_indexes: dict[tuple[str, int], dict[str, list[int]]] = {}


def set_genome(name: str, fasta: str) -> dict:
    """Store a genome given as FASTA text. Returns its length."""
    lines = [ln.strip() for ln in fasta.splitlines() if ln and not ln.startswith(">")]
    _genomes[name] = "".join(lines).upper()
    return {"length": len(_genomes[name])}


def _index(name: str, k: int) -> dict[str, list[int]]:
    if (name, k) not in _indexes:
        _indexes[(name, k)] = build_kmer_index(_genomes[name], k)
    return _indexes[(name, k)]


# ---------- reads ----------

def reads(genome: str, n: int, sub: float = 0.0, indel: float = 0.0, read_len: int = READ_LEN,
          seed: int = 42) -> list[dict]:
    """Simulated reads; sub and indel are rates (0.01 = 1%), indel is split evenly."""
    g = _genomes[genome]
    out = []
    for r in simulate_reads(g, n, read_len, sub, seed, ins_rate=indel / 2, del_rate=indel / 2):
        errs = [] if indel else [i for i, ch in enumerate(r.sequence) if g[r.true_start + i] != ch]
        out.append({"start": r.true_start, "seq": r.sequence, "errors": r.n_errors, "at": errs})
    return out


# ---------- exact search ----------

def exact(text: str, pattern: str) -> dict:
    """Step-by-step naive and KMP runs on a short text."""
    nf, (npos, ncmp) = naive_trace(text, pattern)
    kf, (kpos, kcmp) = kmp_trace(text, pattern)
    return {"naive": {"frames": nf, "positions": npos, "comparisons": ncmp},
            "kmp": {"frames": kf, "positions": kpos, "comparisons": kcmp}}


def prefix(pattern: str) -> dict:
    frames, (pi, comparisons) = prefix_trace(pattern)
    return {"frames": frames, "pi": pi, "comparisons": comparisons}


def find_exact(genome: str, read: str) -> dict:
    positions, comparisons = kmp_search(_genomes[genome], read)
    return {"positions": positions, "comparisons": comparisons}


# ---------- seed and extend ----------

def seeds(genome: str, read: str, k: int = SEED_K) -> dict:
    """Seed lookups and votes. Votes are sent once, as [start, votes] pairs, not per frame."""
    frames, final = seed_trace(read, _genomes[genome], _index(genome, k), k)
    slim = [{"offset": f["offset"], "seed": f["seed"], "hits": f["hits"], "voted": f["voted"]} for f in frames]
    votes = sorted(frames[-1]["votes"].items()) if frames else []
    return {"frames": slim, "final": final, "votes": votes}


def align(a: str, b: str, band: list[int] | None = None, steps: bool = False) -> dict:
    """Smith-Waterman table as rows of values (None = cell not filled), plus path and alignment."""
    frames, fin = sw_trace(a, b, band=tuple(band) if band else None)
    h = fin["H"]
    out = {"rows": [[h.get((i, j)) for j in range(1, len(b) + 1)] for i in range(1, len(a) + 1)],
           "path": fin["path"], "score": fin["score"], "cells": fin["cells"],
           "aligned_a": fin["aligned_a"], "aligned_b": fin["aligned_b"],
           "a_start": fin["a_start"], "a_end": fin["a_end"], "b_start": fin["b_start"], "b_end": fin["b_end"]}
    if steps:
        out["fill"] = [{k: f[k] for k in ("i", "j", "s", "diag", "up", "left", "value")}
                       for f in frames if f["phase"] == "fill"]
    return out


def align_window(genome: str, read: str, banded: bool = False) -> dict:
    """The table seed-and-extend fills for a whole read: read against the voted window."""
    g = _genomes[genome]
    _, fin = seed_trace(read, g, _index(genome, SEED_K), SEED_K)
    if fin["window"] is None:
        return {"window": None}
    w0, w1 = fin["window"]
    band = [fin["candidate"] - w0, DEFAULT_BAND] if banded else None
    return {"window": [w0, w1], "band": band, **align(read, g[w0:w1], band)}


def repeat_demo(copies: int = 2) -> dict:
    """A 600-letter genome with a 120-letter piece planted `copies` times, and a read from inside that piece."""
    g = _genomes["phix174"]
    piece, gap = g[3000:3120], 90
    parts, starts, pos = [], [], 0
    for c in range(copies):
        filler = g[c * gap: (c + 1) * gap]
        parts += [filler, piece]
        starts.append(pos + gap)
        pos += gap + len(piece)
    parts.append(g[copies * gap: copies * gap + max(0, 600 - pos)])
    text = "".join(parts)
    read = piece[10:110]
    frames, fin = seed_trace(read, text, build_kmer_index(text, SEED_K), SEED_K)
    return {"length": len(text), "piece": len(piece), "copies": starts, "read": read,
            "votes": sorted(frames[-1]["votes"].items()), "positions": fin["positions"], "score": fin["score"]}


def map_reads(genome: str, batch: list[dict], method: str) -> dict:
    """Map a batch of reads with one method ("naive", "kmp", "seed" or "banded").

    Returns per read [outcome, first position or None], total operations and seconds.
    """
    g = _genomes[genome]
    index = _index(genome, SEED_K) if method in ("seed", "banded") else None
    found, ops = [], 0
    t0 = time.perf_counter()
    for r in batch:
        if method in ("naive", "kmp"):
            pos, c = (naive_search if method == "naive" else kmp_search)(g, r["seq"])
            ops += c
        else:
            res = seed_extend_map(r["seq"], g, index, SEED_K, band=DEFAULT_BAND if method == "banded" else None,
                                  max_candidates=DEFAULT_MAX_CANDIDATES)
            pos, c = res.positions, res.ops + res.extra_ops
            ops += c
        found.append(pos)
    seconds = time.perf_counter() - t0
    return {"results": [[classify_read(p, r["start"]), p[0] if p else None] for p, r in zip(found, batch)],
            "ops": ops, "seconds": seconds}


# ---------- assembly ----------

def greedy(reads: list[str], min_overlap: int = 4) -> dict:
    frames, fin = greedy_trace(reads, min_overlap)
    return {"frames": frames, "unique": fin["unique"], "contigs": fin["contigs"], "chains": fin["chains"]}


def debruijn(reads: list[str], k: int = 4, min_count: int = 1) -> dict:
    """Graph build frames, the filtered graph, and Hierholzer's walk when one exists."""
    frames, fin = build_trace(reads, k, min_count)
    graph = fin["graph"]
    start = eulerian_start(graph)
    walk, path = hierholzer_trace(graph, start) if start is not None else ([], [])
    spelled = path[0] + "".join(n[-1] for n in path[1:]) if path else None
    return {"frames": frames[:-1], "counts": fin["counts"], "kept": frames[-1]["kept"],
            "dropped": frames[-1]["dropped"], "start": start, "path": path, "spelled": spelled,
            "walk": [{"action": f["action"], "u": f["u"], "v": f["v"], "used": len(f["used"]),
                      "stack": f["stack"], "path": f["path"]} for f in walk],
            "contigs": [spelled] if spelled else compress_paths(graph)}


def _place(contig: str, index: dict[str, list[int]]) -> int | None:
    """Genome position of a contig: its first 15-mer found in the genome, shifted back to the contig start."""
    for off in range(0, len(contig) - PLACE_K + 1, PLACE_K):
        hits = index.get(contig[off: off + PLACE_K])
        if hits:
            return max(0, hits[0] - off)
    return None


def assemble(genome: str, coverage: int, sub: float, method: str, k: int = 31, min_count: int = 2) -> dict:
    """Assemble simulated reads of a real genome with "greedy" or "debruijn"."""
    g = _genomes[genome]
    rs = [r.sequence for r in simulate_reads(g, n_reads_for_coverage(coverage, len(g), READ_LEN), READ_LEN, sub, 42)]
    t0 = time.perf_counter()
    if method == "greedy":
        contigs, eulerian = greedy_assemble(rs).contigs, None
    else:
        res = debruijn_assemble(rs, k=k, min_count=min_count)
        contigs, eulerian = res.contigs, res.used_eulerian
    seconds = time.perf_counter() - t0
    index = _index(genome, PLACE_K)
    return {"n_reads": len(rs), "seconds": seconds, "eulerian": eulerian, **assembly_stats(contigs),
            "fraction": genome_fraction(contigs, g),
            "pieces": [[_place(c, index), len(c)] for c in sorted(contigs, key=len, reverse=True)]}


# ---------- shortest common superstring ----------

def _solve_both(rs: list[str]) -> dict:
    t0 = time.perf_counter()
    ex = exact_scs(rs)
    t1 = time.perf_counter()
    gr = greedy_scs(rs)
    t2 = time.perf_counter()

    def placed(sup: str) -> list[int]:
        return [kmp_search(sup, r)[0][0] for r in rs]

    return {"reads": rs, "exact": ex.superstring, "greedy": gr, "states": ex.states,
            "exact_at": placed(ex.superstring), "greedy_at": placed(gr),
            "exact_seconds": t1 - t0, "greedy_seconds": t2 - t1}


def scs_race(r: int, seed: int = 0, read_len: int = 16) -> dict:
    """Exact vs greedy on r short reads cut from a random window of phiX174."""
    if not 2 <= r <= MAX_EXACT_READS:
        raise ValueError(f"r must be between 2 and {MAX_EXACT_READS}")
    g = _genomes["phix174"]
    rng = random.Random(1000 + seed)
    window = max(r * read_len // 3, read_len + 2 * r)
    w0 = rng.randrange(len(g) - window)
    text = g[w0: w0 + window]
    starts = rng.sample(range(window - read_len + 1), r)
    return _solve_both([text[s: s + read_len] for s in starts])


def scs_trap(k: int) -> dict:
    """The adversarial family c(ab)^k, (ba)^k, (ab)^k c."""
    return _solve_both(["c" + "ab" * k, "ba" * k, "ab" * k + "c"])


FUNCTIONS = {f.__name__: f for f in (
    set_genome, reads, exact, prefix, find_exact, seeds, align, align_window, repeat_demo, map_reads,
    greedy, debruijn, assemble, scs_race, scs_trap)}


def call_json(name: str, args: str) -> str:
    """Call one of FUNCTIONS with keyword arguments given as JSON; return its result as JSON."""
    return json.dumps(FUNCTIONS[name](**json.loads(args)))
