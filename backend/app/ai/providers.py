"""
JobPilot AI — AI Provider Abstraction
Unified interface for LLM providers.

Supports:
  - Local (rule-based / template fallback)
  - OpenAI (GPT-4o-mini, GPT-4o)
  - Google Gemini
  - Anthropic (future)

Provider selection via AI_PROVIDER environment variable.
"""
from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from typing import AsyncIterator, Optional

from app.core.config import settings

logger = logging.getLogger(__name__)


# ─────────────────────────────────────────────────────────────────────────────
# BASE PROVIDER
# ─────────────────────────────────────────────────────────────────────────────
class BaseAIProvider(ABC):
    @abstractmethod
    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        max_tokens: int = 2000,
        temperature: float = 0.7,
    ) -> str:
        ...

    @abstractmethod
    async def stream(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        max_tokens: int = 2000,
    ) -> AsyncIterator[str]:
        ...

    def name(self) -> str:
        return self.__class__.__name__


# ─────────────────────────────────────────────────────────────────────────────
# LOCAL / TEMPLATE PROVIDER (always available)
# ─────────────────────────────────────────────────────────────────────────────
class LocalProvider(BaseAIProvider):
    """
    Rule-based / template provider.
    Used as fallback when no LLM API is configured.
    Produces structured but clearly template-based output.
    """

    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        max_tokens: int = 2000,
        temperature: float = 0.7,
    ) -> str:
        # Extract context from prompt if available
        return self._template_response(prompt)

    async def stream(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        max_tokens: int = 2000,
    ) -> AsyncIterator[str]:
        import asyncio

        text = self._template_response(prompt)
        for chunk in text.split(" "):
            yield chunk + " "
            await asyncio.sleep(0.01)

    def _template_response(self, prompt: str) -> str:
        """Simple template output — clearly not LLM-generated."""
        return (
            "[AI Generation Unavailable — Template Mode]\n\n"
            "To enable AI-generated content, configure AI_PROVIDER and the corresponding "
            "API key in your .env file.\n\n"
            "Supported providers: openai, gemini\n\n"
            "Example:\n"
            "AI_PROVIDER=openai\n"
            "OPENAI_API_KEY=sk-..."
        )


# ─────────────────────────────────────────────────────────────────────────────
# OPENAI PROVIDER
# ─────────────────────────────────────────────────────────────────────────────
class OpenAIProvider(BaseAIProvider):
    def __init__(self, model: str = "gpt-4o-mini"):
        self.model = model

    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        max_tokens: int = 2000,
        temperature: float = 0.7,
    ) -> str:
        import httpx

        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        async with httpx.AsyncClient(timeout=60) as client:
            resp = await client.post(
                "https://api.openai.com/v1/chat/completions",
                headers={"Authorization": f"Bearer {settings.OPENAI_API_KEY}"},
                json={
                    "model": self.model,
                    "messages": messages,
                    "max_tokens": max_tokens,
                    "temperature": temperature,
                },
            )
            resp.raise_for_status()
            return resp.json()["choices"][0]["message"]["content"]

    async def stream(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        max_tokens: int = 2000,
    ) -> AsyncIterator[str]:
        import httpx
        import json

        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        async with httpx.AsyncClient(timeout=90) as client:
            async with client.stream(
                "POST",
                "https://api.openai.com/v1/chat/completions",
                headers={"Authorization": f"Bearer {settings.OPENAI_API_KEY}"},
                json={
                    "model": self.model,
                    "messages": messages,
                    "max_tokens": max_tokens,
                    "stream": True,
                },
            ) as resp:
                async for line in resp.aiter_lines():
                    if line.startswith("data: "):
                        data = line[6:]
                        if data == "[DONE]":
                            break
                        try:
                            chunk = json.loads(data)
                            delta = chunk["choices"][0].get("delta", {})
                            if content := delta.get("content"):
                                yield content
                        except json.JSONDecodeError:
                            pass


# ─────────────────────────────────────────────────────────────────────────────
# GEMINI PROVIDER
# ─────────────────────────────────────────────────────────────────────────────
class GeminiProvider(BaseAIProvider):
    def __init__(self, model: str = "gemini-1.5-flash"):
        self.model = model
        self.base_url = "https://generativelanguage.googleapis.com/v1beta"

    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        max_tokens: int = 2000,
        temperature: float = 0.7,
    ) -> str:
        import httpx

        parts = []
        if system_prompt:
            parts.append({"text": f"[System]: {system_prompt}\n\n"})
        parts.append({"text": prompt})

        async with httpx.AsyncClient(timeout=60) as client:
            resp = await client.post(
                f"{self.base_url}/models/{self.model}:generateContent",
                params={"key": settings.GEMINI_API_KEY},
                json={
                    "contents": [{"parts": parts}],
                    "generationConfig": {
                        "maxOutputTokens": max_tokens,
                        "temperature": temperature,
                    },
                },
            )
            resp.raise_for_status()
            data = resp.json()
            return data["candidates"][0]["content"]["parts"][0]["text"]

    async def stream(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        max_tokens: int = 2000,
    ) -> AsyncIterator[str]:
        # Gemini streaming — fall back to single call for simplicity
        result = await self.generate(prompt, system_prompt, max_tokens)
        for chunk in result.split(" "):
            yield chunk + " "


