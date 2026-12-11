import logging, os
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from apscheduler.schedulers.background import BackgroundScheduler
from . import store
from .publisher import publish
log=logging.getLogger(__name__); _scheduler=None
def process_due_posts():
    if os.getenv('PUBLISHING_ENABLED','false').lower()!='true':
        log.info('Publishing is disabled; leaving scheduled posts untouched.')
        return
    now=datetime.now(timezone.utc).isoformat()
    for post in store.due_posts(now):
        try:
            media_id=publish(post); store.mark_published(post['id'],media_id); log.info('Published post=%s media=%s',post['id'],media_id)
        except Exception as exc:
            store.mark_failed(post['id'],exc); log.exception('Publishing failed for post=%s',post['id'])
def start_scheduler():
    global _scheduler
    if os.getenv('SCHEDULER_ENABLED','true').lower()!='true' or _scheduler: return
    _scheduler=BackgroundScheduler(timezone=ZoneInfo(os.getenv('TIMEZONE','America/New_York')))
    _scheduler.add_job(process_due_posts,'interval',minutes=1,id='publish_due_posts',max_instances=1,coalesce=True); _scheduler.start()
def stop_scheduler():
    global _scheduler
    if _scheduler: _scheduler.shutdown(wait=False); _scheduler=None
