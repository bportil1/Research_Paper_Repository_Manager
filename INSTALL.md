# Research Paper Repository Manager — Installation Guide

**PREPARED & AUTHORED BY BRYAN PORTILLO**

**External installation reference · 4 December 2026**

This guide covers an independent local installation, core-only use through Python, and optional Project Assistant Host (PAH) integration. PAH is **not required** to use Research Paper Repository Manager.

## 1. Requirements and installation modes

| Mode | Requirements | Entry point |
| --- | --- | --- |
| Python API only | Python 3.10+, PyMuPDF | `from reference_manager import ReferenceManager` |
| Standalone web UI | API requirements plus Flask 3.x and a web browser | `python run.py` |
| PAH-managed instance | Web UI dependencies, installed PAH, and discoverable `pah.runtimes` adapter | PAH Instances → New Instance |
| Research Search companion | Separate compatible `paper_searcher` checkout (not included in the supplied snapshot) | Research Search toolbar action, where installed |

The source distribution defines `PyMuPDF>=1.24` as its core dependency and the `web` extra as `Flask>=3.0,<4`. It uses the normal Python build process, which may require packaging tools to be available locally or through an explicitly selected package index.

> **LOCAL-ONLY NOTE** — The application stores library data locally. Package installation may contact a package index unless your environment is configured for offline wheel installation. Research Search, when separately provided, is a different program with its own behavior and requirements.

## 2. Standalone browser installation

From the **standalone** `Research_Paper_Repository_Manager` checkout:

```bash
python3 --version
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[web]'
python run.py
```

Open `http://127.0.0.1:8765`. The standalone `run.py` binds to `127.0.0.1` and uses port **8765**. If another service already holds that port, stop the conflicting service or use the documented PAH-managed independent process mode. The standalone entry point does not offer a port command-line flag.

Alternatively, when working directly from the checkout without installing the Python package in editable mode:

```bash
python -m pip install -r requirements.txt
python run.py
```

Do not launch from an embedded `Project_Assistant_Host/modules/` source copy. The standalone checkout remains the owner of its code and data workflow.

## 3. Core-only Python installation

For scripts or services that do not need Flask:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
```

The alternative `python -m pip install -r requirements-core.txt` installs the core requirement but does **not**, by itself, install the reusable package as a Python distribution; run examples from the source checkout or install the package separately.

```python
from reference_manager import ReferenceManager

manager = ReferenceManager("/absolute/path/to/papers")
print(manager.sync(detect_moves=False, extract_titles=False))
print(manager.list_papers())
```

`ReferenceManager` requires the chosen library root to **already exist** and be a directory. `sync()` creates the paper report and recovery metadata as needed.

## 4. Configure your library

1. Create an ordinary folder outside this repository, e.g. `~/Research/Papers`.
2. Place PDFs directly inside or in nested topic folders.
3. In the browser, open **More → Library Settings** and enter the absolute library path.
4. Select **Sync**. Enable move detection and title extraction as appropriate.
5. Review titles and statuses before saving edits or importing metadata.

The standalone UI stores its selected library in `config.json` at the source checkout root (ignored by Git in this snapshot). The library itself owns:

```text
/path/to/papers/
├── paper_report.csv
└── .paper_manager/
    ├── checkpoints/
    ├── deleted_pdfs/
    └── logs/
```

These are generated research-library state files. Don't place the library itself inside your release source repository, and back it up independently.

## 5. PAH integration (optional)

The `pyproject.toml` entry point registers a `pah.runtimes` adapter called `reference_manager`. Install the standalone repository into the Python environment used for module discovery by your PAH deployment, with the web dependencies enabled:

```bash
python -m pip install -e '.[web]'
```

Then use **PAH → Instances → New Instance** for Reference Manager, when your PAH version supports this contract. PAH assigns a unique instance ID, runtime directory, and local port and launches `python -m reference_manager.process_ui` internally. That module entry point is **not a standalone launcher**: it requires PAH-supplied environment values.

An optional workspace resource named `reference_library` (or recognized `references` / `papers` resource) preselects a library. PAH does **not** infer a PDF library from a generic source-project root. Without such a resource, the instance opens with no library selected and prompts for one.

Each PAH-managed process keeps a private selected-library configuration. Its runtime process isolation does **not** isolate writes if two instances are pointed at the same paper library. Prefer separate library roots for simultaneous independent workflows.

PAH's central launcher, process supervision, and common workspace context are the added host benefits; importing, organizing, moving, and archiving papers remains Reference Manager functionality.

## 6. Optional Research Search companion

The application contains a Research Search toolbar action that looks for `modules/paper_searcher/run.py` **inside the standalone Reference Manager checkout** and uses `127.0.0.1:8770` for the companion service. This snapshot contains an empty nested module directory and **does not provide the companion's source or a working search-provider implementation**.

The repository includes historical nested-submodule metadata, but installation of that missing companion is not part of the core Reference Manager setup. **A separately installed Literature Review Collector is not automatically discovered or launched by this button.** The existing route checks whether port `8770` accepts a connection, and otherwise looks only for the historical nested `modules/paper_searcher/run.py` path. Its missing-module message still suggests recursive Git submodule initialization; that message is obsolete under the standalone-repository model.

**Current independent-use procedure:** install and launch Literature Review Collector according to its own root `INSTALL.md`, using its default `127.0.0.1:8770` address, then open its `/research-search` page directly. Reference Manager's legacy action may reuse the service when that port is reachable, but a port check alone does not establish the service's identity or compatibility. Do not assume PAH setup, installing the `web` extra, or placing a sibling `Literature_Review_Collector` checkout makes that launcher functional. A proper standalone companion-discovery fix is outside this documentation patch.

## 7. Confirm the installation

From the source checkout with the intended environment active:

```bash
python -c "from reference_manager import ReferenceManager; print('ReferenceManager import OK')"
python -m unittest discover -s tests -v
```

Start `python run.py` and verify the local browser loads, then choose a small test library, run Sync, review its records, and inspect `paper_report.csv`. Integration tests may require an installed Flask package; some multi-instance contract checks run without a running PAH server.

## 8. Troubleshooting

| Symptom | What to check |
| --- | --- |
| `ModuleNotFoundError: flask` | Install the `web` extra or `requirements.txt` in the active Python environment |
| `ModuleNotFoundError: fitz` | Install core requirements, including PyMuPDF |
| Browser cannot connect on 8765 | Confirm `python run.py` is running and the port is free |
| Library settings fail | The configured directory must already exist and be accessible |
| No papers appear after Sync | Confirm PDFs are under the selected root; generated `.paper_manager` content is intentionally skipped |
| Research Search reports not installed | The separate `paper_searcher` application is absent from this checkout |
| Two instances interfere with saved metadata | Avoid simultaneous writes to the same `paper_report.csv`; use separate libraries |
| Missing or uncertain title | Review embedded metadata and first-page extraction; correct records manually |
| Restore fails | Check that the archived PDF and destination directory are available and nonconflicting |

## 9. Updating and removing the application

Stop the browser application before updating its source or dependencies. Back up the **library root**, including `paper_report.csv` and `.paper_manager/`, separately from the application source. Update dependencies in your local environment according to your installation method; do not delete the research library when removing an application environment.

Documentation prepared and authored by **Bryan Portillo**. See [README.md](README.md) and [USER_MANUAL.md](USER_MANUAL.md).
