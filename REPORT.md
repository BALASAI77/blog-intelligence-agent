# Blog Intelligence Agent – Technical Report

A multi-agent backend (FastAPI + LangGraph) that analyzes blog content and recommends keywords in real time while a writer drafts.

## 1. Architecture Overview
- FastAPI app in `src/main.py`, routes in `src/api/routes.py`, security in `src/api/security.py`.
- Agents in `src/agents/`, orchestrated by LangGraph (`orchestrator.py`).
- LLM abstraction in `src/services/llm_client.py` with retries and token metrics (supports Gemini and OpenAI; default Gemini).
- Scoring utilities in `src/services/scoring.py`; helpers in `src/services/utils.py`.
- Configuration in `src/config.py` via environment variables (dotenv supported).

## 2. API Endpoints
- `POST /api/analyze-blogs`: analyzes sentiment, detects key topics, suggests keywords per blog, and returns readability, relevance, profile match and a final score.
- `POST /api/recommend-keywords`: suggests keywords for a draft; returns recommendations with readability and relevance metrics and token usage.
- `POST /api/orchestrate`: runs the agentic workflow, combining prior analyses with live keyword suggestions.
- All responses follow the structure `{status, data, token_usage}`.

## 3. Security
- Dual-mode auth: `x-api-key` header or Bearer JWT.
- Both are optional in non-production environments (developer friendly); enforce them in production.
- Configure with `API_KEY`, `JWT_SECRET`, `JWT_ALG`.

## 4. Agentic Workflow (LangGraph)
Flow: User Input → Analysis → Suggestion → Feedback → END

- **Analysis:** optionally analyzes prior blogs to refine context.
- **Suggestion:** generates keyword recommendations.
- **Feedback:** highlights weak sections (readability heuristic) and attaches a note.
- LLM calls use exponential backoff retry (1s, 2s, 4s).

## 5. LLM Integration
- **Provider:** Gemini by default (`gemini-1.5-flash`), configurable via `LLM_PROVIDER` and `LLM_MODEL`. OpenAI is supported as an alternative.
- **Why Gemini:**
  - Strong JSON compliance with `response_mime_type: application/json`, which reduces parsing errors.
  - Competitive cost and latency, suitable for real-time assistance.
  - Rich usage metadata (`prompt_token_count`, `candidates_token_count`, `total_token_count`) for accurate reporting.
- **Prompt design:**
  - The system instruction defines the role and a strict JSON requirement.
  - The user message contains only the raw text/context plus the directive "Return JSON only" to minimize tokens.
- **Token usage:** provider-reported usage is preferred; a `tiktoken` estimate is the fallback when unavailable.

## 6. Scoring System
- **Readability:** `textstat.flesch_reading_ease` (0–100).
- **Keyword relevance:** cosine similarity (TF-IDF) between existing topics and suggested keywords (0–1).
- **Profile match:** Jaccard overlap between user topics and detected/suggested topics (0–1).
- **Final score:** `0.5 * Relevance + 0.3 * Readability + 0.2 * ProfileMatch`, with relevance and profile match scaled to 0–100, clamped to [0, 100].

## 7. Token Efficiency
- Compact system prompts with no extraneous formatting.
- Explicit JSON output mode for Gemini.
- Context limited to a maximum of 3 prior blogs in the orchestrator.
- Every response reports `prompt_tokens`, `completion_tokens` and `total_tokens`.

## 8. Error Handling and Retries
- `exponential_backoff_retry` decorator: 3 attempts (1s, 2s, 4s), then the final error is surfaced.
- Graceful fallback JSON parsing using bracket slicing.
- Fallback keyword generation (multi-word phrases) when LLM output is sparse.

## 9. What Broke the First Time (and the Fix)
> TODO: replace with your real experience before submitting. Suggested structure:
> - **Symptom:** what you observed (e.g. malformed JSON, timeouts, empty keyword lists).
> - **Root cause:** what was actually going wrong.
> - **Fix:** what you changed (e.g. JSON mode, retries, bracket-slicing parser, fallbacks).
> - **Lesson:** what you would do differently next time.

## 10. Local Development
- Install: `pip install -r requirements.txt`
- Run: `uvicorn src.main:app --reload`
- Create a `.env` for Gemini (default):
  - `GEMINI_API_KEY=...`
  - `LLM_PROVIDER=gemini`
  - `LLM_MODEL=gemini-1.5-flash`
  - `API_KEY=changeme`, `JWT_SECRET=...`, `ENV=development`
- For OpenAI instead, set `LLM_PROVIDER=openai`, `OPENAI_API_KEY=...`, and an OpenAI model.

## 11. Known Limitations
- No automated test suite yet.
- Stateless: no persistent storage of analyses.
- Output quality depends on the chosen LLM and prompt design.

## 12. Future Work: Agentic Comment Moderation
- **Problem:** manual moderation of comments is slow and inconsistent.
- **Agent design:**
  - Inputs: comment text, author metadata, thread context.
  - Decisions: toxicity, spam likelihood, policy violation.
  - Outputs: label (toxic/spam/ok), confidence, and a suggested action (hide, warn, auto-reply).
- **Workflow:**

```text
Ingest → LLM Classification → Policy Check → Suggest Action → Human Review → (Approve | Override)
```

- **Impact:** faster moderation and more consistent policy adherence. Risks are false positives and false negatives.
- **Mitigations:** confidence thresholds, human-in-the-loop override, and audit logs.
