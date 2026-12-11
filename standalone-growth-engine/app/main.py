import os
import hmac
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from dotenv import load_dotenv

load_dotenv()

from fastapi import FastAPI, HTTPException, Header, Depends, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from urllib.parse import parse_qs
from pydantic import BaseModel, Field, HttpUrl

from . import store
from .agents import GrowthOrchestrator
from .scheduler import start_scheduler, stop_scheduler


@asynccontextmanager
async def lifespan(app):
    store.init_db()
    start_scheduler()
    yield
    stop_scheduler()


app = FastAPI(
    title=os.getenv("APP_NAME", "Instagram AI Growth Engine"),
    version="0.2.0",
    lifespan=lifespan,
)


def require_admin(x_admin_key: str = Header(default="")):
    expected = os.getenv("ADMIN_API_KEY", "")
    if not expected or not hmac.compare_digest(x_admin_key, expected):
        raise HTTPException(status_code=401, detail="Valid X-Admin-Key header required.")


class GenerateRequest(BaseModel):
    topic: str = Field(min_length=3, max_length=120)
    media_url: HttpUrl
    format: str = "IMAGE"


class ScheduleRequest(BaseModel):
    scheduled_at: datetime


@app.get("/health")
def health():
    return {
        "status": "ok",
        "publishing_enabled": os.getenv("PUBLISHING_ENABLED", "false").lower() == "true",
    }


@app.get("/api/dashboard")
def dashboard():
    return {
        "counts": store.counts(),
        "timezone": os.getenv("TIMEZONE", "America/New_York"),
        "publishing_enabled": os.getenv("PUBLISHING_ENABLED", "false").lower() == "true",
        "posts": store.list_posts(50),
    }


@app.get("/api/posts")
def posts():
    return store.list_posts()


@app.get("/api/analytics/overview")
def analytics_overview():
    from .analytics import account_insights
    try:
        return account_insights()
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Instagram insights unavailable: {exc}")


@app.post("/api/agents/run", dependencies=[Depends(require_admin)])
def run_agents(req: GenerateRequest):
    try:
        return store.create_post(
            GrowthOrchestrator().run(req.topic, str(req.media_url), req.format)
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))

@app.post("/api/agents/run-form")
async def run_agents_form(request: Request):
    """Progressive-enhancement fallback for browsers where dashboard JavaScript is unavailable."""
    raw = (await request.body()).decode("utf-8", errors="replace")
    fields = {key: values[-1] for key, values in parse_qs(raw, keep_blank_values=True).items()}
    require_admin(fields.get("admin_key", ""))
    try:
        req = GenerateRequest(
            topic=fields.get("topic", ""),
            media_url=fields.get("media_url", ""),
            format=fields.get("format", "IMAGE"),
        )
        store.create_post(GrowthOrchestrator().run(req.topic, str(req.media_url), req.format))
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    return RedirectResponse(url="/", status_code=303)


@app.post("/api/posts/{post_id}/schedule", dependencies=[Depends(require_admin)])
def schedule(post_id: int, req: ScheduleRequest):
    if os.getenv("PUBLISHING_ENABLED", "false").lower() != "true":
        raise HTTPException(status_code=403, detail="Scheduling is disabled while PUBLISHING_ENABLED=false")
    post = store.get_post(post_id)
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    if req.scheduled_at.tzinfo is None:
        raise HTTPException(status_code=422, detail="scheduled_at must include a timezone offset")
    if req.scheduled_at <= datetime.now(req.scheduled_at.tzinfo):
        raise HTTPException(status_code=422, detail="scheduled_at must be in the future")
    at = req.scheduled_at.astimezone(timezone.utc).isoformat()
    if not store.schedule_post(post_id, at):
        raise HTTPException(status_code=409, detail="Only draft or failed posts can be scheduled")
    return store.get_post(post_id)


@app.post("/api/posts/{post_id}/publish-now", dependencies=[Depends(require_admin)])
def publish_now(post_id: int):
    if os.getenv("PUBLISHING_ENABLED", "false").lower() != "true":
        raise HTTPException(status_code=403, detail="Publishing is disabled while PUBLISHING_ENABLED=false")
    from .publisher import publish
    post = store.get_post(post_id)
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    if post["status"] not in {"draft", "scheduled", "failed"}:
        raise HTTPException(status_code=409, detail="Post is not eligible")
    try:
        media_id = publish(post)
        store.mark_published(post_id, media_id)
        return store.get_post(post_id)
    except Exception as exc:
        store.mark_failed(post_id, exc)
        raise HTTPException(status_code=502, detail=str(exc))


