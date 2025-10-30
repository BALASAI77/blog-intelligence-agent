import json
from typing import Any, Dict, List, Tuple

from src.services.llm_client import llm_client
from src.services.scoring import (
    compute_keyword_relevance,
    compute_profile_match,
    compute_readability,
)
from src.services.utils import extract_json, simple_keyword_fallback, bigram_keyword_fallback, domain_bias_expansion

SYSTEM_PROMPT = (
    "You assist with keyword recommendations during writing. "
    "Return STRICT JSON, no explanations. Schema: {\"recommendations\": [str,...]}"
)


async def recommend_keywords(
    draft_text: str,
    cursor_context: str,
    user_topics: List[str],
) -> Tuple[Dict[str, Any], Dict[str, int]]:
    user_prompt = (
        "Suggest 5-12 highly relevant, diverse keywords. Prefer domain phrases (e.g., 'ai regulation', 'legal compliance')."
        "\nReturn ONLY minified JSON."
        f"\nUSER_TOPICS: {', '.join(user_topics)}"
        f"\nCURSOR_CONTEXT:\n{cursor_context or ''}"
        f"\nDRAFT:\n{draft_text}"
    )
    content, usage = await llm_client.chat(SYSTEM_PROMPT, user_prompt)

    try:
        data = extract_json(content)
    except Exception:
        content2, usage2 = await llm_client.chat(SYSTEM_PROMPT, "Return VALID JSON only with {\"recommendations\": [str,...]} for the given draft.\n" + draft_text)
        usage = {k: usage.get(k, 0) + usage2.get(k, 0) for k in ("prompt_tokens", "completion_tokens", "total_tokens")}
        data = extract_json(content2)

    recs = data.get("recommendations", [])

    # Local deterministic fallback if LLM returns empty or trivial tokens
    if not recs or all(len(r.split()) == 1 for r in recs):
        recs = bigram_keyword_fallback(draft_text, top_k=8)
        if len(recs) < 6:
            recs += simple_keyword_fallback(draft_text, top_k=6)
        recs = domain_bias_expansion(recs)

    readability = compute_readability(draft_text)
    relevance = compute_keyword_relevance(user_topics, recs)
    profile = compute_profile_match(user_topics, recs)

    metrics = {
        "readability_score": readability,
        "relevance_score": relevance * 100.0,
        "profile_match_score": profile * 100.0,
    }

    return {"recommendations": recs[:12], **metrics}, usage
