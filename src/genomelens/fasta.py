"""Minimal FASTA reader and sequence cleaner (no Biopython)."""

from pathlib import Path

VALID_BASES = "ACGT"


def parse_fasta_text(text: str) -> tuple[str, str]:
    """Parse the first record of FASTA text.

    Returns (header without '>', sequence joined across lines).
    Time O(n), space O(n) for n characters of input.
    """
    header = ""
    parts: list[str] = []
    seen_header = False
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        if line[0] == ">":
            if seen_header:
                break  # only the first record
            header = line[1:]
            seen_header = True
        else:
            parts.append(line)
    return header, "".join(parts)


def read_fasta(path: str | Path) -> tuple[str, str]:
    """Read the first record of a FASTA file. Returns (header, sequence)."""
    return parse_fasta_text(Path(path).read_text())


def clean_sequence(seq: str) -> tuple[str, int]:
    """Uppercase seq and replace any letter that is not A, C, G or T with 'A'.

    Returns (clean sequence, number of letters replaced). Time and space O(n).
    """
    out = []
    replaced = 0
    for ch in seq.upper():
        if ch == "A" or ch == "C" or ch == "G" or ch == "T":
            out.append(ch)
        else:
            out.append("A")
            replaced += 1
    return "".join(out), replaced


def write_fasta(path: str | Path, header: str, seq: str, width: int = 70) -> None:
    """Write one FASTA record with lines of `width` letters."""
    lines = [">" + header]
    for i in range(0, len(seq), width):
        lines.append(seq[i : i + width])
    Path(path).write_text("\n".join(lines) + "\n")
