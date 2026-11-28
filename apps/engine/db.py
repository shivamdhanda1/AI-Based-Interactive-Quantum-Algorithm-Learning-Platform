"""Async SQLAlchemy 2.0 engine, session factory, and schema models."""

from __future__ import annotations

import enum
import os
import uuid
from collections.abc import AsyncIterator
from datetime import datetime
from typing import Annotated

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql as pg
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

UuidPk = Annotated[
    uuid.UUID,
    mapped_column(pg.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
]
CreatedAt = Annotated[
    datetime,
    mapped_column(sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
]


class Role(enum.StrEnum):
    student = "student"
    instructor = "instructor"


class Framework(enum.StrEnum):
    qiskit = "qiskit"
    pennylane = "pennylane"
    cirq = "cirq"


class TutorMode(enum.StrEnum):
    explain = "explain"
    debug = "debug"
    optimize = "optimize"


class Base(DeclarativeBase):
    """Base declarative class shared by all engine ORM models."""


class User(Base):
    __tablename__ = "users"
    id: Mapped[UuidPk]
    email: Mapped[str] = mapped_column(sa.Text, unique=True, nullable=False)
    name: Mapped[str] = mapped_column(sa.Text, nullable=False)
    role: Mapped[Role] = mapped_column(sa.Enum(Role, name="role_t", create_type=False), nullable=False, server_default="student")
    password_hash: Mapped[str | None] = mapped_column(sa.Text)
    created_at: Mapped[CreatedAt]


class Module(Base):
    __tablename__ = "modules"
    id: Mapped[UuidPk]
    slug: Mapped[str] = mapped_column(sa.Text, unique=True, nullable=False)
    title: Mapped[str] = mapped_column(sa.Text, nullable=False)
    order_idx: Mapped[int] = mapped_column(sa.Integer, nullable=False)
    prerequisites: Mapped[list[uuid.UUID]] = mapped_column(pg.ARRAY(pg.UUID(as_uuid=True)), nullable=False, server_default=sa.text("'{}'"))


class Lesson(Base):
    __tablename__ = "lessons"
    __table_args__ = (sa.UniqueConstraint("module_id", "slug", name="lessons_module_id_slug_key"),)
    id: Mapped[UuidPk]
    module_id: Mapped[uuid.UUID] = mapped_column(pg.UUID(as_uuid=True), sa.ForeignKey("modules.id", ondelete="CASCADE"), nullable=False)
    slug: Mapped[str] = mapped_column(sa.Text, nullable=False)
    title: Mapped[str] = mapped_column(sa.Text, nullable=False)
    order_idx: Mapped[int] = mapped_column(sa.Integer, nullable=False)
    content_md: Mapped[str] = mapped_column(sa.Text, nullable=False)
    starter_circuit: Mapped[object | None] = mapped_column(pg.JSONB)


class Circuit(Base):
    __tablename__ = "circuits"
    __table_args__ = (sa.Index("circuits_user_id_updated_at_idx", "user_id", sa.text("updated_at DESC")),)
    id: Mapped[UuidPk]
    user_id: Mapped[uuid.UUID] = mapped_column(pg.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    lesson_id: Mapped[uuid.UUID | None] = mapped_column(pg.UUID(as_uuid=True), sa.ForeignKey("lessons.id"))
    title: Mapped[str] = mapped_column(sa.Text, nullable=False)
    ir: Mapped[object] = mapped_column(pg.JSONB, nullable=False)
    ir_version: Mapped[str] = mapped_column(sa.Text, nullable=False, server_default="1.0")
    code_qiskit: Mapped[str | None] = mapped_column(sa.Text)
    code_cirq: Mapped[str | None] = mapped_column(sa.Text)
    code_pennylane: Mapped[str | None] = mapped_column(sa.Text)
    num_qubits: Mapped[int] = mapped_column(sa.Integer, nullable=False)
    depth: Mapped[int] = mapped_column(sa.Integer, nullable=False)
    created_at: Mapped[CreatedAt]
    updated_at: Mapped[CreatedAt]


class Simulation(Base):
    __tablename__ = "simulations"
    __table_args__ = (sa.Index("simulations_user_id_created_at_idx", "user_id", sa.text("created_at DESC")),)
    id: Mapped[UuidPk]
    user_id: Mapped[uuid.UUID] = mapped_column(pg.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    circuit_id: Mapped[uuid.UUID | None] = mapped_column(pg.UUID(as_uuid=True), sa.ForeignKey("circuits.id", ondelete="SET NULL"))
    backend: Mapped[Framework] = mapped_column(sa.Enum(Framework, name="framework_t", create_type=False), nullable=False)
    shots: Mapped[int] = mapped_column(sa.Integer, nullable=False, server_default="1024")
    seed: Mapped[int | None] = mapped_column(sa.Integer)
    statevector: Mapped[object | None] = mapped_column(pg.JSONB)
    counts: Mapped[object] = mapped_column(pg.JSONB, nullable=False)
    bloch: Mapped[object | None] = mapped_column(pg.JSONB)
    exec_ms: Mapped[int] = mapped_column(sa.Integer, nullable=False)
    status: Mapped[str] = mapped_column(sa.Text, nullable=False, server_default="ok")
    error: Mapped[str | None] = mapped_column(sa.Text)
    created_at: Mapped[CreatedAt]


class Challenge(Base):
    __tablename__ = "challenges"
    __table_args__ = (sa.CheckConstraint("difficulty BETWEEN 1 AND 5", name="challenges_difficulty_check"),)
    id: Mapped[UuidPk]
    author_id: Mapped[uuid.UUID] = mapped_column(pg.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False)
    lesson_id: Mapped[uuid.UUID | None] = mapped_column(pg.UUID(as_uuid=True), sa.ForeignKey("lessons.id"))
    title: Mapped[str] = mapped_column(sa.Text, nullable=False)
    desc_md: Mapped[str] = mapped_column(sa.Text, nullable=False)
    starter_ir: Mapped[object] = mapped_column(pg.JSONB, nullable=False)
    test_cases: Mapped[object] = mapped_column(pg.JSONB, nullable=False)
    max_score: Mapped[int] = mapped_column(sa.Integer, nullable=False, server_default="100")
    difficulty: Mapped[int] = mapped_column(sa.SmallInteger, nullable=False, server_default="1")


class Submission(Base):
    __tablename__ = "submissions"
    __table_args__ = (sa.Index("submissions_challenge_id_user_id_idx", "challenge_id", "user_id"),)
    id: Mapped[UuidPk]
    challenge_id: Mapped[uuid.UUID] = mapped_column(pg.UUID(as_uuid=True), sa.ForeignKey("challenges.id", ondelete="CASCADE"), nullable=False)
    user_id: Mapped[uuid.UUID] = mapped_column(pg.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    framework: Mapped[Framework] = mapped_column(sa.Enum(Framework, name="framework_t", create_type=False), nullable=False)
    ir: Mapped[object] = mapped_column(pg.JSONB, nullable=False)
    results: Mapped[object] = mapped_column(pg.JSONB, nullable=False)
    passed: Mapped[bool] = mapped_column(sa.Boolean, nullable=False)
    score: Mapped[int] = mapped_column(sa.Integer, nullable=False)
    created_at: Mapped[CreatedAt]


class AiTutorLog(Base):
    __tablename__ = "ai_tutor_logs"
    __table_args__ = (sa.Index("ai_tutor_logs_user_id_created_at_idx", "user_id", sa.text("created_at DESC")),)
    id: Mapped[UuidPk]
    user_id: Mapped[uuid.UUID] = mapped_column(pg.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    circuit_id: Mapped[uuid.UUID | None] = mapped_column(pg.UUID(as_uuid=True), sa.ForeignKey("circuits.id", ondelete="SET NULL"))
    lesson_id: Mapped[uuid.UUID | None] = mapped_column(pg.UUID(as_uuid=True), sa.ForeignKey("lessons.id", ondelete="SET NULL"))
    mode: Mapped[TutorMode] = mapped_column(sa.Enum(TutorMode, name="tutor_mode_t", create_type=False), nullable=False)
    prompt: Mapped[str] = mapped_column(sa.Text, nullable=False)
    response: Mapped[object] = mapped_column(pg.JSONB, nullable=False)
    skill_gaps: Mapped[object] = mapped_column(pg.JSONB, nullable=False, server_default=sa.text("'[]'::jsonb"))
    model: Mapped[str] = mapped_column(sa.Text, nullable=False)
    tokens_in: Mapped[int | None] = mapped_column(sa.Integer)
    tokens_out: Mapped[int | None] = mapped_column(sa.Integer)
    latency_ms: Mapped[int | None] = mapped_column(sa.Integer)
    created_at: Mapped[CreatedAt]


def to_async_database_url(database_url: str) -> str:
    """Normalize a PostgreSQL URL to use the asyncpg SQLAlchemy driver."""
    if database_url.startswith("postgresql+asyncpg://"):
        return database_url
    if database_url.startswith("postgresql://"):
        return database_url.replace("postgresql://", "postgresql+asyncpg://", 1)
    if database_url.startswith("postgres://"):
        return database_url.replace("postgres://", "postgresql+asyncpg://", 1)
    return database_url


def get_database_url() -> str:
    """Read DATABASE_URL from the environment without hardcoded credentials."""
    raw = os.getenv("DATABASE_URL")
    if not raw:
        raise RuntimeError("DATABASE_URL environment variable is not set")
    return to_async_database_url(raw)


def build_engine(database_url: str | None = None) -> AsyncEngine:
    """Create a configured SQLAlchemy async engine."""
    url = to_async_database_url(database_url) if database_url else get_database_url()
    return create_async_engine(url, pool_pre_ping=True)


def build_session_factory(engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
    """Create an async session factory bound to an engine."""
    return async_sessionmaker(engine, expire_on_commit=False)


async def get_db_session(session_factory: async_sessionmaker[AsyncSession]) -> AsyncIterator[AsyncSession]:
    """Yield an AsyncSession and ensure it closes after use."""
    async with session_factory() as session:
        yield session
