"""
JobPilot AI — Live Multi-Source Job Sync Service
Fetches real, live job listings from permitted public job APIs (Remotive, Arbeitnow, Jobicy),
extracts canonical technical skills, normalizes metadata, and persists them into both
`jobs` / `job_sources` and `discovery_jobs` in SQLite.
"""
from __future__ import annotations

import hashlib
import html
import logging
import re
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.skill_extractor import extract_skills_from_text
from app.models import Application, DiscoveryJob, Job, JobSource, SavedJob

logger = logging.getLogger(__name__)

_HTML_TAG_RE = re.compile(r"<[^>]+>")
_WHITESPACE_RE = re.compile(r"\s+")

LIVE_SOURCES = {
    "remotive": {
        "name": "remotive_api",
        "display_name": "Remotive",
        "source_type": "api",
        "base_url": "https://remotive.com/api/remote-jobs",
    },
    "arbeitnow": {
        "name": "arbeitnow_api",
        "display_name": "Arbeitnow",
        "source_type": "api",
        "base_url": "https://www.arbeitnow.com/api/job-board-api",
    },
    "jobicy": {
        "name": "jobicy_api",
        "display_name": "Jobicy",
        "source_type": "api",
        "base_url": "https://jobicy.com/api/v2/remote-jobs",
    },
}


def _clean_html(raw: Optional[str], max_len: int = 1800) -> str:
    if not raw:
        return ""
    unescaped = html.unescape(raw)
    text = _HTML_TAG_RE.sub(" ", unescaped)
    text = _WHITESPACE_RE.sub(" ", text).strip()
    if len(text) > max_len:
        text = text[: max_len - 3].rstrip() + "..."
    return text


def _infer_job_role(title: str, category: str = "") -> str:
    t = f"{title} {category}".lower()
    if any(k in t for k in ["machine learning", "ml ", "ai ", "nlp", "llm", "deep learning", "data scientist"]):
        return "Machine Learning & AI"
    if any(k in t for k in ["data analyst", "analytics", "business intelligence", "bi "]):
        return "Data Analyst"
    if any(k in t for k in ["data engineer", "etl", "spark", "airflow", "warehouse"]):
        return "Data Engineer"
    if any(k in t for k in ["devops", "sre", "cloud", "kubernetes", "infrastructure", "platform"]):
        return "Cloud & DevOps"
    if any(k in t for k in ["frontend", "front-end", "react", "next.js", "vue", "angular", "ui "]):
        return "Frontend Developer"
    if any(k in t for k in ["full stack", "fullstack", "full-stack"]):
        return "Full Stack Developer"
    if any(k in t for k in ["backend", "back-end", "api", "python", "java", "golang", "node"]):
        return "Backend Developer"
    if any(k in t for k in ["qa", "test", "automation", "quality"]):
        return "QA & Testing"
    if any(k in t for k in ["mobile", "android", "ios", "flutter", "react native"]):
        return "Mobile Developer"
    if any(k in t for k in ["product", "design", "ux"]):
        return "Product & Design"
    return "Software Engineering"


def _infer_experience_level(title: str, explicit: str = "") -> str:
    combined = f"{title} {explicit}".lower()
    if any(k in combined for k in ["intern", "trainee", "apprentice"]):
        return "Internship"
    if any(k in combined for k in ["senior", "sr.", "staff", "principal", "lead", "architect", "director"]):
        return "Senior"
    if any(k in combined for k in ["junior", "jr.", "entry", "graduate", "fresher", "associate"]):
        return "Entry-level"
    return "Mid-level"


def _normalize_employment_type(raw: Optional[str]) -> str:
    if not raw:
        return "Full-time"
    v = raw.lower().replace("_", "-").strip()
    if "intern" in v:
        return "Internship"
    if "part" in v:
        return "Part-time"
    if "contract" in v or "freelance" in v:
        return "Contract"
    return "Full-time"


def _parse_iso_date(raw: Any) -> tuple[str, datetime]:
    now = datetime.now(timezone.utc)
    if isinstance(raw, (int, float)) and raw > 0:
        try:
            dt = datetime.fromtimestamp(raw, tz=timezone.utc)
            if dt.year > 2027:
                dt = now
            return dt.strftime("%Y-%m-%d"), dt
        except Exception:
            pass
    if isinstance(raw, str) and raw.strip():
        try:
            dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return dt.strftime("%Y-%m-%d"), dt
        except Exception:
            if len(raw) >= 10 and raw[4] == "-":
                return raw[:10], now
    return now.strftime("%Y-%m-%d"), now


