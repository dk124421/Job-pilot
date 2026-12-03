"""
JobPilot AI — Recommendations API
Generates and returns personalized job recommendations.
"""
from __future__ import annotations

import logging
from typing import List

from fastapi import APIRouter, HTTPException
from sqlalchemy import desc, select

from app.api.deps import CurrentUser, DBSession
from app.models import Job, Profile, Recommendation, Resume
from app.matching.engine import MatchInput, compute_match
from app.schemas.jobs import JobCardResponse, MessageResponse

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/recommendations", tags=["Recommendations"])


def _job_to_card(job: Job) -> dict:
    return {
        "id": job.id,
        "title": job.title,
        "company": job.company,
        "location": job.location,
        "is_remote": job.is_remote,
        "is_hybrid": job.is_hybrid,
        "employment_type": job.employment_type,
        "experience_level": job.experience_level,
        "salary_min": job.salary_min,
        "salary_max": job.salary_max,
        "salary_currency": job.salary_currency,
        "skills_required": job.skills_required or [],
        "posted_at": job.posted_at,
        "source_url": job.source_url,
        "is_seed_data": job.is_seed_data,
    }


@router.post("/generate", response_model=MessageResponse)
async def generate_recommendations(current_user: CurrentUser, db: DBSession) -> dict:
    """
    Trigger recommendation generation for the current user.
    Fetches candidate jobs, scores them, saves top results.
    """
    # Get profile
    prof_result = await db.execute(
        select(Profile).where(Profile.user_id == current_user.id)
    )
    profile = prof_result.scalar_one_or_none()
    if not profile or not profile.skills:
        raise HTTPException(
            status_code=400,
            detail="Complete your profile with skills before generating recommendations.",
        )

    # Get primary resume
    resume_result = await db.execute(
        select(Resume).where(
            Resume.user_id == current_user.id,
            Resume.is_primary == True,
        )
    )
    resume = resume_result.scalar_one_or_none()

    # Fetch candidate jobs (active, not duplicates, limit for performance)
    jobs_result = await db.execute(
        select(Job)
        .where(Job.is_active == True, Job.is_duplicate == False)
        .order_by(desc(Job.posted_at))
        .limit(200)
    )
    jobs = jobs_result.scalars().all()

    if not jobs:
        return {"message": "No jobs available for recommendations yet."}

    # Score all candidate jobs
    scored = []
    for job in jobs:
        match_input = MatchInput(
            candidate_skills=profile.skills or [],
            candidate_experience_level=profile.experience_level,
            candidate_years_experience=profile.years_of_experience,
            candidate_degree=profile.degree,
            candidate_location=profile.location,
            candidate_preferred_roles=profile.preferred_roles or [],
            candidate_preferred_locations=profile.preferred_locations or [],
            candidate_remote_preference=profile.remote_preference,
            candidate_embedding=resume.embedding if resume else None,
            job_id=job.id,
            job_title=job.title,
            job_required_skills=job.skills_required or [],
            job_preferred_skills=job.skills_preferred or [],
            job_experience_level=job.experience_level,
            job_location=job.location,
            job_is_remote=job.is_remote,
            job_description=job.description or "",
            job_embedding=job.embedding,
        )
        try:
            result = await compute_match(match_input)
            scored.append((job, result))
        except Exception as e:
            logger.error("Match failed for job %s: %s", job.id, e)

    # Sort by score, take top 20
    scored.sort(key=lambda x: x[1].overall_score, reverse=True)
    top_jobs = scored[:20]

    # Delete old recommendations
    old_recs_result = await db.execute(
        select(Recommendation).where(Recommendation.user_id == current_user.id)
    )
    for rec in old_recs_result.scalars().all():
        await db.delete(rec)

    # Save new recommendations
    for job, match_result in top_jobs:
        rec = Recommendation(
            user_id=current_user.id,
            job_id=job.id,
            score=match_result.overall_score,
            reason=match_result.explanation,
            matched_skills=match_result.skill_gap.matched,
        )
        db.add(rec)

    await db.commit()
    logger.info(
        "Generated %d recommendations for user %s", len(top_jobs), current_user.id
    )
    return {"message": f"Generated {len(top_jobs)} personalized recommendations."}


@router.get("/", response_model=List[dict])
async def get_recommendations(
    current_user: CurrentUser, db: DBSession, limit: int = 10
) -> list:
    """Return cached recommendations for the current user."""
    result = await db.execute(
        select(Recommendation, Job)
        .join(Job, Recommendation.job_id == Job.id)
        .where(
            Recommendation.user_id == current_user.id,
            Recommendation.is_dismissed == False,
        )
        .order_by(desc(Recommendation.score))
        .limit(min(limit, 50))
    )
    rows = result.all()

    recs = []
    for rec, job in rows:
        recs.append(
            {
                "recommendation_id": rec.id,
                "score": rec.score,
                "reason": rec.reason,
                "matched_skills": rec.matched_skills or [],
                "is_seen": rec.is_seen,
                "job": _job_to_card(job),
            }
        )
    return recs


@router.post("/{rec_id}/dismiss", response_model=MessageResponse)
async def dismiss_recommendation(
    rec_id: str, current_user: CurrentUser, db: DBSession
) -> dict:
    result = await db.execute(
        select(Recommendation).where(
            Recommendation.id == rec_id,
            Recommendation.user_id == current_user.id,
        )
    )
    rec = result.scalar_one_or_none()
    if not rec:
        raise HTTPException(status_code=404, detail="Recommendation not found.")
    rec.is_dismissed = True
    await db.commit()
    return {"message": "Recommendation dismissed."}
