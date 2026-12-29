import type { ComponentType } from 'react'
import { exactBeats } from './exact'
import { graphBeats } from './graph'
import { greedyBeats } from './greedy'
import { hardBeats } from './hard'
import { problemBeats } from './problem'
import { seedsBeats } from './seeds'

export type CodeRef = { file: string; fn: string; name: string; cost: string; topic: string }
export type Chapter = { id: string; tab: string; title: string; ask: string; color: string; beats: ComponentType[]; code: CodeRef[] }

export const CHAPTERS: Chapter[] = [
  { id: 'problem', tab: 'The problem', title: 'The problem', color: 'sun', beats: problemBeats,
    ask: 'What do you get from a sequencing machine, and why is it a mess?',
    code: [{ file: 'simulate.py', fn: 'simulate_reads', name: 'Read simulator', cost: 'O(R·L) for R reads of length L', topic: 'Randomised simulation (setup, not a course algorithm)' }] },
  { id: 'exact', tab: 'Find exactly', title: 'Find a perfect match', color: 'sky', beats: exactBeats,
    ask: 'How do you find 100 letters in 30,000 without wasting work?',
    code: [
      { file: 'mapping/naive.py', fn: 'naive_search', name: 'Naive search', cost: 'O(n·m) worst case', topic: 'String matching' },
      { file: 'mapping/kmp.py', fn: 'prefix_function', name: 'KMP prefix table', cost: 'O(m)', topic: 'String matching' },
      { file: 'mapping/kmp.py', fn: 'kmp_search', name: 'KMP search', cost: 'O(n + m)', topic: 'String matching' }] },
  { id: 'seeds', tab: 'Find with typos', title: 'Find it despite typos', color: 'mint', beats: seedsBeats,
    ask: 'What if no part of the genome matches exactly?',
    code: [
      { file: 'mapping/kmer_index.py', fn: 'build_kmer_index', name: 'k-mer index', cost: 'O(n) to build once', topic: 'Hashing' },
      { file: 'mapping/seed_extend.py', fn: 'seed_extend_map', name: 'Seed and extend', cost: 'About O(m) lookups plus a small table', topic: 'Hashing and dynamic programming' },
      { file: 'mapping/smith_waterman.py', fn: 'smith_waterman', name: 'Smith-Waterman', cost: 'O(a·b)', topic: 'Dynamic programming' },
      { file: 'mapping/smith_waterman.py', fn: 'banded_smith_waterman', name: 'Banded Smith-Waterman', cost: 'O(m·w)', topic: 'Dynamic programming' }] },
  { id: 'greedy', tab: 'Rebuild', title: 'Rebuild it by overlaps', color: 'tanger', beats: greedyBeats,
    ask: 'How do you solve a jigsaw with no picture on the box?',
    code: [
      { file: 'assembly/greedy.py', fn: 'find_overlaps', name: 'Finding overlaps', cost: 'O(R²·L) worst case, about O(R·L) with the prefix index', topic: 'Hashing' },
      { file: 'assembly/greedy.py', fn: 'greedy_assemble', name: 'Greedy assembly', cost: 'O(R²·L) worst case', topic: 'Greedy algorithms, union-find as in Kruskal' }] },
  { id: 'graph', tab: 'As a graph', title: 'Rebuild it as a graph', color: 'grape', beats: graphBeats,
    ask: 'Can the pieces join themselves up?',
    code: [
      { file: 'assembly/debruijn.py', fn: 'build_graph', name: 'Building the de Bruijn graph', cost: 'O(R·L)', topic: 'Graphs' },
      { file: 'assembly/debruijn.py', fn: 'eulerian_start', name: 'Is there an Eulerian path?', cost: 'O(V + E)', topic: 'Graphs, BFS' },
      { file: 'assembly/debruijn.py', fn: 'hierholzer', name: "Hierholzer's walk", cost: 'O(V + E)', topic: 'Graphs, Euler tours' },
      { file: 'assembly/debruijn.py', fn: 'compress_paths', name: 'Unbranched stretches', cost: 'O(V + E)', topic: 'Graphs' }] },
  { id: 'hard', tab: "Why it's hard", title: 'Why it is hard', color: 'coral', beats: hardBeats,
    ask: 'Why not just compute the perfect answer?',
    code: [
      { file: 'assembly/exact_scs.py', fn: 'exact_scs', name: 'Exact shortest superstring (Held-Karp)', cost: 'O(2^R·R²)', topic: 'NP-completeness, dynamic programming over subsets' },
      { file: 'assembly/greedy.py', fn: 'greedy_scs', name: 'Greedy superstring', cost: 'About O(R²·L)', topic: 'Greedy algorithms' }] },
]
