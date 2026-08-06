# Contributing to ChemPaper2Draw

Thanks for helping! Issues and pull requests are welcome.

## Development setup

See the [README quick start](README.md#quick-start). In short: backend is a
Python ≥ 3.10 venv with `pip install -e ".[dev]"`, frontend is `npm install`.

## Before you push

Backend (from `backend/`):

```bash
ruff check app tests
ruff format app tests
pytest
```

Frontend (from `frontend/`):

```bash
npm run lint
npm run build
```

CI runs all of the above plus Docker image builds on every PR.

## Guidelines

- Keep the pipeline stages pluggable: new detectors implement
  `app/pipeline/detect/base.py::Detector`, new OCSR engines implement
  `app/pipeline/recognize/base.py::RecognitionEngine`. Heavy ML dependencies
  must stay optional extras with lazy imports.
- The API is versioned (`/api/v1`); breaking changes need a new version.
- Add tests for new behavior. The synthetic-PDF fixture in
  `backend/tests/conftest.py` makes end-to-end pipeline tests cheap — prefer
  that over mocking.
- Chemistry correctness beats convenience: anything that touches molecules
  should round-trip through RDKit in a test (see `test_cdxml.py`).

## Commit style

Conventional commits (`feat:`, `fix:`, `docs:`, `refactor:`, `test:`, `ci:`).
