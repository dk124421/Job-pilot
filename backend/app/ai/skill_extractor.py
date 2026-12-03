"""
JobPilot AI — Skill Extractor
NLP-based skill extraction using a curated skill taxonomy.
Uses sentence-transformers for fuzzy matching when available.
"""
from __future__ import annotations

import re
from typing import List

# ─────────────────────────────────────────────────────────────────────────────
# SKILL TAXONOMY — curated set for tech/CSE jobs
# ─────────────────────────────────────────────────────────────────────────────
SKILL_TAXONOMY: dict[str, list[str]] = {
    # Programming Languages
    "Python": [r"\bpython\b", r"\bpython3\b", r"\bpy\b"],
    "JavaScript": [r"\bjavascript\b", r"\bjs\b", r"\bes6\b", r"\bes2015\b"],
    "TypeScript": [r"\btypescript\b", r"\bts\b"],
    "Java": [r"\bjava\b", r"\bjava8\b", r"\bjava11\b", r"\bjava17\b"],
    "C++": ["c++", r"\bcpp\b", "c plus plus"],
    "C": [r"\bc\b", "c language"],
    "C#": ["c#", r"\bcsharp\b", "c sharp"],
    "Go": [r"\bgo\b", r"\bgolang\b"],
    "Rust": [r"\brust\b", r"\brustlang\b"],
    "Ruby": [r"\bruby\b", "ruby on rails", r"\brails\b"],
    "PHP": [r"\bphp\b"],
    "Swift": [r"\bswift\b"],
    "Kotlin": [r"\bkotlin\b"],
    "Dart": [r"\bdart\b"],
    "R": [r"\br\b", "r programming", "r language"],
    "Scala": [r"\bscala\b"],
    "MATLAB": [r"\bmatlab\b"],
    "Shell/Bash": [r"\bbash\b", "shell scripting", "bash scripting"],
    # Web Frameworks
    "React": [r"\breact\b", r"\breactjs\b", "react.js"],
    "Next.js": ["next.js", r"\bnextjs\b"],
    "Vue.js": [r"\bvue\b", r"\bvuejs\b", "vue.js"],
    "Angular": [r"\bangular\b", r"\bangularjs\b"],
    "Node.js": ["node.js", r"\bnodejs\b"],
    "Express.js": ["express.js", r"\bexpressjs\b"],
    "FastAPI": [r"\bfastapi\b", "fast api"],
    "Django": [r"\bdjango\b"],
    "Flask": [r"\bflask\b"],
    "Spring Boot": ["spring boot", r"\bspringboot\b"],
    "Laravel": [r"\blaravel\b"],
    "Svelte": [r"\bsvelte\b", r"\bsveltekit\b"],
    # Databases
    "PostgreSQL": [r"\bpostgresql\b", r"\bpostgres\b"],
    "MySQL": [r"\bmysql\b"],
    "MongoDB": [r"\bmongodb\b", r"\bmongo\b"],
    "Redis": [r"\bredis\b"],
    "SQLite": [r"\bsqlite\b"],
    "Cassandra": [r"\bcassandra\b"],
    "Elasticsearch": [r"\belasticsearch\b", "elastic search"],
    "DynamoDB": [r"\bdynamodb\b"],
    "Oracle": ["oracle db"],
    "SQL": [r"\bsql\b", "t-sql", "pl/sql"],
    # Cloud & DevOps
    "AWS": [r"\baws\b", "amazon web services"],
    "Google Cloud": [r"\bgcp\b", "google cloud", "google cloud platform"],
    "Azure": [r"\bazure\b", "microsoft azure"],
    "Docker": [r"\bdocker\b", r"\bdockerfile\b", "docker compose"],
    "Kubernetes": [r"\bkubernetes\b", r"\bk8s\b"],
    "CI/CD": ["ci/cd", r"\bcicd\b", "continuous integration", "continuous deployment"],
    "Terraform": [r"\bterraform\b"],
    "Ansible": [r"\bansible\b"],
    "Jenkins": [r"\bjenkins\b"],
    "GitHub Actions": ["github actions"],
    "Linux": [r"\blinux\b", r"\bubuntu\b", r"\bdebian\b", r"\bcentos\b", r"\bredhat\b"],
    # AI/ML
    "Machine Learning": ["machine learning", r"\bml\b"],
    "Deep Learning": ["deep learning", r"\bdl\b"],
    "TensorFlow": [r"\btensorflow\b", r"\btf\b"],
    "PyTorch": [r"\bpytorch\b", r"\btorch\b"],
    "Scikit-learn": ["scikit-learn", r"\bsklearn\b"],
    "NLP": [r"\bnlp\b", "natural language processing"],
    "Computer Vision": ["computer vision"],
    "Pandas": [r"\bpandas\b"],
    "NumPy": [r"\bnumpy\b", r"\bnp\b"],
    "Matplotlib": [r"\bmatplotlib\b"],
    "Seaborn": [r"\bseaborn\b"],
    "Keras": [r"\bkeras\b"],
    "Hugging Face": [r"\bhuggingface\b", "hugging face"],
    "LLM": [r"\bllm\b", "large language model", r"\bgpt\b", r"\bgemini\b", r"\bclaude\b"],
    "RAG": [r"\brag\b", "retrieval augmented generation"],
    # Tools
    "Git": [r"\bgit\b", r"\bgithub\b", r"\bgitlab\b", r"\bbitbucket\b"],
    "Jira": [r"\bjira\b"],
    "Figma": [r"\bfigma\b"],
    "REST API": [r"\brestful\b", "rest api", "rest apis"],
    "GraphQL": [r"\bgraphql\b"],
    "gRPC": [r"\bgrpc\b"],
    "WebSocket": [r"\bwebsocket\b", r"\bwebsockets\b"],
    "System Design": ["system design"],
    # Frontend Fundamentals
    "HTML": [r"\bhtml\b", r"\bhtml5\b"],
    "CSS": [r"\bcss\b", r"\bcss3\b"],
    "Tailwind CSS": [r"\btailwind\b", "tailwind css", r"\btailwindcss\b"],
    # Analytics & BI
    "Excel": [r"\bexcel\b", "microsoft excel", "ms excel"],
    "Power BI": ["power bi", r"\bpowerbi\b"],
    "Tableau": [r"\btableau\b"],
    "Data Analysis": ["data analysis", "data analytics"],
    "Statistics": [r"\bstatistics\b", "statistical analysis"],
    # Testing & QA
    "Pytest": [r"\bpytest\b"],
    "Selenium": [r"\bselenium\b"],
    "Playwright": [r"\bplaywright\b"],
    # Mobile
    "React Native": ["react native"],
    "Flutter": [r"\bflutter\b"],
    "Android": [r"\bandroid\b", "android studio"],
    "iOS": [r"\bios\b", r"\bxcode\b"],
    # Data Engineering
    "Apache Spark": ["apache spark", r"\bpyspark\b"],
    "Apache Kafka": [r"\bkafka\b", "apache kafka"],
    "Airflow": [r"\bairflow\b", "apache airflow"],
    "dbt": [r"\bdbt\b"],
    "ETL": [r"\betl\b"],
    # Soft Skills (limited)
    "Agile": [r"\bagile\b", r"\bscrum\b", r"\bkanban\b"],
    "Leadership": ["team lead", "tech lead", r"\bleadership\b"],
    "Communication": [r"\bcommunication\b"],
}

