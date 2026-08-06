"""End-to-end API tests: upload -> pipeline -> structures -> edit -> export."""

from __future__ import annotations

import io
import zipfile

from fastapi.testclient import TestClient


def _upload(client: TestClient, pdf_bytes: bytes) -> dict:
    response = client.post(
        "/api/v1/papers",
        files={"files": ("sample-paper.pdf", pdf_bytes, "application/pdf")},
    )
    assert response.status_code == 201, response.text
    return response.json()


def test_health(client: TestClient) -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["detector"] in ("opencv", "decimer-segmentation")


def test_full_pipeline_flow(client: TestClient, sample_pdf_bytes: bytes) -> None:
    result = _upload(client, sample_pdf_bytes)
    paper_id = result["papers"][0]["id"]
    job_id = result["job_ids"][0]

    # Jobs run synchronously in tests, so everything is already done.
    job = client.get(f"/api/v1/jobs/{job_id}").json()
    assert job["status"] == "completed", job

    paper = client.get(f"/api/v1/papers/{paper_id}").json()
    assert paper["status"] == "completed"
    assert paper["page_count"] == 1
    assert paper["doi"] == "10.1000/demo.12345"
    assert len(paper["pages"]) == 1

    structures = client.get(f"/api/v1/papers/{paper_id}/structures").json()
    assert structures, "the aspirin drawing should have been detected"
    first = structures[0]
    assert first["page_number"] == 1
    # No ML engine in tests: detected but not recognized.
    assert first["recognition_status"] == "unrecognized"

    # The crop image should be served.
    image = client.get(f"/files/{first['image_path']}")
    assert image.status_code == 200
    assert image.headers["content-type"] == "image/png"


def test_edit_and_export_structure(client: TestClient, sample_pdf_bytes: bytes) -> None:
    result = _upload(client, sample_pdf_bytes)
    paper_id = result["papers"][0]["id"]
    structures = client.get(f"/api/v1/papers/{paper_id}/structures").json()
    structure_id = structures[0]["id"]

    # Simulate a user drawing aspirin in the editor.
    response = client.patch(
        f"/api/v1/structures/{structure_id}",
        json={"smiles": "CC(=O)Oc1ccccc1C(=O)O", "label": "compound 1"},
    )
    assert response.status_code == 200, response.text
    updated = response.json()
    assert updated["formula"] == "C9H8O4"
    assert updated["recognition_status"] == "recognized"
    assert updated["edited"] is True
    assert updated["inchikey"]

    for fmt in ("mol", "sdf", "smi", "inchi", "cdxml", "svg", "png"):
        export = client.get(f"/api/v1/structures/{structure_id}/export", params={"fmt": fmt})
        assert export.status_code == 200, f"{fmt}: {export.text}"
        assert export.content
    cdxml = client.get(f"/api/v1/structures/{structure_id}/export", params={"fmt": "cdxml"}).text
    assert "<CDXML" in cdxml and "<fragment" in cdxml

    # Batch exports.
    combined = client.get(f"/api/v1/papers/{paper_id}/export", params={"fmt": "sdf"})
    assert combined.status_code == 200
    assert b"$$$$" in combined.content

    archive = client.get(f"/api/v1/papers/{paper_id}/export", params={"fmt": "zip"})
    assert archive.status_code == 200
    names = zipfile.ZipFile(io.BytesIO(archive.content)).namelist()
    assert any(n.startswith("cdxml/") for n in names)
    assert any(n.endswith(".csv") for n in names)


def test_search_and_duplicates(client: TestClient, sample_pdf_bytes: bytes) -> None:
    result = _upload(client, sample_pdf_bytes)
    paper_id = result["papers"][0]["id"]
    structures = client.get(f"/api/v1/papers/{paper_id}/structures").json()
    structure_id = structures[0]["id"]
    client.patch(f"/api/v1/structures/{structure_id}", json={"label": "cmpd 7a"})

    found = client.get(f"/api/v1/papers/{paper_id}/structures", params={"q": "7a"}).json()
    assert [s["id"] for s in found] == [structure_id]

    missing = client.get(
        f"/api/v1/papers/{paper_id}/structures", params={"q": "no-such-thing"}
    ).json()
    assert missing == []


def test_rejects_non_pdf(client: TestClient) -> None:
    response = client.post(
        "/api/v1/papers", files={"files": ("evil.exe", b"MZ...", "application/exe")}
    )
    assert response.status_code == 415


def test_delete_paper(client: TestClient, sample_pdf_bytes: bytes) -> None:
    result = _upload(client, sample_pdf_bytes)
    paper_id = result["papers"][0]["id"]
    assert client.delete(f"/api/v1/papers/{paper_id}").status_code == 204
    assert client.get(f"/api/v1/papers/{paper_id}").status_code == 404
