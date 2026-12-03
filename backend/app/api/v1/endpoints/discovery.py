"""
JobPilot AI — Live Multi-Source Job Discovery Endpoints
Serves real multi-source job listings synced from permitted public job APIs
(Remotive, Arbeitnow, Jobicy) and authorized career entries stored in SQLite,
plus resume skill extraction, matching, and skill-gap recommendations.
"""
from __future__ import annotations

import csv
import io
import json
import uuid
from datetime import datetime, timezone
from typing import Dict, List, Optional

from fastapi import APIRouter, File, Form, HTTPException, Query, UploadFile, status
from fastapi.responses import Response
from sqlalchemy import desc, func, select

from app.api.deps import DBSession
from app.ai.skill_extractor import extract_skills_from_text
from app.discovery.live_sync import sync_live_jobs
from app.discovery.service import (
    ACADEMIC_DISCLAIMER,
    FUTURE_SCOPE_LABEL,
    analyze_resume_against_jobs,
    extract_resume_text_from_bytes,
    filter_demo_jobs,
    get_filter_options,
    load_demo_jobs,
)
from app.models import DiscoveryAnalysis, DiscoveryJob, Job, JobSource
from app.schemas.discovery import (
    CreateDiscoveryJobRequest,
    DemoJobListing,
    DemoJobsListResponse,
    LiveSyncResponse,
    ResumeDiscoveryAnalysisResponse,
    ResumeTextAnalyzeRequest,
)

router = APIRouter(prefix="/discovery", tags=["Multi-Source Discovery"])

ALLOWED_UPLOAD_EXTENSIONS = {".pdf", ".docx", ".txt"}
MAX_DEMO_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB

LIVE_DISCLAIMER = (
    "Aggregates live job listings from permitted public job APIs (Remotive, Arbeitnow, Jobicy) "
    "and authorized career feeds. Does not scrape restricted platforms."
)


def _parse_csv_list(raw: Optional[str]) -> Optional[List[str]]:
    if not raw or not raw.strip():
        return None
    return [item.strip() for item in raw.split(",") if item.strip()]


async def _get_db_discovery_jobs(db: DBSession) -> List[DemoJobListing]:
    res = await db.execute(select(DiscoveryJob).order_by(desc(DiscoveryJob.posted_date)))
    rows = res.scalars().all()
    if not rows:
        seed_items = load_demo_jobs()
        for item in seed_items:
            db.add(DiscoveryJob(**item.model_dump(exclude={"main_job_id"})))
        await db.commit()
        return seed_items

    # Map source_url -> main Job.id so Save/Track actions connect seamlessly
    url_res = await db.execute(
        select(Job.source_url, Job.id).where(Job.is_active == True, Job.source_url != None)
    )
    url_to_job_id = {u: jid for u, jid in url_res if u}

    return [
        DemoJobListing(
            id=r.id,
            main_job_id=url_to_job_id.get(r.original_application_url),
            job_title=r.job_title,
            company_name=r.company_name,
            location=r.location,
            employment_type=r.employment_type,
            experience_level=r.experience_level,
            work_mode=r.work_mode,
            job_role=r.job_role,
            required_skills=r.required_skills or [],
            job_description=r.job_description,
            source_name=r.source_name,
            original_application_url=r.original_application_url,
            posted_date=r.posted_date,
        )
        for r in rows
    ]


async def _get_sync_meta(db: DBSession, jobs: List[DemoJobListing]) -> tuple[Optional[str], Dict[str, int]]:
    summary: Dict[str, int] = {}
    for j in jobs:
        summary[j.source_name] = summary.get(j.source_name, 0) + 1

    res = await db.execute(
        select(func.max(JobSource.last_fetched_at)).where(JobSource.source_type == "api")
    )
    latest = res.scalar_one_or_none()
    return (latest.isoformat() if latest else None), summary


async def _record_analysis(db: DBSession, result: dict) -> None:
    recs = result.get("recommendations", [])
    top = recs[0] if recs else None
    entry = DiscoveryAnalysis(
        source_label=result["source_label"],
        extracted_skills=result["extracted_skills"],
        resume_preview=result["resume_preview"],
        total_matched_jobs=result["total_matched_jobs"],
        top_job_id=top.job.id if top else None,
        top_match_percentage=top.match_percentage if top else None,
    )
    db.add(entry)
    await db.commit()


