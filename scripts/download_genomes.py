"""Download the reference genomes from NCBI into data/raw/ and log them in data/MANIFEST.md."""

import argparse
import datetime
import sys
import time
from pathlib import Path

import requests

from genomelens.fasta import clean_sequence, parse_fasta_text, write_fasta

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
MANIFEST = ROOT / "data" / "MANIFEST.md"
URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db=nuccore&id={acc}&rettype=fasta&retmode=text"

GENOMES = [
    ("phix174", "NC_001422.1", 5386),
    ("sarscov2", "NC_045512.2", 29903),
    ("lambda", "NC_001416.1", 48502),
    ("ecoli", "NC_000913.3", 4641652),
]


def fetch(url: str, retries: int = 2) -> str:
    for attempt in range(retries + 1):
        try:
            r = requests.get(url, timeout=120)
            r.raise_for_status()
            return r.text
        except requests.RequestException as e:
            print(f"  request failed ({e}), attempt {attempt + 1} of {retries + 1}")
            time.sleep(3)
    raise RuntimeError("download failed")


def add_manifest_row(name: str, acc: str, url: str, length: int) -> None:
    if not MANIFEST.exists():
        MANIFEST.write_text(
            "# Data manifest\n\nEvery downloaded file, written by scripts/download_genomes.py.\n\n"
            "| Short name | Accession | URL | Length (bp) | Downloaded |\n|---|---|---|---|---|\n"
        )
    lines = [l for l in MANIFEST.read_text().splitlines() if not l.startswith(f"| {name} |")]
    lines.append(f"| {name} | {acc} | {url} | {length} | {datetime.date.today().isoformat()} |")
    MANIFEST.write_text("\n".join(lines) + "\n")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--force", action="store_true", help="download again even if the file exists")
    args = parser.parse_args()
    RAW.mkdir(parents=True, exist_ok=True)

    for i, (name, acc, expected) in enumerate(GENOMES):
        out = RAW / f"{name}.fasta"
        if out.exists() and not args.force:
            print(f"{name}: {out.name} exists, skipping (use --force to download again)")
            continue
        if i > 0:
            time.sleep(1)
        url = URL.format(acc=acc)
        print(f"{name}: downloading {acc}")
        try:
            text = fetch(url)
        except RuntimeError:
            sys.exit(f"Could not download {acc} ({name}). Download it by hand from "
                     f"https://www.ncbi.nlm.nih.gov/nuccore/{acc} into {out}.")
        header, seq = parse_fasta_text(text)
        seq, replaced = clean_sequence(seq)
        if len(seq) != expected:
            print(f"  WARNING: length {len(seq)} differs from expected {expected}")
        print(f"  length {len(seq)}, non-ACGT letters replaced: {replaced}")
        write_fasta(out, header, seq)
        add_manifest_row(name, acc, url, len(seq))


if __name__ == "__main__":
    main()
