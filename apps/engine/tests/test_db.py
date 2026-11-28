"""Tests for async SQLAlchemy engine helpers and schema metadata."""

from __future__ import annotations

import os

import pytest
from sqlalchemy import select, text

from db import (
    Base,
    Module,
    Role,
    User,
    build_engine,
    build_session_factory,
    get_database_url,
    to_async_database_url,
)


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


def test_to_async_database_url_normalizes_postgres_schemes() -> None:
    assert (
        to_async_database_url("postgresql://user:pass@localhost:5432/db")
        == "postgresql+asyncpg://user:pass@localhost:5432/db"
    )
    assert (
        to_async_database_url("postgres://user:pass@localhost:5432/db")
        == "postgresql+asyncpg://user:pass@localhost:5432/db"
    )
    assert (
        to_async_database_url("postgresql+asyncpg://user:pass@localhost:5432/db")
        == "postgresql+asyncpg://user:pass@localhost:5432/db"
    )


def test_get_database_url_requires_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("DATABASE_URL", raising=False)
    with pytest.raises(RuntimeError, match="DATABASE_URL"):
        get_database_url()


def test_metadata_contains_expected_tables_and_indexes() -> None:
    expected_tables = {
        "users",
        "modules",
        "lessons",
        "circuits",
        "simulations",
        "challenges",
        "submissions",
        "ai_tutor_logs",
    }
    assert set(Base.metadata.tables.keys()) == expected_tables

    circuit_indexes = {idx.name for idx in Base.metadata.tables["circuits"].indexes}
    assert "circuits_user_id_updated_at_idx" in circuit_indexes

    simulation_indexes = {idx.name for idx in Base.metadata.tables["simulations"].indexes}
    assert "simulations_user_id_created_at_idx" in simulation_indexes

    submission_indexes = {idx.name for idx in Base.metadata.tables["submissions"].indexes}
    assert "submissions_challenge_id_user_id_idx" in submission_indexes

    tutor_indexes = {idx.name for idx in Base.metadata.tables["ai_tutor_logs"].indexes}
    assert "ai_tutor_logs_user_id_created_at_idx" in tutor_indexes


@pytest.mark.anyio
async def test_engine_connects_and_queries_seeded_schema() -> None:
    if not os.getenv("DATABASE_URL"):
        pytest.skip("DATABASE_URL not configured")
    engine = build_engine()
    session_factory = build_session_factory(engine)
    try:
        async with session_factory() as session:
            table_count = await session.execute(
                text(
                    "SELECT count(*) FROM information_schema.tables "
                    "WHERE table_schema = 'public' AND table_name IN ("
                    "'users','modules','lessons','circuits','simulations',"
                    "'challenges','submissions','ai_tutor_logs')"
                )
            )
            assert table_count.scalar_one() == 8

            instructor = await session.scalar(
                select(User).where(User.email == "instructor@quantum.local")
            )
            assert instructor is not None
            assert instructor.role == Role.instructor

            qubits_mod = await session.scalar(
                select(Module).where(Module.slug == "qubits")
            )
            assert qubits_mod is not None
            assert qubits_mod.prerequisites == []
    finally:
        await engine.dispose()
