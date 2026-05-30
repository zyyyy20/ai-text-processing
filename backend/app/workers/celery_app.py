from celery import Celery

from app.core.config import settings

celery_app = Celery(
    "ai_text_processing",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
    include=["app.workers.tasks"],
)
celery_app.conf.task_routes = {"app.workers.tasks.run_ai_task": {"queue": "ai_tasks"}}
