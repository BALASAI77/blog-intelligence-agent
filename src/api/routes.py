from typing import Any, Dict, List

from fastapi import APIRouter, Depends

from src.api.models import (
    AnalyzeBlogsRequest,
    AnalyzeBlogsResponse,
    AnalyzeBlogResult,
    RecommendKeywordsRequest,
    RecommendKeywordsResponse,
)
from src.api.security import auth_guard
from src.agents.blog_analyzer import analyze_single_blog
from src.agents.keyword_agent import recommend_keywords
from src.agents.orchestrator import orchestrator

router = APIRouter(prefix="/api", tags=["api"])


@router.post("/analyze-blogs", response_model=AnalyzeBlogsResponse)
async def analyze_blogs(req: AnalyzeBlogsRequest, _: None = Depends(auth_guard)) -> Any:
    results: List[AnalyzeBlogResult] = []
    total_usage = {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}
    for blog in req.blogs:
        res, usage = await analyze_single_blog(blog, user_topics=[])
        for k in total_usage:
            total_usage[k] += usage.get(k, 0)
        results.append(AnalyzeBlogResult(**res))

    return AnalyzeBlogsResponse(
        status="success",
        data={"results": results},
        token_usage=total_usage,
    )


@router.post("/recommend-keywords", response_model=RecommendKeywordsResponse)
async def recommend(req: RecommendKeywordsRequest, _: None = Depends(auth_guard)) -> Any:
    user_topics = (req.user_profile.preferred_topics if req.user_profile else []) or []
    rec, usage = await recommend_keywords(req.draft_text, req.cursor_context or "", user_topics)
    return RecommendKeywordsResponse(
        status="success",
        data={
            "recommendations": rec.get("recommendations", []),
            "readability_score": rec.get("readability_score", 0.0),
            "relevance_score": rec.get("relevance_score", 0.0),
            "profile_match_score": rec.get("profile_match_score", 0.0),
        },
        token_usage=usage,
    )


@router.post("/orchestrate", response_model=RecommendKeywordsResponse)
async def orchestrate(req: RecommendKeywordsRequest, _: None = Depends(auth_guard)) -> Any:
    user_topics = (req.user_profile.preferred_topics if req.user_profile else []) or []
    result = await orchestrator.run(
        draft_text=req.draft_text,
        cursor_context=req.cursor_context or "",
        user_topics=user_topics,
        prior_blogs=[],
    )
    rec = result.get("recommendation", {})
    usage = result.get("token_usage", {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0})
    return RecommendKeywordsResponse(
        status="success",
        data={
            "recommendations": rec.get("recommendations", []),
            "readability_score": rec.get("readability_score", 0.0),
            "relevance_score": rec.get("relevance_score", 0.0),
            "profile_match_score": rec.get("profile_match_score", 0.0),
        },
        token_usage=usage,
    )
