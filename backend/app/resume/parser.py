"""
JobPilot AI — Resume Parser
Extracts text and structured data from PDF and DOCX files.
"""
from __future__ import annotations

import asyncio
import logging
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


# ─────────────────────────────────────────────────────────────────────────────
# TEXT EXTRACTION
# ─────────────────────────────────────────────────────────────────────────────
def extract_text_from_pdf(path: str) -> str:
    try:
        import pypdf

        reader = pypdf.PdfReader(path)
        text = "\n".join(page.extract_text() or "" for page in reader.pages)
        return text.strip()
    except ImportError:
        pass
    try:
        from PyPDF2 import PdfReader

        reader = PdfReader(path)
        text = "\n".join(page.extract_text() or "" for page in reader.pages)
        return text.strip()
    except Exception as e:
        logger.error("PDF extraction failed: %s", e)
        return ""


def extract_text_from_docx(path: str) -> str:
    try:
        from docx import Document

        doc = Document(path)
        return "\n".join(p.text for p in doc.paragraphs).strip()
    except Exception as e:
        logger.error("DOCX extraction failed: %s", e)
        return ""


def extract_text(path: str, mime_type: str) -> str:
    ext = Path(path).suffix.lower()
    if ext == ".pdf" or "pdf" in mime_type:
        return extract_text_from_pdf(path)
    elif ext == ".docx" or "wordprocessingml" in mime_type:
        return extract_text_from_docx(path)
    return ""


# ─────────────────────────────────────────────────────────────────────────────
# SECTION DETECTION
# ─────────────────────────────────────────────────────────────────────────────
SECTION_PATTERNS = {
    "experience": r"(work\s+experience|professional\s+experience|employment|experience)",
    "education": r"(education|academic|qualification|degree|university|college)",
    "skills": r"(skills?|technical\s+skills?|core\s+competencies|technologies)",
    "projects": r"(projects?|portfolio|personal\s+projects?)",
    "certifications": r"(certifications?|certificates?|accreditations?|courses?)",
    "summary": r"(summary|objective|profile|about\s+me|career\s+objective)",
    "contact": r"(contact|personal\s+details?|personal\s+information)",
    "achievements": r"(achievements?|awards?|honors?|accomplishments?)",
}


def detect_sections(text: str) -> Dict[str, str]:
    lines = text.split("\n")
    sections: Dict[str, List[str]] = {"header": []}
    current_section = "header"

    for line in lines:
        stripped = line.strip()
        if not stripped:
            sections.setdefault(current_section, []).append("")
            continue

        # Check if this line is a section header
        matched_section = None
        for section_name, pattern in SECTION_PATTERNS.items():
            if re.match(pattern, stripped.lower()) and len(stripped) < 60:
                matched_section = section_name
                break

        if matched_section:
            current_section = matched_section
            sections.setdefault(current_section, [])
        else:
            sections.setdefault(current_section, []).append(stripped)

    return {k: "\n".join(v).strip() for k, v in sections.items() if v}


# ─────────────────────────────────────────────────────────────────────────────
# CONTACT & HEADER EXTRACTION
# ─────────────────────────────────────────────────────────────────────────────
def extract_email(text: str) -> Optional[str]:
    match = re.search(r"[\w\.-]+@[\w\.-]+\.\w+", text)
    return match.group(0) if match else None


def extract_phone(text: str) -> Optional[str]:
    match = re.search(r"[\+]?[\d\s\-\(\)]{10,}", text)
    return match.group(0).strip() if match else None


def extract_linkedin(text: str) -> Optional[str]:
    match = re.search(r"linkedin\.com/in/[\w\-]+", text, re.IGNORECASE)
    return f"https://{match.group(0)}" if match else None


def extract_github(text: str) -> Optional[str]:
    match = re.search(r"github\.com/[\w\-]+", text, re.IGNORECASE)
    return f"https://{match.group(0)}" if match else None


# ─────────────────────────────────────────────────────────────────────────────
# EDUCATION EXTRACTION
# ─────────────────────────────────────────────────────────────────────────────
DEGREE_PATTERNS = [
    r"(B\.?Tech|B\.?E\.?|Bachelor\s+of\s+\w+|B\.?Sc\.?|B\.?Com\.?|BCA|BBA)",
    r"(M\.?Tech|M\.?E\.?|Master\s+of\s+\w+|M\.?Sc\.?|MBA|MCA)",
    r"(Ph\.?D\.?|Doctor\s+of\s+\w+)",
    r"(12th|10th|HSC|SSC|Intermediate|Senior\s+Secondary)",
]

