from celery import Celery
from app.core.config import settings
from app.services.lead_scraper import scrape_leads
from app.core.database import get_sync_db
from datetime import datetime
import asyncio

# Create Celery app with minimal configuration
celery_app = Celery(
    "kainskep_agent",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL
)

# Configure Celery with Redis retry and connection settings
celery_app.conf.broker_connection_retry_on_startup = True
celery_app.conf.broker_connection_retry = True
celery_app.conf.broker_connection_max_retries = 10
celery_app.conf.redis_socket_keepalive = True
celery_app.conf.redis_socket_keepalive_options = {
    1: 1,  # TCP_KEEPIDLE
    2: 1,  # TCP_KEEPINTVL  
    3: 3   # TCP_KEEPCNT
}
celery_app.conf.redis_retry_on_timeout = True
celery_app.conf.result_backend_transport_options = {
    'master_name': 'mymaster',
    'socket_keepalive': True,
    'socket_keepalive_options': {
        1: 1,
        2: 1,
        3: 3
    },
    'retry_on_timeout': True,
    'max_connections': 50
}
celery_app.conf.task_serializer = "json"
celery_app.conf.result_serializer = "json"
celery_app.conf.accept_content = ["json"]
celery_app.conf.timezone = "UTC"
celery_app.conf.enable_utc = True
celery_app.conf.task_ignore_result = True  # Don't store results in Redis to reduce load

@celery_app.task(bind=True, max_retries=3)
def run_scrape(self, query: str, source: str, max_count: int, agent_id: str, user_id: str):
    """Background task to scrape leads and save to MongoDB."""
    try:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        leads = loop.run_until_complete(scrape_leads(query, source, max_count))
        loop.close()

        db = get_sync_db()
        docs = [{
            "agent_id":   agent_id, "user_id": user_id,
            "name":       l["name"], "phone": l["phone"], "city": l.get("city",""),
            "source":     source, "status": "queued", "created_at": datetime.utcnow(),
        } for l in leads if l.get("phone")]

        if docs:
            db.leads.insert_many(docs)
            db.agents.update_one({"agent_id": agent_id}, {"$set": {"total_leads": len(docs)}})
        return {"count": len(docs), "status": "done"}
    except Exception as exc:
        raise self.retry(exc=exc, countdown=30)
