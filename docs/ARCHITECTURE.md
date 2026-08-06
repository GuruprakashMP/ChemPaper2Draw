# Architecture

## Overview

ChemPaper2Draw is a two-service application:

```
┌────────────────────┐        REST (JSON)         ┌─────────────────────────┐
│  frontend (Next.js) │ ◀────────────────────────▶ │  backend (FastAPI)      │
│  React Query state  │        /files (images)     │                         │
│  Ketcher editor     │                            │  ┌───────────────────┐  │
└────────────────────┘                             │  │ job queue (threads)│ │
                                                   │  └─────────┬─────────┘  │
                                                   │            ▼            │
                                                   │  processing pipeline    │
                                                   │  SQLAlchemy ── SQLite/PG│
                                                   │  Storage ──── data dir  │
                                                   └─────────────────────────┘
```

## Processing pipeline

Every uploaded PDF becomes one `Job` row processed by
`app/pipeline/runner.py`:

1. **Metadata** (`pipeline/metadata.py`) — PDF info dict + DOI/year regex over
   the first two pages of text.
2. **Page rendering** (`pipeline/pdf.py`) — PyMuPDF renders pages to PNG at
   `CP2D_RENDER_DPI` (default 300), one page at a time so 1000-page PDFs
   stream through in constant memory.
3. **Detection** (`pipeline/detect/`) — returns bounding boxes per page.
   - `decimer_detector` wraps DECIMER-Segmentation's Mask R-CNN (optional).
   - `opencv_detector` is the always-available fallback: Otsu binarization →
     morphological close → connected components → per-blob scoring using ink
     density and Hough line segments at "bond-like" angles (chemistry line art
     has long slanted segments; text is short axis-aligned strokes).
4. **Enhancement** (`pipeline/enhance.py`) — pad, upscale small crops,
   denoise, CLAHE contrast, white margin.
5. **Recognition** (`pipeline/recognize/`) — pluggable OCSR engines resolved
   once per process: MolScribe (preferred: emits a molfile with coordinates)
   or DECIMER (SMILES). Absence of an engine degrades gracefully to
   `unrecognized` structures.
6. **Validation** (`pipeline/validate.py`) — RDKit parse (molblock preferred,
   SMILES fallback), partial-sanitization repair for common OCSR mistakes,
   then canonical SMILES, molblock with 2D coords, InChI/InChIKey, formula,
   molecular weight.
7. **Deduplication** (`pipeline/dedupe.py`) — same InChIKey within a paper ⇒
   `duplicate_of` pointing at the first occurrence.

Progress is reported through a callback that updates the `Job` row and checks
the cooperative cancellation flag between steps.

## CDXML export

`app/chem/cdxml.py` writes ChemDraw's XML format directly (no external
dependency): kekulized molecule, coordinates rescaled so the median bond is
30 pt (ChemDraw's default), Y axis flipped, elements/charges/isotopes/radicals
as node attributes, wedge/hash displays from RDKit bond wedging, multiple
molecules laid out in a grid with caption text. The test suite round-trips the
output through RDKit's `MolsFromCDXML` to guarantee ChemDraw compatibility.

## Job queue

`app/services/jobs.py` runs jobs on a `ThreadPoolExecutor` and tracks state in
the `jobs` table (queued → running → completed/failed/cancelled + progress +
message). The interface is deliberately narrow — `submit`, `request_cancel`,
state via DB — so a Celery/Redis executor can replace the thread pool for
horizontally scaled deployments without touching the API layer. Set
`CP2D_SYNC_JOBS=true` to run jobs inline (used by the test suite).

## Storage

`app/services/storage.py` maps logical keys (`papers/{id}/original.pdf`,
`papers/{id}/pages/page-0001.png`, `papers/{id}/structures/structure-0001.png`)
onto `CP2D_DATA_DIR`. Paths stored in the database are always relative, so the
data directory can move, and an S3-backed implementation only needs to map the
same keys to object names. The FastAPI app serves the directory read-only at
`/files/…`.

## Database schema

| Table | Purpose |
| --- | --- |
| `papers` | Upload + bibliographic metadata + processing status |
| `pages` | One row per rendered page (image path, pixel dimensions) |
| `structures` | Crop bbox/image, recognition output, validated chemistry, label, duplicate link, edit flag |
| `jobs` | Background processing state, progress, cancellation |

SQLite by default (`data/chempaper2draw.db`); any SQLAlchemy URL via
`CP2D_DATABASE_URL` — models avoid dialect-specific features.

## Frontend

Next.js 14 App Router, TypeScript strict, Tailwind. Server components render
the shell; data-driven views are client components using React Query with
polling intervals that activate only while a paper is `queued`/`processing`.
Ketcher (ketcher-react + ketcher-standalone) runs the Indigo engine fully
client-side and is dynamically imported (`ssr: false`) only when the user
opens the edit tab. Saving posts the molfile to `PATCH /structures/{id}`,
which re-validates server-side and refreshes all derived properties.
