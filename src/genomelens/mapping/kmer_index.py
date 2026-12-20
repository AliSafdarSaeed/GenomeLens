"""Hash index from every k-mer of a genome to the positions where it occurs."""

MIN_K, MAX_K = 11, 15


def build_kmer_index(genome: str, k: int = 12) -> dict[str, list[int]]:
    """Map every k-mer of genome to the sorted list of its 0-based start positions.

    Time O(n * k) for the slicing and hashing (O(n) hash insertions),
    space O(n) positions plus up to min(n, 4^k) keys.
    """
    if not MIN_K <= k <= MAX_K:
        raise ValueError(f"k must be between {MIN_K} and {MAX_K}, got {k}")
    index: dict[str, list[int]] = {}
    for i in range(len(genome) - k + 1):
        kmer = genome[i : i + k]
        hits = index.get(kmer)
        if hits is None:
            index[kmer] = [i]
        else:
            hits.append(i)
    return index