def _extract_skills(title: str, description: str, tags: Optional[List[str]] = None) -> List[str]:
    blob = " ".join([title, " ".join(tags or []), description])
    skills = extract_skills_from_text(blob)
    if not skills and tags:
        # Preserve clean technical tags if regex didn't match any taxonomy entry
        skills = [t.strip() for t in tags if t and len(t.strip()) <= 25][:5]
    return skills[:10]


async def _fetch_remotive(client: httpx.AsyncClient) -> List[Dict[str, Any]]:
    records: List[Dict[str, Any]] = []
    seen_ids = set()
    for category in ("software-dev", "data"):
        try:
            resp = await client.get(
                "https://remotive.com/api/remote-jobs",
                params={"category": category, "limit": 15},
                timeout=15,
            )
            resp.raise_for_status()
            for item in resp.json().get("jobs", []):
                jid = str(item.get("id", ""))
                if not jid or jid in seen_ids:
                    continue
                seen_ids.add(jid)
                desc_clean = _clean_html(item.get("description"))
                title = (item.get("title") or "").strip()
                company = (item.get("company_name") or "Unknown").strip()
                url = (item.get("url") or "").strip()
                if not title or not url:
                    continue
                posted_str, posted_dt = _parse_iso_date(item.get("publication_date"))
                skills = _extract_skills(title, desc_clean, item.get("tags") or [])
                records.append(
                    {
                        "source_key": "remotive",
                        "source_name": "Remotive",
                        "source_job_id": jid,
                        "discovery_id": f"remotive-{jid}",
                        "job_title": title,
                        "company_name": company,
                        "location": (item.get("candidate_required_location") or "Worldwide (Remote)").strip()[:120],
                        "employment_type": _normalize_employment_type(item.get("job_type")),
                        "experience_level": _infer_experience_level(title),
                        "work_mode": "Remote",
                        "job_role": _infer_job_role(title, item.get("category") or ""),
                        "required_skills": skills,
                        "job_description": desc_clean or f"{title} at {company}.",
                        "original_application_url": url,
                        "posted_date": posted_str,
                        "posted_dt": posted_dt,
                    }
                )
        except Exception as exc:
            logger.warning("Remotive fetch (%s) failed: %s", category, exc)
    return records


async def _fetch_arbeitnow(client: httpx.AsyncClient) -> List[Dict[str, Any]]:
    records: List[Dict[str, Any]] = []
    try:
        resp = await client.get("https://www.arbeitnow.com/api/job-board-api", timeout=15)
        resp.raise_for_status()
        for item in resp.json().get("data", [])[:25]:
            slug = str(item.get("slug") or "").strip()
            title = (item.get("title") or "").strip()
            company = (item.get("company_name") or "Unknown").strip()
            url = (item.get("url") or "").strip()
            if not slug or not title or not url:
                continue
            desc_clean = _clean_html(item.get("description"))
            is_remote = bool(item.get("remote"))
            loc = (item.get("location") or ("Remote" if is_remote else "Europe")).strip()[:120]
            job_types = item.get("job_types") or []
            emp_type = _normalize_employment_type(job_types[0] if job_types else "Full-time")
            posted_str, posted_dt = _parse_iso_date(item.get("created_at"))
            skills = _extract_skills(title, desc_clean, item.get("tags") or [])
            records.append(
                {
                    "source_key": "arbeitnow",
                    "source_name": "Arbeitnow",
                    "source_job_id": slug[:180],
                    "discovery_id": f"arbeitnow-{hashlib.sha256(slug.encode()).hexdigest()[:16]}",
                    "job_title": title,
                    "company_name": company,
                    "location": loc,
                    "employment_type": emp_type,
                    "experience_level": _infer_experience_level(title),
                    "work_mode": "Remote" if is_remote else "On-site",
                    "job_role": _infer_job_role(title, " ".join(item.get("tags") or [])),
                    "required_skills": skills,
                    "job_description": desc_clean or f"{title} at {company}.",
                    "original_application_url": url,
                    "posted_date": posted_str,
                    "posted_dt": posted_dt,
                }
            )
    except Exception as exc:
        logger.warning("Arbeitnow fetch failed: %s", exc)
    return records


