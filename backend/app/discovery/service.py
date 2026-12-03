"""
JobPilot AI — Multi-Source Job Discovery Demo Service
Loads the authorized/synthetic multi-source dataset, applies multi-attribute filters,
extracts skills from uploaded/pasted resumes, and generates qualitative match scores
and actionable skill-gap recommendations.
"""
from __future__ import annotations

import json
import tempfile
from collections import Counter
from functools import lru_cache
from pathlib import Path
from typing import Dict, List, Optional

from app.ai.skill_extractor import extract_skills_from_text, normalize_skill_name
from app.resume.parser import extract_text_from_docx, extract_text_from_pdf
from app.schemas.discovery import (
    DemoFilterOptions,
    DemoJobListing,
    DemoJobRecommendation,
    SkillGapRecommendation,
)

ACADEMIC_DISCLAIMER = (
    "This academic prototype uses authorized, public, manually curated, or synthetic "
    "job data. It does not scrape restricted job platforms."
)

FUTURE_SCOPE_LABEL = (
    "Future Scope: Integration with permitted job APIs, employer career feeds, "
    "and approved partners."
)

DATASET_PATH = (
    Path(__file__).resolve().parent.parent / "data" / "multi_source_jobs_demo.json"
)
CSV_DATASET_PATH = (
    Path(__file__).resolve().parent.parent / "data" / "multi_source_jobs_demo.csv"
)

# Concrete, academic-friendly skill-gap recommendations keyed by canonical skill name.
SKILL_GAP_PLAYBOOK: Dict[str, str] = {
    "Python": "Build a small CLI or REST utility in Python covering file I/O, data structures, and error handling.",
    "SQL": "Practice joins, window functions, and aggregations on a sample relational schema using PostgreSQL or SQLite.",
    "Data Analysis": "Complete an exploratory notebook cleaning a public CSV dataset and summarizing key trends with charts.",
    "Excel": "Create a KPI workbook using XLOOKUP, pivot tables, and conditional formatting on sample business metrics.",
    "Power BI": "Import a CSV dataset into Power BI Desktop and design a 3-visual interactive dashboard with slicers.",
    "Tableau": "Build a multi-sheet Tableau dashboard with calculated fields and parameter filters.",
    "Statistics": "Review hypothesis testing, confidence intervals, p-values, and A/B test sample sizing.",
    "Pandas": "Practice DataFrame filtering, groupby aggregations, and missing-value imputation on real tabular data.",
    "Machine Learning": "Train and cross-validate baseline regression and classification models with train/test split discipline.",
    "PyTorch": "Implement a custom Dataset, DataLoader, and training loop for a small neural network in PyTorch.",
    "Scikit-learn": "Build an end-to-end Scikit-learn Pipeline combining preprocessing, feature scaling, and model evaluation.",
    "NLP": "Build a text classification or TF-IDF similarity baseline and inspect precision/recall errors.",
    "Hugging Face": "Fine-tune or run inference with a lightweight Transformers encoder model on a sample text task.",
    "LLM": "Design structured prompts, evaluate output consistency, and measure latency/token tradeoffs.",
    "RAG": "Chunk documents, index embeddings locally, and build a retrieval-grounded Q&A prototype.",
    "FastAPI": "Create a FastAPI service with Pydantic validation, dependency injection, and OpenAPI docs.",
    "PostgreSQL": "Design normalized tables with indexes and run EXPLAIN ANALYZE on common query patterns.",
    "Docker": "Write a multi-stage Dockerfile and docker-compose.yml to containerize a backend + database stack.",
    "REST API": "Design resource-oriented endpoints with proper HTTP status codes, pagination, and validation.",
    "Pytest": "Add unit and API endpoint tests with fixtures, parametrization, and clear failure assertions.",
    "TypeScript": "Convert a React or Node module to strict TypeScript interfaces and typed API responses.",
    "React": "Build reusable state-driven components with clean hooks, loading states, and error boundaries.",
    "Next.js": "Create an App Router page in Next.js combining client interactivity with typed backend fetching.",
    "Tailwind CSS": "Build a responsive card and filter layout using Tailwind spacing, grid, and utility tokens.",
    "HTML": "Audit semantic landmarks (<main>, <nav>, <section>) and accessible form labels.",
    "CSS": "Practice Flexbox/Grid layouts, responsive breakpoints, and accessible focus states.",
    "Node.js": "Build an Express or Fastify API route with structured logging and input validation.",
    "Git": "Practice feature branching, clean commit messages, interactive rebasing, and pull-request reviews.",
    "AWS": "Deploy a containerized app or static site using IAM least-privilege roles and managed storage.",
    "Google Cloud": "Explore BigQuery or Cloud Run for serverless analytics and container hosting.",
    "Kubernetes": "Write Deployment, Service, and ConfigMap manifests and test pod health probes locally.",
    "Terraform": "Author declarative Terraform modules with variables and state outputs for repeatable infra.",
    "CI/CD": "Configure a GitHub Actions workflow that runs linting, tests, and build checks on every PR.",
    "Linux": "Practice process inspection, shell scripting, file permissions, and systemd/log troubleshooting.",
    "Apache Spark": "Write a PySpark transformation job reading Parquet/CSV files and optimizing partition counts.",
    "Airflow": "Author a scheduled Airflow DAG with task dependencies, retries, and idempotent backfills.",
    "ETL": "Design an extract-transform-load script with schema validation and deduplication checks.",
    "Playwright": "Write end-to-end browser tests verifying filters, form submissions, and navigation flows.",
    "Go": "Build a concurrent HTTP microservice in Go using context cancellation and structured error handling.",
    "Redis": "Implement TTL-based response caching and rate-limiting patterns using Redis.",
    "Apache Kafka": "Prototype a producer/consumer event stream and handle idempotent message processing.",
    "System Design": "Practice designing scalable APIs covering caching, queues, database indexing, and bottlenecks.",
    "JavaScript": "Strengthen async/await, array transformations, and clean fetch error handling.",
    "Figma": "Translate spacing grids, typography scales, and component states from Figma specs into code.",
    "Java": "Build an object-oriented service in Java 17+ with clean collections, streams, and exception handling.",
    "Spring Boot": "Create a Spring Boot REST controller with JPA repositories and DTO validation.",
}