# Flatten to list of (canonical_name, pattern) for matching
_SKILL_PATTERNS: list[tuple[str, re.Pattern]] = []
for canonical, aliases in SKILL_TAXONOMY.items():
    patterns = [re.escape(a) if not a.startswith(r"\b") else a for a in aliases]
    combined = "|".join(patterns)
    _SKILL_PATTERNS.append((canonical, re.compile(combined, re.IGNORECASE)))


def extract_skills_from_text(text: str) -> List[str]:
    """
    Extract canonical skill names from free text using regex matching.
    Returns a deduplicated list of matched canonical skill names.
    """
    found: set[str] = set()
    lower_text = " " + text.lower() + " "  # pad for word boundaries

    for canonical, pattern in _SKILL_PATTERNS:
        try:
            if pattern.search(lower_text):
                found.add(canonical)
        except Exception:
            pass

    return sorted(found)


def normalize_skill_name(name: str) -> str:
    """Normalize a skill name to its canonical form."""
    name_lower = name.lower().strip()
    for canonical, aliases in SKILL_TAXONOMY.items():
        for alias in aliases:
            clean_alias = alias.replace(r"\b", "").strip()
            if name_lower == clean_alias:
                return canonical
    return name.strip()


def get_skill_categories() -> dict[str, list[str]]:
    """Return skills organized by category."""
    categories = {
        "Programming Languages": [
            "Python", "JavaScript", "TypeScript", "Java", "C++", "C", "C#",
            "Go", "Rust", "Ruby", "PHP", "Swift", "Kotlin", "Dart", "R",
            "Scala", "Shell/Bash",
        ],
        "Web Frameworks": [
            "React", "Next.js", "Vue.js", "Angular", "Node.js", "Express.js",
            "FastAPI", "Django", "Flask", "Spring Boot", "Laravel", "Svelte",
        ],
        "Databases": [
            "PostgreSQL", "MySQL", "MongoDB", "Redis", "SQLite", "SQL",
            "Cassandra", "Elasticsearch", "DynamoDB", "Oracle",
        ],
        "Cloud & DevOps": [
            "AWS", "Google Cloud", "Azure", "Docker", "Kubernetes",
            "CI/CD", "Terraform", "Ansible", "Jenkins", "Linux",
        ],
        "AI/ML": [
            "Machine Learning", "Deep Learning", "TensorFlow", "PyTorch",
            "Scikit-learn", "NLP", "Computer Vision", "Pandas", "NumPy",
            "Keras", "Hugging Face", "LLM", "RAG",
        ],
    }
    return categories
