"""Cached loaders for genomes, k-mer indexes and benchmark CSVs."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import streamlit as st

from genomelens.fasta import read_fasta
from genomelens.mapping.kmer_index import build_kmer_index

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
BENCH = ROOT / "results" / "benchmarks"
FIGS = ROOT / "results" / "figures"
MANIFEST = ROOT / "data" / "MANIFEST.md"

SEED_K = 12
READ_LEN = 100
# only these two genomes ever run live; E. coli is far too big for a laptop demo
LIVE_GENOMES = {"phiX174 (5,386 letters)": "phix174", "SARS-CoV-2 (29,903 letters)": "sarscov2"}
GENOME_LENGTHS = {"phix174": 5386, "sarscov2": 29903, "lambda": 48502, "ecoli": 4641652}
GENOME_NAMES = {"phix174": "phiX174", "sarscov2": "SARS-CoV-2", "lambda": "lambda", "ecoli": "E. coli"}


def genome_available(name: str) -> bool:
    return (RAW / f"{name}.fasta").exists()


def require_genome(name: str) -> bool:
    """Show a friendly error and return False when the genome hasn't been downloaded."""
    if genome_available(name):
        return True
    st.error(f"`data/raw/{name}.fasta` is missing. Run `python scripts/download_genomes.py` first.")
    return False


@st.cache_data(show_spinner=False)
def load_genome(name: str) -> str:
    return read_fasta(RAW / f"{name}.fasta")[1]


@st.cache_resource(show_spinner=False)
def load_index(name: str, k: int = SEED_K) -> dict[str, list[int]]:
    return build_kmer_index(load_genome(name), k)


@st.cache_data(show_spinner=False)
def load_csv(stem: str) -> pd.DataFrame:
    return pd.read_csv(BENCH / f"{stem}.csv")