@router.get("/jobs", response_model=DemoJobsListResponse)
async def list_discovery_jobs(
    db: DBSession,
    q: Optional[str] = Query(None, max_length=200),
    skills: Optional[str] = Query(None, description="Comma-separated list of required skills"),
    location: Optional[str] = Query(None),
    job_role: Optional[str] = Query(None),
    experience_level: Optional[str] = Query(None),
    employment_type: Optional[str] = Query(None),
    work_mode: Optional[str] = Query(None),
    source_name: Optional[str] = Query(None),
) -> DemoJobsListResponse:
    """List and filter live multi-source job listings from SQLite DB."""
    all_jobs = await _get_db_discovery_jobs(db)
    last_synced_at, summary = await _get_sync_meta(db, all_jobs)
    filtered = filter_demo_jobs(
        jobs=all_jobs,
        q=q,
        skills=_parse_csv_list(skills),
        location=location,
        job_role=job_role,
        experience_level=experience_level,
        employment_type=employment_type,
        work_mode=work_mode,
        source_name=source_name,
    )
    return DemoJobsListResponse(
        disclaimer=ACADEMIC_DISCLAIMER,
        future_scope=FUTURE_SCOPE_LABEL,
        total=len(filtered),
        last_synced_at=last_synced_at,
        sources_summary=summary,
        filters=get_filter_options(all_jobs),
        items=filtered,
    )


@router.post("/sync", response_model=LiveSyncResponse)
async def trigger_live_sync(db: DBSession) -> LiveSyncResponse:
    """Fetch fresh real jobs from Remotive, Arbeitnow, and Jobicy into SQLite."""
    stats = await sync_live_jobs(db)
    return LiveSyncResponse(**stats)


@router.post("/jobs", response_model=DemoJobListing, status_code=status.HTTP_201_CREATED)
async def add_authorized_job(
    payload: CreateDiscoveryJobRequest, db: DBSession
) -> DemoJobListing:
    """Add an authorized listing (e.g. Company Career Page) to both `jobs` and `discovery_jobs`."""
    skills = payload.required_skills or extract_skills_from_text(
        f"{payload.job_title} {payload.job_description}"
    )
    now = datetime.now(timezone.utc)
    posted_str = now.strftime("%Y-%m-%d")
    disc_id = f"custom-{uuid.uuid4().hex[:8]}"

    main_job = Job(
        source_url=payload.original_application_url,
        title=payload.job_title,
        normalized_title=payload.job_title.lower(),
        company=payload.company_name,
        normalized_company=payload.company_name.lower(),
        location=payload.location,
        normalized_location=payload.location.lower(),
        is_remote=payload.work_mode == "Remote",
        is_hybrid=payload.work_mode == "Hybrid",
        employment_type=payload.employment_type.lower(),
        experience_level="junior" if "entry" in payload.experience_level.lower() else "mid",
        description=payload.job_description,
        skills_required=skills,
        posted_at=now,
        fetched_at=now,
        is_active=True,
        is_seed_data=False,
        process_status="completed",
    )
    db.add(main_job)
    await db.flush()

    disc_job = DiscoveryJob(
        id=disc_id,
        job_title=payload.job_title,
        company_name=payload.company_name,
        location=payload.location,
        employment_type=payload.employment_type,
        experience_level=payload.experience_level,
        work_mode=payload.work_mode,
        job_role=payload.job_role,
        required_skills=skills,
        job_description=payload.job_description,
        source_name=payload.source_name,
        original_application_url=payload.original_application_url,
        posted_date=posted_str,
    )
    db.add(disc_job)
    await db.commit()

    return DemoJobListing(
        id=disc_job.id,
        main_job_id=main_job.id,
        job_title=disc_job.job_title,
        company_name=disc_job.company_name,
        location=disc_job.location,
        employment_type=disc_job.employment_type,
        experience_level=disc_job.experience_level,
        work_mode=disc_job.work_mode,
        job_role=disc_job.job_role,
        required_skills=disc_job.required_skills,
        job_description=disc_job.job_description,
        source_name=disc_job.source_name,
        original_application_url=disc_job.original_application_url,
        posted_date=disc_job.posted_date,
    )


