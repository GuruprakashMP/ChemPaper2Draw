"""SQLAlchemy ORM models."""

from __future__ import annotations

import enum
import uuid
from datetime import datetime, timezone

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def _uuid() -> str:
    return uuid.uuid4().hex


def _now() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class PaperStatus(str, enum.Enum):
    QUEUED = "queued"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class JobStatus(str, enum.Enum):
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class Paper(Base):
    __tablename__ = "papers"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_uuid)
    filename: Mapped[str] = mapped_column(String(512))
    status: Mapped[str] = mapped_column(String(16), default=PaperStatus.QUEUED.value)
    error: Mapped[str | None] = mapped_column(Text, default=None)

    title: Mapped[str | None] = mapped_column(Text, default=None)
    authors: Mapped[str | None] = mapped_column(Text, default=None)
    doi: Mapped[str | None] = mapped_column(String(256), default=None)
    year: Mapped[int | None] = mapped_column(Integer, default=None)

    page_count: Mapped[int] = mapped_column(Integer, default=0)
    file_size: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    pages: Mapped[list[Page]] = relationship(
        back_populates="paper", cascade="all, delete-orphan", order_by="Page.number"
    )
    structures: Mapped[list[Structure]] = relationship(
        back_populates="paper", cascade="all, delete-orphan", order_by="Structure.index"
    )
    jobs: Mapped[list[Job]] = relationship(
        back_populates="paper", cascade="all, delete-orphan", order_by="Job.created_at"
    )


class Page(Base):
    __tablename__ = "pages"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_uuid)
    paper_id: Mapped[str] = mapped_column(ForeignKey("papers.id", ondelete="CASCADE"), index=True)
    number: Mapped[int] = mapped_column(Integer)  # 1-based
    image_path: Mapped[str] = mapped_column(String(1024))  # relative to data_dir
    width: Mapped[int] = mapped_column(Integer)
    height: Mapped[int] = mapped_column(Integer)

    paper: Mapped[Paper] = relationship(back_populates="pages")


class Structure(Base):
    __tablename__ = "structures"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_uuid)
    paper_id: Mapped[str] = mapped_column(ForeignKey("papers.id", ondelete="CASCADE"), index=True)
    index: Mapped[int] = mapped_column(Integer)  # ordinal within the paper
    page_number: Mapped[int] = mapped_column(Integer, index=True)
    bbox: Mapped[dict | None] = mapped_column(JSON, default=None)  # {x0,y0,x1,y1} page pixels
    image_path: Mapped[str] = mapped_column(String(1024))  # cropped image, relative to data_dir

    # Recognition output
    engine: Mapped[str | None] = mapped_column(String(32), default=None)
    confidence: Mapped[float | None] = mapped_column(Float, default=None)
    smiles: Mapped[str | None] = mapped_column(Text, default=None)
    molblock: Mapped[str | None] = mapped_column(Text, default=None)
    inchi: Mapped[str | None] = mapped_column(Text, default=None)
    inchikey: Mapped[str | None] = mapped_column(String(27), index=True, default=None)
    formula: Mapped[str | None] = mapped_column(String(128), default=None)
    mol_weight: Mapped[float | None] = mapped_column(Float, default=None)
    num_atoms: Mapped[int | None] = mapped_column(Integer, default=None)
    num_bonds: Mapped[int | None] = mapped_column(Integer, default=None)

    # "recognized" | "unrecognized" | "invalid"
    recognition_status: Mapped[str] = mapped_column(String(16), default="unrecognized")
    validation_issues: Mapped[list | None] = mapped_column(JSON, default=None)
    edited: Mapped[bool] = mapped_column(Boolean, default=False)

    label: Mapped[str | None] = mapped_column(String(128), default=None)  # e.g. compound "3a"
    duplicate_of: Mapped[str | None] = mapped_column(String(32), default=None, index=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    paper: Mapped[Paper] = relationship(back_populates="structures")


class Job(Base):
    __tablename__ = "jobs"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_uuid)
    paper_id: Mapped[str] = mapped_column(ForeignKey("papers.id", ondelete="CASCADE"), index=True)
    status: Mapped[str] = mapped_column(String(16), default=JobStatus.QUEUED.value)
    progress: Mapped[float] = mapped_column(Float, default=0.0)  # 0..1
    message: Mapped[str | None] = mapped_column(Text, default=None)
    error: Mapped[str | None] = mapped_column(Text, default=None)
    cancel_requested: Mapped[bool] = mapped_column(Boolean, default=False)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)

    paper: Mapped[Paper] = relationship(back_populates="jobs")
