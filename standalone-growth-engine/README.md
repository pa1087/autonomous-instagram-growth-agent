# Standalone Instagram AI Growth Engine

An independently runnable service isolated from the existing GitHub Actions publisher. It provides specialized content agents, a local Ollama model by default, optional OpenAI cloud AI, a SQLite content queue, dashboard/API, timezone-aware scheduling, and official Instagram Graph API adapters.

## Zero-cost local AI (recommended)
1. Install Ollama from https://ollama.com/download.
2. Open Terminal and run:
   ```bash
   ollama pull llama3.2:3b
   ollama serve
   ```
   Ollama normally runs as a background service after installation; if it is already running, you do not need a second `ollama serve`.
3. In this directory, copy `.env.example` to `.env` and keep:
   ```env
   AI_PROVIDER=ollama
   OLLAMA_BASE_URL=http://127.0.0.1:11434
   OLLAMA_MODEL=llama3.2:3b
   OPENAI_API_KEY=
   ```
4. The first generation can take longer while the model loads. Ollama runs on your computer; prompts are sent to your local Ollama service, not the OpenAI API.

Alternative smaller/faster model: `ollama pull qwen2.5:3b`, then set `OLLAMA_MODEL=qwen2.5:3b`.

## Safe rollout
- Publishing is disabled by default. Set `PUBLISHING_ENABLED=true` only after configuring and testing the account.
- Set a long random `ADMIN_API_KEY`; all write endpoints require it in the `X-Admin-Key` header.
- Scheduled publishing processes posts explicitly marked `scheduled` whose due time has arrived.
- Run one application instance/worker for this initial SQLite + in-process scheduler deployment.
- No automated likes, follows, scraping, unsolicited DMs, or mass comments.
- Media must be available at a public HTTPS URL that Instagram can fetch.
- Existing publishing workflows and files are not modified.

## Run locally
```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Set ADMIN_API_KEY in .env
uvicorn app.main:app --reload
```
Dashboard: http://127.0.0.1:8000 · API docs: http://127.0.0.1:8000/docs

## AI provider options
- `AI_PROVIDER=ollama` (default): local inference, no OpenAI API key or API billing.
- `AI_PROVIDER=baseline`: deterministic fallback, no model server required.
- `AI_PROVIDER=openai`: optional paid OpenAI Responses API; requires `OPENAI_API_KEY`. Leave unused to avoid API charges.

Ollama mode does not perform live web research; its research agent uses the supplied topic seed and clearly labels that status. Review generated content before scheduling.

## Instagram configuration
Set `IG_USER_ID`, `IG_ACCESS_TOKEN`, and `INSTAGRAM_API_VERSION`. The token must have the permissions required by the publishing and insights endpoints and the account must meet Meta's professional-account/API requirements. Account insights may be unavailable until Meta grants the required app access. Live publishing remains disabled until `PUBLISHING_ENABLED=true`.

## API
- `GET /health`
- `GET /api/dashboard`
- `GET /api/posts`
- `POST /api/agents/run` — create a draft from a topic and public media URL.
- `POST /api/posts/{id}/schedule` — schedule a draft; timestamp must include a timezone offset.
- `POST /api/posts/{id}/publish-now` — explicit publish action, subject to the publishing kill switch.
- `GET /api/analytics/overview` — read-only account insights from Meta, subject to permissions.

Every POST request requires `X-Admin-Key: <ADMIN_API_KEY>`. Example schedule body: `{"scheduled_at":"2026-12-15T09:00:00-05:00"}`

## Tests
```bash
python -m unittest discover -s tests -v
```