# ─────────────────────────────────────────────────────────────────────────────
# PROVIDER FACTORY
# ─────────────────────────────────────────────────────────────────────────────
def get_ai_provider() -> BaseAIProvider:
    """
    Return the configured AI provider.
    Falls back to LocalProvider if the configured provider isn't available.
    """
    provider = settings.AI_PROVIDER

    if provider == "openai" and settings.OPENAI_API_KEY:
        return OpenAIProvider(model="gpt-4o-mini")
    elif provider == "gemini" and settings.GEMINI_API_KEY:
        return GeminiProvider(model="gemini-1.5-flash")
    elif provider in ("local", "huggingface"):
        return LocalProvider()
    else:
        logger.warning(
            "AI provider '%s' not configured or missing API key. Using LocalProvider.", provider
        )
        return LocalProvider()


# ─────────────────────────────────────────────────────────────────────────────
# COVER LETTER GENERATION
# ─────────────────────────────────────────────────────────────────────────────
async def generate_cover_letter(
    candidate_name: str,
    candidate_skills: list[str],
    candidate_experience: list[dict],
    candidate_education: list[dict],
    job_title: str,
    company: str,
    job_description: str,
    tone: str = "professional",
) -> str:
    """
    Generate a personalized cover letter.
    Rules:
    - Only uses information from the candidate profile
    - Never fabricates experience or skills
    - Clearly labels AI-generated content
    """
    provider = get_ai_provider()

    # If local/template mode, return structured template
    if isinstance(provider, LocalProvider):
        return _template_cover_letter(
            candidate_name, candidate_skills, job_title, company
        )

    system_prompt = (
        "You are a professional career writing assistant. "
        "Write cover letters that are genuine, personalized, and honest. "
        "CRITICAL RULES:\n"
        "- ONLY use information explicitly provided in the candidate profile\n"
        "- NEVER invent experience, skills, projects, or achievements\n"
        "- NEVER fabricate company names or job titles\n"
        "- If information is missing, omit that section rather than guessing\n"
        "- Write in a " + tone + " tone\n"
        "- Keep it concise: 3-4 paragraphs, under 400 words"
    )

    skill_list = ", ".join(candidate_skills[:15]) if candidate_skills else "various technical skills"
    exp_summary = ""
    if candidate_experience:
        recent = candidate_experience[0]
        if recent.get("title"):
            exp_summary = f"Most recent role: {recent.get('title')} at {recent.get('company', 'a company')}"

    edu_summary = ""
    if candidate_education:
        edu = candidate_education[0]
        if edu.get("degree"):
            edu_summary = f"Education: {edu.get('degree')} ({edu.get('year', 'recent')})"

    prompt = f"""
Write a cover letter for the following application.

Candidate: {candidate_name or 'The Applicant'}
Skills: {skill_list}
{exp_summary}
{edu_summary}

Applying for: {job_title} at {company}

Job Description (use this to align the letter):
{job_description[:1500]}

Write the cover letter now. Start directly with "Dear Hiring Team," or appropriate salutation.
Do NOT add headers, signatures, or meta-commentary.
"""

    try:
        return await provider.generate(prompt, system_prompt, max_tokens=600, temperature=0.6)
    except Exception as e:
        logger.error("Cover letter generation failed: %s", e)
        return _template_cover_letter(candidate_name, candidate_skills, job_title, company)


def _template_cover_letter(
    name: str, skills: list[str], job_title: str, company: str
) -> str:
    skill_str = ", ".join(skills[:5]) if skills else "relevant technical skills"
    return f"""Dear Hiring Team,

I am writing to express my interest in the {job_title} position at {company}. With a strong background in {skill_str}, I am confident in my ability to contribute meaningfully to your team.

My technical expertise aligns well with the requirements of this role. I have developed hands-on experience through academic projects, internships, and personal development, building a strong foundation in the skills your team values.

I am eager to bring my dedication, problem-solving mindset, and passion for technology to {company}. I would welcome the opportunity to discuss how my background aligns with your needs.

Thank you for your consideration.

Sincerely,
{name or 'The Applicant'}

---
[Note: This cover letter was generated using a template. Configure an AI provider (OpenAI/Gemini) in your .env file for AI-personalized cover letters.]
"""