YEAR_PATTERN = re.compile(r"\b(19|20)\d{2}\b")


def extract_education(text: str) -> List[Dict[str, Any]]:
    education = []
    lines = [l.strip() for l in text.split("\n") if l.strip()]

    i = 0
    while i < len(lines):
        line = lines[i]
        entry: Dict[str, Any] = {}

        # Check for degree
        for pattern in DEGREE_PATTERNS:
            match = re.search(pattern, line, re.IGNORECASE)
            if match:
                entry["degree"] = match.group(0)
                entry["raw"] = line
                # Look for year in current or nearby lines
                for nearby in lines[max(0, i - 1) : i + 3]:
                    year_match = YEAR_PATTERN.search(nearby)
                    if year_match:
                        entry["year"] = int(year_match.group(0))
                        break
                # Look for institution
                for nearby in lines[max(0, i - 1) : i + 3]:
                    if any(
                        kw in nearby.lower()
                        for kw in ["university", "college", "institute", "school", "iit", "nit"]
                    ):
                        entry["institution"] = nearby
                        break
                if entry:
                    education.append(entry)
                break
        i += 1

    return education


# ─────────────────────────────────────────────────────────────────────────────
# EXPERIENCE EXTRACTION
# ─────────────────────────────────────────────────────────────────────────────
def extract_experience(text: str) -> List[Dict[str, Any]]:
    experiences = []
    lines = [l.strip() for l in text.split("\n") if l.strip()]

    date_pattern = re.compile(
        r"(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s*\d{4}"
        r"|\b\d{4}\s*[-–]\s*(\d{4}|Present|Current)",
        re.IGNORECASE,
    )

    current_entry: Dict[str, Any] = {}
    current_bullets: List[str] = []

    for line in lines:
        date_match = date_pattern.search(line)
        if date_match and len(line) < 100:
            if current_entry:
                current_entry["bullets"] = current_bullets
                experiences.append(current_entry)
            current_entry = {"date_range": line, "bullets": []}
            current_bullets = []
        elif current_entry and line.startswith(("•", "-", "*", "→")):
            current_bullets.append(line.lstrip("•-*→ "))
        elif current_entry and not current_entry.get("title"):
            current_entry["title"] = line
        elif current_entry and not current_entry.get("company"):
            current_entry["company"] = line

    if current_entry:
        current_entry["bullets"] = current_bullets
        experiences.append(current_entry)

    return experiences


# ─────────────────────────────────────────────────────────────────────────────
# PROJECT EXTRACTION
# ─────────────────────────────────────────────────────────────────────────────
def extract_projects(text: str) -> List[Dict[str, Any]]:
    projects = []
    lines = [l.strip() for l in text.split("\n") if l.strip()]
    url_pattern = re.compile(r"https?://\S+|github\.com/\S+", re.IGNORECASE)

    current_project: Dict[str, Any] = {}
    current_desc: List[str] = []

    for line in lines:
        if len(line) < 80 and not line.startswith(("•", "-", "*")) and current_desc:
            if current_project:
                current_project["description"] = " ".join(current_desc)
                projects.append(current_project)
            current_project = {"name": line}
            current_desc = []
        elif line.startswith(("•", "-", "*")):
            current_desc.append(line.lstrip("•-* "))
        else:
            url_match = url_pattern.search(line)
            if url_match and current_project:
                current_project["url"] = url_match.group(0)

    if current_project and current_desc:
        current_project["description"] = " ".join(current_desc)
        projects.append(current_project)

    return projects[:10]  # Cap at 10


# ─────────────────────────────────────────────────────────────────────────────
# KEYWORD EXTRACTION
# ─────────────────────────────────────────────────────────────────────────────
def extract_keywords(text: str, skills: List[str]) -> List[str]:
    """Extract important keywords from resume text."""
    from app.ai.skill_extractor import extract_skills_from_text

    # Start with extracted skills
    keywords = list(set(skills))

    # Add common tech keywords found in text
    tech_keywords = [
        "API", "REST", "GraphQL", "microservices", "cloud", "DevOps", "CI/CD",
        "agile", "scrum", "machine learning", "deep learning", "NLP",
        "data analysis", "full stack", "backend", "frontend", "mobile",
    ]
    lower_text = text.lower()
    for kw in tech_keywords:
        if kw.lower() in lower_text and kw not in keywords:
            keywords.append(kw)

    return keywords[:50]