@lru_cache(maxsize=1)
def load_demo_jobs() -> List[DemoJobListing]:
    """Load the curated/synthetic multi-source job dataset from disk."""
    raw = json.loads(DATASET_PATH.read_text(encoding="utf-8"))
    return [DemoJobListing(**item) for item in raw]


def get_filter_options(jobs: Optional[List[DemoJobListing]] = None) -> DemoFilterOptions:
    """Extract sorted distinct filter values across the dataset."""
    items = jobs if jobs is not None else load_demo_jobs()
    skills = sorted({s for job in items for s in job.required_skills})
    locations = sorted({job.location for job in items})
    job_roles = sorted({job.job_role for job in items})
    experience_levels = sorted({job.experience_level for job in items})
    employment_types = sorted({job.employment_type for job in items})
    work_modes = sorted({job.work_mode for job in items})
    source_names = sorted({job.source_name for job in items})
    return DemoFilterOptions(
        skills=skills,
        locations=locations,
        job_roles=job_roles,
        experience_levels=experience_levels,
        employment_types=employment_types,
        work_modes=work_modes,
        source_names=source_names,
    )


def filter_demo_jobs(
    *,
    jobs: Optional[List[DemoJobListing]] = None,
    q: Optional[str] = None,
    skills: Optional[List[str]] = None,
    location: Optional[str] = None,
    job_role: Optional[str] = None,
    experience_level: Optional[str] = None,
    employment_type: Optional[str] = None,
    work_mode: Optional[str] = None,
    source_name: Optional[str] = None,
) -> List[DemoJobListing]:
    """Filter the synthetic dataset across search text and all 6+ filter dimensions."""
    items = jobs if jobs is not None else load_demo_jobs()
    normalized_filter_skills = [
        normalize_skill_name(s).lower() for s in (skills or []) if s.strip()
    ]
    q_lower = q.strip().lower() if q and q.strip() else None

    filtered: List[DemoJobListing] = []
    for job in items:
        if location and job.location.lower() != location.strip().lower():
            continue
        if job_role and job.job_role.lower() != job_role.strip().lower():
            continue
        if experience_level and job.experience_level.lower() != experience_level.strip().lower():
            continue
        if employment_type and job.employment_type.lower() != employment_type.strip().lower():
            continue
        if work_mode and job.work_mode.lower() != work_mode.strip().lower():
            continue
        if source_name and job.source_name.lower() != source_name.strip().lower():
            continue

        job_skills_lower = {s.lower() for s in job.required_skills}
        if normalized_filter_skills and not all(
            req in job_skills_lower for req in normalized_filter_skills
        ):
            continue

        if q_lower:
            haystack = " ".join(
                [
                    job.job_title,
                    job.company_name,
                    job.location,
                    job.job_role,
                    job.job_description,
                    job.source_name,
                    " ".join(job.required_skills),
                ]
            ).lower()
            if q_lower not in haystack:
                continue

        filtered.append(job)

    return sorted(filtered, key=lambda j: j.posted_date, reverse=True)


def _qualitative_label(percentage: int) -> str:
    """Map skill compatibility percentage to a qualitative demonstration tier."""
    if percentage >= 80:
        return "Excellent Match"
    if percentage >= 60:
        return "Strong Match"
    if percentage >= 40:
        return "Good Match"
    if percentage >= 20:
        return "Moderate Match"
    return "Developing Match"


def _recommendation_for_skill(skill: str) -> SkillGapRecommendation:
    tip = SKILL_GAP_PLAYBOOK.get(
        skill,
        f"Complete a hands-on mini-project demonstrating {skill} and document it on GitHub.",
    )
    return SkillGapRecommendation(skill=skill, recommendation=tip)


