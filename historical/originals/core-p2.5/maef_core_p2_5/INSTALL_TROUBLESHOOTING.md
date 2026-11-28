# Linux editable installation troubleshooting (P2.5)

The `pyproject.toml` uses `setuptools.build_meta` with `setuptools>=68`, which supports PEP 660 editable installation. Old or distribution-modified pip may report `missing the 'build_editable' hook` even when setuptools is compatible. This archive includes a minimal `setup.py` compatibility shim; project metadata remains in `pyproject.toml`.

Recommended on Ubuntu/Linux (Python 3.11+):

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade pip setuptools wheel
python -m pip install -e '.[dev]'
maef --help
python -m pytest -q tests/
```

If your system says `ensurepip is not available`, install the Ubuntu package `python3-venv` (or the version-specific `python3.X-venv`) first.

If build isolation still fails after upgrading pip, try `python -m pip install --no-build-isolation -e '.[dev]'` *after* installing compatible `setuptools` and `wheel` in the activated venv.

For diagnosis:

```sh
python --version
python -m pip --version
python -c "import setuptools, setuptools.build_meta as b; print(setuptools.__version__, hasattr(b, 'build_editable'))"
python -m pip config list
```

The shim does not change MAEF code, contracts, authorization, or project runtime semantics.
