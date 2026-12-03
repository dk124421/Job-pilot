"""
JobPilot AI — SQLAlchemy ORM Models
Complete normalized database schema.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import List, Optional

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


# ── Mixins ────────────────────────────────────────────────────────────────────
class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )


class UUIDMixin:
    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
    )


# ═══════════════════════════════════════════════════════════════════════════════
# USERS & AUTH
# ═══════════════════════════════════════════════════════════════════════════════
class User(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "users"

    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[Optional[str]] = mapped_column(String(255))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_admin: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    last_login_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))

    # Relationships
    profile: Mapped[Optional["Profile"]] = relationship(
        back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    resumes: Mapped[List["Resume"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    saved_jobs: Mapped[List["SavedJob"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    applications: Mapped[List["Application"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    notifications: Mapped[List["Notification"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    notification_preferences: Mapped[Optional["NotificationPreferences"]] = relationship(
        back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    recommendations: Mapped[List["Recommendation"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    search_history: Mapped[List["SearchHistory"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    match_results: Mapped[List["MatchResult"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )


# ═══════════════════════════════════════════════════════════════════════════════
# PROFILE
# ═══════════════════════════════════════════════════════════════════════════════
class Profile(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "profiles"

    user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False
    )

    # Personal
    headline: Mapped[Optional[str]] = mapped_column(String(255))
    location: Mapped[Optional[str]] = mapped_column(String(255))
    phone: Mapped[Optional[str]] = mapped_column(String(50))
    linkedin_url: Mapped[Optional[str]] = mapped_column(String(500))
    github_url: Mapped[Optional[str]] = mapped_column(String(500))
    portfolio_url: Mapped[Optional[str]] = mapped_column(String(500))
    bio: Mapped[Optional[str]] = mapped_column(Text)
    avatar_url: Mapped[Optional[str]] = mapped_column(String(500))

    # Education
    degree: Mapped[Optional[str]] = mapped_column(String(255))
    field_of_study: Mapped[Optional[str]] = mapped_column(String(255))
    institution: Mapped[Optional[str]] = mapped_column(String(255))
    graduation_year: Mapped[Optional[int]] = mapped_column(Integer)
    cgpa: Mapped[Optional[float]] = mapped_column(Float)

    # Experience
    years_of_experience: Mapped[Optional[float]] = mapped_column(Float)
    experience_level: Mapped[Optional[str]] = mapped_column(
        String(50)
    )  # fresher | junior | mid | senior | lead

    # Structured career sections (JSON lists)
    skills: Mapped[Optional[list]] = mapped_column(JSON, default=list)
    experiences: Mapped[Optional[list]] = mapped_column(JSON, default=list)
    educations: Mapped[Optional[list]] = mapped_column(JSON, default=list)
    projects: Mapped[Optional[list]] = mapped_column(JSON, default=list)

    # Preferences
    preferred_roles: Mapped[Optional[list]] = mapped_column(JSON, default=list)
    preferred_locations: Mapped[Optional[list]] = mapped_column(JSON, default=list)
    remote_preference: Mapped[Optional[str]] = mapped_column(
        String(20)
    )  # remote | hybrid | onsite | any
    employment_type: Mapped[Optional[str]] = mapped_column(
        String(50)
    )  # full-time | part-time | contract | internship
    expected_salary_min: Mapped[Optional[int]] = mapped_column(Integer)
    expected_salary_max: Mapped[Optional[int]] = mapped_column(Integer)
    salary_currency: Mapped[Optional[str]] = mapped_column(String(10), default="INR")
    preferred_industries: Mapped[Optional[list]] = mapped_column(JSON, default=list)

    # Profile completeness (0-100)
    completeness_score: Mapped[int] = mapped_column(Integer, default=0)

    # Relationships
    user: Mapped["User"] = relationship(back_populates="profile")


# ═══════════════════════════════════════════════════════════════════════════════
# SKILLS (normalized)
# ═══════════════════════════════════════════════════════════════════════════════
class Skill(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "skills"

    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    normalized_name: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    category: Mapped[Optional[str]] = mapped_column(
        String(100)
    )  # programming | framework | tool | soft | etc.
    aliases: Mapped[Optional[list]] = mapped_column(JSON, default=list)

    # Relationships
    resume_skills: Mapped[List["ResumeSkill"]] = relationship(back_populates="skill")
    job_skills: Mapped[List["JobSkill"]] = relationship(back_populates="skill")


# ═══════════════════════════════════════════════════════════════════════════════
# RESUMES
# ═══════════════════════════════════════════════════════════════════════════════
class Resume(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "resumes"

    user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    file_path: Mapped[str] = mapped_column(String(1000), nullable=False)
    file_size: Mapped[int] = mapped_column(Integer, nullable=False)
    mime_type: Mapped[str] = mapped_column(String(100), nullable=False)
    is_primary: Mapped[bool] = mapped_column(Boolean, default=False)

    # Parsing status
    parse_status: Mapped[str] = mapped_column(
        String(20), default="pending"
    )  # pending | processing | completed | failed
    parse_error: Mapped[Optional[str]] = mapped_column(Text)
    parsed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))

    # Extracted content
    raw_text: Mapped[Optional[str]] = mapped_column(Text)
    parsed_data: Mapped[Optional[dict]] = mapped_column(JSON)  # structured sections
    extracted_skills: Mapped[Optional[list]] = mapped_column(JSON, default=list)
    extracted_education: Mapped[Optional[list]] = mapped_column(JSON, default=list)
    extracted_experience: Mapped[Optional[list]] = mapped_column(JSON, default=list)
    extracted_projects: Mapped[Optional[list]] = mapped_column(JSON, default=list)
    extracted_keywords: Mapped[Optional[list]] = mapped_column(JSON, default=list)
    completeness_score: Mapped[Optional[int]] = mapped_column(Integer)
    improvement_suggestions: Mapped[Optional[list]] = mapped_column(JSON, default=list)

    # Embedding (stored as JSON list for SQLite; use pgvector column for PostgreSQL)
    embedding: Mapped[Optional[list]] = mapped_column(JSON)

    # Relationships
    user: Mapped["User"] = relationship(back_populates="resumes")
    skills: Mapped[List["ResumeSkill"]] = relationship(
        back_populates="resume", cascade="all, delete-orphan"
    )


class ResumeSkill(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "resume_skills"
    __table_args__ = (UniqueConstraint("resume_id", "skill_id"),)

    resume_id: Mapped[str] = mapped_column(
        ForeignKey("resumes.id", ondelete="CASCADE"), nullable=False
    )
    skill_id: Mapped[str] = mapped_column(
        ForeignKey("skills.id", ondelete="CASCADE"), nullable=False
    )
    proficiency: Mapped[Optional[str]] = mapped_column(String(50))  # beginner | intermediate | advanced | expert
    years_used: Mapped[Optional[float]] = mapped_column(Float)
    context: Mapped[Optional[str]] = mapped_column(Text)  # where it appeared

    resume: Mapped["Resume"] = relationship(back_populates="skills")
    skill: Mapped["Skill"] = relationship(back_populates="resume_skills")


# ═══════════════════════════════════════════════════════════════════════════════
# JOB SOURCES
# ═══════════════════════════════════════════════════════════════════════════════
class JobSource(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "job_sources"

    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    display_name: Mapped[str] = mapped_column(String(200), nullable=False)
    source_type: Mapped[str] = mapped_column(String(50))  # api | rss | seed | scrape
    base_url: Mapped[Optional[str]] = mapped_column(String(500))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    last_fetched_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    fetch_interval_minutes: Mapped[int] = mapped_column(Integer, default=60)
    config: Mapped[Optional[dict]] = mapped_column(JSON)  # source-specific config
    stats: Mapped[Optional[dict]] = mapped_column(JSON, default=dict)  # ingestion stats

    jobs: Mapped[List["Job"]] = relationship(back_populates="source")


# ═══════════════════════════════════════════════════════════════════════════════
# JOBS
# ═══════════════════════════════════════════════════════════════════════════════
class Job(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "jobs"
    __table_args__ = (
        UniqueConstraint("source_id", "source_job_id", name="uq_source_job"),
    )

    source_id: Mapped[Optional[str]] = mapped_column(
        ForeignKey("job_sources.id", ondelete="SET NULL")
    )
    source_job_id: Mapped[Optional[str]] = mapped_column(String(500), index=True)
    source_url: Mapped[Optional[str]] = mapped_column(String(2000))

    # Core fields
    title: Mapped[str] = mapped_column(String(500), nullable=False, index=True)
    normalized_title: Mapped[Optional[str]] = mapped_column(String(500), index=True)
    company: Mapped[str] = mapped_column(String(500), nullable=False, index=True)
    normalized_company: Mapped[Optional[str]] = mapped_column(String(500))
    location: Mapped[Optional[str]] = mapped_column(String(500))
    normalized_location: Mapped[Optional[str]] = mapped_column(String(500))

    # Job type flags
    is_remote: Mapped[bool] = mapped_column(Boolean, default=False)
    is_hybrid: Mapped[bool] = mapped_column(Boolean, default=False)
    employment_type: Mapped[Optional[str]] = mapped_column(String(50))
    experience_level: Mapped[Optional[str]] = mapped_column(String(50))

    # Compensation
    salary_min: Mapped[Optional[int]] = mapped_column(Integer)
    salary_max: Mapped[Optional[int]] = mapped_column(Integer)
    salary_currency: Mapped[Optional[str]] = mapped_column(String(10))
    salary_period: Mapped[Optional[str]] = mapped_column(String(20))  # annual | monthly

    # Content
    description: Mapped[Optional[str]] = mapped_column(Text)
    responsibilities: Mapped[Optional[str]] = mapped_column(Text)
    requirements: Mapped[Optional[str]] = mapped_column(Text)
    benefits: Mapped[Optional[str]] = mapped_column(Text)

    # Extracted skills (JSON list)
    skills_required: Mapped[Optional[list]] = mapped_column(JSON, default=list)
    skills_preferred: Mapped[Optional[list]] = mapped_column(JSON, default=list)

    # Dates
    posted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    fetched_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))

    # Status & quality
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, index=True)
    is_seed_data: Mapped[bool] = mapped_column(Boolean, default=False)  # dev/demo flag
    quality_score: Mapped[Optional[float]] = mapped_column(Float)

    # Processing status
    process_status: Mapped[str] = mapped_column(String(20), default="pending")
    embedding_status: Mapped[str] = mapped_column(String(20), default="pending")

    # Embedding (JSON for SQLite; use pgvector Vector column for production)
    embedding: Mapped[Optional[list]] = mapped_column(JSON)

    # Duplicate tracking
    is_duplicate: Mapped[bool] = mapped_column(Boolean, default=False)
    duplicate_of_id: Mapped[Optional[str]] = mapped_column(
        ForeignKey("jobs.id", ondelete="SET NULL")
    )

    # Relationships
    source: Mapped[Optional["JobSource"]] = relationship(back_populates="jobs")
    skills: Mapped[List["JobSkill"]] = relationship(
        back_populates="job", cascade="all, delete-orphan"
    )
    saved_by: Mapped[List["SavedJob"]] = relationship(
        back_populates="job", cascade="all, delete-orphan"
    )
    applications: Mapped[List["Application"]] = relationship(
        back_populates="job", cascade="all, delete-orphan"
    )
    match_results: Mapped[List["MatchResult"]] = relationship(
        back_populates="job", cascade="all, delete-orphan"
    )
    recommendations: Mapped[List["Recommendation"]] = relationship(
        back_populates="job", cascade="all, delete-orphan"
    )


class JobSkill(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "job_skills"
    __table_args__ = (UniqueConstraint("job_id", "skill_id"),)

    job_id: Mapped[str] = mapped_column(
        ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False
    )
    skill_id: Mapped[str] = mapped_column(
        ForeignKey("skills.id", ondelete="CASCADE"), nullable=False
    )
    is_required: Mapped[bool] = mapped_column(Boolean, default=True)
    context: Mapped[Optional[str]] = mapped_column(Text)

    job: Mapped["Job"] = relationship(back_populates="skills")
    skill: Mapped["Skill"] = relationship(back_populates="job_skills")


class JobDuplicate(UUIDMixin, TimestampMixin, Base):
    """Records why two jobs were considered duplicates."""

    __tablename__ = "job_duplicates"

    original_job_id: Mapped[str] = mapped_column(
        ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False
    )
    duplicate_job_id: Mapped[str] = mapped_column(
        ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False
    )
    detection_method: Mapped[str] = mapped_column(String(100))  # source_id | url | text_similarity | semantic
    similarity_score: Mapped[Optional[float]] = mapped_column(Float)
    details: Mapped[Optional[dict]] = mapped_column(JSON)


# ═══════════════════════════════════════════════════════════════════════════════
# SAVED JOBS & APPLICATIONS
# ═══════════════════════════════════════════════════════════════════════════════
class SavedJob(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "saved_jobs"
    __table_args__ = (UniqueConstraint("user_id", "job_id"),)

    user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    job_id: Mapped[str] = mapped_column(
        ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False
    )
    folder: Mapped[Optional[str]] = mapped_column(String(100), default="General")
    notes: Mapped[Optional[str]] = mapped_column(Text)

    user: Mapped["User"] = relationship(back_populates="saved_jobs")
    job: Mapped["Job"] = relationship(back_populates="saved_by")


class Application(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "applications"

    user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    job_id: Mapped[str] = mapped_column(
        ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False
    )

    # Status lifecycle
    status: Mapped[str] = mapped_column(
        String(50), default="saved", nullable=False, index=True
    )  # saved | applied | assessment | interview | offer | rejected | withdrawn

    # Dates
    applied_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    interview_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    offer_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    rejection_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))

    # Optional
    cover_letter: Mapped[Optional[str]] = mapped_column(Text)
    application_url: Mapped[Optional[str]] = mapped_column(String(2000))
    notes: Mapped[Optional[str]] = mapped_column(Text)
    is_archived: Mapped[bool] = mapped_column(Boolean, default=False)

    user: Mapped["User"] = relationship(back_populates="applications")
    job: Mapped["Job"] = relationship(back_populates="applications")
    events: Mapped[List["ApplicationEvent"]] = relationship(
        back_populates="application", cascade="all, delete-orphan"
    )


class ApplicationEvent(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "application_events"

    application_id: Mapped[str] = mapped_column(
        ForeignKey("applications.id", ondelete="CASCADE"), nullable=False
    )
    event_type: Mapped[str] = mapped_column(String(100), nullable=False)
    old_status: Mapped[Optional[str]] = mapped_column(String(50))
    new_status: Mapped[Optional[str]] = mapped_column(String(50))
    notes: Mapped[Optional[str]] = mapped_column(Text)
    event_date: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))

    application: Mapped["Application"] = relationship(back_populates="events")


# ═══════════════════════════════════════════════════════════════════════════════
# MATCHING & RECOMMENDATIONS
# ═══════════════════════════════════════════════════════════════════════════════
class MatchResult(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "match_results"
    __table_args__ = (UniqueConstraint("user_id", "job_id"),)

    user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    job_id: Mapped[str] = mapped_column(
        ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False
    )
    resume_id: Mapped[Optional[str]] = mapped_column(
        ForeignKey("resumes.id", ondelete="SET NULL")
    )

    # Scores (0-100)
    overall_score: Mapped[float] = mapped_column(Float, nullable=False)
    semantic_score: Mapped[Optional[float]] = mapped_column(Float)
    skill_score: Mapped[Optional[float]] = mapped_column(Float)
    experience_score: Mapped[Optional[float]] = mapped_column(Float)
    education_score: Mapped[Optional[float]] = mapped_column(Float)
    location_score: Mapped[Optional[float]] = mapped_column(Float)
    role_score: Mapped[Optional[float]] = mapped_column(Float)

    # Detailed breakdown
    matched_skills: Mapped[Optional[list]] = mapped_column(JSON, default=list)
    missing_skills: Mapped[Optional[list]] = mapped_column(JSON, default=list)
    partial_skills: Mapped[Optional[list]] = mapped_column(JSON, default=list)
    explanation: Mapped[Optional[str]] = mapped_column(Text)

    user: Mapped["User"] = relationship(back_populates="match_results")
    job: Mapped["Job"] = relationship(back_populates="match_results")


class Recommendation(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "recommendations"

    user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    job_id: Mapped[str] = mapped_column(
        ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False
    )
    score: Mapped[float] = mapped_column(Float, nullable=False)
    reason: Mapped[Optional[str]] = mapped_column(Text)
    matched_skills: Mapped[Optional[list]] = mapped_column(JSON, default=list)
    is_seen: Mapped[bool] = mapped_column(Boolean, default=False)
    is_dismissed: Mapped[bool] = mapped_column(Boolean, default=False)

    user: Mapped["User"] = relationship(back_populates="recommendations")
    job: Mapped["Job"] = relationship(back_populates="recommendations")


# ═══════════════════════════════════════════════════════════════════════════════
# NOTIFICATIONS
# ═══════════════════════════════════════════════════════════════════════════════
class Notification(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "notifications"

    user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    type: Mapped[str] = mapped_column(String(100), nullable=False)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    data: Mapped[Optional[dict]] = mapped_column(JSON)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False)
    read_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    channel: Mapped[str] = mapped_column(String(50), default="in_app")  # in_app | telegram

    user: Mapped["User"] = relationship(back_populates="notifications")


class NotificationPreferences(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "notification_preferences"

    user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    telegram_chat_id: Mapped[Optional[str]] = mapped_column(String(100))
    telegram_enabled: Mapped[bool] = mapped_column(Boolean, default=False)

    # Notification type toggles
    notify_new_match: Mapped[bool] = mapped_column(Boolean, default=True)
    notify_high_match: Mapped[bool] = mapped_column(Boolean, default=True)
    notify_application_reminder: Mapped[bool] = mapped_column(Boolean, default=True)
    notify_interview_reminder: Mapped[bool] = mapped_column(Boolean, default=True)
    notify_status_update: Mapped[bool] = mapped_column(Boolean, default=True)
    high_match_threshold: Mapped[float] = mapped_column(Float, default=80.0)

    user: Mapped["User"] = relationship(back_populates="notification_preferences")


# ═══════════════════════════════════════════════════════════════════════════════
# SEARCH HISTORY
# ═══════════════════════════════════════════════════════════════════════════════
class SearchHistory(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "search_history"

    user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    query: Mapped[str] = mapped_column(Text, nullable=False)
    filters: Mapped[Optional[dict]] = mapped_column(JSON)
    result_count: Mapped[Optional[int]] = mapped_column(Integer)

    user: Mapped["User"] = relationship(back_populates="search_history")


# ═══════════════════════════════════════════════════════════════════════════════
# BACKGROUND TASKS
# ═══════════════════════════════════════════════════════════════════════════════
class BackgroundTask(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "background_tasks"

    task_type: Mapped[str] = mapped_column(String(100), nullable=False)
    status: Mapped[str] = mapped_column(
        String(20), default="pending", index=True
    )  # pending | processing | completed | failed
    user_id: Mapped[Optional[str]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL")
    )
    input_data: Mapped[Optional[dict]] = mapped_column(JSON)
    result_data: Mapped[Optional[dict]] = mapped_column(JSON)
    error_message: Mapped[Optional[str]] = mapped_column(Text)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    retry_count: Mapped[int] = mapped_column(Integer, default=0)


# ═══════════════════════════════════════════════════════════════════════════════
# MULTI-SOURCE JOB DISCOVERY DEMO (ACADEMIC PROTOTYPE)
# ═══════════════════════════════════════════════════════════════════════════════
class DiscoveryJob(TimestampMixin, Base):
    """Authorized / synthetic multi-source job listings stored in DB."""

    __tablename__ = "discovery_jobs"

    id: Mapped[str] = mapped_column(
        String(64),
        primary_key=True,
        default=lambda: f"demo-{uuid.uuid4().hex[:8]}",
    )
    job_title: Mapped[str] = mapped_column(String(500), nullable=False, index=True)
    company_name: Mapped[str] = mapped_column(String(500), nullable=False, index=True)
    location: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    employment_type: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    experience_level: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    work_mode: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    job_role: Mapped[str] = mapped_column(String(150), nullable=False, index=True)
    required_skills: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    job_description: Mapped[str] = mapped_column(Text, nullable=False)
    source_name: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    original_application_url: Mapped[str] = mapped_column(String(2000), nullable=False)
    posted_date: Mapped[str] = mapped_column(String(32), nullable=False, index=True)


class DiscoveryAnalysis(UUIDMixin, TimestampMixin, Base):
    """Persisted resume skill-extraction & match runs for the discovery demo."""

    __tablename__ = "discovery_analyses"

    source_label: Mapped[str] = mapped_column(String(255), nullable=False)
    extracted_skills: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    resume_preview: Mapped[str] = mapped_column(Text, nullable=False)
    total_matched_jobs: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    top_job_id: Mapped[Optional[str]] = mapped_column(String(64))
    top_match_percentage: Mapped[Optional[int]] = mapped_column(Integer)