# ─────────────────────────────────────────────────────────────────────────────
# COMPLETENESS SCORE
# ─────────────────────────────────────────────────────────────────────────────
def compute_resume_completeness(
    sections: Dict[str, str],
    skills: List[str],
    education: List,
    experience: List,
    projects: List,
) -> tuple[int, List[str]]:
    score = 0
    suggestions = []

    checks = {
        "contact_info": (bool(sections.get("contact") or sections.get("header")), 15, "Add contact information"),
        "summary": (bool(sections.get("summary")), 10, "Add a professional summary/objective"),
        "skills": (len(skills) >= 5, 20, "List at least 5 technical skills"),
        "education": (len(education) >= 1, 15, "Add your education history"),
        "experience": (len(experience) >= 1, 25, "Add work/internship experience"),
        "projects": (len(projects) >= 1, 15, "Add projects to demonstrate practical skills"),
    }

    for check_name, (passed, points, suggestion) in checks.items():
        if passed:
            score += points
        else:
            suggestions.append(suggestion)

    return min(score, 100), suggestions


# ─────────────────────────────────────────────────────────────────────────────
# MAIN PARSE FUNCTION
# ─────────────────────────────────────────────────────────────────────────────
def parse_resume(file_path: str, mime_type: str) -> Dict[str, Any]:
    """
    Full synchronous resume parse. Returns structured dict.
    """
    from app.ai.skill_extractor import extract_skills_from_text

    raw_text = extract_text(file_path, mime_type)
    if not raw_text:
        return {"error": "Could not extract text from resume."}

    sections = detect_sections(raw_text)
    skills_text = sections.get("skills", "") + "\n" + raw_text
    skills = extract_skills_from_text(skills_text)
    education = extract_education(sections.get("education", raw_text))
    experience = extract_experience(sections.get("experience", ""))
    projects = extract_projects(sections.get("projects", ""))
    keywords = extract_keywords(raw_text, skills)
    completeness, suggestions = compute_resume_completeness(
        sections, skills, education, experience, projects
    )

    return {
        "raw_text": raw_text,
        "sections": sections,
        "skills": skills,
        "education": education,
        "experience": experience,
        "projects": projects,
        "keywords": keywords,
        "contact": {
            "email": extract_email(raw_text),
            "phone": extract_phone(raw_text),
            "linkedin": extract_linkedin(raw_text),
            "github": extract_github(raw_text),
        },
        "completeness_score": completeness,
        "improvement_suggestions": suggestions,
    }


# ─────────────────────────────────────────────────────────────────────────────
# BACKGROUND TASK ENTRYPOINT
# ─────────────────────────────────────────────────────────────────────────────
async def parse_resume_background(resume_id: str) -> None:
    """Called by FastAPI BackgroundTasks after upload."""
    from datetime import datetime, timezone
    from sqlalchemy import select
    from app.core.database import AsyncSessionLocal
    from app.models import Resume
    from app.ai.embeddings import generate_text_embedding

    logger.info("Starting resume parse for: %s", resume_id)
    async with AsyncSessionLocal() as db:
        try:
            result = await db.execute(select(Resume).where(Resume.id == resume_id))
            resume = result.scalar_one_or_none()
            if not resume:
                logger.error("Resume %s not found for parsing", resume_id)
                return

            resume.parse_status = "processing"
            await db.commit()

            # Run CPU-bound parsing in executor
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

                # Generate embedding async
                raw_text = parsed.get("raw_text", "")
                if raw_text:
                    embedding = await generate_text_embedding(raw_text[:2000])
                    resume.embedding = embedding

            await db.commit()
            logger.info("Resume parse completed: %s status=%s", resume_id, resume.parse_status)

        except Exception as e:
            logger.exception("Resume parse failed for %s: %s", resume_id, e)
            try:
                result = await db.execute(select(Resume).where(Resume.id == resume_id))
                resume = result.scalar_one_or_none()
                if resume:
                    resume.parse_status = "failed"
                    resume.parse_error = str(e)
                    await db.commit()
            except Exception:
                pass
