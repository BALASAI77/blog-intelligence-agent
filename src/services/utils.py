import asyncio
import json
import re
import time
from collections import Counter
from functools import wraps
from typing import Any, Awaitable, Callable, Dict, List, Optional, Tuple

import tiktoken


def exponential_backoff_retry(max_retries: int = 3) -> Callable:
    def decorator(func: Callable[..., Awaitable[Any]]):
        @wraps(func)
        async def wrapper(*args: Any, **kwargs: Any) -> Any:
            delay = 1.0
            attempt = 0
            last_exc: Optional[Exception] = None
            while attempt < max_retries:
                try:
                    return await func(*args, **kwargs)
                except Exception as exc:  # noqa: BLE001
                    last_exc = exc
                    attempt += 1
                    if attempt >= max_retries:
                        break
                    await asyncio.sleep(delay)
                    delay *= 2
            assert last_exc is not None
            raise last_exc
        return wrapper
    return decorator


def count_tokens(text: str, model: str = "gpt-4o-mini") -> int:
    try:
        enc = tiktoken.encoding_for_model(model)
    except Exception:
        enc = tiktoken.get_encoding("cl100k_base")
    return len(enc.encode(text or ""))


def aggregate_token_usage(prompt_tokens: int, completion_tokens: int) -> Dict[str, int]:
    total = int(prompt_tokens) + int(completion_tokens)
    return {
        "prompt_tokens": int(prompt_tokens),
        "completion_tokens": int(completion_tokens),
        "total_tokens": total,
    }


def extract_json(text: str) -> Dict[str, Any]:
    """Attempt to parse JSON from possibly noisy LLM output.
    - Strips markdown fences
    - Finds the first {...} JSON object block
    - Falls back to replacing single quotes
    """
    if not text:
        raise ValueError("empty text")
    # Remove code fences
    cleaned = re.sub(r"```[a-zA-Z]*", "", text).replace("```", "").strip()
    # Try direct parse
    try:
        return json.loads(cleaned)
    except Exception:
        pass
    # Find first JSON object
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start != -1 and end != -1 and end > start:
        candidate = cleaned[start : end + 1]
        try:
            return json.loads(candidate)
        except Exception:
            # Try lenient single-quote replacement
            try:
                candidate2 = candidate.replace("'", '"')
                return json.loads(candidate2)
            except Exception:
                pass
    # As last resort, try replacing single quotes globally
    try:
        return json.loads(cleaned.replace("'", '"'))
    except Exception as exc:
        raise ValueError(f"Failed to parse JSON from output: {exc}")


_STOPWORDS: set = {
    "the","and","for","with","that","this","from","into","about","your","have","will","would","could","should",
    "are","was","were","been","being","over","under","between","within","without","than","then","also","such",
    "a","an","in","on","at","by","to","of","as","it","its","is","be","or","we","you","they","them","their",
    "our","us","can","may","might","more","most","least","some","any","all","not","no","yes","do","does","did",
}


def _word_tokens(text: str) -> List[str]:
    tokens = re.findall(r"[A-Za-z][A-Za-z\-]{2,}", text or "")
    lowered = [t.lower() for t in tokens if t.lower() not in _STOPWORDS]
    return lowered


def simple_keyword_fallback(text: str, top_k: int = 10) -> List[str]:
    """Extract top keywords by frequency, filtering stopwords and short tokens."""
    lowered = _word_tokens(text)
    counts = Counter(lowered)
    common = [w for w, _ in counts.most_common(top_k * 2)]
    # de-duplicate while preserving order and prefer unique stems
    deduped: List[str] = []
    seen: set = set()
    for w in common:
        stem = w.rstrip('s')
        if stem in seen or w in seen:
            continue
        seen.add(stem)
        seen.add(w)
        deduped.append(w)
        if len(deduped) >= top_k:
            break
    return deduped


def bigram_keyword_fallback(text: str, top_k: int = 8) -> List[str]:
    """Form frequent bigrams to get more meaningful phrases like 'ai regulation'."""
    words = _word_tokens(text)
    bigrams = [f"{words[i]} {words[i+1]}" for i in range(len(words)-1)]
    counts = Counter(bigrams)
    phrases = [p for p, _ in counts.most_common(top_k * 2)]
    # Deduplicate by lowercased phrase
    deduped: List[str] = []
    seen: set = set()
    for p in phrases:
        pl = p.lower()
        if pl in seen:
            continue
        seen.add(pl)
        deduped.append(p)
        if len(deduped) >= top_k:
            break
    return deduped


def domain_bias_expansion(candidates: List[str]) -> List[str]:
    """Promote domain-relevant phrases for law/AI contexts if present as unigrams."""
    base = [c for c in candidates]
    lower_set = {c.lower() for c in candidates}
    pairs = [
        ("ai", "regulation"),
        ("legal", "compliance"),
        ("responsible", "ai"),
        ("data", "privacy"),
        ("case", "law"),
    ]
    for a, b in pairs:
        if a in lower_set or b in lower_set:
            phrase = f"{a} {b}"
            if phrase not in lower_set:
                base.append(phrase)
                lower_set.add(phrase)
    return base
