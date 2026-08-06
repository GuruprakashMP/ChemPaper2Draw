# ChemPaper2Draw

**Stop redrawing structures from papers.** Upload a chemistry research paper
(PDF) and ChemPaper2Draw finds every chemical structure drawing, converts it
into an editable molecule, lets you fix it in a browser-based ChemDraw-style
editor, and exports **CDXML** (opens directly in ChemDraw), MOL, SDF, SMILES,
InChI, PNG, and SVG — one structure at a time or the whole paper as a ZIP.

[![CI](https://github.com/GuruprakashMP/ChemPaper2Draw/actions/workflows/ci.yml/badge.svg)](https://github.com/GuruprakashMP/ChemPaper2Draw/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

```
PDF ─▶ render pages ─▶ detect structures ─▶ crop + enhance
    ─▶ recognize (OCSR) ─▶ validate (RDKit) ─▶ dedupe
    ─▶ preview / edit in browser ─▶ export CDXML · MOL · SDF · SMILES · …
```

## Features

- **Upload** one or many PDFs (drag & drop), processed as background jobs with
  live progress and cancellation.
- **Detection** of structure drawings on every page — DECIMER-Segmentation
  (Mask R-CNN trained on chemical literature) when installed, with a built-in
  OpenCV line-geometry fallback that needs no ML stack.
- **Recognition (OCSR)** through pluggable engines: [MolScribe] (PyTorch,
  predicts coordinates too) or [DECIMER] (TensorFlow). Without an engine the
  app still detects, crops, and previews every structure — you can draw the
  molecule in the editor yourself.
- **Validation & repair** with RDKit: valences, aromaticity, stereochemistry;
  computes formula, molecular weight, InChI/InChIKey, canonical SMILES.
- **Editing** in the browser with [Ketcher] (EPAM's open-source editor) —
  move/add/delete atoms and bonds, undo/redo, save back with re-validation.
- **Exports**: per-structure or batch. The custom CDXML writer preserves
  coordinates, charges, isotopes, radicals, and stereo wedges, and is
  round-trip verified against RDKit's CDXML parser.
- **Duplicate detection** by InChIKey (batch exports skip duplicates by
  default), **search** by SMILES / formula / label, **metadata** extraction
  (title, authors, DOI, year).
- **Modern UI**: Next.js + Tailwind, dark mode, responsive, GitHub/Linear
  aesthetic.

[MolScribe]: https://github.com/thomas0809/MolScribe
[DECIMER]: https://github.com/Kohulan/DECIMER-Image_transformer
[Ketcher]: https://github.com/epam/ketcher

## Quick start

### Docker (recommended)

```bash
docker compose up --build
```

- Frontend: http://localhost:3000
- API + OpenAPI docs: http://localhost:8000/docs

For automatic structure recognition build with an OCSR engine
(large download):

```bash
INSTALL_ML=molscribe docker compose up --build
```

### Manual (development)

Backend (Python ≥ 3.10):

```bash
cd backend
python -m venv .venv && .venv/Scripts/activate   # source .venv/bin/activate on Unix
pip install -e ".[dev]"
uvicorn app.main:app --reload
```

Frontend (Node ≥ 18):

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:3000, drop in a PDF, and watch the structures appear.

### Enabling recognition engines

| Engine | Install | Stack | Notes |
| --- | --- | --- | --- |
| MolScribe | `pip install -e ".[molscribe]"` | PyTorch | Predicts molfile with drawing coordinates; ~1.5 GB checkpoint from Hugging Face on first run. **Recommended.** |
| DECIMER | `pip install -e ".[decimer]"` | TensorFlow | SMILES output; Linux/WSL2/Docker only (no native Windows TF). Also installs DECIMER-Segmentation for high-quality detection. |
| none | — | — | Detection, cropping, preview, manual drawing, and all exports still work. |

Select explicitly with `CP2D_RECOGNITION_ENGINE=molscribe|decimer|none`
(default `auto` picks the best installed).

## API

REST API versioned under `/api/v1`, interactive docs at `/docs`.

| Endpoint | Purpose |
| --- | --- |
| `POST /api/v1/papers` | Upload PDFs (multipart, multiple files) |
| `GET /api/v1/papers` · `GET /papers/{id}` | List / inspect papers |
| `GET /api/v1/papers/{id}/structures` | Structures with search & filters |
| `PATCH /api/v1/structures/{id}` | Save an edited molecule (re-validated) |
| `GET /api/v1/structures/{id}/export?fmt=` | `cdxml mol sdf smi inchi png svg` |
| `GET /api/v1/papers/{id}/export?fmt=` | `zip` archive or combined `cdxml/sdf/smi` |
| `GET /api/v1/jobs/{id}` · `POST /jobs/{id}/cancel` | Job progress / cancel |
| `GET /api/v1/health` | Version + available engines |

## Project structure

```
backend/          FastAPI app
  app/api/        REST routes + schemas
  app/pipeline/   pdf → detect → enhance → recognize → validate → dedupe
  app/chem/       CDXML writer, format converters, 2D rendering
  app/services/   storage abstraction, background job queue
  app/db/         SQLAlchemy models (SQLite default, PostgreSQL ready)
  tests/          pytest suite (pipeline runs on a generated PDF fixture)
frontend/         Next.js 14 + TypeScript + Tailwind + React Query + Ketcher
docs/             architecture & contributor docs
.github/          CI (ruff + pytest, eslint + build, docker builds)
```

More detail in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Configuration

All backend settings are environment variables prefixed `CP2D_`
([app/core/config.py](backend/app/core/config.py)). Highlights:

| Variable | Default | Purpose |
| --- | --- | --- |
| `CP2D_DATABASE_URL` | SQLite in data dir | Set a `postgresql+psycopg://` URL in production |
| `CP2D_DATA_DIR` | `backend/data` | Uploads, page renders, crops |
| `CP2D_RECOGNITION_ENGINE` | `auto` | `molscribe` / `decimer` / `none` |
| `CP2D_RENDER_DPI` | `300` | Page render resolution |
| `CP2D_MAX_WORKERS` | `2` | Parallel processing jobs |
| `CP2D_MAX_UPLOAD_MB` | `300` | Upload size limit |

## Accuracy expectations

Optical chemical structure recognition is an open research problem. MolScribe
and DECIMER are excellent but not perfect — always eyeball the extracted
molecule against the original crop (shown side by side in the app) before
using it. The built-in OpenCV detector is a heuristic fallback tuned for
precision; install DECIMER-Segmentation for the best detection recall.

## Roadmap

- Reaction scheme detection (arrows, reagents, conditions → editable schemes)
- Compound label OCR (link "3a" in text to the right structure)
- Celery/Redis executor for horizontal scaling (interface already in place)
- S3 storage backend, user accounts & team workspaces
- CDX (binary) export, patent (XML) input

See [docs/ROADMAP.md](docs/ROADMAP.md).

## Contributing

PRs welcome — see [CONTRIBUTING.md](CONTRIBUTING.md). Run `ruff check` +
`pytest` (backend) and `npm run lint` + `npm run build` (frontend) before
pushing; CI enforces both.

## License

[MIT](LICENSE)
