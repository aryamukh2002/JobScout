"""
Resume utilities:
  - Parse PDF → plain text
  - Generate sentence-transformer embedding for similarity matching
"""
import os
from functools import lru_cache
from typing import Optional
import numpy as np


def parse_resume(path: str) -> str:
    """Extract plain text from a PDF resume."""
    ext = os.path.splitext(path)[-1].lower()
    if ext == ".pdf":
        return _parse_pdf(path)
    elif ext in (".txt", ".md"):
        with open(path) as f:
            return f.read()
    else:
        raise ValueError(f"Unsupported resume format: {ext}")


def _parse_pdf(path: str) -> str:
    try:
        import pdfplumber
        with pdfplumber.open(path) as pdf:
            return "\n".join(p.extract_text() or "" for p in pdf.pages)
    except Exception as e:
        print(f"[Resume] pdfplumber failed: {e}, trying PyPDF2")
        import PyPDF2
        with open(path, "rb") as f:
            reader = PyPDF2.PdfReader(f)
            return "\n".join(page.extract_text() or "" for page in reader.pages)


@lru_cache(maxsize=1)
def get_resume_embedding(resume_text: str) -> np.ndarray:
    """Embed resume text once and cache it."""
    model = _get_model()
    return model.encode(resume_text, convert_to_numpy=True)


def embed_text(text: str) -> np.ndarray:
    model = _get_model()
    return model.encode(text[:2000], convert_to_numpy=True)   # cap to avoid OOM


def cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    norm_a = np.linalg.norm(a)
    norm_b = np.linalg.norm(b)
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return float(np.dot(a, b) / (norm_a * norm_b))


@lru_cache(maxsize=1)
def _get_model():
    from sentence_transformers import SentenceTransformer
    print("[Embeddings] Loading model (first run only)...")
    return SentenceTransformer("all-MiniLM-L6-v2")   # small + fast, good quality
