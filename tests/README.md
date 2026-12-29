# Running the tests

Follow the [setup instructions](../README.md#quick-start) through the editable install.
Run these commands from the repository root with the virtual environment active.

| Scope | Command |
|---|---|
| Full suite with skip reasons | `python -m pytest -q -rs` |
| One file | `python -m pytest tests/test_metrics_edge_cases.py` |
| One test | `python -m pytest tests/test_fasta_edge_cases.py::test_empty_input` |
| Integration tests | `python -m pytest tests/test_integration.py` |
| Dashboard interactions | `python -m pytest tests/test_app.py` |
| Navigation and benchmark files | `python -m pytest tests/test_navigation.py tests/test_benchmark_consistency.py` |

## Local data and skips

The edge-case and integration tests use small synthetic inputs. File tests write to
pytest's `tmp_path` directory. Dashboard and benchmark checks read the committed
files in `data/raw/`, `results/benchmarks/` and `results/figures/`.

- Some dashboard and mapping tests skip if `data/raw/phix174.fasta` is missing.
- The byte-for-byte simulation regression test also needs
  `data/reads/phix174_cov10_err0.01.csv`. A fresh checkout normally skips this case.
  To include it, follow steps 1 and 2 of the [full pipeline](../README.md#reproduce-the-full-pipeline)
  with the default seed. These scripts can update the manifest and replace local read files.

## Adding tests

Place new `test_*.py` files in this directory. Use fixed seeds for randomized fixtures
and `tmp_path` for generated files. Keep benchmark checks independent of machine speed.
For dashboard imports, `conftest.py` adds the app directory to the test import path.
