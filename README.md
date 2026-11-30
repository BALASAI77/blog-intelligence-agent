# Blog Intelligence Agent

A multi-agent backend that analyzes blog content and gives real-time keyword recommendations while a writer drafts. Built with **FastAPI + LangGraph**, using **Gemini** (default) or **OpenAI** as the LLM.

## What it does

- **Analyzes blogs**: sentiment, key topics, keyword suggestions, and readability / relevance / profile / final scores.
- **Recommends keywords live**: takes the current draft, cursor context and a reader profile, and returns targeted suggestions.
- **Orchestrates agents**: a LangGraph workflow combines prior analysis with live suggestions in one call.
- **Tracks cost**: every response includes `token_usage` (prompt / completion / total tokens).

## Architecture

```
Client
  |
  v
FastAPI (api/routes.py)  -- auth: API key or JWT (api/security.py)
  |
  v
LangGraph Orchestrator (agents/orchestrator.py)
  |-- Blog Analyzer Agent   (agents/blog_analyzer.py)
  |-- Keyword Agent         (agents/keyword_agent.py)
  |
  v
Services
  |-- llm_client.py   Gemini / OpenAI client with retries + token counting
  |-- scoring.py      readability, relevance, profile scoring
  |-- utils.py        JSON parsing, retries, fallbacks
```

## Reliability features

- Retries with configurable `MAX_RETRIES` and `TIMEOUT_SECONDS`
- Robust JSON parsing of LLM output
- Fallback keyword generation (multi-word phrases) when the LLM output is sparse or malformed
- Provider switch (Gemini <-> OpenAI) through one environment variable

## Quick start

```bash
git clone https://github.com/BALASAI77/<new-repo-name>.git
cd <new-repo-name>

python -m venv .venv
# Windows PowerShell: . .venv\Scripts\Activate.ps1
# macOS/Linux:        source .venv/bin/activate

pip install --upgrade pip
pip install -r requirements.txt
```

Create a `.env` in the project root:

```env
ENV=development
API_KEY=changeme
JWT_SECRET=replace-me
JWT_ALG=HS256

# LLM (default: Gemini)
LLM_PROVIDER=gemini
LLM_MODEL=gemini-1.5-flash
GEMINI_API_KEY=your-gemini-api-key

# Optional: OpenAI
# LLM_PROVIDER=openai
# LLM_MODEL=gpt-4o-mini
# OPENAI_API_KEY=your-openai-api-key

TIMEOUT_SECONDS=60
MAX_RETRIES=3
```

Run the server:

```bash
python -m uvicorn src.main:app --reload --host 127.0.0.1 --port 8000
```

- Health check: http://localhost:8000/health
- Interactive docs: http://localhost:8000/docs

## Authentication

Send either:
- `x-api-key: <API_KEY>`, or
- `Authorization: Bearer <JWT>` signed with `JWT_SECRET` (HS256)

## API

| Method | Endpoint | Purpose |
|--------|----------|---------|
| POST | `/api/analyze-blogs` | Analyze one or more blog texts |
| POST | `/api/recommend-keywords` | Keyword suggestions for a live draft |
| POST | `/api/orchestrate` | Full agent workflow (analysis + live suggestions) |
| GET | `/health` | Health check |

### Analyze blogs

```bash
curl -X POST "http://localhost:8000/api/analyze-blogs" \
  -H "Content-Type: application/json" \
  -H "x-api-key: changeme" \
  -d '{"blogs": ["AI is transforming legal research with higher accuracy."]}'
```

Returns: sentiment, key topics, keyword suggestions, readability / relevance / profile / final scores, and `token_usage`.

### Recommend keywords

```bash
curl -X POST "http://localhost:8000/api/recommend-keywords" \
  -H "Content-Type: application/json" \
  -H "x-api-key: changeme" \
  -d '{
    "draft_text": "This draft explores AI regulation and fairness in legal systems.",
    "cursor_context": "typing intro",
    "user_profile": {"preferred_topics": ["law", "AI ethics"], "reading_level": "intermediate"}
  }'
```

Returns: recommendations, readability / relevance / profile scores, and `token_usage`.

A Postman collection is included: import `postman_collection.json` and set the `API_KEY` variable.

## Project structure

```
src/
  main.py                # FastAPI entry point
  config.py              # Settings
  api/
    routes.py            # Endpoints
    models.py            # Request/response schemas
    security.py          # API key / JWT auth
  agents/
    blog_analyzer.py     # Blog analysis agent
    keyword_agent.py     # Keyword recommendation agent
    orchestrator.py      # LangGraph workflow
  services/
    llm_client.py        # LLM client (retries, token usage)
    scoring.py           # Scoring logic
    utils.py             # Helpers, parsing, fallbacks
```

## What broke the first time (and how I fixed it)

> TODO: replace this with your real story before submitting. Be specific. Example structure:
> - **Symptom:** what you saw (e.g. malformed JSON from the LLM, timeouts, empty keyword lists)
> - **Cause:** what was actually going wrong
> - **Fix:** what you changed (e.g. retry logic, stricter parsing, fallbacks)

## Known limitations

- No automated test suite yet
- No persistent storage; analysis is stateless
- Quality depends on the chosen LLM and prompt design

## Roadmap

- [ ] Unit tests for scoring and parsing
- [ ] Dockerfile and a deployed demo
- [ ] Prompt and output evaluation set
- [ ] Streaming responses for live suggestions

## Tech stack

Python, FastAPI, LangGraph, Google Gemini, OpenAI, Pydantic, Uvicorn

## License

Add a license (e.g. MIT) before sharing publicly.
