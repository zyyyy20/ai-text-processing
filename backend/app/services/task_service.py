from uuid import UUID

import redis
from celery import Celery
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.models import Task
from app.db.repositories import create_task, get_task, list_tasks, mark_task_status
from app.schemas.tasks import TaskCreate, TaskStatus


def create_and_enqueue_task(db: Session, celery_app: Celery, payload: TaskCreate) -> Task:
    task = create_task(
        db=db,
        function_type=payload.function_type,
        input_text=payload.input_text,
        params=payload.params,
    )
    celery_app.send_task("app.workers.tasks.run_ai_task", args=[str(task.id)])
    return task


def request_cancel(db: Session, redis_client: redis.Redis, task_id: UUID) -> Task:
    task = get_task(db, task_id)
    if task is None:
        raise KeyError(str(task_id))
    if task.status in {
        TaskStatus.DONE.value,
        TaskStatus.FAILED.value,
        TaskStatus.CANCELLED.value,
    }:
        return task
    mark_task_status(db, task, TaskStatus.CANCELLING.value)
    redis_client.set(f"cancel:{task_id}", "1", ex=settings.task_timeout_seconds)
    return task


def query_tasks(
    db: Session,
    function_type: str | None,
    status: str | None,
    keyword: str | None,
    page: int,
    page_size: int,
) -> list[Task]:
    return list_tasks(db, function_type, status, keyword, page, page_size)
