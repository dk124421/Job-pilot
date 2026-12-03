"""
JobPilot AI — Pydantic Schemas: Jobs, Matching, Search, Applications
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, HttpUrl


# ═══════════════════════════════════════════════════════════════════════════════
# JOB SCHEMAS
# ═══════════════════════════════════════════════════════════════════════════════
class JobSkillResponse(BaseModel):
    skill_id: str
    name: str
    is_required: bool

    model_config = {"from_attributes": True}


class JobCardResponse(BaseModel):
    """Lightweight job representation for list views."""

    id: str
    title: str
    company: str
    location: Optional[str]
    is_remote: bool
    is_hybrid: bool
    employment_type: Optional[str]
    experience_level: Optional[str]
    salary_min: Optional[int]
    salary_max: Optional[int]
    salary_currency: Optional[str]
    skills_required: Optional[List[str]]
    posted_at: Optional[datetime]
    source_url: Optional[str]
    is_seed_data: bool
    is_saved: bool = False
    match_score: Optional[float] = None
    folder: Optional[str] = None
    saved_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class JobDetailResponse(JobCardResponse):
    """Full job detail response."""

    source_id: Optional[str]
    description: Optional[str]
    responsibilities: Optional[str]
    requirements: Optional[str]
    benefits: Optional[str]
    skills_preferred: Optional[List[str]]
    expires_at: Optional[datetime]
    fetched_at: Optional[datetime]
    created_at: datetime

    model_config = {"from_attributes": True}


class JobSearchParams(BaseModel):
    query: Optional[str] = Field(None, max_length=500)
    location: Optional[str] = Field(None, max_length=255)
    is_remote: Optional[bool] = None
    employment_type: Optional[str] = None
    experience_level: Optional[str] = None
    salary_min: Optional[int] = Field(None, ge=0)
    salary_max: Optional[int] = Field(None, ge=0)
    skills: Optional[List[str]] = Field(None, max_length=20)
    company: Optional[str] = Field(None, max_length=255)
    days_posted: Optional[int] = Field(None, ge=1, le=365)
    page: int = Field(1, ge=1)
    page_size: int = Field(20, ge=1, le=100)
    sort_by: str = Field("relevance", pattern="^(relevance|date|salary|match_score)$")


class PaginatedJobResponse(BaseModel):
    items: List[JobCardResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


# ═══════════════════════════════════════════════════════════════════════════════
# MATCHING SCHEMAS
# ═══════════════════════════════════════════════════════════════════════════════
class MatchScoreBreakdown(BaseModel):
    semantic_score: float
    skill_score: float
    experience_score: float
    education_score: float
    location_score: float
    role_score: float
    weights_used: Dict[str, float]


class SkillGapAnalysis(BaseModel):
    matched_skills: List[str]
    missing_skills: List[str]
    partial_skills: List[str]
    optional_skills: List[str]
    priority_gaps: List[str]  # top missing skills to focus on


class MatchResultResponse(BaseModel):
    job_id: str
    overall_score: float = Field(ge=0, le=100)
    breakdown: MatchScoreBreakdown
    skill_gap: SkillGapAnalysis
    explanation: str
    label: str  # Excellent | Strong | Good | Fair | Weak

    model_config = {"from_attributes": True}


class JobWithMatchResponse(BaseModel):
    job: JobCardResponse
    match: Optional[MatchResultResponse]


# ═══════════════════════════════════════════════════════════════════════════════
# RESUME SCHEMAS
# ═══════════════════════════════════════════════════════════════════════════════
class ResumeResponse(BaseModel):
    id: str
    user_id: str
    original_filename: str
    file_size: int
    mime_type: str
    is_primary: bool
    parse_status: str
    parsed_at: Optional[datetime]
    raw_text: Optional[str] = None
    extracted_skills: Optional[List[str]]
    extracted_education: Optional[List[Dict[str, Any]]]
    extracted_experience: Optional[List[Dict[str, Any]]]
    extracted_projects: Optional[List[Dict[str, Any]]]
    extracted_keywords: Optional[List[str]]
    completeness_score: Optional[int]
    improvement_suggestions: Optional[List[str]]
    created_at: datetime

    model_config = {"from_attributes": True}


# ═══════════════════════════════════════════════════════════════════════════════
# APPLICATION SCHEMAS
# ═══════════════════════════════════════════════════════════════════════════════
class ApplicationCreate(BaseModel):
    job_id: str
    status: Optional[str] = Field(
        "saved",
        pattern="^(saved|applied|assessment|interview|offer|rejected|withdrawn)$",
    )
    application_url: Optional[str] = Field(None, max_length=2000)
    notes: Optional[str] = Field(None, max_length=5000)
    cover_letter: Optional[str] = Field(None, max_length=10000)


class ApplicationUpdate(BaseModel):
    status: Optional[str] = Field(
        None,
        pattern="^(saved|applied|assessment|interview|offer|rejected|withdrawn)$",
    )
    notes: Optional[str] = Field(None, max_length=5000)
    cover_letter: Optional[str] = Field(None, max_length=10000)
    application_url: Optional[str] = Field(None, max_length=2000)
    applied_at: Optional[datetime] = None
    interview_at: Optional[datetime] = None
    is_archived: Optional[bool] = None


class ApplicationResponse(BaseModel):
    id: str
    user_id: str
    job_id: str
    status: str
    applied_at: Optional[datetime]
    interview_at: Optional[datetime]
    offer_at: Optional[datetime]
    notes: Optional[str]
    cover_letter: Optional[str]
    application_url: Optional[str]
    is_archived: bool
    created_at: datetime
    updated_at: datetime
    job: Optional[JobCardResponse]

    model_config = {"from_attributes": True}


class ApplicationStats(BaseModel):
    total: int
    saved: int
    applied: int
    assessment: int
    interview: int
    offer: int
    rejected: int
    withdrawn: int
    active: int


# ═══════════════════════════════════════════════════════════════════════════════
# NOTIFICATION SCHEMAS
# ═══════════════════════════════════════════════════════════════════════════════
class NotificationResponse(BaseModel):
    id: str
    type: str
    title: str
    message: str
    data: Optional[Dict[str, Any]]
    is_read: bool
    read_at: Optional[datetime]
    channel: str
    created_at: datetime

    model_config = {"from_attributes": True}


class NotificationPreferencesUpdate(BaseModel):
    telegram_chat_id: Optional[str] = Field(None, max_length=100)
    telegram_enabled: Optional[bool] = None
    notify_new_match: Optional[bool] = None
    notify_high_match: Optional[bool] = None
    notify_application_reminder: Optional[bool] = None
    notify_interview_reminder: Optional[bool] = None
    notify_status_update: Optional[bool] = None
    high_match_threshold: Optional[float] = Field(None, ge=0, le=100)


# ═══════════════════════════════════════════════════════════════════════════════
# COVER LETTER
# ═══════════════════════════════════════════════════════════════════════════════
class CoverLetterRequest(BaseModel):
    job_id: str
    tone: str = Field("professional", pattern="^(professional|enthusiastic|concise)$")
    additional_context: Optional[str] = Field(None, max_length=2000)


class CoverLetterResponse(BaseModel):
    cover_letter: str
    job_title: str
    company: str
    ai_generated: bool = True
    disclaimer: str = (
        "This cover letter was generated by AI based on your profile and the job description. "
        "Please review, personalize, and verify all information before submitting."
    )


# ═══════════════════════════════════════════════════════════════════════════════
# COMMON
# ═══════════════════════════════════════════════════════════════════════════════
class MessageResponse(BaseModel):
    message: str


class ErrorResponse(BaseModel):
    error: str
    detail: Optional[str] = None
    code: Optional[str] = None


class TaskStatusResponse(BaseModel):
    task_id: str
    task_type: str
    status: str
    result_data: Optional[Dict[str, Any]]
    error_message: Optional[str]
    created_at: datetime
    completed_at: Optional[datetime]
