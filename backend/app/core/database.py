"""
JobPilot AI — Database Engine & Session Management
Supports SQLite (dev) and PostgreSQL (production) via SQLAlchemy async.
"""

from __future__ import annotations

from typing import AsyncGenerator

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase, MappedColumn
from sqlalchemy import MetaData

from app.core.config import settings

# ── Naming convention for Alembic migrations ──────────────────────────────────
NAMING_CONVENTION: dict = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}

# ── Engine ────────────────────────────────────────────────────────────────────
# SQLite needs check_same_thread disabled; PostgreSQL does not.
_connect_args: dict = {}
if settings.DATABASE_URL.startswith("sqlite"):
    _connect_args = {"check_same_thread": False}

engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG,
    connect_args=_connect_args,
    # Pool config (SQLite ignores pool settings)
    pool_pre_ping=True,
)

AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)


# ── Base Model ────────────────────────────────────────────────────────────────
class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)


# ── Dependency ────────────────────────────────────────────────────────────────
async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency: yields an async DB session per request."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


# ── Init DB (create tables + safe SQLite column sync + seed discovery) ────────
async def init_db() -> None:
    """Create all tables and ensure additive SQLite columns & demo seed exist."""
    import json
    from pathlib import Path
    from sqlalchemy import text
    import app.models  # noqa: F401 - ensure all ORM models are registered on Base.metadata

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

        # Safely add newly introduced columns to pre-existing SQLite tables
        if settings.DATABASE_URL.startswith("sqlite"):
            migrations = {
                "profiles": {
                    "headline": "VARCHAR(255)",
                    "experiences": "JSON DEFAULT '[]'",
                    "educations": "JSON DEFAULT '[]'",
                    "projects": "JSON DEFAULT '[]'",
                },
                "saved_jobs": {
                    "folder": "VARCHAR(100) DEFAULT 'General'",
                },
            }
            for table_name, cols in migrations.items():
                existing_rows = await conn.execute(text(f"PRAGMA table_info({table_name})"))
                existing_cols = {row[1] for row in existing_rows}
                for col_name, col_def in cols.items():
                    if col_name not in existing_cols:
                        await conn.execute(
                            text(f"ALTER TABLE {table_name} ADD COLUMN {col_name} {col_def}")
                        )

    # Auto-seed discovery_jobs from curated JSON dataset if empty
    dataset_path = Path(__file__).resolve().parent.parent / "data" / "multi_source_jobs_demo.json"
    if dataset_path.exists():
        from sqlalchemy import func, select
        from app.models import DiscoveryJob

        async with AsyncSessionLocal() as session:
            count_res = await session.execute(select(func.count(DiscoveryJob.id)))
            if (count_res.scalar() or 0) == 0:
                raw = json.loads(dataset_path.read_text(encoding="utf-8"))
                for item in raw:
                    session.add(DiscoveryJob(**item))
                await session.commit()

            # Backfill missing source_url on existing jobs so Apply always has a target URL
            import re
            from app.models import Job

            missing_url_res = await session.execute(
                select(Job).where((Job.source_url == None) | (Job.source_url == ""))
            )
            missing_jobs = missing_url_res.scalars().all()
            if missing_jobs:
                for job in missing_jobs:
                    comp_slug = re.sub(r"[^a-z0-9]+", "-", (job.company or "company").lower()).strip("-")
                    title_slug = re.sub(r"[^a-z0-9]+", "-", (job.title or "role").lower()).strip("-")
                    job.source_url = f"https://example.org/careers/{comp_slug}/{title_slug}"
                await session.commit()