@router.post("/analyze-text", response_model=ResumeDiscoveryAnalysisResponse)
async def analyze_pasted_resume(
    payload: ResumeTextAnalyzeRequest,
    db: DBSession,
) -> ResumeDiscoveryAnalysisResponse:
    """Extract skills from pasted resume text and compare with live DB job requirements."""
    all_jobs = await _get_db_discovery_jobs(db)
    result = analyze_resume_against_jobs(
        payload.resume_text,
        jobs=all_jobs,
        source_label="Pasted Resume Text",
        q=payload.q,
        skills=payload.skills,
        location=payload.location,
        job_role=payload.job_role,
        experience_level=payload.experience_level,
        employment_type=payload.employment_type,
        work_mode=payload.work_mode,
        source_name=payload.source_name,
    )
    await _record_analysis(db, result)
    return ResumeDiscoveryAnalysisResponse(**result)


@router.post("/analyze-file", response_model=ResumeDiscoveryAnalysisResponse)
async def analyze_uploaded_resume(
    db: DBSession,
    file: UploadFile = File(...),
    q: Optional[str] = Form(None),
    skills: Optional[str] = Form(None),
    location: Optional[str] = Form(None),
    job_role: Optional[str] = Form(None),
    experience_level: Optional[str] = Form(None),
    employment_type: Optional[str] = Form(None),
    work_mode: Optional[str] = Form(None),
    source_name: Optional[str] = Form(None),
) -> ResumeDiscoveryAnalysisResponse:
    """Extract text & skills from an uploaded PDF/DOCX/TXT resume and recommend live jobs."""
    filename = file.filename or ""
    ext = ("." + filename.rsplit(".", 1)[-1].lower()) if "." in filename else ""
    if ext not in ALLOWED_UPLOAD_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Unsupported file format. Please upload a .pdf, .docx, or .txt resume.",
        )

    content = await file.read()
    if len(content) > MAX_DEMO_UPLOAD_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Resume file exceeds the 10 MB limit.",
        )

    extracted_text = extract_resume_text_from_bytes(filename, content)
    if not extracted_text or len(extracted_text.strip()) < 10:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Could not extract readable text from the uploaded resume.",
        )

    all_jobs = await _get_db_discovery_jobs(db)
    result = analyze_resume_against_jobs(
        extracted_text,
        jobs=all_jobs,
        source_label=f"Uploaded File: {filename}",
        q=q,
        skills=_parse_csv_list(skills),
        location=location,
        job_role=job_role,
        experience_level=experience_level,
        employment_type=employment_type,
        work_mode=work_mode,
        source_name=source_name,
    )
    await _record_analysis(db, result)
    return ResumeDiscoveryAnalysisResponse(**result)


@router.get("/history")
async def list_discovery_history(db: DBSession, limit: int = 10) -> list:
    """Return recent persisted resume discovery analyses from DB."""
    res = await db.execute(
        select(DiscoveryAnalysis)
        .order_by(desc(DiscoveryAnalysis.created_at))
        .limit(min(limit, 50))
    )
    rows = res.scalars().all()
    return [
        {
            "id": r.id,
            "source_label": r.source_label,
            "extracted_skills": r.extracted_skills or [],
            "total_matched_jobs": r.total_matched_jobs,
            "top_job_id": r.top_job_id,
            "top_match_percentage": r.top_match_percentage,
            "created_at": r.created_at,
        }
        for r in rows
    ]


@router.get("/dataset/{fmt}")
async def export_live_dataset(fmt: str, db: DBSession):
    """Export the current live multi-source jobs from DB as JSON or CSV."""
    jobs = await _get_db_discovery_jobs(db)
    fmt_lower = fmt.lower()
    if fmt_lower == "json":
        payload = json.dumps([j.model_dump(exclude={"main_job_id"}) for j in jobs], indent=2)
        return Response(
            content=payload,
            media_type="application/json",
            headers={"Content-Disposition": "attachment; filename=jobpilot_multi_source_jobs.json"},
        )
    if fmt_lower == "csv":
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow([
            "id", "job_title", "company_name", "location", "employment_type",
            "experience_level", "work_mode", "job_role", "required_skills",
            "job_description", "source_name", "original_application_url", "posted_date",
        ])
        for j in jobs:
            writer.writerow([
                j.id, j.job_title, j.company_name, j.location, j.employment_type,
                j.experience_level, j.work_mode, j.job_role, "; ".join(j.required_skills),
                j.job_description, j.source_name, j.original_application_url, j.posted_date,
            ])
        return Response(
            content=buf.getvalue(),
            media_type="text/csv",
            headers={"Content-Disposition": "attachment; filename=jobpilot_multi_source_jobs.csv"},
        )
    raise HTTPException(status_code=400, detail="Format must be 'json' or 'csv'.")