@app.get("/", response_class=HTMLResponse)
def home():
    return """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Instagram AI Growth Engine</title>
<style>
:root{color-scheme:dark}*{box-sizing:border-box}
body{font:15px/1.5 system-ui,-apple-system,sans-serif;background:#10131a;color:#edf1f7;margin:0;padding:28px 18px;max-width:1120px;margin-inline:auto}
h1{font-size:30px;margin:0}h2{font-size:21px;margin:28px 0 12px}
.muted,.hint{color:#9ba7b8}.muted{margin:4px 0 22px}.hint{font-size:13px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(145px,1fr));gap:12px}
.card,.post-card{background:#1b2230;border:1px solid #303b4d;border-radius:13px;padding:16px}
label{display:block;margin-top:12px;font-weight:600}
input,select{display:block;width:100%;margin:6px 0 14px;padding:11px;background:#111722;color:white;border:1px solid #43516a;border-radius:8px}
button{padding:10px 15px;border:0;border-radius:8px;background:#8da8ff;color:#111827;font-weight:700;cursor:pointer}
button:disabled{opacity:.45;cursor:not-allowed}
.primary-form{max-width:680px}.notice{margin-top:12px;color:#c8d5ff;min-height:24px}
.posts{display:grid;gap:14px}.post-card{display:grid;grid-template-columns:minmax(180px,280px) minmax(0,1fr);gap:18px}
.preview{background:#0d1118;border-radius:10px;overflow:hidden;min-height:170px;display:flex;align-items:center;justify-content:center}
.preview img,.preview video{display:block;width:100%;max-height:360px;object-fit:contain}
.preview-empty{padding:20px;text-align:center;color:#9ba7b8}
.post-title{display:flex;align-items:center;gap:9px;flex-wrap:wrap}
.status{font-size:12px;text-transform:uppercase;letter-spacing:.05em;padding:3px 8px;border-radius:99px;background:#303b4d;color:#dbe5f4}
.caption{white-space:pre-wrap;overflow-wrap:anywhere;color:#e1e7f0;margin:12px 0}
.meta{font-size:13px;color:#9ba7b8}.schedule-row{display:flex;gap:8px;align-items:end;flex-wrap:wrap;margin-top:14px}
.schedule-row label{flex:1;min-width:210px;margin:0}.schedule-row input{margin-bottom:0}
.schedule-note{font-size:12px;color:#9ba7b8;margin-top:7px}
@media(max-width:680px){body{padding:20px 13px}.post-card{grid-template-columns:1fr}.preview{max-height:300px}}
</style>
</head>
<body>
<h1>Instagram AI Growth Engine</h1>
<p class="muted">Standalone control center · review drafts before scheduling</p>
<div id="stats" class="grid"></div>

<h2>Create a content draft</h2>
<form id="create-form" method="post" action="/api/agents/run-form" class="card primary-form" onsubmit="if (window.submitDraft) { event.preventDefault(); window.submitDraft(event); return false; }">
<label>Admin API key<input name="admin_key" type="password" required autocomplete="off" placeholder="Enter ADMIN_API_KEY from your .env file"></label>
<label>Topic<input name="topic" minlength="3" maxlength="120" required placeholder="e.g. consistency for creators"></label>
<label>Public media URL<input name="media_url" type="url" required placeholder="https://..."></label>
<label>Format<select name="format"><option>IMAGE</option><option>REEL</option></select></label>
<button type="submit">Create draft with agents</button>
<div id="create-message" class="notice" role="status"></div>
</form>

<h2>Draft preview &amp; scheduled posts</h2>
<p class="hint">Review the media and caption here. Scheduling is available only after live publishing is deliberately enabled in your .env file.</p>
<div id="posts" class="posts"><div class="card">Loading posts...</div></div>

<script>
let publishingEnabled = false;
const escapeHtml = (value) => String(value ?? "").replace(/[&<>"']/g, ch => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[ch]));
const adminKey = () => document.querySelector('[name="admin_key"]').value.trim();

function mediaPreview(post){
  const url = escapeHtml(post.media_url);
  if (!url) return '<div class="preview-empty">No media URL</div>';
  if (post.format === "REEL") return '<video src="' + url + '" controls preload="metadata"></video>';
  return '<img src="' + url + '" alt="Preview for draft ' + escapeHtml(post.id) + '" loading="lazy" onerror="this.replaceWith(Object.assign(document.createElement(\'div\'),{className:\'preview-empty\',textContent:\'Image preview unavailable. Check that the URL is a direct public image link.\'}))">';
}

function renderPost(post){
  const status = escapeHtml(post.status);
  const scheduled = post.scheduled_at ? new Date(post.scheduled_at).toLocaleString() : "";
  const scheduleControl = ["draft","failed"].includes(post.status)
    ? '<div class="schedule-row"><label>Schedule time (your computer\'s local time)<input type="datetime-local" data-time-for="' + post.id + '" ' + 'required' + '></label><button data-schedule="' + post.id + '" ' + (publishingEnabled ? '' : 'disabled') + '>Schedule post</button></div><div class="schedule-note">' + (publishingEnabled ? 'The selected time will be converted to UTC and shown in your configured timezone.' : 'Live publishing is off. Your draft is safe; scheduling is disabled.') + '</div>'
    : "";
  return '<article class="post-card"><div class="preview">' + mediaPreview(post) + '</div><div><div class="post-title"><strong>#' + escapeHtml(post.id) + ' · ' + escapeHtml(post.format) + '</strong><span class="status">' + status + '</span></div><div class="meta">' + escapeHtml(post.topic) + '</div><div class="caption">' + escapeHtml(post.caption) + '</div><div class="meta">' + (scheduled ? 'Scheduled: ' + escapeHtml(scheduled) : 'Created: ' + escapeHtml(post.created_at || '')) + '</div>' + scheduleControl + (post.error ? '<p class="meta">Last error: ' + escapeHtml(post.error) + '</p>' : '') + '</div></article>';
}

async function refresh(){
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 10000);
  let response;
  try {
    response = await fetch('/api/dashboard', {signal: controller.signal, cache: 'no-store'});
  } catch (error) {
    if (error.name === 'AbortError') throw new Error('Dashboard API timed out after 10 seconds. Check that the Codespaces server is still running, then retry.');
    throw new Error('Could not reach the dashboard API. Check that port 8000 is running and forwarded.');
  } finally {
    clearTimeout(timeout);
  }
  if (!response.ok) throw new Error('Dashboard API returned HTTP ' + response.status + '. Check the Codespaces terminal for the server error.');
  const data = await response.json();
  publishingEnabled = data.publishing_enabled;
  document.getElementById('stats').innerHTML =
    Object.entries(data.counts).map(([key,value]) => '<div class="card"><b>' + escapeHtml(key) + '</b><h2>' + escapeHtml(value) + '</h2></div>').join('') +
    '<div class="card"><b>Publishing</b><h2>' + (publishingEnabled ? 'Enabled' : 'Dry run') + '</h2><div class="hint">Timezone: ' + escapeHtml(data.timezone) + '</div></div>';
  document.getElementById('posts').innerHTML = data.posts.map(renderPost).join('') || '<div class="card">No posts yet. Create your first draft above.</div>';
}

window.submitDraft = async event => {
  event.preventDefault();
  const values = Object.fromEntries(new FormData(event.currentTarget));
  const key = values.admin_key;
  delete values.admin_key;
  const message = document.getElementById('create-message');
  message.textContent = 'Generating draft with your local AI model...';
  try {
    const response = await fetch('/api/agents/run', {
      method:'POST',
      headers:{'Content-Type':'application/json','X-Admin-Key':key},
      body:JSON.stringify(values)
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.detail || 'Draft creation failed.');
    message.textContent = 'Draft #' + result.id + ' created. Review it below.';
    await refresh();
  } catch(error) { message.textContent = error.message; }
};

document.getElementById('posts').addEventListener('click', async event => {
  const button = event.target.closest('[data-schedule]');
  if (!button) return;
  const id = button.dataset.schedule;
  const timeInput = document.querySelector('[data-time-for="' + id + '"]');
  if (!timeInput || !timeInput.value) { alert('Choose a future date and time first.'); return; }
  const key = adminKey();
  if (!key) { alert('Enter your Admin API key in the form above first.'); return; }
  const scheduledAt = new Date(timeInput.value);
  if (Number.isNaN(scheduledAt.getTime()) || scheduledAt <= new Date()) { alert('Choose a valid future time.'); return; }
  button.disabled = true;
  try {
    const response = await fetch('/api/posts/' + id + '/schedule', {
      method:'POST',
      headers:{'Content-Type':'application/json','X-Admin-Key':key},
      body:JSON.stringify({scheduled_at:scheduledAt.toISOString()})
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.detail || 'Could not schedule this post.');
    alert('Draft #' + id + ' scheduled successfully.');
    await refresh();
  } catch(error) { alert(error.message); button.disabled = false; }
});

function showLoadError(error){
  const posts = document.getElementById('posts');
  posts.innerHTML = '<div class="card"><p>' + escapeHtml(error.message) + '</p><button id="retry-load" type="button">Retry loading posts</button></div>';
}
document.getElementById('posts').addEventListener('click', event => {
  if (event.target && event.target.id === 'retry-load') {
    document.getElementById('posts').innerHTML = '<div class="card">Retrying…</div>';
    refresh().catch(showLoadError);
  }
});
refresh().catch(showLoadError);
</script>
</body>
</html>"""
