# Research Paper Repository Manager — User Manual

**PREPARED & AUTHORED BY**

**BRYAN PORTILLO**

Research Paper Repository Manager software development and documentation

**Audience:** Researchers, graduate students, reviewers, and software users

**Edition:** 4 December 2026 · Source-aligned external user reference

**Operating modes:** Standalone local application; reusable Python API; optional PAH-hosted instance

> **Attribution** — Research Paper Repository Manager is presented here as Bryan Portillo's research software and documentation work. PDF metadata parsing, BibTeX/CSV interchange, and text-similarity matching use established methods and external Python packages. This guide does not claim authorship of those underlying techniques or dependencies.

## Start here

A typical session is: **select a local PDF library → synchronize → review records → import or correct metadata → save → inspect history/checkpoints**. The core library and all PDF files remain under the selected local directory.

For installation, see [INSTALL.md](INSTALL.md). To launch the standalone UI from its source directory after installing browser dependencies:

```bash
python run.py
```

Open `http://127.0.0.1:8765` and select a library through **More → Library Settings**.

## 1. Understand the local library model

The application works with a directory you own. PDFs may be placed at its root or inside topic directories:

```text
Papers/
├── Software_Quality/
│   ├── paper-a.pdf
│   └── paper-b.pdf
├── Information_Theory/
│   └── paper-c.pdf
├── paper_report.csv
└── .paper_manager/
    ├── checkpoints/
    ├── deleted_pdfs/
    └── logs/
```

`paper_report.csv` is the current paper-record table. It stores identity, topic, bibliographic fields, status, file state, original paths, and timestamps. `.paper_manager/` contains local history, checkpoints, and archived PDFs. The scanner excludes this internal directory to avoid rediscovering archived files as active papers.

### Record identity and file state

| Field or state | Meaning |
| --- | --- |
| `PaperID` | Stable identifier used to address a paper record |
| `Topic` | Primarily the paper's current top-level folder or import inbox |
| `Path` / `Filename` | Known physical file location and name, where applicable |
| `SHA256` | Optional content digest used to help recognize moved/renamed PDFs |
| `Present` | PDF currently found in the selected library |
| `Missing` | Previously known PDF not found by the latest scan |
| `Deleted` | PDF moved into the library's managed archive area |
| `Reference Only` | Imported bibliographic record without a managed PDF |

> **IMPORTANT** — `Missing` does not mean deliberately deleted, and `Reference Only` is not proof that a PDF exists. Confirm file state before using Open PDF, Move, Archive, or Restore.

## 2. Navigate the interface

The current browser interface includes a left **Topics** sidebar, summary counters, a searchable record table, status filters, per-paper actions, and the **Sync**, **Save**, **Research Search**, and **More** controls.

- **Topics** groups available records by their topic field. Select a topic to restrict the table.
- **Search** filters displayed records using text across available record fields.
- **Status filter** narrows the view to a particular reading/review status.
- **Record actions** include opening a PDF, showing its folder, copying a path, changing a title, moving a PDF, archiving, or restoring where appropriate.
- **More** provides library settings, CSV/BibTeX imports, metadata extraction, duplicate review, history, checkpoints, recovery, and full CSV export.

### Reading/review status

| Status | Suggested interpretation |
| --- | --- |
| `Needs Review` | Metadata or paper still needs attention |
| `Priority` | Marked for higher-priority review |
| `Read` | User has reviewed the paper |
| `Cited` | Marked as cited in the research workflow |
| `OK` | Record accepted without immediate review action |
| `Ignore` | Record intentionally excluded from ordinary review |

These statuses are organizational labels, not independent verification that the associated research has been evaluated or cited correctly.

## 3. Create or select a paper library

1. Prepare an existing local directory containing PDFs, optionally arranged by topic folders.
2. Open **More → Library Settings**.
3. Enter the absolute directory path and save.
4. Select **Sync** and wait for the local job status to finish.
5. Review the total and topic/status counters.

The standalone application stores the selected path in the checkout's local `config.json`; PAH-launched instances store their selection in an instance-specific runtime configuration file. The selected **paper library**, not either configuration file, owns the report and archive data.

## 4. Synchronize and recognize file changes

Use **Sync** when adding new PDFs, changing folder placement outside the interface, or refreshing the catalog.

