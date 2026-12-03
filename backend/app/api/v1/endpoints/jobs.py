"""
JobPilot AI — Jobs API Endpoints
GET  /jobs               - list/search jobs (hybrid search)
GET  /jobs/{id}          - job detail
POST /jobs/{id}/match    - compute match score for a job
GET  /jobs/{id}/similar  - find similar jobs
POST /jobs/saved         - save a job
DELETE /jobs/saved/{id}  - unsave
GET  /jobs/saved         - list saved jobs
POST /jobs/{id}/cover-letter - generate cover letter
"""
from __future__ import annotations

import logging
from typing import List, Optional

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import and_, or_, select, func, desc
from sqlalchemy.orm import selectinload

from app.api.deps import CurrentUser, DBSession
from app.models import Job, MatchResult as MatchResultModel, Profile, Resume, SavedJob
from app.matching.engine import MatchInput, compute_match
from app.schemas.jobs import (
    CoverLetterRequest,
    CoverLetterResponse,
    JobCardResponse,
    JobDetailResponse,
    JobWithMatchResponse,
    MatchResultResponse,
    MatchScoreBreakdown,
    MessageResponse,
    PaginatedJobResponse,
    SkillGapAnalysis,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/jobs", tags=["Jobs"])


# ─────────────────────────────────────────────────────────────────────────────
# HELPERS
# ─────────────────────────────────────────────────────────────────────────────
def _job_to_card(
    job: Job,
    *,
    is_saved: bool = False,
    match_score: Optional[float] = None,
    folder: Optional[str] = None,
    saved_at=None,
) -> JobCardResponse:
    return JobCardResponse(
        id=job.id,
        title=job.title,
        company=job.company,
        location=job.location,
        is_remote=job.is_remote,
        is_hybrid=job.is_hybrid,
        employment_type=job.employment_type,
        experience_level=job.experience_level,
        salary_min=job.salary_min,
        salary_max=job.salary_max,
        salary_currency=job.salary_currency,
        skills_required=job.skills_required or [],
        posted_at=job.posted_at,
        source_url=job.source_url,
        is_seed_data=job.is_seed_data,
        is_saved=is_saved,
        match_score=match_score,
        folder=folder,
        saved_at=saved_at,
    )


def _quick_skill_score(user_skills: List[str], job: Job) -> float:
    req = job.skills_required or []
    if not user_skills or not req:
        return 0.0
    user_set = {s.lower() for s in user_skills}
    matched = sum(1 for r in req if r.lower() in user_set)
    return round((matched / len(req)) * 100, 1)


async def _get_user_profile_for_match(
    user_id: str, db
) -> tuple[Optional[Profile], Optional[Resume]]:
    prof_result = await db.execute(select(Profile).where(Profile.user_id == user_id))
    profile = prof_result.scalar_one_or_none()
    if not profile:
        profile = Profile(user_id=user_id)
        db.add(profile)
        await db.commit()
        await db.refresh(profile)

    resume_result = await db.execute(
        select(Resume).where(
            Resume.user_id == user_id,
            Resume.is_primary == True,
            Resume.parse_status == "completed",
        )
    )
    resume = resume_result.scalar_one_or_none()
    return profile, resume


# ─────────────────────────────────────────────────────────────────────────────
# SEARCH / LIST
# ─────────────────────────────────────────────────────────────────────────────
@router.get("/", response_model=PaginatedJobResponse)
async def search_jobs(
    db: DBSession,
    current_user: CurrentUser,
    q: Optional[str] = Query(None, max_length=500, description="Search query"),
    location: Optional[str] = Query(None, max_length=255),
    is_remote: Optional[bool] = None,
    work_mode: Optional[str] = Query(None, pattern="^(remote|hybrid|onsite)$"),
    employment_type: Optional[str] = None,
    experience_level: Optional[str] = None,
    salary_min: Optional[int] = None,
    days_posted: Optional[int] = Query(None, ge=1, le=365),
    company: Optional[str] = Query(None, max_length=255),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    sort_by: str = Query("date", pattern="^(date|salary|match_score)$"),
) -> dict:
    from datetime import datetime, timedelta, timezone

    stmt = select(Job).where(Job.is_active == True, Job.is_duplicate == False)

    # Keyword search (title + company + description)
    if q:
        q_lower = f"%{q.lower()}%"
        stmt = stmt.where(
            or_(
                func.lower(Job.title).like(q_lower),
                func.lower(Job.company).like(q_lower),
                func.lower(Job.description).like(q_lower),
            )
        )

    if location:
        stmt = stmt.where(func.lower(Job.location).like(f"%{location.lower()}%"))
    if is_remote is not None:
        stmt = stmt.where(Job.is_remote == is_remote)
    if work_mode == "remote":
        stmt = stmt.where(Job.is_remote == True)
    elif work_mode == "hybrid":
        stmt = stmt.where(Job.is_hybrid == True)
    elif work_mode == "onsite":
        stmt = stmt.where(Job.is_remote == False, Job.is_hybrid == False)
    if employment_type:
        stmt = stmt.where(Job.employment_type == employment_type)
    if experience_level:
        stmt = stmt.where(Job.experience_level == experience_level)
    if salary_min is not None:
        stmt = stmt.where(Job.salary_max >= salary_min)
    if days_posted is not None:
        cutoff = datetime.now(timezone.utc) - timedelta(days=days_posted)
        stmt = stmt.where(Job.posted_at >= cutoff)
    if company:
        stmt = stmt.where(func.lower(Job.company).like(f"%{company.lower()}%"))

    # Count total
    count_stmt = select(func.count()).select_from(stmt.subquery())
    total_result = await db.execute(count_stmt)
    total = total_result.scalar() or 0

    # Sort
    if sort_by == "salary":
        stmt = stmt.order_by(desc(Job.salary_max))
    else:
        stmt = stmt.order_by(desc(Job.posted_at))

    # Paginate
    offset = (page - 1) * page_size
    stmt = stmt.offset(offset).limit(page_size)
    result = await db.execute(stmt)
    jobs = result.scalars().all()

    # Load user saved IDs & match scores for real UI cards
    saved_res = await db.execute(
        select(SavedJob.job_id).where(SavedJob.user_id == current_user.id)
    )
    saved_ids = {row[0] for row in saved_res}

    match_res = await db.execute(
        select(MatchResultModel.job_id, MatchResultModel.overall_score).where(
            MatchResultModel.user_id == current_user.id
        )
    )
    match_map = {row[0]: round(row[1], 1) for row in match_res}

    profile, resume = await _get_user_profile_for_match(current_user.id, db)
    user_skills = list(profile.skills or []) if profile else []
    if not user_skills and resume and resume.extracted_skills:
        user_skills = list(resume.extracted_skills)

    cards = [
        _job_to_card(
            j,
            is_saved=j.id in saved_ids,
            match_score=match_map.get(j.id)
            if j.id in match_map
            else (_quick_skill_score(user_skills, j) if user_skills else None),
        )
        for j in jobs
    ]
    if sort_by == "match_score":
        cards.sort(key=lambda c: c.match_score or 0.0, reverse=True)

    return {
        "items": cards,
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": max(1, -(-total // page_size)),
    }


# ─────────────────────────────────────────────────────────────────────────────
# JOB DETAIL
# ─────────────────────────────────────────────────────────────────────────────
@router.get("/{job_id}", response_model=JobDetailResponse)
async def get_job(job_id: str, db: DBSession, current_user: CurrentUser) -> Job:
    result = await db.execute(select(Job).where(Job.id == job_id, Job.is_active == True))
    job = result.scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found.")
    return job


# ─────────────────────────────────────────────────────────────────────────────
# MATCH SCORE
# ─────────────────────────────────────────────────────────────────────────────
@router.post("/{job_id}/match", response_model=MatchResultResponse)
async def get_match_score(
    job_id: str, db: DBSession, current_user: CurrentUser
) -> dict:
    # Fetch job
    job_result = await db.execute(select(Job).where(Job.id == job_id, Job.is_active == True))
    job = job_result.scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found.")

    # Fetch user profile + primary resume
    profile, resume = await _get_user_profile_for_match(current_user.id, db)
    if not profile:
        raise HTTPException(
            status_code=400, detail="Complete your profile before computing match scores."
        )

    # Build match input
    candidate_skills = list(profile.skills or [])
    if not candidate_skills and resume and resume.extracted_skills:
        candidate_skills = list(resume.extracted_skills)

    match_input = MatchInput(
        candidate_skills=candidate_skills,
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

    result = await compute_match(match_input)

    # Persist match result
    existing = await db.execute(
        select(MatchResultModel).where(
            MatchResultModel.user_id == current_user.id,
            MatchResultModel.job_id == job_id,
        )
    )
    match_record = existing.scalar_one_or_none()
    if not match_record:
        match_record = MatchResultModel(user_id=current_user.id, job_id=job_id)
        db.add(match_record)

    match_record.overall_score = result.overall_score
    match_record.semantic_score = result.breakdown.semantic_score
    match_record.skill_score = result.breakdown.skill_score
    match_record.experience_score = result.breakdown.experience_score
    match_record.education_score = result.breakdown.education_score
    match_record.location_score = result.breakdown.location_score
    match_record.role_score = result.breakdown.role_score
    match_record.matched_skills = result.skill_gap.matched
    match_record.missing_skills = result.skill_gap.missing
    match_record.explanation = result.explanation
    if resume:
        match_record.resume_id = resume.id
    await db.commit()

    return {
        "job_id": result.job_id,
        "overall_score": result.overall_score,
        "breakdown": {
            "semantic_score": result.breakdown.semantic_score,
            "skill_score": result.breakdown.skill_score,
            "experience_score": result.breakdown.experience_score,
            "education_score": result.breakdown.education_score,
            "location_score": result.breakdown.location_score,
            "role_score": result.breakdown.role_score,
            "weights_used": result.breakdown.weights,
        },
        "skill_gap": {
            "matched_skills": result.skill_gap.matched,
            "missing_skills": result.skill_gap.missing,
            "partial_skills": result.skill_gap.partial,
            "optional_skills": result.skill_gap.optional,
            "priority_gaps": result.skill_gap.priority_gaps,
        },
        "explanation": result.explanation,
        "label": result.label,
    }


# ─────────────────────────────────────────────────────────────────────────────
# SAVED JOBS
# ─────────────────────────────────────────────────────────────────────────────
@router.get("/saved/list", response_model=List[JobCardResponse])
async def list_saved_jobs(current_user: CurrentUser, db: DBSession) -> list:
    result = await db.execute(
        select(Job, SavedJob)
        .join(SavedJob, SavedJob.job_id == Job.id)
        .where(SavedJob.user_id == current_user.id)
        .order_by(desc(SavedJob.created_at))
    )
    rows = result.all()

    profile, resume = await _get_user_profile_for_match(current_user.id, db)
    user_skills = list(profile.skills or []) if profile else []
    if not user_skills and resume and resume.extracted_skills:
        user_skills = list(resume.extracted_skills)

    match_res = await db.execute(
        select(MatchResultModel.job_id, MatchResultModel.overall_score).where(
            MatchResultModel.user_id == current_user.id
        )
    )
    match_map = {row[0]: round(row[1], 1) for row in match_res}

    return [
        _job_to_card(
            job,
            is_saved=True,
            folder=saved.folder or "General",
            saved_at=saved.created_at,
            match_score=match_map.get(job.id)
            if job.id in match_map
            else (_quick_skill_score(user_skills, job) if user_skills else None),
        )
        for job, saved in rows
    ]


@router.post("/{job_id}/save", response_model=MessageResponse)
async def save_job(
    job_id: str,
    current_user: CurrentUser,
    db: DBSession,
    folder: str = Query("General", max_length=100),
) -> dict:
    job_result = await db.execute(select(Job).where(Job.id == job_id))
    if not job_result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Job not found.")

    existing = await db.execute(
        select(SavedJob).where(
            SavedJob.user_id == current_user.id, SavedJob.job_id == job_id
        )
    )
    existing_saved = existing.scalar_one_or_none()
    if existing_saved:
        if folder and existing_saved.folder != folder:
            existing_saved.folder = folder
            await db.commit()
        return {"message": "Job already saved."}

    db.add(SavedJob(user_id=current_user.id, job_id=job_id, folder=folder or "General"))
    await db.commit()
    return {"message": "Job saved successfully."}


@router.patch("/{job_id}/save", response_model=MessageResponse)
async def update_saved_job_folder(
    job_id: str,
    current_user: CurrentUser,
    db: DBSession,
    folder: str = Query(..., min_length=1, max_length=100),
) -> dict:
    result = await db.execute(
        select(SavedJob).where(
            SavedJob.user_id == current_user.id, SavedJob.job_id == job_id
        )
    )
    saved = result.scalar_one_or_none()
    if not saved:
        raise HTTPException(status_code=404, detail="Saved job not found.")
    saved.folder = folder.strip()
    await db.commit()
    return {"message": "Saved job folder updated."}


@router.delete("/{job_id}/save", response_model=MessageResponse)
async def unsave_job(job_id: str, current_user: CurrentUser, db: DBSession) -> dict:
    result = await db.execute(
        select(SavedJob).where(
            SavedJob.user_id == current_user.id, SavedJob.job_id == job_id
        )
    )
    saved = result.scalar_one_or_none()
    if not saved:
        raise HTTPException(status_code=404, detail="Saved job not found.")
    await db.delete(saved)
    await db.commit()
    return {"message": "Job removed from saved."}


# ─────────────────────────────────────────────────────────────────────────────
# COVER LETTER
# ─────────────────────────────────────────────────────────────────────────────
@router.post("/{job_id}/cover-letter", response_model=CoverLetterResponse)
async def generate_cover_letter_for_job(
    job_id: str,
    payload: CoverLetterRequest,
    current_user: CurrentUser,
    db: DBSession,
) -> dict:
    job_result = await db.execute(select(Job).where(Job.id == job_id, Job.is_active == True))
    job = job_result.scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found.")

    profile, resume = await _get_user_profile_for_match(current_user.id, db)

    from app.ai.providers import generate_cover_letter

    cover_letter = await generate_cover_letter(
        candidate_name=current_user.full_name or "",
        candidate_skills=profile.skills if profile else [],
        candidate_experience=resume.extracted_experience if resume else [],
        candidate_education=resume.extracted_education if resume else [],
        job_title=job.title,
        company=job.company,
        job_description=job.description or "",
        tone=payload.tone,
    )

    return {
        "cover_letter": cover_letter,
        "job_title": job.title,
        "company": job.company,
        "ai_generated": True,
    }
