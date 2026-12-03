"""
JobPilot AI — Resume API Endpoints
Handles upload, parsing, listing, and deletion of resumes.
"""
from __future__ import annotations

import logging
import os
import uuid
from pathlib import Path
from typing import List

from fastapi import APIRouter, BackgroundTasks, File, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy import select

from app.api.deps import CurrentUser, DBSession
from app.core.config import settings
from app.models import Resume
from app.schemas.jobs import MessageResponse, ResumeResponse, TaskStatusResponse
from app.resume.parser import parse_resume, parse_resume_background

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/resumes", tags=["Resumes"])

SAFE_EXTENSIONS = {".pdf", ".docx"}


def _safe_filename(original: str) -> str:
    ext = Path(original).suffix.lower()
    return f"{uuid.uuid4().hex}{ext}"


@router.post("/upload", response_model=ResumeResponse, status_code=status.HTTP_201_CREATED)
async def upload_resume(
    file: UploadFile,
    background_tasks: BackgroundTasks,
    current_user: CurrentUser,
    db: DBSession,
    set_primary: bool = True,
) -> Resume:
    # ── Validate extension ────────────────────────────────────────────────────
    ext = Path(file.filename or "").suffix.lower()
    if ext not in SAFE_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=f"Unsupported file type. Allowed: {', '.join(SAFE_EXTENSIONS)}",
        )

    # ── Validate size ─────────────────────────────────────────────────────────
    content = await file.read()
    if len(content) > settings.max_upload_size_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds maximum size of {settings.MAX_UPLOAD_SIZE_MB} MB.",
        )

    # ── Validate MIME ─────────────────────────────────────────────────────────
    mime = file.content_type or ""
    allowed_mimes = {
        ".pdf": "application/pdf",
        ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    }
    if mime and mime != allowed_mimes.get(ext, ""):
        logger.warning("MIME mismatch on upload: declared=%s ext=%s", mime, ext)

    # ── Save file ─────────────────────────────────────────────────────────────
    user_upload_dir = settings.UPLOAD_DIR / current_user.id
    user_upload_dir.mkdir(parents=True, exist_ok=True)
    safe_name = _safe_filename(file.filename or "resume" + ext)
    file_path = user_upload_dir / safe_name
    file_path.write_bytes(content)

    # ── If set_primary, unset others ──────────────────────────────────────────
    if set_primary:
        existing = await db.execute(
            select(Resume).where(
                Resume.user_id == current_user.id, Resume.is_primary == True
            )
        )
        for r in existing.scalars().all():
            r.is_primary = False

    resume = Resume(
        user_id=current_user.id,
        filename=safe_name,
        original_filename=file.filename or safe_name,
        file_path=str(file_path),
        file_size=len(content),
        mime_type=mime or allowed_mimes.get(ext, "application/octet-stream"),
        is_primary=set_primary,
        parse_status="processing",
    )
    db.add(resume)
    await db.commit()
    await db.refresh(resume)

    # Parse immediately so UI has real extracted skills/score right away
    import asyncio
    from datetime import datetime, timezone

    loop = asyncio.get_event_loop()
    parsed = await loop.run_in_executor(
        None, parse_resume, resume.file_path, resume.mime_type
    )
    if "error" in parsed:
        resume.parse_status = "failed"
        resume.parse_error = parsed["error"]
    else:
        resume.parse_status = "completed"
        resume.parsed_at = datetime.now(timezone.utc)
        resume.raw_text = parsed.get("raw_text", "")
        resume.parsed_data = parsed.get("sections", {})
        resume.extracted_skills = parsed.get("skills", [])
        resume.extracted_education = parsed.get("education", [])
        resume.extracted_experience = parsed.get("experience", [])
        resume.extracted_projects = parsed.get("projects", [])
        resume.extracted_keywords = parsed.get("keywords", [])
        resume.completeness_score = parsed.get("completeness_score", 0)
        resume.improvement_suggestions = parsed.get("improvement_suggestions", [])

    await db.commit()
    await db.refresh(resume)
    logger.info("Resume uploaded & parsed: %s for user %s", resume.id, current_user.id)
    return resume


@router.get("/", response_model=List[ResumeResponse])
async def list_resumes(current_user: CurrentUser, db: DBSession) -> list:
    result = await db.execute(
        select(Resume)
        .where(Resume.user_id == current_user.id)
        .order_by(Resume.created_at.desc())
    )
    return result.scalars().all()


@router.get("/{resume_id}", response_model=ResumeResponse)
async def get_resume(resume_id: str, current_user: CurrentUser, db: DBSession) -> Resume:
    result = await db.execute(
        select(Resume).where(Resume.id == resume_id, Resume.user_id == current_user.id)
    )
    resume = result.scalar_one_or_none()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found.")
    return resume


@router.delete("/{resume_id}", response_model=MessageResponse)
async def delete_resume(
    resume_id: str, current_user: CurrentUser, db: DBSession
) -> dict:
    result = await db.execute(
        select(Resume).where(Resume.id == resume_id, Resume.user_id == current_user.id)
    )
    resume = result.scalar_one_or_none()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found.")

    # Delete physical file
    try:
        Path(resume.file_path).unlink(missing_ok=True)
    except Exception as e:
        logger.error("Failed to delete resume file: %s", e)

    await db.delete(resume)
    await db.commit()
    return {"message": "Resume deleted."}


@router.post("/{resume_id}/set-primary", response_model=ResumeResponse)
async def set_primary_resume(
    resume_id: str, current_user: CurrentUser, db: DBSession
) -> Resume:
    result = await db.execute(
        select(Resume).where(Resume.id == resume_id, Resume.user_id == current_user.id)
    )
    resume = result.scalar_one_or_none()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found.")

    all_resumes = await db.execute(
        select(Resume).where(Resume.user_id == current_user.id)
    )
    for r in all_resumes.scalars().all():
        r.is_primary = r.id == resume_id

    await db.commit()
    await db.refresh(resume)
    return resume


@router.get("/{resume_id}/download")
async def download_resume(resume_id: str, current_user: CurrentUser, db: DBSession):
    result = await db.execute(
        select(Resume).where(Resume.id == resume_id, Resume.user_id == current_user.id)
    )
    resume = result.scalar_one_or_none()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found.")
    path = Path(resume.file_path)
    if not path.exists():
        raise HTTPException(status_code=404, detail="Resume file missing on disk.")
    return FileResponse(
        path,
        media_type=resume.mime_type or "application/octet-stream",
        filename=resume.original_filename,
    )
