# ChemPaper2Draw backend
#
# Default image: detection + validation + exports (no ML recognition, ~1 GB).
# Full OCSR:     docker build --build-arg INSTALL_ML=molscribe .
#                (adds PyTorch + MolScribe; checkpoint downloads on first run)
FROM python:3.11-slim

ARG INSTALL_ML=none

WORKDIR /srv/app

# libgl/libglib for OpenCV, libxrender/libxext for RDKit drawing
RUN apt-get update && apt-get install -y --no-install-recommends \
    libgl1 libglib2.0-0 libxrender1 libxext6 \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml README.md* ./
COPY app ./app

RUN pip install --no-cache-dir . \
    && if [ "$INSTALL_ML" = "molscribe" ]; then pip install --no-cache-dir ".[molscribe]"; fi \
    && if [ "$INSTALL_ML" = "decimer" ]; then pip install --no-cache-dir ".[decimer]"; fi

ENV CP2D_DATA_DIR=/srv/data
VOLUME /srv/data
EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