async def _fetch_jobicy(client: httpx.AsyncClient) -> List[Dict[str, Any]]:
    records: List[Dict[str, Any]] = []
    try:
        resp = await client.get(
            "https://jobicy.com/api/v2/remote-jobs",
            params={"count": 20},
            timeout=15,
        )
        resp.raise_for_status()
        for item in resp.json().get("jobs", []):
            jid = str(item.get("id") or "").strip()
            title = html.unescape((item.get("jobTitle") or "").strip())
            company = html.unescape((item.get("companyName") or "Unknown").strip())
            url = (item.get("url") or "").strip()
            if not jid or not title or not url:
                continue
            desc_raw = item.get("jobDescription") or item.get("jobExcerpt") or ""
            desc_clean = _clean_html(desc_raw)
            jtypes = item.get("jobType") or []
            emp_type = _normalize_employment_type(jtypes[0] if isinstance(jtypes, list) and jtypes else str(jtypes))
            posted_str, posted_dt = _parse_iso_date(item.get("pubDate"))
            industries = item.get("jobIndustry") or []
            ind_str = " ".join(industries) if isinstance(industries, list) else str(industries)
            skills = _extract_skills(title, desc_clean, industries if isinstance(industries, list) else [])
            records.append(
                {
                    "source_key": "jobicy",
                    "source_name": "Jobicy",
                    "source_job_id": jid,
                    "discovery_id": f"jobicy-{jid}",
                    "job_title": title,
                    "company_name": company,
                    "location": (item.get("jobGeo") or "Anywhere (Remote)").strip()[:120],
                    "employment_type": emp_type,
                    "experience_level": _infer_experience_level(title, item.get("jobLevel") or ""),
                    "work_mode": "Remote",
                    "job_role": _infer_job_role(title, ind_str),
                    "required_skills": skills,
                    "job_description": desc_clean or f"{title} at {company}.",
                    "original_application_url": url,
                    "posted_date": posted_str,
                    "posted_dt": posted_dt,
                }
            )
    except Exception as exc:
        logger.warning("Jobicy fetch failed: %s", exc)
    return records


def _map_exp_for_jobs_table(exp_level: str) -> str:
    v = exp_level.lower()
    if "intern" in v or "entry" in v:
        return "junior" if "entry" in v else "fresher"
    if "senior" in v:
        return "senior"
    return "mid"


