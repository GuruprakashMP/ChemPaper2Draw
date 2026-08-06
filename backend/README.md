# ChemPaper2Draw — Backend

FastAPI service that turns research-paper PDFs into editable chemical
structures. See the [repository README](../README.md) for the full picture.

```bash
python -m venv .venv
.venv/Scripts/activate          # Windows (source .venv/bin/activate on Unix)
pip install -e ".[dev]"
uvicorn app.main:app --reload   # API on http://localhost:8000, docs at /docs
pytest                          # run the test suite
```

Optional OCSR engines (multi-GB ML stacks, install one):

```bash
pip install -e ".[molscribe]"   # PyTorch — Windows/Linux/macOS
pip install -e ".[decimer]"     # TensorFlow — Linux/WSL2/Docker only
```

Configuration is environment-driven with the `CP2D_` prefix
(see `app/core/config.py`): `CP2D_DATABASE_URL`, `CP2D_DATA_DIR`,
`CP2D_RECOGNITION_ENGINE`, `CP2D_RENDER_DPI`, `CP2D_MAX_WORKERS`, …
