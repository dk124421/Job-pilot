"""
JobPilot AI — Notifications API + Analytics
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import List

from fastapi import APIRouter, HTTPException
from sqlalchemy import desc, func, select

from app.api.deps import CurrentUser, DBSession
from app.models import (
    Application,
    Job,
    Notification,
    NotificationPreferences,
    Profile,
    Recommendation,
    Resume,
    SavedJob,
)
from app.schemas.jobs import (
    MessageResponse,
    NotificationPreferencesUpdate,
    NotificationResponse,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/notifications", tags=["Notifications"])
analytics_router = APIRouter(prefix="/analytics", tags=["Analytics"])


# ─────────────────────────────────────────────────────────────────────────────
# NOTIFICATIONS
# ─────────────────────────────────────────────────────────────────────────────
@router.get("/", response_model=List[NotificationResponse])
async def list_notifications(
    current_user: CurrentUser, db: DBSession, unread_only: bool = False, limit: int = 50
) -> list:
    stmt = (
        select(Notification)
        .where(Notification.user_id == current_user.id)
        .order_by(desc(Notification.created_at))
        .limit(min(limit, 100))
    )
    if unread_only:
        stmt = stmt.where(Notification.is_read == False)
    result = await db.execute(stmt)
    return result.scalars().all()


@router.get("/unread-count")
async def unread_count(current_user: CurrentUser, db: DBSession) -> dict:
    result = await db.execute(
        select(func.count(Notification.id)).where(
            Notification.user_id == current_user.id, Notification.is_read == False
        )
    )
    count = result.scalar() or 0
    return {"count": count}


@router.post("/{notif_id}/read", response_model=MessageResponse)
async def mark_read(notif_id: str, current_user: CurrentUser, db: DBSession) -> dict:
    result = await db.execute(
        select(Notification).where(
            Notification.id == notif_id, Notification.user_id == current_user.id
        )
    )
    notif = result.scalar_one_or_none()
    if not notif:
        raise HTTPException(status_code=404, detail="Notification not found.")
    notif.is_read = True
    notif.read_at = datetime.now(timezone.utc)
    await db.commit()
    return {"message": "Marked as read."}


@router.post("/read-all", response_model=MessageResponse)
async def mark_all_read(current_user: CurrentUser, db: DBSession) -> dict:
    result = await db.execute(
        select(Notification).where(
            Notification.user_id == current_user.id, Notification.is_read == False
        )
    )
    now = datetime.now(timezone.utc)
    for notif in result.scalars().all():
        notif.is_read = True
        notif.read_at = now
    await db.commit()
    return {"message": "All notifications marked as read."}


# ─────────────────────────────────────────────────────────────────────────────
# NOTIFICATION PREFERENCES
# ─────────────────────────────────────────────────────────────────────────────
@router.get("/preferences")
async def get_preferences(current_user: CurrentUser, db: DBSession) -> dict:
    result = await db.execute(
        select(NotificationPreferences).where(
            NotificationPreferences.user_id == current_user.id
        )
    )
    prefs = result.scalar_one_or_none()
    if not prefs:
        prefs = NotificationPreferences(user_id=current_user.id)
        db.add(prefs)
        await db.commit()
        await db.refresh(prefs)
    return {
        "telegram_enabled": prefs.telegram_enabled,
        "telegram_configured": bool(prefs.telegram_chat_id),
        "notify_new_match": prefs.notify_new_match,
        "notify_high_match": prefs.notify_high_match,
        "notify_application_reminder": prefs.notify_application_reminder,
        "notify_interview_reminder": prefs.notify_interview_reminder,
        "notify_status_update": prefs.notify_status_update,
        "high_match_threshold": prefs.high_match_threshold,
    }


@router.put("/preferences", response_model=MessageResponse)
async def update_preferences(
    payload: NotificationPreferencesUpdate, current_user: CurrentUser, db: DBSession
) -> dict:
    result = await db.execute(
        select(NotificationPreferences).where(
            NotificationPreferences.user_id == current_user.id
        )
    )
    prefs = result.scalar_one_or_none()
    if not prefs:
        prefs = NotificationPreferences(user_id=current_user.id)
        db.add(prefs)

    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(prefs, key, value)
    await db.commit()
    return {"message": "Preferences updated."}


# ─────────────────────────────────────────────────────────────────────────────
# ANALYTICS
# ─────────────────────────────────────────────────────────────────────────────
@analytics_router.get("/dashboard")
async def get_dashboard_analytics(current_user: CurrentUser, db: DBSession) -> dict:
    """Aggregated real DB career analytics for the dashboard."""
    from datetime import timedelta

    # Application stats
    app_counts = await db.execute(
        select(Application.status, func.count(Application.id))
        .where(Application.user_id == current_user.id, Application.is_archived == False)
        .group_by(Application.status)
    )
    app_by_status = {row[0]: row[1] for row in app_counts}

    # Saved jobs count
    saved_jobs_res = await db.execute(
        select(func.count(SavedJob.id)).where(SavedJob.user_id == current_user.id)
    )
    saved_jobs_count = saved_jobs_res.scalar() or 0
    saved_ids_res = await db.execute(
        select(SavedJob.job_id).where(SavedJob.user_id == current_user.id)
    )
    saved_job_ids = {r[0] for r in saved_ids_res}

    # Profile + Resume for real profile strength & top matches
    prof_res = await db.execute(select(Profile).where(Profile.user_id == current_user.id))
    profile = prof_res.scalar_one_or_none()

    resumes_res = await db.execute(
        select(Resume).where(Resume.user_id == current_user.id).order_by(desc(Resume.created_at))
    )
    resumes = resumes_res.scalars().all()
    primary_resume = next((r for r in resumes if r.is_primary), resumes[0] if resumes else None)

    has_basic_info = bool(profile and (profile.location or profile.headline or current_user.full_name))
    has_resume = len(resumes) > 0
    user_skills = list(profile.skills or []) if profile else []
    if not user_skills and primary_resume and primary_resume.extracted_skills:
        user_skills = list(primary_resume.extracted_skills)
    has_skills = len(user_skills) > 0
    has_bio = bool(profile and profile.bio and profile.bio.strip())
    has_roles = bool(profile and profile.preferred_roles and len(profile.preferred_roles) > 0)

    checklist = [
        {"key": "basic_info", "label": "Add basic information", "completed": has_basic_info},
        {"key": "resume", "label": "Upload resume", "completed": has_resume},
        {"key": "skills", "label": "Add key skills", "completed": has_skills},
        {"key": "bio", "label": "Write a short bio", "completed": has_bio},
        {"key": "preferred_roles", "label": "Add preferred roles", "completed": has_roles},
    ]
    strength_score = round((sum(1 for c in checklist if c["completed"]) / len(checklist)) * 100)

    # Top matches from real jobs table
    jobs_res = await db.execute(
        select(Job)
        .where(Job.is_active == True, Job.is_duplicate == False)
        .order_by(desc(Job.posted_at))
        .limit(50)
    )
    all_jobs = jobs_res.scalars().all()
    user_skill_set = {s.lower() for s in user_skills}

    scored_jobs = []
    for job in all_jobs:
        req = job.skills_required or []
        if user_skill_set and req:
            matched = sum(1 for s in req if s.lower() in user_skill_set)
            score = round((matched / len(req)) * 100)
        else:
            score = 0
        scored_jobs.append((score, job))

    scored_jobs.sort(key=lambda pair: (pair[0], pair[1].posted_at or datetime.min.replace(tzinfo=timezone.utc)), reverse=True)
    top_matches = [
        {
            "id": job.id,
            "title": job.title,
            "company": job.company,
            "location": job.location,
            "is_remote": job.is_remote,
            "is_hybrid": job.is_hybrid,
            "employment_type": job.employment_type,
            "skills_required": (job.skills_required or [])[:4],
            "match_score": score if user_skill_set else None,
            "is_saved": job.id in saved_job_ids,
        }
        for score, job in scored_jobs[:3]
    ]

    # Next step derived from real applications or profile state
    apps_res = await db.execute(
        select(Application, Job)
        .join(Job, Application.job_id == Job.id)
        .where(Application.user_id == current_user.id, Application.is_archived == False)
        .order_by(desc(Application.updated_at))
    )
    app_rows = apps_res.all()
    next_step = None
    for app, job in app_rows:
        if app.status == "interview":
            next_step = {
                "title": f"Prepare for {job.title} interview",
                "description": f"{job.company} · Review required skills and project highlights before your interview.",
                "cta_label": "View application",
                "href": "/dashboard/applications",
            }
            break
    if not next_step:
        for app, job in app_rows:
            if app.status in ("assessment", "applied"):
                next_step = {
                    "title": f"Follow up on {job.title}",
                    "description": f"{job.company} · Current status: {app.status.title()}. Keep your notes and timeline updated.",
                    "cta_label": "Open tracker",
                    "href": "/dashboard/applications",
                }
                break
    if not next_step:
        if not has_resume:
            next_step = {
                "title": "Upload your resume",
                "description": "Extract your technical skills automatically to unlock real match scores across all jobs.",
                "cta_label": "Upload resume",
                "href": "/dashboard/resumes",
            }
        elif not has_skills:
            next_step = {
                "title": "Add your skills & preferences",
                "description": "Complete your career profile so JobPilot can rank matching opportunities from the database.",
                "cta_label": "Complete profile",
                "href": "/dashboard/profile",
            }
        else:
            next_step = {
                "title": "Explore matching jobs",
                "description": "Browse live multi-source roles and track your applications in one place.",
                "cta_label": "Job Discovery",
                "href": "/discovery",
            }

    # Recommendation count
    rec_result = await db.execute(
        select(func.count(Recommendation.id)).where(
            Recommendation.user_id == current_user.id,
            Recommendation.is_dismissed == False,
        )
    )
    rec_count = rec_result.scalar() or 0

    thirty_days_ago = datetime.now(timezone.utc) - timedelta(days=30)
    recent_apps_result = await db.execute(
        select(
            func.date(Application.created_at).label("date"),
            func.count(Application.id).label("count"),
        )
        .where(
            Application.user_id == current_user.id,
            Application.created_at >= thirty_days_ago,
        )
        .group_by(func.date(Application.created_at))
        .order_by(func.date(Application.created_at))
    )
    recent_trend = [
        {"date": str(row[0]), "count": row[1]} for row in recent_apps_result
    ]

    total_apps = sum(app_by_status.values())
    interview_rate = (
        round(app_by_status.get("interview", 0) / total_apps * 100, 1)
        if total_apps > 0
        else 0
    )

    return {
        "avatar_url": profile.avatar_url if profile else None,
        "counts": {
            "saved_jobs": saved_jobs_count,
            "applied": app_by_status.get("applied", 0),
            "assessment": app_by_status.get("assessment", 0),
            "interview": app_by_status.get("interview", 0),
            "offer": app_by_status.get("offer", 0),
            "saved_applications": app_by_status.get("saved", 0),
            "total_applications": total_apps,
        },
        "profile_strength": {
            "score": strength_score,
            "checklist": checklist,
        },
        "top_matches": top_matches,
        "next_step": next_step,
        "applications": {
            "total": total_apps,
            "by_status": app_by_status,
            "interview_rate": interview_rate,
        },
        "recommendations": {
            "pending": rec_count,
        },
        "activity_trend": recent_trend,
    }