| Option | Operation |
| --- | --- |
| Detect moved or renamed PDFs | Calculate/use file digests when enabled to match discovered PDFs with known records |
| Extract missing titles | Read available PDF metadata and first-page text heuristically when a title is blank or placeholder |

The sync preserves known bibliographic fields where records can be matched, adds newly observed PDFs, labels missing active files, and keeps archived records. It does not automatically resolve all same-title, same-filename, or changed-content ambiguities. Review the summary and any unexpected file states.

> **CAUTION** — PDF title extraction is heuristic. It may select a heading, an author line, or incomplete content. Verify titles, authors, and citation details against the actual paper before using them in publications.

## 5. Edit and save paper metadata

A record can include title, authors, publication year, venue, DOI, BibTeX key, abstract, keywords, notes, reading status, and file information. Edit supported fields through the table and record menus, then choose **Save** to persist them.

The report writer normalizes columns, repairs duplicate internal IDs when detected, checks CSV round-tripping, and refuses a destructive write that would replace a nonempty report with an empty one. It creates a checkpoint around supported operations. These precautions do not make simultaneous edits from two separate processes conflict-free.

Use **Export Full CSV** from More to save a client-side CSV copy of the currently loaded complete record set.

## 6. Import CSV metadata

Choose **More → Import / Transfer CSV**. The import recognizes the standard paper columns and common aliases such as `paper title`, `author`, `journal`, and `reading status`.

It matches rows using available identities in this order: PaperID, hash, DOI, path, filename, normalized title, and sufficiently similar title. For existing records, it transfers bibliographic metadata while protecting file ownership fields such as topic, path, filename, hash, and file state.

The default leaves unmatched imported rows unmatched. Enable **Create unmatched rows** to create *reference-only* entries in a `CSV Import Inbox`, without pretending files have been downloaded or registered.

Unrecognized columns with values are retained in the Notes field as imported extra-field metadata. Review matches and resulting notes before assuming an import was exact.

## 7. Import BibTeX references

Choose **More → Import BibTeX** and select a `.bib` file. The parser reads compatible entries and attempts to match them against existing papers using DOI or title similarity. Strong matches update citation-related fields. Other entries are added as *reference-only* rows in the `BibTeX Inbox`.

The import returns counts for processed, matched, and created entries, along with limited information about uncertain candidate matches. It does not download missing PDFs or verify that every imported citation is bibliographically correct.

## 8. Extract PDF titles and metadata

Choose **More → Extract PDF Titles & Metadata** to update records for available PDFs. The extractor uses PyMuPDF to read embedded title/author/keywords/subject fields and applies first-page text heuristics to find a likely title. It updates fields when they are blank or have a recognized missing-title placeholder, rather than indiscriminately replacing all prior edits.

Extraction runs as a local job. Review reported errors and updated counts. Some PDFs have malformed, scanned, or sparse metadata; automatic extraction is not a substitute for manual verification.

## 9. Review possible duplicates

Choose **More → Duplicate Review**. The application groups duplicate candidates based on matching SHA-256 values, matching DOI values, or highly similar normalized titles. It provides similarity values for review.

The duplicate review **does not automatically merge or delete records**. Similar titles can describe distinct editions or papers; inspect the PDF, DOI, and year before deciding how to organize records.

## 10. Move, archive, and restore PDFs

Use the per-paper actions only on appropriate file states:

1. **Move to Topic** moves a present PDF to an existing or newly created topic directory and updates its record. A destination filename collision is rejected.
2. **Archive** moves a present PDF beneath `.paper_manager/deleted_pdfs/` and records its original location.
3. **Restore** moves an archived PDF back to its original or selected topic location. A destination collision is rejected.

The application creates checkpoints for these operations and logs their details. File movements change the filesystem; use a test library when first learning this workflow.

> **CAUTION** — An application archive is not an off-machine backup. If the entire library root is deleted, its archive and checkpoints may be lost with the PDFs.

## 11. Checkpoints, history, and recovery

**More → History** shows recent logged operations. **More → Checkpoints** lists available saved report snapshots and selected file copies.

**Restore Latest Report Checkpoint** restores the latest nonempty `paper_report.csv` checkpoint. It first creates an emergency copy of the current report when one exists. This action restores the **report**, not an arbitrary full historical state of all PDFs in the library. Inspect physical files afterward and synchronize when necessary.

