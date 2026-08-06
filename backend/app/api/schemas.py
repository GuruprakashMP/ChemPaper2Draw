"""Pydantic response/request models for the public API."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class JobOut(ORMModel):
    id: str
    paper_id: str
    status: str
    progress: float
    message: str | None
    error: str | None
    created_at: datetime
    started_at: datetime | None
    finished_at: datetime | None


class PageOut(ORMModel):
    id: str
    number: int
    image_path: str
    width: int
    height: int


class StructureOut(ORMModel):
    id: str
    paper_id: str
    index: int
    page_number: int
    bbox: dict | None
    image_path: str
    engine: str | None
    confidence: float | None
    smiles: str | None
    molblock: str | None
    inchi: str | None
    inchikey: str | None
    formula: str | None
    mol_weight: float | None
    num_atoms: int | None
    num_bonds: int | None
    recognition_status: str
    validation_issues: list | None
    edited: bool
    label: str | None
    duplicate_of: str | None


class PaperOut(ORMModel):
    id: str
    filename: str
    status: str
    error: str | None
    title: str | None
    authors: str | None
    doi: str | None
    year: int | None
    page_count: int
    file_size: int
    created_at: datetime
    structure_count: int = 0
    recognized_count: int = 0


class PaperDetail(PaperOut):
    pages: list[PageOut] = Field(default_factory=list)


class StructureUpdate(BaseModel):
    """Edited molecule from the browser editor; at least one field required."""

    molblock: str | None = None
    smiles: str | None = None
    label: str | None = None

    @model_validator(mode="after")
    def _at_least_one(self) -> StructureUpdate:
        if self.molblock is None and self.smiles is None and self.label is None:
            raise ValueError("Provide molblock, smiles, or label")
        return self


class UploadResult(BaseModel):
    papers: list[PaperOut]
    job_ids: list[str]


class HealthOut(BaseModel):
    status: str
    version: str
    rdkit_version: str
    detector: str
    recognition_engines: dict[str, bool]