def extract_resume_text_from_bytes(filename: str, content: bytes) -> str:
    """Extract plain text from uploaded .pdf, .docx, or .txt resume bytes safely."""
    ext = Path(filename or "").suffix.lower()
    if ext == ".txt":
        return content.decode("utf-8", errors="ignore").strip()

    if ext in {".pdf", ".docx"}:
        tmp_path = None
        try:
            with tempfile.NamedTemporaryFile(delete=False, suffix=ext) as tmp:
                tmp.write(content)
                tmp_path = tmp.name
            if ext == ".pdf":
                return extract_text_from_pdf(tmp_path)
            return extract_text_from_docx(tmp_path)
        finally:
            if tmp_path:
                Path(tmp_path).unlink(missing_ok=True)

    return ""


def analyze_resume_against_jobs(
    resume_text: str,
    *,
    jobs: Optional[List[DemoJobListing]] = None,
    source_label: str = "Pasted Resume Text",
    q: Optional[str] = None,
    skills: Optional[List[str]] = None,
    location: Optional[str] = None,
    job_role: Optional[str] = None,
    experience_level: Optional[str] = None,
    employment_type: Optional[str] = None,
    work_mode: Optional[str] = None,
    source_name: Optional[str] = None,
) -> dict:
    """
    Extract skills from resume text, compare against filtered demo jobs,
    and return ranked recommendations with qualitative scores and skill-gap guidance.
    """
    extracted_skills = extract_skills_from_text(resume_text)
    extracted_lower = {s.lower() for s in extracted_skills}
    resume_lower = resume_text.lower()

    candidate_jobs = filter_demo_jobs(
        jobs=jobs,
        q=q,
        skills=skills,
        location=location,
        job_role=job_role,
        experience_level=experience_level,
        employment_type=employment_type,
        work_mode=work_mode,
        source_name=source_name,
    )

    recommendations: List[DemoJobRecommendation] = []
    missing_counter: Counter[str] = Counter()

    for job in candidate_jobs:
        matched: List[str] = []
        missing: List[str] = []
        for req in job.required_skills:
            if req.lower() in extracted_lower:
                matched.append(req)
            else:
                missing.append(req)

        total_req = len(job.required_skills)
        skill_pct = round((len(matched) / total_req) * 100) if total_req > 0 else 0

        # Small contextual bonus if role words appear in resume text, capped at 100
        role_tokens = [t for t in job.job_role.lower().split() if len(t) > 2]
        role_hits = sum(1 for t in role_tokens if t in resume_lower)
        contextual_bonus = 5 if role_hits > 0 and len(matched) > 0 else 0
        final_pct = min(100, skill_pct + contextual_bonus)

        qualitative = _qualitative_label(final_pct)
        gap_recs = [_recommendation_for_skill(s) for s in missing]

        if len(matched) > 0:
            for s in missing:
                missing_counter[s] += 1

        if len(matched) == total_req and total_req > 0:
            summary = (
                f"Covers all {total_req} required skills for {job.job_title}."
            )
        elif len(matched) > 0:
            summary = (
                f"Matches {len(matched)} of {total_req} required skills "
                f"({', '.join(matched[:3])}{'...' if len(matched) > 3 else ''}); "
                f"closing {len(missing)} gap{'s' if len(missing) != 1 else ''} improves readiness."
            )
        else:
            summary = (
                f"Currently no direct overlap with the {total_req} required skills; "
                f"focus on {missing[0] if missing else 'core prerequisites'} first."
            )

        recommendations.append(
            DemoJobRecommendation(
                job=job,
                qualitative_match=qualitative,
                match_percentage=final_pct,
                matched_count=len(matched),
                total_required=total_req,
                matched_skills=matched,
                missing_skills=missing,
                skill_gap_recommendations=gap_recs,
                match_summary=summary,
            )
        )

    recommendations.sort(
        key=lambda r: (r.match_percentage, r.matched_count, r.job.posted_date),
        reverse=True,
    )

    # Fallback: if no jobs had >0 overlap, count missing across top 3 jobs
    if not missing_counter:
        for rec in recommendations[:3]:
            for s in rec.missing_skills:
                missing_counter[s] += 1

    top_gaps = [
        _recommendation_for_skill(skill)
        for skill, _ in missing_counter.most_common(5)
    ]

    preview = " ".join(resume_text.split())[:320]
    if len(resume_text.strip()) > 320:
        preview += "..."

    return {
        "disclaimer": ACADEMIC_DISCLAIMER,
        "future_scope": FUTURE_SCOPE_LABEL,
        "source_label": source_label,
        "extracted_skills": extracted_skills,
        "resume_preview": preview,
        "total_matched_jobs": len(recommendations),
        "top_priority_gaps": top_gaps,
        "recommendations": recommendations,
    }
