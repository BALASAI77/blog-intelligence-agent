import json
from typing import Any, Dict, List, Tuple

from src.services.llm_client import llm_client
from src.services.scoring import (
    compute_keyword_relevance,
    compute_profile_match,
    compute_readability,
    final_score,
)
from src.services.utils import extract_json, simple_keyword_fallback, bigram_keyword_fallback, domain_bias_expansion

SYSTEM_PROMPT = (
    "You are an AI blog assistant. Extract topics and suggest contextually relevant keywords. "
    "Return STRICT JSON, no explanations. Schema: "
    "{\"sentiment\": {\"positive\": float, \"neutral\": float, \"negative\": float}, "
    "\"key_topics\": [str,...], \"keyword_suggestions\": [str,...]}"
)


async def _llm_analyze(blog_text: str) -> Dict[str, Any]:
    user_prompt = (
        "Analyze this blog."
        "\nRequirements: 3-8 key_topics, 5-12 keyword_suggestions, probabilities sum to 1. Prefer domain phrases (e.g., 'ai regulation', 'legal compliance')."
        "\nReturn ONLY minified JSON."
        f"\nBLOG:\n{blog_text}"
    )
    content, _ = await llm_client.chat(SYSTEM_PROMPT, user_prompt)
    return extract_json(content)


async def analyze_single_blog(blog_text: str, user_topics: List[str]) -> Tuple[Dict[str, Any], Dict[str, int]]:
    content, usage = await llm_client.chat(
        SYSTEM_PROMPT,
        (
            "Analyze this blog."
            "\nRequirements: 3-8 key_topics, 5-12 keyword_suggestions, probabilities sum to 1. Prefer domain phrases (e.g., 'ai regulation', 'legal compliance')."
            "\nReturn ONLY minified JSON."
            f"\nBLOG:\n{blog_text}"
        ),
    )

    try:
        data = extract_json(content)
    except Exception:
        # Retry with even stricter instruction
        content2, usage2 = await llm_client.chat(
            SYSTEM_PROMPT,
            (
                "Return VALID JSON ONLY matching the schema. No prose, no markdown."
                f"\nBLOG:\n{blog_text}"
            ),
        )
        usage = {k: usage.get(k, 0) + usage2.get(k, 0) for k in ("prompt_tokens", "completion_tokens", "total_tokens")}
        try:
            data = extract_json(content2)
        except Exception:
            data = {
                "sentiment": {"positive": 0.33, "neutral": 0.34, "negative": 0.33},
                "key_topics": [],
                "keyword_suggestions": [],
            }

    sentiment = data.get("sentiment", {"positive": 0.33, "neutral": 0.34, "negative": 0.33})
    topics = data.get("key_topics", [])
    suggestions = data.get("keyword_suggestions", [])

    # Local deterministic fallback if LLM arrays are empty or trivial
    if not topics or all(len(t.split()) == 1 for t in topics):
        topics = bigram_keyword_fallback(blog_text, top_k=6) or simple_keyword_fallback(blog_text, top_k=6)
    if not suggestions or all(len(s.split()) == 1 for s in suggestions):
        suggestions = bigram_keyword_fallback(blog_text, top_k=10)
        if len(suggestions) < 6:
            suggestions += simple_keyword_fallback(blog_text, top_k=6)
        suggestions = domain_bias_expansion(suggestions)

    readability = compute_readability(blog_text)
    relevance = compute_keyword_relevance(topics, suggestions)
    profile = compute_profile_match(user_topics, topics)
    score = final_score(relevance, readability, profile)

    result = {
        "sentiment": sentiment,
        "key_topics": topics[:8],
        "keyword_suggestions": suggestions[:12],
        "readability_score": readability,
        "relevance_score": relevance * 100.0,
        "profile_match_score": profile * 100.0,
        "final_score": score,
    }
    return result, usage
