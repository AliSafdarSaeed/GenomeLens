"""de Bruijn graph assembly: k-mer graph, non-branching path compression, Hierholzer's Eulerian path."""

import time
from collections import deque
from dataclasses import dataclass, field

MIN_K, MAX_K = 21, 41


@dataclass
class DeBruijnGraph:
    k: int
    edge_counts: dict[str, int]  # k-mer -> times seen in the reads (after filtering)
    out_edges: dict[str, list[str]] = field(default_factory=dict)  # (k-1)-mer -> successor (k-1)-mers
    in_degree: dict[str, int] = field(default_factory=dict)

    @property
    def nodes(self) -> list[str]:
        return list(self.in_degree)

    def out_degree(self, node: str) -> int:
        return len(self.out_edges.get(node, ()))


@dataclass
class DeBruijnResult:
    contigs: list[str]
    used_eulerian: bool
    n_nodes: int
    n_edges: int
    seconds: float


def build_graph(reads: list[str], k: int = 31, min_count: int = 2) -> DeBruijnGraph:
    """Build the de Bruijn graph of the reads.

    Nodes are (k-1)-mers; each distinct k-mer is one edge from its prefix to its
    suffix. k-mers seen fewer than min_count times are dropped, a simple filter
    for sequencing errors (an error makes k new k-mers that are usually seen once).
    Time O(R * L) k-mer insertions (each costs O(k) to slice and hash);
    space O(number of distinct k-mers).
    """
    counts: dict[str, int] = {}
    for read in reads:
        for i in range(len(read) - k + 1):
            kmer = read[i : i + k]
            counts[kmer] = counts.get(kmer, 0) + 1
    kept = {kmer: c for kmer, c in counts.items() if c >= min_count}

    graph = DeBruijnGraph(k, kept)
    for kmer in kept:
        u, v = kmer[:-1], kmer[1:]
        graph.out_edges.setdefault(u, []).append(v)
        graph.in_degree.setdefault(u, 0)
        graph.in_degree[v] = graph.in_degree.get(v, 0) + 1
        graph.out_edges.setdefault(v, [])
    return graph


def _spell(path: list[str]) -> str:
    """Join a path of (k-1)-mers: first node, then the last letter of each next node."""
    return path[0] + "".join(node[-1] for node in path[1:])


def compress_paths(graph: DeBruijnGraph) -> list[str]:
    """Spell every maximal non-branching path as a contig.

    A node is non-branching if it has exactly one edge in and one edge out.
    Every path starts at a branching node (or a node with no incoming edge) and
    is extended while the next node is non-branching. Cycles made only of
    non-branching nodes are found in a second pass.
    Time O(V + E) path steps (each step costs O(k) for spelling), space O(V + E).
    """
    def one_in_one_out(v: str) -> bool:
        return graph.in_degree[v] == 1 and graph.out_degree(v) == 1

    contigs: list[str] = []
    visited: set[str] = set()
    for v in graph.nodes:
        if one_in_one_out(v):
            continue
        for w in graph.out_edges[v]:
            path = [v, w]
            while one_in_one_out(w):
                visited.add(w)
                w = graph.out_edges[w][0]
                path.append(w)
            contigs.append(_spell(path))

    for v in graph.nodes:  # isolated cycles
        if v in visited or not one_in_one_out(v):
            continue
        path = [v]
        visited.add(v)
        w = graph.out_edges[v][0]
        while w != v:
            visited.add(w)
            path.append(w)
            w = graph.out_edges[w][0]
        path.append(v)
        contigs.append(_spell(path))
    return contigs


def eulerian_start(graph: DeBruijnGraph) -> str | None:
    """Return a start node if the graph has an Eulerian path, else None.

    Conditions: all edges are in one weakly connected piece; at most one node has
    out - in = 1 (the start), at most one has in - out = 1 (the end), and every
    other node is balanced. Time O(V + E).
    """
    if not graph.edge_counts:
        return None
    start = None
    starts = ends = 0
    for v in graph.nodes:
        diff = graph.out_degree(v) - graph.in_degree[v]
        if diff == 1:
            starts += 1
            start = v
        elif diff == -1:
            ends += 1
        elif diff != 0:
            return None
    if starts > 1 or ends > 1 or starts != ends:
        return None
    if start is None:  # balanced graph: an Eulerian cycle, start anywhere with an edge
        start = next(v for v in graph.nodes if graph.out_degree(v) > 0)

    # weak connectivity: BFS ignoring edge direction
    undirected: dict[str, list[str]] = {v: [] for v in graph.nodes}
    for u, outs in graph.out_edges.items():
        for v in outs:
            undirected[u].append(v)
            undirected[v].append(u)
    seen = {start}
    queue = deque([start])
    while queue:
        u = queue.popleft()
        for v in undirected[u]:
            if v not in seen:
                seen.add(v)
                queue.append(v)
    return start if len(seen) == len(graph.nodes) else None


def hierholzer(graph: DeBruijnGraph, start: str) -> list[str]:
    """Hierholzer's algorithm: walk every edge exactly once from start.

    Follow unused edges until stuck, then back up and splice in the detours.
    Assumes an Eulerian path from start exists (see eulerian_start).
    Returns the path as a list of nodes. Time O(V + E), space O(V + E).
    """
    next_edge = {v: 0 for v in graph.nodes}
    stack = [start]
    path: list[str] = []
    while stack:
        u = stack[-1]
        outs = graph.out_edges[u]
        if next_edge[u] < len(outs):
            stack.append(outs[next_edge[u]])
            next_edge[u] += 1
        else:
            path.append(stack.pop())
    path.reverse()
    return path


def debruijn_assemble(reads: list[str], k: int = 31, min_count: int = 2) -> DeBruijnResult:
    """Assemble reads with a de Bruijn graph.

    Builds the graph (build_graph). If it has an Eulerian path, returns the one
    sequence spelled by Hierholzer's walk; otherwise returns the contigs from
    compress_paths. Returns the contigs, whether the Eulerian path was used,
    node and edge counts, and the time taken.
    Time O(R * L) to build plus O(V + E) to walk; space O(V + E).
    """
    if not MIN_K <= k <= MAX_K:
        raise ValueError(f"k must be between {MIN_K} and {MAX_K}, got {k}")
    t0 = time.perf_counter()
    graph = build_graph(reads, k, min_count)
    start = eulerian_start(graph)
    if start is not None:
        contigs, used = [_spell(hierholzer(graph, start))], True
    else:
        contigs, used = compress_paths(graph), False
    return DeBruijnResult(contigs, used, len(graph.nodes), len(graph.edge_counts),
                          time.perf_counter() - t0)
