"""
JobPilot AI — Pydantic Schemas: Profile
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class ProfileUpdate(BaseModel):
    headline: Optional[str] = Field(None, max_length=255)
    location: Optional[str] = Field(None, max_length=255)
    phone: Optional[str] = Field(None, max_length=50)
    linkedin_url: Optional[str] = Field(None, max_length=500)
    github_url: Optional[str] = Field(None, max_length=500)
    portfolio_url: Optional[str] = Field(None, max_length=500)
    bio: Optional[str] = Field(None, max_length=2000)
    avatar_url: Optional[str] = Field(None, max_length=500)

    # Education
    degree: Optional[str] = Field(None, max_length=255)
    field_of_study: Optional[str] = Field(None, max_length=255)
    institution: Optional[str] = Field(None, max_length=255)
    graduation_year: Optional[int] = Field(None, ge=1950, le=2035)
    cgpa: Optional[float] = Field(None, ge=0, le=10)

    # Experience
    years_of_experience: Optional[float] = Field(None, ge=0, le=50)
    experience_level: Optional[str] = Field(None, pattern="^(fresher|junior|mid|senior|lead)$")

    # Skills & Structured Career History
    skills: Optional[List[str]] = Field(None, max_length=100)
    experiences: Optional[List[Dict[str, Any]]] = None
    educations: Optional[List[Dict[str, Any]]] = None
    projects: Optional[List[Dict[str, Any]]] = None

    # Preferences
    preferred_roles: Optional[List[str]] = Field(None, max_length=20)
    preferred_locations: Optional[List[str]] = Field(None, max_length=20)
    remote_preference: Optional[str] = Field(None, pattern="^(remote|hybrid|onsite|any)$")
    employment_type: Optional[str] = Field(
        None, pattern="^(full-time|part-time|contract|internship|any)$"
    )
    expected_salary_min: Optional[int] = Field(None, ge=0)
    expected_salary_max: Optional[int] = Field(None, ge=0)
    salary_currency: Optional[str] = Field(None, max_length=10)
    preferred_industries: Optional[List[str]] = Field(None, max_length=20)


class ProfileResponse(BaseModel):
    id: str
    user_id: str
    headline: Optional[str] = None
    location: Optional[str]
    phone: Optional[str]
    linkedin_url: Optional[str]
    github_url: Optional[str]
    portfolio_url: Optional[str]
    bio: Optional[str]
    avatar_url: Optional[str]
    degree: Optional[str]
    field_of_study: Optional[str]
    institution: Optional[str]
    graduation_year: Optional[int]
    cgpa: Optional[float]
    years_of_experience: Optional[float]
    experience_level: Optional[str]
    skills: Optional[List[str]]
    experiences: Optional[List[Dict[str, Any]]] = []
    educations: Optional[List[Dict[str, Any]]] = []
    projects: Optional[List[Dict[str, Any]]] = []
    preferred_roles: Optional[List[str]]
    preferred_locations: Optional[List[str]]
    remote_preference: Optional[str]
    employment_type: Optional[str]
    expected_salary_min: Optional[int]
    expected_salary_max: Optional[int]
    salary_currency: Optional[str]
    preferred_industries: Optional[List[str]]
    completeness_score: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class GitHubImportRequest(BaseModel):
    github_url: Optional[str] = Field(None, max_length=500)
    include_forks: bool = False
    sync_skills: bool = True


class GitHubImportResponse(BaseModel):
    imported_count: int
    total_projects: int
    github_username: str
    profile: ProfileResponse
