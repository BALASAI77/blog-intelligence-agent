from typing import Dict, List, Sequence, Tuple

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import textstat


def compute_readability(text: str) -> float:
    try:
        score = textstat.flesch_reading_ease(text or "")
    except Exception:
        score = 60.0
    return float(max(0.0, min(100.0, score)))


def _tokenize(phrases: Sequence[str]) -> List[str]:
    tokens: List[str] = []
    for p in phrases or []:
        for t in str(p).lower().split():
            if len(t) >= 3:
                tokens.append(t.rstrip('s'))
    return tokens


def compute_keyword_relevance(existing_keywords: Sequence[str], suggested_keywords: Sequence[str]) -> float:
    existing = " ".join(existing_keywords or [])
    suggested = " ".join(suggested_keywords or [])
    if not existing.strip() or not suggested.strip():
        return 0.0
    # Cosine over TF-IDF
    vec = TfidfVectorizer().fit([existing, suggested])
    emb = vec.transform([existing, suggested])
    cos = float(cosine_similarity(emb[0], emb[1])[0][0])
    cos = max(0.0, min(1.0, cos))
    # Token-level Jaccard overlap as a complementary measure
    a = set(_tokenize(existing_keywords))
    b = set(_tokenize(suggested_keywords))
    jac = (len(a & b) / len(a | b)) if a and b else 0.0
    # Combine, emphasizing cosine but not ignoring exact token overlaps
    combined = 0.7 * cos + 0.3 * jac
    return float(max(0.0, min(1.0, combined)))


def compute_profile_match(user_topics: Sequence[str], detected_topics: Sequence[str]) -> float:
    # Token-level Jaccard so phrases like "legal compliance" match with "compliance"
    a = set(_tokenize(user_topics))
    b = set(_tokenize(detected_topics))
    if not a or not b:
        return 0.0
    overlap = len(a.intersection(b)) / float(len(a.union(b)))
    return float(max(0.0, min(1.0, overlap)))


def final_score(relevance: float, readability: float, profile_match: float) -> float:
    relevance_pct = relevance * 100.0
    profile_pct = profile_match * 100.0
    score = 0.5 * relevance_pct + 0.3 * readability + 0.2 * profile_pct
    return float(max(0.0, min(100.0, score)))
