# LawVriksh Agentic Blog Support System – Backend Report

## 1. Architecture Overview
- FastAPI app in `src/main.py`, routes in `src/api/routes.py`, security in `src/api/security.py`.
- Agents in `src/agents/` orchestrated by LangGraph (`orchestrator.py`).
- LLM abstraction in `src/services/llm_client.py` with retry and token metrics (supports Gemini and OpenAI; default Gemini).
- Scoring utilities in `src/services/scoring.py`; helpers in `src/services/utils.py`.
- Config via `src/config.py` using environment variables (dotenv supported).

## 2. API Endpoints
- POST `/api/analyze-blogs`: Analyzes sentiment, detects key topics, suggests keywords per blog and returns readability, relevance, profile match, and final score.
- POST `/api/recommend-keywords`: Suggests keywords for a draft; returns recommendations with readability and relevance metrics and token usage.
- POST `/api/orchestrate`: Runs the agentic workflow combining prior analyses with live keyword suggestions.
- All responses follow `{status, data, token_usage}` structure.

## 3. Security
- Dual-mode auth: `x-api-key` header or Bearer JWT; both optional in non-production (dev friendly). Configure `API_KEY`, `JWT_SECRET`, `JWT_ALG`.

## 4. Agentic Workflow (LangGraph)
Nodes:
- User Input → Analysis → Suggestion → Feedback → END
- Analysis: Optionally analyzes prior blogs to refine context.
- Suggestion: Generates keyword recommendations.
- Feedback: Highlights weak sections (readability heuristic) and attaches note.
- Exponential backoff retry in LLM client (1s, 2s, 4s).

## 5. LLM Integration
- Provider: Gemini (default, `gemini-1.5-flash`), configurable via `LLM_PROVIDER` and `LLM_MODEL`. OpenAI supported as fallback.
- Rationale for Gemini:
  - Strong JSON compliance with `response_mime_type: application/json` reduces parsing errors.
  - Competitive cost/latency, suitable for real-time assist.
  - Rich usage metadata (`prompt_token_count`, `candidates_token_count`, `total_token_count`) for accurate reporting.
- Prompt templates:
  - System instruction defines role and strict JSON requirement.
  - User contains only the raw text/context and the directive “Return JSON only” to minimize tokens.
- Token usage:
  - Prefer provider-reported usage; fallback to `tiktoken` estimate when unavailable.

## 6. Scoring System
- Readability: `textstat.flesch_reading_ease` (0–100).
- Keyword relevance: cosine similarity (TF-IDF) between existing topics and suggested keywords (0–1).
- Profile match: Jaccard overlap between user topics and detected/suggested (0–1).
- Final score: `0.5 * Relevance + 0.3 * Readability + 0.2 * ProfileMatch` with relevance/profile scaled to 0–100; clamped to [0, 100].

## 7. Token Efficiency
- Techniques:
  - Compact system prompts; no extraneous formatting.
  - Explicit JSON output setting for Gemini.
  - Limit context (max 3 prior blogs) in orchestrator.
- Metrics: Each response reports `prompt_tokens`, `completion_tokens`, `total_tokens`.

## 8. Error Handling & Retries
- `exponential_backoff_retry` decorator with 3 attempts (1s, 2s, 4s); surfaces final error.
- Graceful fallback JSON parsing with bracket slicing.

## 9. Local Development
- Install: `pip install -r requirements.txt`
- Run: `uvicorn src.main:app --reload`
- Env vars: create `.env` with for Gemini (default):
  - `GEMINI_API_KEY=...`
  - `LLM_PROVIDER=gemini`
  - `LLM_MODEL=gemini-1.5-flash`
  - `API_KEY=changeme`, `JWT_SECRET=...`, `ENV=development`
- For OpenAI instead, set `LLM_PROVIDER=openai`, `OPENAI_API_KEY=...`, and an OpenAI model.

## 10. (Optional) Assignment 2 Proposal – Agentic Comment Moderation System
- Feature Identification: Manual moderation of comments is slow/inconsistent.
- Agent Design:
  - Inputs: comment text, author metadata, thread context.
  - Decisions: toxicity, spam likelihood, policy violation.
  - Outputs: labels (toxic/spam/ok), confidence, suggested response or action (hide, warn, auto-reply).
- Workflow:
  - Ingest → LLMClassification → PolicyCheck → SuggestAction → HumanReview → (Approve|Override)
- Impact:
  - Benefits: faster moderation, consistent policy adherence; Risks: false positives/negatives.
  - Mitigations: confidence thresholds, human-in-the-loop override, audit logs.
- Pseudocode:
```text
UserComment → LLMModeration → PolicyCheck → SuggestAction → HumanReview → (Approve|Override)
```