async def sync_live_jobs(db: AsyncSession) -> Dict[str, Any]:
    """
    Fetch live jobs from Remotive, Arbeitnow, and Jobicy, upsert into `jobs` + `job_sources`
    and `discovery_jobs`, and deactivate unreferenced synthetic demo listings.
    """
    async with httpx.AsyncClient(
        follow_redirects=True,
        headers={"User-Agent": "JobPilotAI/1.0"},
    ) as client:
        remotive_rows = await _fetch_remotive(client)
        arbeitnow_rows = await _fetch_arbeitnow(client)
        jobicy_rows = await _fetch_jobicy(client)

    fetched_raw = remotive_rows + arbeitnow_rows + jobicy_rows
    # Deduplicate in-memory by discovery_id so batch inserts never collide
    seen_disc_ids = set()
    fetched_all = []
    for rec in fetched_raw:
        if rec["discovery_id"] not in seen_disc_ids:
            seen_disc_ids.add(rec["discovery_id"])
            fetched_all.append(rec)

    if not fetched_all:
        return {
            "fetched": 0,
            "inserted": 0,
            "updated": 0,
            "sources": {},
            "synced_at": datetime.now(timezone.utc).isoformat(),
        }

    # Ensure JobSource entries exist
    source_map: Dict[str, JobSource] = {}
    now = datetime.now(timezone.utc)
    for key, meta in LIVE_SOURCES.items():
        res = await db.execute(select(JobSource).where(JobSource.name == meta["name"]))
        src = res.scalar_one_or_none()
        if not src:
            src = JobSource(**meta, is_active=True, last_fetched_at=now)
            db.add(src)
            await db.flush()
        else:
            src.last_fetched_at = now
        source_map[key] = src

    inserted = 0
    updated = 0
    source_counts: Dict[str, int] = {}

    for rec in fetched_all:
        src = source_map[rec["source_key"]]
        source_counts[rec["source_name"]] = source_counts.get(rec["source_name"], 0) + 1

        # 1. Upsert into main `jobs` table so Find Jobs / Applications / Saved Jobs use real data
        existing_job_res = await db.execute(
            select(Job).where(
                Job.source_id == src.id,
                Job.source_job_id == rec["source_job_id"],
            )
        )
        job_row = existing_job_res.scalar_one_or_none()
        if not job_row:
            job_row = Job(
                source_id=src.id,
                source_job_id=rec["source_job_id"],
                source_url=rec["original_application_url"],
                title=rec["job_title"],
                normalized_title=rec["job_title"].lower(),
                company=rec["company_name"],
                normalized_company=rec["company_name"].lower(),
                location=rec["location"],
                normalized_location=rec["location"].lower(),
                is_remote=rec["work_mode"] == "Remote",
                is_hybrid=rec["work_mode"] == "Hybrid",
                employment_type=rec["employment_type"].lower(),
                experience_level=_map_exp_for_jobs_table(rec["experience_level"]),
                description=rec["job_description"],
                skills_required=rec["required_skills"],
                posted_at=rec["posted_dt"],
                fetched_at=now,
                is_active=True,
                is_seed_data=False,
                process_status="completed",
            )
            db.add(job_row)
            inserted += 1
        else:
            job_row.source_url = rec["original_application_url"]
            job_row.title = rec["job_title"]
            job_row.company = rec["company_name"]
            job_row.location = rec["location"]
            job_row.description = rec["job_description"]
            job_row.skills_required = rec["required_skills"]
            job_row.fetched_at = now
            job_row.is_active = True
            updated += 1

        # 2. Upsert into `discovery_jobs` table
        disc_res = await db.execute(
            select(DiscoveryJob).where(DiscoveryJob.id == rec["discovery_id"])
        )
        disc_row = disc_res.scalar_one_or_none()
        if not disc_row:
            disc_row = DiscoveryJob(
                id=rec["discovery_id"],
                job_title=rec["job_title"],
                company_name=rec["company_name"],
                location=rec["location"],
                employment_type=rec["employment_type"],
                experience_level=rec["experience_level"],
                work_mode=rec["work_mode"],
                job_role=rec["job_role"],
                required_skills=rec["required_skills"],
                job_description=rec["job_description"],
                source_name=rec["source_name"],
                original_application_url=rec["original_application_url"],
                posted_date=rec["posted_date"],
            )
            db.add(disc_row)
        else:
            disc_row.job_title = rec["job_title"]
            disc_row.company_name = rec["company_name"]
            disc_row.location = rec["location"]
            disc_row.employment_type = rec["employment_type"]
            disc_row.experience_level = rec["experience_level"]
            disc_row.work_mode = rec["work_mode"]
            disc_row.job_role = rec["job_role"]
            disc_row.required_skills = rec["required_skills"]
            disc_row.job_description = rec["job_description"]
            disc_row.source_name = rec["source_name"]
            disc_row.original_application_url = rec["original_application_url"]
            disc_row.posted_date = rec["posted_date"]

    # Clean up old static demo-* listings from discovery_jobs once real live jobs are synced
    demo_rows_res = await db.execute(
        select(DiscoveryJob).where(DiscoveryJob.id.like("demo-%"))
    )
    for drow in demo_rows_res.scalars().all():
        await db.delete(drow)

    # Deactivate unreferenced seed jobs in `jobs` so Find Jobs shows real live jobs
    app_job_ids_res = await db.execute(select(Application.job_id))
    saved_job_ids_res = await db.execute(select(SavedJob.job_id))
    protected_ids = {r[0] for r in app_job_ids_res} | {r[0] for r in saved_job_ids_res}

    seed_jobs_res = await db.execute(select(Job).where(Job.is_seed_data == True))
    for sjob in seed_jobs_res.scalars().all():
        if sjob.id not in protected_ids:
            sjob.is_active = False

    await db.commit()
    return {
        "fetched": len(fetched_all),
        "inserted": inserted,
        "updated": updated,
        "sources": source_counts,
        "synced_at": now.isoformat(),
    }
