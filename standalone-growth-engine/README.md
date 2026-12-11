# Standalone Instagram AI Growth Engine

An independently runnable service isolated from the existing GitHub Actions publisher. It provides specialized content agents, optional OpenAI model intelligence, optional live web research, a SQLite content queue, a dashboard/API, timezone-aware scheduling, and official Instagram Graph API adapters.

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
# Set ADMIN_API_KEY and any provider credentials in .env
uvicorn app.main:app --reload
```
Dashboard: http://127.0.0.1:8000 · API docs: http://127.0.0.1:8000/docs

## AI configuration
Set `OPENAI_API_KEY` to enable model-backed content ideation and caption writing through the OpenAI Responses API. `OPENAI_MODEL` selects the model. Without a key, a deterministic baseline generator is used. Set `OPENAI_WEB_RESEARCH=true` to enable the Responses API web-search tool for current public context; this may incur additional API usage charges. The model is instructed not to fabricate trends or sources. Review generated content before scheduling.

## Instagram configuration
Set `IG_USER_ID`, `IG_ACCESS_TOKEN`, and `INSTAGRAM_API_VERSION`. The token must have the permissions required by the publishing and insights endpoints and the account must meet Meta's professional-account/API requirements. Account insights may be unavailable until Meta grants the required app access. Live publishing remains disabled until `PUBLISHING_ENABLED=true`.

## API
- `GET /health`
- `GET /api/dashboard`
- `GET /api/posts`
- `POST /api/agents/run` — create an AI-assisted draft from a topic and public media URL.
- `POST /api/posts/{id}/schedule` — schedule a draft; timestamp must include a timezone offset.
- `POST /api/posts/{id}/publish-now` — explicit publish action, subject to the publishing kill switch.
- `GET /api/analytics/overview` — read-only account insights from Meta, subject to permissions.

Every POST request requires `X-Admin-Key: <ADMIN_API_KEY>`. Example schedule body: `{"scheduled_at":"2026-12-15T09:00:00-05:00"}`

## Tests
```bash
python -m unittest discover -s tests -v
```
