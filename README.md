# Research Paper Repository Manager

**A local-first research PDF library and reference-management workbench**

**PREPARED & AUTHORED BY BRYAN PORTILLO**

Research Paper Repository Manager software and documentation

**External-user edition · 4 December 2026**

Research Paper Repository Manager organizes a collection of locally stored research PDFs and associated bibliographic records. It provides a standalone browser interface and a reusable Python API for maintaining paper metadata, topic folders, reading status, duplicate candidates, and recovery checkpoints. The paper library remains on the user's filesystem; PAH integration is optional.

## What it offers

| Capability | What users can do |
| --- | --- |
| Local library synchronization | Find PDFs, add new records, identify missing files, and recognize moves or renames when matching hashes exist |
| Paper metadata | Review and edit titles, authors, venues, years, DOIs, keywords, notes, and citation keys |
| Topic and reading workflows | Browse topic folders, search/filter records, and assign review/reading statuses |
| Metadata acquisition | Extract embedded PDF metadata and heuristic first-page titles |
| Bibliographic import | Merge compatible CSV metadata and BibTeX entries into the library |
| Duplicate review | Inspect candidate duplicates by hash, DOI, or title similarity |
| File lifecycle | Move papers between topic folders; archive and restore local PDFs |
| Recovery evidence | Inspect operation history, checkpoints, and a recoverable paper report |
| Optional orchestration | Run standalone or open separately managed instances through PAH |

> **SCOPE** — This is a local PDF library manager, not an automatic scholarly literature retrieval service. A **Research Search** button is present, but it requires a separate companion checkout that is **not included in this repository snapshot**. Its availability and supported search providers depend on that companion installation. Research Search launch/reuse requires the PAH_Shared runtime policy contract and explicit effective permission; the local library does not. This guard does not verify provider-side enforcement in the missing companion.

## Quick start

Requirements: **Python 3.10 or newer**; Flask for the browser interface; PyMuPDF for PDF metadata extraction.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[web]'
python run.py
```

Open `http://127.0.0.1:8765`, choose **Library Settings**, and point the application to an **existing** directory containing your PDFs. Select **Sync** to build or refresh the paper catalog.

```text
research_papers/
├── Security/
│   └── example-paper.pdf
├── Machine_Learning/
│   └── another-paper.pdf
├── paper_report.csv       # generated after synchronization
└── .paper_manager/        # generated checkpoints, deleted PDFs, logs
```

Keep your paper library **outside the application's source checkout**. Library metadata and checkpoints are data, not repository source files.

## Use the Python API without the browser

```bash
python -m pip install -e .
```

```python
from reference_manager import ReferenceManager

manager = ReferenceManager("/path/to/research_papers")
summary = manager.sync(detect_moves=True, extract_titles=False)
records = manager.list_papers()
possible_duplicates = manager.find_duplicates()
print(summary, len(records), len(possible_duplicates))
```

The supported public integration surface is `reference_manager.ReferenceManager`. Flask routes and internal services are not required to use this API.

## Standalone and PAH-hosted operation

| Standalone | With Project Assistant Host (PAH) |
| --- | --- |
| Launch `python run.py` on local port 8765 | Launch a separate Reference Manager process from PAH's Instances interface |
| Select and manage a local library | Optionally preselect a PAH `reference_library` resource |
| Maintain library reports, metadata, and checkpoints | PAH supplies instance identity, process lifecycle, runtime directory, and port |
| Use the same paper-library functionality | Reference Manager **continues to own** paper data and library operations |

Different PAH processes can keep different **selected-library configurations**. Two processes editing the **same** library still share its `paper_report.csv` and `.paper_manager/` data; concurrent writes to the same library are not guaranteed conflict-free.

## Documentation

- [Installation Guide](INSTALL.md) — standalone, API-only, and PAH-hosted setup
- [User Manual](USER_MANUAL.md) — library workflows, metadata, recovery, and limitations

## Attribution and scientific-use boundaries

**Documentation prepared and authored by Bryan Portillo.** Research Paper Repository Manager is presented as Bryan Portillo's software development work; the application incorporates established PDF metadata, bibliographic interchange, and text-similarity methods, including third-party libraries where installed. These techniques and dependencies are not claimed as original inventions.

Metadata extracted from PDFs is provisional until reviewed. Duplicate suggestions are candidates, not proof that two bibliographic records refer to the same publication. Operation checkpoints are recovery aids, not a substitute for maintaining backups of your research collection.
