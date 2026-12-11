import os
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from dotenv import load_dotenv
load_dotenv()
from fastapi import FastAPI, HTTPException, Header, Depends
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field, HttpUrl
import hmac
from . import store
from .agents import GrowthOrchestrator
from .scheduler import start_scheduler, stop_scheduler
@asynccontextmanager
async def lifespan(app):
    store.init_db(); start_scheduler(); yield; stop_scheduler()
app=FastAPI(title=os.getenv('APP_NAME','Instagram AI Growth Engine'),version='0.1.0',lifespan=lifespan)
def require_admin(x_admin_key:str=Header(default='')):
    expected=os.getenv('ADMIN_API_KEY','')
    if not expected or not hmac.compare_digest(x_admin_key,expected):
        raise HTTPException(status_code=401,detail='Valid X-Admin-Key header required.')
class GenerateRequest(BaseModel):
    topic:str=Field(min_length=3,max_length=120); media_url:HttpUrl; format:str='IMAGE'
class ScheduleRequest(BaseModel): scheduled_at:datetime
@app.get('/health')
def health(): return {'status':'ok','publishing_enabled':os.getenv('PUBLISHING_ENABLED','false').lower()=='true'}
@app.get('/api/dashboard')
def dashboard(): return {'counts':store.counts(),'timezone':os.getenv('TIMEZONE','America/New_York'),'publishing_enabled':os.getenv('PUBLISHING_ENABLED','false').lower()=='true','posts':store.list_posts(10)}
@app.get('/api/posts')
def posts(): return store.list_posts()
@app.get('/api/analytics/overview')
def analytics_overview():
    from .analytics import account_insights
    try: return account_insights()
    except Exception as exc: raise HTTPException(status_code=502,detail=f'Instagram insights unavailable: {exc}')
@app.post('/api/agents/run',dependencies=[Depends(require_admin)])
def run_agents(req:GenerateRequest):
    try: return store.create_post(GrowthOrchestrator().run(req.topic,str(req.media_url),req.format))
    except ValueError as exc: raise HTTPException(status_code=422,detail=str(exc))
@app.post('/api/posts/{post_id}/schedule',dependencies=[Depends(require_admin)])
def schedule(post_id:int,req:ScheduleRequest):
    post=store.get_post(post_id)
    if not post: raise HTTPException(status_code=404,detail='Post not found')
    if req.scheduled_at.tzinfo is None: raise HTTPException(status_code=422,detail='scheduled_at must include a timezone offset')
    if req.scheduled_at<=datetime.now(req.scheduled_at.tzinfo): raise HTTPException(status_code=422,detail='scheduled_at must be in the future')
    at=req.scheduled_at.astimezone(timezone.utc).isoformat()
    if not store.schedule_post(post_id,at): raise HTTPException(status_code=409,detail='Only draft or failed posts can be scheduled')
    return store.get_post(post_id)
@app.post('/api/posts/{post_id}/publish-now',dependencies=[Depends(require_admin)])
def publish_now(post_id:int):
    from .publisher import publish
    post=store.get_post(post_id)
    if not post: raise HTTPException(status_code=404,detail='Post not found')
    if post['status'] not in {'draft','scheduled','failed'}: raise HTTPException(status_code=409,detail='Post is not eligible')
    try:
        media_id=publish(post); store.mark_published(post_id,media_id); return store.get_post(post_id)
    except Exception as exc:
        store.mark_failed(post_id,exc); raise HTTPException(status_code=502,detail=str(exc))
@app.get('/',response_class=HTMLResponse)
def home():
    return '''<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Instagram AI Growth Engine</title><style>body{font:16px system-ui;background:#10131a;color:#edf1f7;margin:0;padding:30px;max-width:980px;margin:auto}.muted{color:#9ba7b8}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px}.card{background:#1b2230;border:1px solid #303b4d;border-radius:12px;padding:16px}label{display:block;margin-top:12px}input,select{display:block;width:100%;box-sizing:border-box;margin:6px 0 14px;padding:10px;background:#111722;color:white;border:1px solid #43516a;border-radius:8px}button{padding:10px 14px;border:0;border-radius:8px;background:#7c9cff;font-weight:bold}.post{border-bottom:1px solid #303b4d;padding:12px 0;white-space:pre-wrap}</style></head><body><h1>Instagram AI Growth Engine</h1><p class="muted">Standalone control center · scheduled publishing</p><div id="stats" class="grid"></div><h2>Create a content draft</h2><form id="f"><label>Admin API key<input name="admin_key" type="password" required autocomplete="off" placeholder="Enter ADMIN_API_KEY from your .env file"></label><label>Topic<input name="topic" minlength="3" required placeholder="e.g. consistency for creators"></label><label>Public media URL<input name="media_url" type="url" required placeholder="https://..."></label><label>Format<select name="format"><option>IMAGE</option><option>REEL</option></select></label><button>Create draft with agents</button></form><h2>Recent posts</h2><div id="posts" class="card">Loading...</div><script>async function refresh(){let d=await fetch('/api/dashboard').then(r=>r.json());document.getElementById('stats').innerHTML=Object.entries(d.counts).map(([k,v])=>'<div class="card"><b>'+k+'</b><h2>'+v+'</h2></div>').join('')+'<div class="card"><b>Publishing</b><h2>'+(d.publishing_enabled?'Enabled':'Dry run')+'</h2></div>';document.getElementById('posts').innerHTML=d.posts.map(p=>'<div class="post"><b>#'+p.id+' · '+p.status+' · '+p.format+'</b><br>'+p.topic+'<p>'+p.caption+'</p></div>').join('')||'No posts yet.'}document.getElementById('f').addEventListener('submit',async e=>{e.preventDefault();let values=Object.fromEntries(new FormData(e.target));let adminKey=values.admin_key;delete values.admin_key;let r=await fetch('/api/agents/run',{method:'POST',headers:{'Content-Type':'application/json','X-Admin-Key':adminKey},body:JSON.stringify(values)});let x=await r.json();alert(r.ok?'Draft #'+x.id+' created':x.detail);refresh()});refresh();</script></body></html>'''