Keep independent backups of your PDFs, report, and `.paper_manager/` directory. Checkpoint evidence is limited to the operations performed by this application.

## 12. Background jobs

Synchronization, BibTeX/CSV imports, and metadata extraction use local job IDs and progress/status reporting in the browser. Job state is process-local and can be lost when the process exits; completed library files and reports persist in the selected library.

If a job fails, inspect its displayed error and technical details; avoid launching a second conflicting write to the same report without checking the first job's status.

## 13. Research Search companion

The **Research Search** button requests the separate `paper_searcher` application at local port **8770**, launching it from `modules/paper_searcher/run.py` when that source exists. The current provided repository snapshot does **not** include that companion's implementation. The button may therefore report that the module is missing.

Research Search checks the live PAH policy before launch or reuse. Standalone use requires explicit process-level permission (see INSTALL.md); missing policy support, hard offline settings and managed host denial block the action. A previously launched companion is not automatically terminated by revocation, and a separately running listener is not automatically adopted. The companion itself must enforce policy before provider requests; this launch guard does not guarantee that an already-open companion window is offline.

No automated paper discovery, external provider capability, or search-result ingestion is guaranteed by the Reference Manager package alone. Treat the companion as a separate installation with independently verified functionality.

## 14. PAH-managed instances

When installed with its `web` dependencies, Reference Manager advertises a `pah.runtimes` adapter. A compatible PAH host can start multiple independent local UI processes. PAH owns their instance IDs, runtime paths, ports, and lifecycle; Reference Manager owns the library records and operations.

A PAH workspace can explicitly declare a `reference_library` resource to choose a paper library at launch. Without that resource, the user selects a library in the new instance. Opening different libraries in independent instances keeps their selected configurations and data directories separate.

**Shared-library boundary:** two PAH instances targeting the same physical library are not independent editing transactions. Avoid writing concurrently to the same `paper_report.csv` and `.paper_manager/` storage.

## 15. Reusable Python API

The supported programmatic entry point is `reference_manager.ReferenceManager`, which does not import Flask:

```python
from reference_manager import ReferenceManager

manager = ReferenceManager("/path/to/papers")
summary = manager.sync(detect_moves=True, extract_titles=False)
all_papers = manager.list_papers()
duplicate_groups = manager.find_duplicates()
recent_history = manager.history()

print(summary)
print(f"Records: {len(all_papers)}; possible duplicate groups: {len(duplicate_groups)}")
```

Additional public methods include `get_paper`, `save_papers`, `extract_metadata`, `import_csv`, `import_bibtex_text`, `move_paper`, `archive_paper`, `restore_paper`, `checkpoints`, and `restore_latest_checkpoint`. File operations should be used against an intentionally selected library and with backups in place.

## 16. Troubleshooting and responsible use

| Symptom | Recommended check |
| --- | --- |
| Browser opens without records | Select an existing library and run Sync |
| A paper is missing | Verify the physical path, sync results, and Missing state |
| A file move fails | Ensure the PDF is Present and the destination filename is free |
| Titles are inaccurate | Correct them manually and check metadata/first-page heuristics |
| BibTeX citation has no PDF | Reference-only entries intentionally do not create PDFs |
| Two browser windows show unexpected state | Verify their selected library roots and avoid simultaneous writes to one library |
| Research Search cannot launch | Confirm the optional companion checkout exists separately |
| A restore updates metadata but not paper files | Report-checkpoint restore restores CSV records, not every PDF |

## Glossary and attribution

| Term | Meaning |
| --- | --- |
| Paper report | `paper_report.csv`, the current library metadata table |
| Topic | Folder or classification used to group papers |
| PaperID | Application-managed stable record identifier |
| Reference-only record | Bibliographic entry with no managed PDF |
| Checkpoint | Recorded report snapshot and, for selected operations, supporting file copy |
| Research Search | Optional separate companion process; not bundled in this snapshot |
| PAH | Project Assistant Host, an optional instance orchestrator |

**Document author: Bryan Portillo.** Research Paper Repository Manager implementation and documentation are attributed to Bryan Portillo for this release presentation. The PDF parser, metadata standards, bibliographic formats, and third-party dependencies retain their separate origin and attribution. Feature behavior may depend on installed optional components and the particular source revision.
