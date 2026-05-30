from collections.abc import Generator
from typing import Annotated
from uuid import UUID

import redis
from celery import Celery
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.repositories import get_task
from app.db.session import get_db
from app.schemas.tasks import TaskCreate, TaskCreated, TaskRead
from app.schemas.tasks import TaskStatus
from app.services.redis_events import format_sse, subscribe_events
from app.services.task_service import create_and_enqueue_task, query_tasks, request_cancel
from app.workers.celery_app import celery_app

router = APIRouter(prefix="/api", tags=["tasks"])


def get_redis() -> Generator[redis.Redis, None, None]:
    client = redis.Redis.from_url(settings.redis_url)
    try:
        yield client
    finally:
        client.close()


def get_celery_app() -> Celery:
    return celery_app


@router.post("/task", response_model=TaskCreated)
def create_task_endpoint(
    payload: TaskCreate,
    db: Annotated[Session, Depends(get_db)],
    celery: Annotated[Celery, Depends(get_celery_app)],
) -> TaskCreated:
    task = create_and_enqueue_task(db, celery, payload)
    return TaskCreated(taskId=task.id, status=task.status)


@router.get("/task/{task_id}", response_model=TaskRead)
def get_task_endpoint(task_id: UUID, db: Annotated[Session, Depends(get_db)]) -> TaskRead:
    task = get_task(db, task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return TaskRead.model_validate(task)


@router.get("/tasks", response_model=list[TaskRead])
def list_tasks_endpoint(
    db: Annotated[Session, Depends(get_db)],
    function_type: Annotated[str | None, Query(alias="functionType")] = None,
    status: str | None = None,
    keyword: str | None = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(alias="pageSize", ge=1, le=100)] = 20,
) -> list[TaskRead]:
    return [
        TaskRead.model_validate(task)
        for task in query_tasks(db, function_type, status, keyword, page, page_size)
    ]


@router.delete("/task/{task_id}", response_model=TaskRead)
def cancel_task_endpoint(
    task_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    redis_client: Annotated[redis.Redis, Depends(get_redis)],
) -> TaskRead:
    try:
        task = request_cancel(db, redis_client, task_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Task not found") from exc
    return TaskRead.model_validate(task)


@router.get("/task/{task_id}/stream")
def stream_task_events(
    task_id: UUID,
    db: Annotated[Session, Depends(get_db)],
) -> StreamingResponse:
    task = get_task(db, task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    if task.status in {
        TaskStatus.DONE.value,
        TaskStatus.FAILED.value,
        TaskStatus.CANCELLED.value,
    }:
        event_name = {
            TaskStatus.DONE.value: "task_done",
            TaskStatus.FAILED.value: "task_failed",
            TaskStatus.CANCELLED.value: "task_cancelled",
        }[task.status]

        def terminal_event():
            data = {"status": task.status}
            if task.status == TaskStatus.DONE.value:
                data["latencyMs"] = task.latency_ms
            if task.status == TaskStatus.FAILED.value:
                data["error"] = task.error_message
            yield format_sse(event_name, data)

        return StreamingResponse(
            terminal_event(),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )

    def live_events():
        redis_client = redis.Redis.from_url(settings.redis_url)
        try:
            yield from subscribe_events(redis_client, str(task_id))
        finally:
            redis_client.close()

    return StreamingResponse(
        live_events(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
