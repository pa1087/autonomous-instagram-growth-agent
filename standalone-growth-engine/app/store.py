import json, os, sqlite3
from datetime import datetime, timezone
from pathlib import Path
DB_PATH = Path(os.getenv('DATABASE_PATH', './data/growth.db'))
def connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    db=sqlite3.connect(DB_PATH, timeout=5); db.execute('PRAGMA busy_timeout=5000'); db.row_factory=sqlite3.Row; return db
def init_db():
    with connect() as db:
        db.execute('''CREATE TABLE IF NOT EXISTS posts (id INTEGER PRIMARY KEY AUTOINCREMENT, topic TEXT NOT NULL, format TEXT NOT NULL, caption TEXT NOT NULL, media_url TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'draft', scheduled_at TEXT, media_id TEXT, created_at TEXT NOT NULL, updated_at TEXT NOT NULL, agent_trace TEXT NOT NULL DEFAULT '[]', error TEXT)''')
        db.execute('CREATE INDEX IF NOT EXISTS idx_posts_due ON posts(status, scheduled_at)')
def create_post(p):
    now=datetime.now(timezone.utc).isoformat()
    with connect() as db:
        cur=db.execute('INSERT INTO posts(topic,format,caption,media_url,status,created_at,updated_at,agent_trace) VALUES(?,?,?,?,\'draft\',?,?,?)',(p['topic'],p['format'],p['caption'],p['media_url'],now,now,json.dumps(p.get('agent_trace',[]))))
        post_id=cur.lastrowid
    return get_post(post_id)
def get_post(pid):
    with connect() as db:
        row=db.execute('SELECT * FROM posts WHERE id=?',(pid,)).fetchone(); return dict(row) if row else None
def list_posts(limit=50):
    with connect() as db: return [dict(r) for r in db.execute('SELECT * FROM posts ORDER BY created_at DESC LIMIT ?',(limit,)).fetchall()]
def schedule_post(pid, at):
    with connect() as db:
        cur=db.execute("UPDATE posts SET status='scheduled',scheduled_at=?,updated_at=?,error=NULL WHERE id=? AND status IN ('draft','failed')",(at,datetime.now(timezone.utc).isoformat(),pid)); return cur.rowcount==1
def due_posts(now):
    with connect() as db: return [dict(r) for r in db.execute("SELECT * FROM posts WHERE status='scheduled' AND scheduled_at<=? ORDER BY scheduled_at",(now,)).fetchall()]
def mark_published(pid, media_id):
    with connect() as db: db.execute("UPDATE posts SET status='published',media_id=?,updated_at=?,error=NULL WHERE id=?",(media_id,datetime.now(timezone.utc).isoformat(),pid))
def mark_failed(pid, error):
    with connect() as db: db.execute("UPDATE posts SET status='failed',error=?,updated_at=? WHERE id=?",(str(error)[:1000],datetime.now(timezone.utc).isoformat(),pid))
def counts():
    with connect() as db: return {r['status']:r['n'] for r in db.execute('SELECT status,COUNT(*) n FROM posts GROUP BY status').fetchall()}
