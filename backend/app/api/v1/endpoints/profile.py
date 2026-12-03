"""
JobPilot AI — Profile API Endpoints
Includes automatic & manual GitHub public repository project import.
"""
from __future__ import annotations

import logging
import re
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse

import httpx
from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select

from app.ai.skill_extractor import extract_skills_from_text
from app.api.deps import CurrentUser, DBSession
from app.models import Profile
from app.schemas.profile import (
    GitHubImportRequest,
    GitHubImportResponse,
    ProfileResponse,
    ProfileUpdate,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/profile", tags=["Profile"])

_GITHUB_RESERVED = {
    "settings",
    "explore",
    "topics",
    "trending",
    "collections",
    "events",
    "sponsors",
    "login",
    "join",
    "organizations",
    "marketplace",
    "features",
    "pricing",
    "orgs",
}


def extract_github_username(raw: Optional[str]) -> Optional[str]:
    """Extract a valid GitHub username from a URL, handle, or plain username."""
    if not raw or not raw.strip():
        return None
    val = raw.strip().lstrip("@")
    if "/" not in val and re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?", val):
        return val if val.lower() not in _GITHUB_RESERVED else None

    if not val.startswith(("http://", "https://")):
        val = "https://" + val
    parsed = urlparse(val)
    if "github.com" not in (parsed.netloc or "").lower():
        return None
    parts = [p for p in parsed.path.split("/") if p]
    if not parts:
        return None
    username = parts[0].strip()
    if username.lower() in _GITHUB_RESERVED:
        return None
    if not re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?", username):
        return None
    return username


async def fetch_github_user_avatar(username: str) -> Optional[str]:
    """Fetch the public avatar_url for a GitHub user."""
    url = f"https://api.github.com/users/{username}"
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "JobPilotAI/1.0",
    }
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(url, headers=headers)
        if resp.status_code == 200:
            data = resp.json()
            if isinstance(data, dict) and data.get("avatar_url"):
                return str(data["avatar_url"])
    except Exception as exc:
        logger.warning("GitHub avatar lookup failed for %s: %s", username, exc)
    return None


async def fetch_github_projects(
    username: str, *, include_forks: bool = False, limit: int = 12
) -> List[Dict[str, Any]]:
    """Fetch public repositories for a GitHub username via GitHub REST API."""
    url = f"https://api.github.com/users/{username}/repos"
    params = {"sort": "updated", "direction": "desc", "per_page": 30, "type": "owner"}
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "JobPilotAI/1.0",
    }
    async with httpx.AsyncClient(timeout=12.0) as client:
        resp = await client.get(url, params=params, headers=headers)

    if resp.status_code == 404:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"GitHub user '{username}' was not found.",
        )
    if resp.status_code == 403:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="GitHub API rate limit reached. Please try again shortly.",
        )
    if resp.status_code >= 400:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"GitHub API returned status {resp.status_code}.",
        )

    repos = resp.json()
    if not isinstance(repos, list):
        return []

    filtered = [r for r in repos if include_forks or not r.get("fork")]
    if not filtered:
        filtered = repos

    projects: List[Dict[str, Any]] = []
    for repo in filtered[:limit]:
        tech: List[str] = []
        lang = repo.get("language")
        if lang and lang not in tech:
            tech.append(lang)
        for topic in repo.get("topics") or []:
            label = str(topic).strip()
            if label and label.lower() not in {t.lower() for t in tech}:
                tech.append(label)
            if len(tech) >= 6:
                break

        projects.append(
            {
                "id": f"gh-{repo.get('id')}",
                "name": repo.get("name") or "Untitled Repo",
                "description": (
                    repo.get("description")
                    or f"Public GitHub repository ({lang or 'Software Project'})."
                ),
                "tech": tech,
                "url": repo.get("html_url") or "",
                "stars": repo.get("stargazers_count", 0),
                "source": "github",
                "updated_at": repo.get("updated_at"),
            }
        )
    return projects


def _merge_github_projects(
    existing_projects: List[Dict[str, Any]],
    fetched_projects: List[Dict[str, Any]],
) -> tuple[List[Dict[str, Any]], int]:
    """Merge fetched GitHub projects into existing projects without duplicating URLs/IDs."""
    merged = list(existing_projects or [])
    seen_urls = {
        str(p.get("url") or "").rstrip("/").lower()
        for p in merged
        if p.get("url")
    }
    seen_ids = {str(p.get("id") or "") for p in merged if p.get("id")}

    added = 0
    for proj in fetched_projects:
        url_key = str(proj.get("url") or "").rstrip("/").lower()
        id_key = str(proj.get("id") or "")
        if (url_key and url_key in seen_urls) or (id_key and id_key in seen_ids):
            # Refresh stars/description/tech on existing synced GitHub entry
            for idx, cur in enumerate(merged):
                cur_url = str(cur.get("url") or "").rstrip("/").lower()
                if cur.get("id") == id_key or (url_key and cur_url == url_key):
                    merged[idx] = {**cur, **proj}
                    break
            continue
        merged.append(proj)
        if url_key:
            seen_urls.add(url_key)
        if id_key:
            seen_ids.add(id_key)
        added += 1

    return merged, added


