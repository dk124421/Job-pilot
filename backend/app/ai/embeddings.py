"""
JobPilot AI — Embedding Service
AI provider abstraction for generating text embeddings.

Provider hierarchy:
  1. sentence-transformers (local, free, runs on CPU)
  2. OpenAI text-embedding-3-small (if key configured)
  3. Gemini embedding (if key configured)
  4. Deterministic hash fallback (always available, for dev only)
"""
from __future__ import annotations

import hashlib
import logging
from typing import List, Optional

import numpy as np

from app.core.config import settings

logger = logging.getLogger(__name__)

# Cache loaded model in process memory
_local_model = None
_model_loading = False


def _get_local_model():
    """Lazy-load sentence-transformers model."""
    global _local_model, _model_loading
    if _local_model is not None:
        return _local_model
    if _model_loading:
        return None

    try:
        _model_loading = True
        from sentence_transformers import SentenceTransformer

        logger.info("Loading embedding model: %s", settings.LOCAL_EMBEDDING_MODEL)
        _local_model = SentenceTransformer(settings.LOCAL_EMBEDDING_MODEL)
        logger.info("Embedding model loaded successfully.")
        return _local_model
    except Exception as e:
        logger.error("Failed to load embedding model: %s", e)
        return None
    finally:
        _model_loading = False


def _hash_fallback_embedding(text: str, dim: int = 384) -> List[float]:
    """
    Deterministic pseudo-embedding from text hash.
    NOT semantically meaningful — development fallback only.
    """
    h = hashlib.sha256(text.encode()).hexdigest()
    # Generate dim floats from hash bytes
    seed = int(h[:8], 16)
    rng = np.random.default_rng(seed)
    vec = rng.standard_normal(dim)
    # Normalize to unit vector
    norm = np.linalg.norm(vec)
    if norm > 0:
        vec = vec / norm
    return vec.tolist()


async def _openai_embedding(text: str) -> Optional[List[float]]:
    try:
        import httpx

        async with httpx.AsyncClient() as client:
            resp = await client.post(
                "https://api.openai.com/v1/embeddings",
                headers={"Authorization": f"Bearer {settings.OPENAI_API_KEY}"},
                json={"model": "text-embedding-3-small", "input": text[:8000]},
                timeout=30,
            )
            resp.raise_for_status()
            data = resp.json()
            return data["data"][0]["embedding"]
    except Exception as e:
        logger.error("OpenAI embedding failed: %s", e)
        return None


async def generate_text_embedding(text: str) -> List[float]:
    """
    Generate a normalized text embedding using the configured provider.
    Falls back through provider chain until one succeeds.
    """
    if not text or not text.strip():
        return _hash_fallback_embedding("empty", 384)

    # Clean text
    text = " ".join(text.split())[:2000]

    # 1. Try local sentence-transformers
    if settings.AI_PROVIDER in ("local", "huggingface"):
        model = _get_local_model()
        if model is not None:
            try:
                import asyncio

                loop = asyncio.get_event_loop()
                embedding = await loop.run_in_executor(
                    None, lambda: model.encode(text, normalize_embeddings=True).tolist()
                )
                return embedding
            except Exception as e:
                logger.error("Local embedding failed: %s", e)

    # 2. Try OpenAI
    if settings.AI_PROVIDER == "openai" and settings.OPENAI_API_KEY:
        result = await _openai_embedding(text)
        if result:
            return result

    # 3. Fallback
    logger.warning("Using hash fallback embedding — NOT semantically meaningful")
    return _hash_fallback_embedding(text, 384)


def cosine_similarity(a: List[float], b: List[float]) -> float:
    """Compute cosine similarity between two embedding vectors."""
    va = np.array(a, dtype=np.float32)
    vb = np.array(b, dtype=np.float32)
    na = np.linalg.norm(va)
    nb = np.linalg.norm(vb)
    if na == 0 or nb == 0:
        return 0.0
    return float(np.dot(va, vb) / (na * nb))


def batch_cosine_similarity(query: List[float], corpus: List[List[float]]) -> List[float]:
    """Efficient batch cosine similarity computation."""
    q = np.array(query, dtype=np.float32)
    c = np.array(corpus, dtype=np.float32)
    q_norm = np.linalg.norm(q)
    if q_norm == 0:
        return [0.0] * len(corpus)
    q = q / q_norm
    norms = np.linalg.norm(c, axis=1, keepdims=True)
    norms = np.where(norms == 0, 1, norms)
    c_norm = c / norms
    scores = c_norm @ q
    return scores.tolist()
