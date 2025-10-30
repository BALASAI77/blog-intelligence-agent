# LawVriksh Agentic Blog Support System (Backend)

FastAPI + LangGraph backend providing blog analysis and keyword recommendations with Gemini (default) or OpenAI.

## Quick Start

1) Clone and enter the project
- Ensure repository name is `genai-intern-agent` and code resides here.

2) Create virtual environment (Windows PowerShell)
```
python -m venv .venv
. .venv\Scripts\Activate.ps1
```

3) Install dependencies
```
pip install --upgrade pip
pip install -r requirements.txt
```

4) Create .env (at project root)
```
ENV=development
API_KEY=changeme
JWT_SECRET=replace-me
JWT_ALG=HS256

# LLM (default: Gemini)
LLM_PROVIDER=gemini
LLM_MODEL=gemini-1.5-flash
GEMINI_API_KEY=your-gemini-api-key

# Optional OpenAI support (if you switch provider)
# LLM_PROVIDER=openai
# LLM_MODEL=gpt-4o-mini
# OPENAI_API_KEY=your-openai-api-key

TIMEOUT_SECONDS=60
MAX_RETRIES=3
```

5) Run the server
```
python -m uvicorn src.main:app --reload --host 127.0.0.1 --port 8000
```
- Health: http://localhost:8000/health
- Docs: http://localhost:8000/docs

## Authentication
- API Key header: `x-api-key: <your API_KEY>`
- OR Bearer JWT in `Authorization: Bearer <token>` signed with `JWT_SECRET` (HS256).

## Endpoints
- POST `/api/analyze-blogs`
  - Input: `{ "blogs": ["Text...", "Text..."] }`
  - Output: sentiment, key_topics, keyword_suggestions, readability/relevance/profile/final score, token_usage

- POST `/api/recommend-keywords`
  - Input: `{ "draft_text": "...", "cursor_context": "...", "user_profile": { "preferred_topics": [...], "reading_level": "..." } }`
  - Output: recommendations, readability/relevance/profile scores, token_usage

- POST `/api/orchestrate`
  - Real-time agent workflow combining prior analysis heuristics and live suggestions

## cURL Examples
- Analyze Blogs:
```
curl -X POST "http://localhost:8000/api/analyze-blogs" \
  -H "Content-Type: application/json" \
  -H "x-api-key: changeme" \
  -d "{ \"blogs\": [\"AI is transforming legal research with higher accuracy.\"] }"
```

- Recommend Keywords:
```
curl -X POST "http://localhost:8000/api/recommend-keywords" \
  -H "Content-Type: application/json" \
  -H "x-api-key: changeme" \
  -d "{\n  \"draft_text\": \"This draft explores AI regulation and fairness in legal systems.\",\n  \"cursor_context\": \"typing intro\",\n  \"user_profile\": { \"preferred_topics\": [\"law\", \"AI ethics\"], \"reading_level\": \"intermediate\" }\n}"
```

## Postman
- Import `postman_collection.json`.
- Set collection variable `API_KEY`.
- Run: Health, Analyze Blogs, Recommend Keywords, Orchestrate.

## Project Structure
```
src/
  main.py                # FastAPI app entry
  api/
    routes.py            # Endpoints
    models.py            # Schemas
    security.py          # API key / JWT
  agents/
    blog_analyzer.py     # Analyze blogs agent
    keyword_agent.py     # Keyword recommender agent
    orchestrator.py      # LangGraph orchestrator
  services/
    llm_client.py        # Gemini/OpenAI client with retry + tokens
    scoring.py           # Readability + relevance + profile scoring
    utils.py             # Token counting, retries, JSON parsing, fallbacks
  config.py              # Settings
```

## Notes
- Default LLM is Gemini (`gemini-1.5-flash`). OpenAI supported via `LLM_PROVIDER=openai`.
- Every response includes `token_usage` with prompt/completion/total tokens.
- Fallbacks generate meaningful multi-word phrases when LLM output is sparse.

## License
For assignment/demo use.
