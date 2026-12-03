"""
JobPilot AI — Multi-Source Job Discovery Demo Schemas
Academic prototype schemas for authorized/synthetic multi-source job discovery and skill-gap analysis.
"""
from __future__ import annotations

from typing import Dict, List, Optional
from pydantic import BaseModel, Field


class DemoJobListing(BaseModel):
    """Job listing stored in the multi-source discovery database."""

    id: str
    main_job_id: Optional[str] = None
    job_title: str
    company_name: str
    location: str
    employment_type: str
    experience_level: str
    work_mode: str
    job_role: str
    required_skills: List[str]
    job_description: str
    source_name: str
    original_application_url: str
    posted_date: str


class DemoFilterOptions(BaseModel):
    """Available filter values derived from the database listings."""

    skills: List[str]
    locations: List[str]
    job_roles: List[str]
    experience_levels: List[str]
    employment_types: List[str]
    work_modes: List[str]
    source_names: List[str]


class DemoJobsListResponse(BaseModel):
    """Response for browsing and filtering multi-source job listings."""

    disclaimer: str
    future_scope: str
    total: int
    last_synced_at: Optional[str] = None
    sources_summary: Dict[str, int] = Field(default_factory=dict)
    filters: DemoFilterOptions
    items: List[DemoJobListing]


class LiveSyncResponse(BaseModel):
    """Summary returned after syncing live jobs from permitted public APIs."""

    fetched: int
    inserted: int
    updated: int
    sources: Dict[str, int]
    synced_at: str


class CreateDiscoveryJobRequest(BaseModel):
    """Payload to add a verified company career or curated listing to DB."""

    job_title: str = Field(..., min_length=2, max_length=250)
    company_name: str = Field(..., min_length=2, max_length=250)
    location: str = Field(..., min_length=2, max_length=200)
    employment_type: str = Field("Full-time", max_length=50)
    experience_level: str = Field("Entry-level", max_length=50)
    work_mode: str = Field("Remote", pattern="^(Remote|Hybrid|On-site)$")
    job_role: str = Field("Software Engineering", max_length=120)
    required_skills: List[str] = Field(default_factory=list)
    job_description: str = Field(..., min_length=10, max_length=5000)
    source_name: str = Field("Company Career Page", max_length=100)
    original_application_url: str = Field(..., min_length=8, max_length=2000)


class SkillGapRecommendation(BaseModel):
    """Actionable learning/project recommendation for a missing skill."""

    skill: str
    recommendation: str


class DemoJobRecommendation(BaseModel):
    """Job listing enriched with qualitative match score and skill-gap analysis."""

    job: DemoJobListing
    qualitative_match: str
    match_percentage: int = Field(ge=0, le=100)
    matched_count: int
    total_required: int
    matched_skills: List[str]
    missing_skills: List[str]
    skill_gap_recommendations: List[SkillGapRecommendation]
    match_summary: str


class ResumeTextAnalyzeRequest(BaseModel):
    """Request payload for pasted resume text analysis and job matching."""

    resume_text: str = Field(..., min_length=10, max_length=50000)
    q: Optional[str] = Field(None, max_length=200)
    skills: Optional[List[str]] = None
    location: Optional[str] = None
    job_role: Optional[str] = None
    experience_level: Optional[str] = None
    employment_type: Optional[str] = None
    work_mode: Optional[str] = None
    source_name: Optional[str] = None


class ResumeDiscoveryAnalysisResponse(BaseModel):
    """Full response containing extracted user skills and ranked job recommendations."""

    disclaimer: str
    future_scope: str
    source_label: str
    extracted_skills: List[str]
    resume_preview: str
    total_matched_jobs: int
    top_priority_gaps: List[SkillGapRecommendation]
    recommendations: List[DemoJobRecommendation]
