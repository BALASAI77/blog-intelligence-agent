from typing import Any, Dict, List, Optional

from langgraph.graph import StateGraph, END

from src.agents.keyword_agent import recommend_keywords
from src.agents.blog_analyzer import analyze_single_blog


class Orchestrator:
    def __init__(self) -> None:
        self.graph = self._build_graph()

    def _build_graph(self):
        # State: dict with fields: draft_text, cursor_context, user_topics, prior_blogs
        graph = StateGraph(dict)

        async def user_input_node(state: Dict[str, Any]):
            return state

        async def analysis_node(state: Dict[str, Any]):
            # Optionally analyze prior blogs to refine context
            prior_blogs: List[str] = state.get("prior_blogs", [])
            user_topics: List[str] = state.get("user_topics", [])
            analyses: List[Dict[str, Any]] = []
            total_usage = {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}
            for b in prior_blogs[:3]:
                res, usage = await analyze_single_blog(b, user_topics)
                analyses.append(res)
                for k in total_usage:
                    total_usage[k] += usage.get(k, 0)
            state["analyses"] = analyses
            state["token_usage"] = total_usage
            return state

        async def suggestion_node(state: Dict[str, Any]):
            draft_text = state.get("draft_text", "")
            cursor_context = state.get("cursor_context", "")
            user_topics: List[str] = state.get("user_topics", [])
            rec, usage = await recommend_keywords(draft_text, cursor_context, user_topics)
            # Merge token usage
            agg = state.get("token_usage", {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0})
            for k in agg:
                agg[k] += usage.get(k, 0)
            state["token_usage"] = agg
            state["recommendation"] = rec
            return state

        async def feedback_node(state: Dict[str, Any]):
            # Adjust scores based on weak sections: naive heuristic using readability
            rec = state.get("recommendation", {})
            if rec:
                readability = rec.get("readability_score", 60.0)
                if readability < 50:
                    rec["note"] = "Consider simplifying sentences for better readability."
                state["recommendation"] = rec
            return state

        graph.add_node("user_input", user_input_node)
        graph.add_node("analysis", analysis_node)
        graph.add_node("suggest", suggestion_node)
        graph.add_node("feedback", feedback_node)

        graph.set_entry_point("user_input")
        graph.add_edge("user_input", "analysis")
        graph.add_edge("analysis", "suggest")
        graph.add_edge("suggest", "feedback")
        graph.add_edge("feedback", END)

        return graph.compile()

    async def run(self, draft_text: str, cursor_context: Optional[str], user_topics: List[str], prior_blogs: Optional[List[str]] = None):
        state: Dict[str, Any] = {
            "draft_text": draft_text,
            "cursor_context": cursor_context or "",
            "user_topics": user_topics or [],
            "prior_blogs": prior_blogs or [],
        }
        result = await self.graph.ainvoke(state)
        return {
            "recommendation": result.get("recommendation", {}),
            "analyses": result.get("analyses", []),
            "token_usage": result.get("token_usage", {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}),
        }


orchestrator = Orchestrator()
