# Roadmap

## v0.2

- [ ] Reaction scheme detection: arrows, plus signs, reagents/conditions text
      → editable reaction objects, exported as CDXML reaction schemes
- [ ] Compound label OCR: link "**3a**" captions to structures and use them as
      export filenames automatically
- [ ] Re-run recognition per structure from the UI (e.g. after installing an
      engine, or with a different engine)
- [ ] Page viewer with bounding-box overlays

## v0.3

- [ ] Celery/Redis job executor (JobManager interface is already in place)
- [ ] S3-compatible storage backend
- [ ] User accounts (OAuth) and per-user libraries
- [ ] PostgreSQL migrations with Alembic

## Later

- [ ] Binary CDX export
- [ ] Patent XML ingestion
- [ ] Named reaction recognition
- [ ] Confidence-guided AI structure correction
- [ ] Public REST API tokens + rate limiting
- [ ] Plugin system for custom exporters
