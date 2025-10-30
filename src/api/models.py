from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field


class AnalyzeBlogsRequest(BaseModel):
    blogs: List[str] = Field(..., description="List of blog texts to analyze")


class SentimentScores(BaseModel):
    positive: float
    neutral: float
    negative: float


class AnalyzeBlogResult(BaseModel):
    sentiment: SentimentScores
    key_topics: List[str]
    keyword_suggestions: List[str]
    readability_score: float
    relevance_score: float
    profile_match_score: float
    final_score: float


class AnalyzeBlogsResponse(BaseModel):
    status: str = "success"
    data: Dict[str, List[AnalyzeBlogResult]]
    token_usage: Dict[str, int]


class UserProfile(BaseModel):
    preferred_topics: List[str] = []
    reading_level: Optional[str] = None


class RecommendKeywordsRequest(BaseModel):
    draft_text: str
    cursor_context: Optional[str] = None
    user_profile: Optional[UserProfile] = None


class RecommendKeywordsResponse(BaseModel):
    status: str = "success"
    data: Dict[str, Any]
    token_usage: Dict[str, int]