def _merge_extracted_skills(
    existing_skills: List[str], fetched_projects: List[Dict[str, Any]]
) -> List[str]:
    blob_parts: List[str] = []
    for p in fetched_projects:
        blob_parts.append(p.get("name", ""))
        blob_parts.append(p.get("description", ""))
        blob_parts.extend(p.get("tech") or [])
    detected = extract_skills_from_text(" ".join(blob_parts))
    merged = list(existing_skills or [])
    seen = {s.lower() for s in merged}
    for skill in detected:
        if skill.lower() not in seen:
            merged.append(skill)
            seen.add(skill.lower())
    return merged


def _compute_completeness(profile: Profile) -> int:
    """Score profile completeness from 0–100."""
    fields = [
        profile.headline,
        profile.location,
        profile.bio,
        profile.degree or bool(profile.educations),
        profile.institution or bool(profile.educations),
        profile.experience_level or bool(profile.experiences),
        bool(profile.skills),
        bool(profile.projects),
        bool(profile.preferred_roles),
        profile.remote_preference,
        profile.employment_type,
    ]
    filled = sum(1 for f in fields if f)
    return round((filled / len(fields)) * 100)


@router.get("/", response_model=ProfileResponse)
async def get_profile(current_user: CurrentUser, db: DBSession) -> Profile:
    result = await db.execute(
        select(Profile).where(Profile.user_id == current_user.id)
    )
    profile = result.scalar_one_or_none()
    if not profile:
        profile = Profile(user_id=current_user.id)
        db.add(profile)
        await db.commit()
        await db.refresh(profile)
    return profile


@router.put("/", response_model=ProfileResponse)
async def update_profile(
    payload: ProfileUpdate, current_user: CurrentUser, db: DBSession
) -> Profile:
    result = await db.execute(
        select(Profile).where(Profile.user_id == current_user.id)
    )
    profile = result.scalar_one_or_none()
    if not profile:
        profile = Profile(user_id=current_user.id)
        db.add(profile)

    previous_github = (profile.github_url or "").strip()
    update_data = payload.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(profile, key, value)

    # Auto-fetch public GitHub projects & avatar when github_url is added or updated
    new_github = (profile.github_url or "").strip()
    if (
        "github_url" in update_data
        and "projects" not in update_data
        and new_github
        and (new_github != previous_github or not profile.projects or not profile.avatar_url)
    ):
        username = extract_github_username(new_github)
        if username:
            if not profile.avatar_url or new_github != previous_github:
                avatar = await fetch_github_user_avatar(username)
                if avatar:
                    profile.avatar_url = avatar
            try:
                fetched = await fetch_github_projects(username)
                merged_projects, _ = _merge_github_projects(
                    profile.projects or [], fetched
                )
                profile.projects = merged_projects
                profile.skills = _merge_extracted_skills(
                    profile.skills or [], fetched
                )
            except Exception as exc:
                logger.warning(
                    "Auto GitHub fetch skipped for %s: %s", username, exc
                )

    profile.completeness_score = _compute_completeness(profile)
    await db.commit()
    await db.refresh(profile)
    logger.info("Profile updated for user %s", current_user.id)
    return profile


@router.post("/import-github", response_model=GitHubImportResponse)
async def import_github_projects(
    payload: GitHubImportRequest,
    current_user: CurrentUser,
    db: DBSession,
) -> GitHubImportResponse:
    """Explicitly fetch and merge public GitHub repositories into profile.projects."""
    result = await db.execute(
        select(Profile).where(Profile.user_id == current_user.id)
    )
    profile = result.scalar_one_or_none()
    if not profile:
        profile = Profile(user_id=current_user.id)
        db.add(profile)

    target_url = (payload.github_url or profile.github_url or "").strip()
    username = extract_github_username(target_url)
    if not username:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please provide a valid GitHub profile URL or username (e.g., https://github.com/username).",
        )

    if payload.github_url:
        profile.github_url = (
            target_url
            if target_url.startswith(("http://", "https://"))
            else f"https://github.com/{username}"
        )

    avatar = await fetch_github_user_avatar(username)
    if avatar:
        profile.avatar_url = avatar

    fetched = await fetch_github_projects(
        username, include_forks=payload.include_forks
    )
    merged_projects, added_count = _merge_github_projects(
        profile.projects or [], fetched
    )
    profile.projects = merged_projects

    if payload.sync_skills:
        profile.skills = _merge_extracted_skills(profile.skills or [], fetched)

    profile.completeness_score = _compute_completeness(profile)
    await db.commit()
    await db.refresh(profile)

    return GitHubImportResponse(
        imported_count=added_count,
        total_projects=len(profile.projects or []),
        github_username=username,
        profile=profile,
    )
