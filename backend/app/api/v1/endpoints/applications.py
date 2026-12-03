"""
JobPilot AI — Applications API Endpoints
Full CRUD for application tracking with status lifecycle.
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import List

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import desc, select, func
from sqlalchemy.orm import selectinload

from app.api.deps import CurrentUser, DBSession
from app.models import Application, ApplicationEvent, Job, SavedJob
from app.schemas.jobs import (
    ApplicationCreate,
    ApplicationResponse,
    ApplicationStats,
    ApplicationUpdate,
    MessageResponse,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/applications", tags=["Applications"])

VALID_STATUSES = {"saved", "applied", "assessment", "interview", "offer", "rejected", "withdrawn"}


def _app_to_response(app: Application, job: Job | None) -> dict:
    return {
        "id": app.id,
        "user_id": app.user_id,
        "job_id": app.job_id,
        "status": app.status,
        "applied_at": app.applied_at,
        "interview_at": app.interview_at,
        "offer_at": app.offer_at,
        "notes": app.notes,
        "cover_letter": app.cover_letter,
        "application_url": app.application_url,
        "is_archived": app.is_archived,
        "created_at": app.created_at,
        "updated_at": app.updated_at,
        "job": {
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
        } if job else None,
    }


@router.post("/", response_model=ApplicationResponse, status_code=status.HTTP_201_CREATED)
async def create_application(
    payload: ApplicationCreate, current_user: CurrentUser, db: DBSession
) -> dict:
    # Verify job exists
    job_result = await db.execute(select(Job).where(Job.id == payload.job_id))
    job = job_result.scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found.")

    # Check for duplicate
    existing = await db.execute(
        select(Application).where(
            Application.user_id == current_user.id,
            Application.job_id == payload.job_id,
        )
    )
    if existing.scalar_one_or_none():
        raise HTTPException(
            status_code=409, detail="Application for this job already exists."
        )

    initial_status = payload.status or "saved"
    now = datetime.now(timezone.utc)
    app = Application(
        user_id=current_user.id,
        job_id=payload.job_id,
        status=initial_status,
        applied_at=now if initial_status == "applied" else None,
        application_url=payload.application_url or job.source_url,
        notes=payload.notes,
        cover_letter=payload.cover_letter,
    )
    db.add(app)
    await db.flush()

    event = ApplicationEvent(
        application_id=app.id,
        event_type="created",
        new_status=initial_status,
        event_date=now,
    )
    db.add(event)
    await db.commit()
    await db.refresh(app)
    return _app_to_response(app, job)


@router.get("/", response_model=List[ApplicationResponse])
async def list_applications(
    current_user: CurrentUser,
    db: DBSession,
    status_filter: str | None = Query(None),
    include_archived: bool = False,
) -> list:
    stmt = (
        select(Application)
        .where(Application.user_id == current_user.id)
        .order_by(desc(Application.updated_at))
    )
    if status_filter:
        stmt = stmt.where(Application.status == status_filter)
    if not include_archived:
        stmt = stmt.where(Application.is_archived == False)

    result = await db.execute(stmt)
    apps = result.scalars().all()

    # Batch-load jobs
    job_ids = [a.job_id for a in apps]
    jobs_result = await db.execute(select(Job).where(Job.id.in_(job_ids)))
    jobs_map = {j.id: j for j in jobs_result.scalars().all()}

    return [_app_to_response(a, jobs_map.get(a.job_id)) for a in apps]


@router.get("/stats", response_model=ApplicationStats)
async def get_application_stats(current_user: CurrentUser, db: DBSession) -> dict:
    result = await db.execute(
        select(Application.status, func.count(Application.id))
        .where(Application.user_id == current_user.id, Application.is_archived == False)
        .group_by(Application.status)
    )
    counts = {row[0]: row[1] for row in result}

    saved_jobs_res = await db.execute(
        select(func.count(SavedJob.id)).where(SavedJob.user_id == current_user.id)
    )
    saved_jobs_count = saved_jobs_res.scalar() or 0

    active_statuses = {"applied", "assessment", "interview"}
    return {
        "total": sum(counts.values()),
        "saved": max(counts.get("saved", 0), saved_jobs_count),
        "applied": counts.get("applied", 0),
        "assessment": counts.get("assessment", 0),
        "interview": counts.get("interview", 0),
        "offer": counts.get("offer", 0),
        "rejected": counts.get("rejected", 0),
        "withdrawn": counts.get("withdrawn", 0),
        "active": sum(counts.get(s, 0) for s in active_statuses),
    }


@router.get("/activity")
async def get_application_activity(current_user: CurrentUser, db: DBSession) -> list:
    """Return real chronological ApplicationEvent activity for the user."""
    result = await db.execute(
        select(ApplicationEvent, Application, Job)
        .join(Application, ApplicationEvent.application_id == Application.id)
        .join(Job, Application.job_id == Job.id)
        .where(Application.user_id == current_user.id)
        .order_by(desc(ApplicationEvent.created_at))
        .limit(25)
    )
    rows = result.all()
    return [
        {
            "id": ev.id,
            "application_id": app.id,
            "job_id": job.id,
            "job_title": job.title,
            "company": job.company,
            "event_type": ev.event_type,
            "old_status": ev.old_status,
            "new_status": ev.new_status,
            "notes": ev.notes,
            "event_date": ev.event_date or ev.created_at,
            "created_at": ev.created_at,
        }
        for ev, app, job in rows
    ]


@router.get("/{app_id}", response_model=ApplicationResponse)
async def get_application(app_id: str, current_user: CurrentUser, db: DBSession) -> dict:
    result = await db.execute(
        select(Application).where(
            Application.id == app_id, Application.user_id == current_user.id
        )
    )
    app = result.scalar_one_or_none()
    if not app:
        raise HTTPException(status_code=404, detail="Application not found.")

    job_result = await db.execute(select(Job).where(Job.id == app.job_id))
    job = job_result.scalar_one_or_none()
    return _app_to_response(app, job)


@router.patch("/{app_id}", response_model=ApplicationResponse)
async def update_application(
    app_id: str,
    payload: ApplicationUpdate,
    current_user: CurrentUser,
    db: DBSession,
) -> dict:
    result = await db.execute(
        select(Application).where(
            Application.id == app_id, Application.user_id == current_user.id
        )
    )
    app = result.scalar_one_or_none()
    if not app:
        raise HTTPException(status_code=404, detail="Application not found.")

    old_status = app.status
    update_data = payload.model_dump(exclude_unset=True)

    for key, value in update_data.items():
        setattr(app, key, value)

    # Auto-set dates based on status transition
    if payload.status and payload.status != old_status:
        now = datetime.now(timezone.utc)
        if payload.status == "applied" and not app.applied_at:
            app.applied_at = now
        elif payload.status == "offer" and not app.offer_at:
            app.offer_at = now
        elif payload.status == "rejected" and not app.rejection_at:
            app.rejection_at = now

        event = ApplicationEvent(
            application_id=app.id,
            event_type="status_changed",
            old_status=old_status,
            new_status=payload.status,
            event_date=now,
        )
        db.add(event)

    await db.commit()
    await db.refresh(app)

    job_result = await db.execute(select(Job).where(Job.id == app.job_id))
    job = job_result.scalar_one_or_none()
    return _app_to_response(app, job)


@router.delete("/{app_id}", response_model=MessageResponse)
async def delete_application(
    app_id: str, current_user: CurrentUser, db: DBSession
) -> dict:
    result = await db.execute(
        select(Application).where(
            Application.id == app_id, Application.user_id == current_user.id
        )
    )
    app = result.scalar_one_or_none()
    if not app:
        raise HTTPException(status_code=404, detail="Application not found.")
    await db.delete(app)
    await db.commit()
    return {"message": "Application deleted."}
