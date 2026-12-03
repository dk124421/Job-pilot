"""
JobPilot AI — AI Job Matching Engine
Explainable, configurable multi-signal scoring pipeline.

Score components (configurable weights):
  - Semantic similarity (embedding cosine similarity)
  - Skill overlap (Jaccard + partial matching)
  - Experience compatibility
  - Education match
  - Location / remote preference
  - Role / title relevance

Output: 0–100 normalized match score + full breakdown.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from app.ai.embeddings import cosine_similarity
from app.ai.skill_extractor import extract_skills_from_text
from app.core.config import settings

logger = logging.getLogger(__name__)

EXPERIENCE_LEVEL_MAP = {
    "fresher": 0,
    "junior": 1,
    "entry": 1,
    "mid": 2,
    "intermediate": 2,
    "senior": 3,
    "lead": 4,
    "principal": 5,
    "staff": 5,
}

DEGREE_LEVEL_MAP = {
    "10th": 0,
    "12th": 1,
    "diploma": 2,
    "bca": 3,
    "bsc": 3,
    "btech": 3,
    "be": 3,
    "bachelor": 3,
    "mca": 4,
    "msc": 4,
    "mtech": 4,
    "me": 4,
    "master": 4,
    "mba": 4,
    "phd": 5,
}


@dataclass
class MatchInput:
    """All inputs needed for matching."""

    # Candidate
    candidate_skills: List[str]
    candidate_experience_level: Optional[str]  # fresher | junior | mid | senior | lead
    candidate_years_experience: Optional[float]
    candidate_degree: Optional[str]
    candidate_location: Optional[str]
    candidate_preferred_roles: List[str]
    candidate_preferred_locations: List[str]
    candidate_remote_preference: Optional[str]
    candidate_embedding: Optional[List[float]]

    # Job
    job_id: str
    job_title: str
    job_required_skills: List[str]
    job_preferred_skills: List[str]
    job_experience_level: Optional[str]
    job_location: Optional[str]
    job_is_remote: bool
    job_description: str
    job_embedding: Optional[List[float]]


@dataclass
class SkillGapResult:
    matched: List[str] = field(default_factory=list)
    missing: List[str] = field(default_factory=list)
    partial: List[str] = field(default_factory=list)
    optional: List[str] = field(default_factory=list)
    priority_gaps: List[str] = field(default_factory=list)


@dataclass
class MatchBreakdown:
    semantic_score: float = 0.0
    skill_score: float = 0.0
    experience_score: float = 0.0
    education_score: float = 0.0
    location_score: float = 0.0
    role_score: float = 0.0
    weights: Dict[str, float] = field(default_factory=dict)


@dataclass
class MatchResult:
    job_id: str
    overall_score: float  # 0–100
    breakdown: MatchBreakdown
    skill_gap: SkillGapResult
    explanation: str
    label: str  # Excellent | Strong | Good | Fair | Weak


# ─────────────────────────────────────────────────────────────────────────────
# SKILL MATCHING
# ─────────────────────────────────────────────────────────────────────────────
def _normalize_skill(s: str) -> str:
    return s.lower().strip().replace("-", " ").replace(".", " ")


def compute_skill_gap(
    candidate_skills: List[str],
    required_skills: List[str],
    preferred_skills: List[str],
) -> tuple[float, SkillGapResult]:
    """
    Compute skill match score (0–100) and full gap analysis.
    Uses exact + partial matching.
    """
    if not required_skills:
        return 80.0, SkillGapResult(optional=list(preferred_skills))

    cand_norm = {_normalize_skill(s) for s in candidate_skills}
    req_norm = [_normalize_skill(s) for s in required_skills]
    pref_norm = [_normalize_skill(s) for s in preferred_skills]

    result = SkillGapResult()
    matched_count = 0

    for req in req_norm:
        # Exact match
        if req in cand_norm:
            result.matched.append(req)
            matched_count += 1
        else:
            # Partial match (one is substring of other)
            partial = any(
                req in c or c in req for c in cand_norm if len(c) > 2 and len(req) > 2
            )
            if partial:
                result.partial.append(req)
                matched_count += 0.5
            else:
                result.missing.append(req)

    # Optional (preferred) skills
    for pref in pref_norm:
        if pref not in cand_norm:
            result.optional.append(pref)

    # Priority gaps — first 3 missing required skills
    result.priority_gaps = result.missing[:3]

    # Score: weighted by required skills
    score = (matched_count / len(req_norm)) * 100 if req_norm else 80.0
    return min(score, 100.0), result


# ─────────────────────────────────────────────────────────────────────────────
# EXPERIENCE MATCHING
# ─────────────────────────────────────────────────────────────────────────────
def compute_experience_score(
    candidate_level: Optional[str],
    candidate_years: Optional[float],
    job_level: Optional[str],
) -> float:
    if not job_level:
        return 75.0  # no requirement specified

    job_lvl = EXPERIENCE_LEVEL_MAP.get(job_level.lower(), 2)
    cand_lvl = EXPERIENCE_LEVEL_MAP.get((candidate_level or "fresher").lower(), 0)

    diff = job_lvl - cand_lvl

    if diff == 0:
        return 100.0  # Perfect match
    elif diff == -1:
        return 90.0  # Slightly over-qualified (acceptable)
    elif diff == 1:
        return 60.0  # Slightly under — still worth applying
    elif diff == 2:
        return 30.0  # Under-qualified
    else:
        return 10.0  # Far off


# ─────────────────────────────────────────────────────────────────────────────
# EDUCATION MATCHING
# ─────────────────────────────────────────────────────────────────────────────
def compute_education_score(
    candidate_degree: Optional[str],
    job_description: str,
) -> float:
    """Simple education scoring based on keywords in JD."""
    if not candidate_degree:
        return 50.0

    cand_level = 0
    degree_lower = candidate_degree.lower()
    for key, level in DEGREE_LEVEL_MAP.items():
        if key in degree_lower:
            cand_level = level
            break

    jd_lower = job_description.lower()
    req_level = 3  # Default: bachelor's level

    if "phd" in jd_lower or "doctorate" in jd_lower:
        req_level = 5
    elif "master" in jd_lower or "mtech" in jd_lower or "mba" in jd_lower:
        req_level = 4
    elif "bachelor" in jd_lower or "btech" in jd_lower or "degree" in jd_lower:
        req_level = 3

    diff = req_level - cand_level
    if diff <= 0:
        return 100.0
    elif diff == 1:
        return 70.0
    else:
        return 40.0


# ─────────────────────────────────────────────────────────────────────────────
# LOCATION MATCHING
# ─────────────────────────────────────────────────────────────────────────────
def compute_location_score(
    candidate_location: Optional[str],
    candidate_preferred_locations: List[str],
    candidate_remote_pref: Optional[str],
    job_location: Optional[str],
    job_is_remote: bool,
) -> float:
    # Remote job + candidate wants remote = perfect
    if job_is_remote and candidate_remote_pref in ("remote", "any"):
        return 100.0
    if job_is_remote:
        return 85.0  # Remote is generally good

    if not job_location:
        return 70.0

    job_loc_lower = job_location.lower()

    # Check preferred locations
    for pref in candidate_preferred_locations:
        if pref.lower() in job_loc_lower or job_loc_lower in pref.lower():
            return 100.0

    # Check current location
    if candidate_location and candidate_location.lower() in job_loc_lower:
        return 95.0

    # Hybrid job
    if "hybrid" in job_loc_lower:
        return 70.0

    return 40.0  # Location mismatch


# ─────────────────────────────────────────────────────────────────────────────
# ROLE / TITLE MATCHING
# ─────────────────────────────────────────────────────────────────────────────
def compute_role_score(
    preferred_roles: List[str],
    job_title: str,
) -> float:
    if not preferred_roles:
        return 60.0

    job_title_lower = job_title.lower()
    for role in preferred_roles:
        role_lower = role.lower()
        if role_lower in job_title_lower or job_title_lower in role_lower:
            return 100.0
        # Partial word match
        role_words = set(role_lower.split())
        title_words = set(job_title_lower.split())
        overlap = role_words & title_words
        if len(overlap) >= 1 and len(overlap) / max(len(role_words), 1) > 0.5:
            return 80.0

    return 40.0


# ─────────────────────────────────────────────────────────────────────────────
# EXPLANATION GENERATOR
# ─────────────────────────────────────────────────────────────────────────────
def _generate_explanation(
    breakdown: MatchBreakdown,
    skill_gap: SkillGapResult,
    job_title: str,
    overall: float,
) -> str:
    parts = []

    if overall >= 85:
        parts.append(f"Your profile is an excellent match for {job_title}.")
    elif overall >= 70:
        parts.append(f"Your profile is a strong match for {job_title}.")
    elif overall >= 55:
        parts.append(f"Your profile is a moderate match for {job_title}.")
    else:
        parts.append(f"Your profile partially matches {job_title}.")

    if skill_gap.matched:
        parts.append(
            f"Matched skills: {', '.join(skill_gap.matched[:5])}."
        )

    if skill_gap.missing:
        parts.append(
            f"Key skill gaps: {', '.join(skill_gap.missing[:3])}. "
            "Developing these would strengthen your candidacy."
        )

    if breakdown.location_score >= 90:
        parts.append("Location/remote preference aligns well.")
    elif breakdown.location_score < 50:
        parts.append("Location may require relocation or negotiation.")

    parts.append(
        "\n[Note: This is an internal compatibility score — not a guarantee of selection.]"
    )

    return " ".join(parts)


def _score_to_label(score: float) -> str:
    if score >= 85:
        return "Excellent"
    elif score >= 70:
        return "Strong"
    elif score >= 55:
        return "Good"
    elif score >= 40:
        return "Fair"
    else:
        return "Weak"


# ─────────────────────────────────────────────────────────────────────────────
# MAIN MATCHING FUNCTION
# ─────────────────────────────────────────────────────────────────────────────
async def compute_match(inp: MatchInput) -> MatchResult:
    """
    Compute a weighted match score between a candidate and a job.
    All weights are configurable via settings.
    """
    weights = {
        "semantic": settings.MATCH_WEIGHT_SEMANTIC,
        "skills": settings.MATCH_WEIGHT_SKILLS,
        "experience": settings.MATCH_WEIGHT_EXPERIENCE,
        "education": settings.MATCH_WEIGHT_EDUCATION,
        "location": settings.MATCH_WEIGHT_LOCATION,
        "role": settings.MATCH_WEIGHT_ROLE,
    }

    # 1. Semantic similarity
    if inp.candidate_embedding and inp.job_embedding:
        semantic_raw = cosine_similarity(inp.candidate_embedding, inp.job_embedding)
        semantic_score = max(0.0, min(100.0, (semantic_raw + 1) / 2 * 100))
    else:
        semantic_score = 50.0  # neutral when no embeddings

    # 2. Skill matching
    all_job_skills = list(set(inp.job_required_skills + inp.job_preferred_skills))
    if not inp.job_required_skills and inp.job_description:
        # Extract skills from description if not pre-extracted
        extracted = extract_skills_from_text(inp.job_description)
        inp.job_required_skills = extracted

    skill_score, skill_gap = compute_skill_gap(
        inp.candidate_skills, inp.job_required_skills, inp.job_preferred_skills
    )

    # 3. Experience
    experience_score = compute_experience_score(
        inp.candidate_experience_level,
        inp.candidate_years_experience,
        inp.job_experience_level,
    )

    # 4. Education
    education_score = compute_education_score(
        inp.candidate_degree, inp.job_description
    )

    # 5. Location
    location_score = compute_location_score(
        inp.candidate_location,
        inp.candidate_preferred_locations,
        inp.candidate_remote_preference,
        inp.job_location,
        inp.job_is_remote,
    )

    # 6. Role
    role_score = compute_role_score(inp.candidate_preferred_roles, inp.job_title)

    # Weighted final score
    overall = (
        semantic_score * weights["semantic"]
        + skill_score * weights["skills"]
        + experience_score * weights["experience"]
        + education_score * weights["education"]
        + location_score * weights["location"]
        + role_score * weights["role"]
    )
    overall = round(min(100.0, max(0.0, overall)), 1)

    breakdown = MatchBreakdown(
        semantic_score=round(semantic_score, 1),
        skill_score=round(skill_score, 1),
        experience_score=round(experience_score, 1),
        education_score=round(education_score, 1),
        location_score=round(location_score, 1),
        role_score=round(role_score, 1),
        weights=weights,
    )

    explanation = _generate_explanation(breakdown, skill_gap, inp.job_title, overall)
    label = _score_to_label(overall)

    return MatchResult(
        job_id=inp.job_id,
        overall_score=overall,
        breakdown=breakdown,
        skill_gap=skill_gap,
        explanation=explanation,
        label=label,
    )
