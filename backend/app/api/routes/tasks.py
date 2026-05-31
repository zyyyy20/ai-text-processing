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
    """为单次请求创建 Redis 连接，并在请求结束后关闭。"""
    client = redis.Redis.from_url(settings.redis_url)
    try:
        yield client
    finally:
        client.close()


def get_celery_app() -> Celery:
    """返回 Celery 应用实例，用于向后台 worker 投递任务。"""
    return celery_app


@router.post("/task", response_model=TaskCreated)
def create_task_endpoint(
    payload: TaskCreate,
    db: Annotated[Session, Depends(get_db)],
    celery: Annotated[Celery, Depends(get_celery_app)],
) -> TaskCreated:
    """创建 AI 处理任务，写入数据库后投递到 Celery 队列异步执行。"""
    task = create_and_enqueue_task(db, celery, payload)
    return TaskCreated(taskId=task.id, status=task.status)


@router.get("/task/{task_id}", response_model=TaskRead)
def get_task_endpoint(task_id: UUID, db: Annotated[Session, Depends(get_db)]) -> TaskRead:
    """根据任务 ID 查询单条任务详情。"""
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
    """分页查询任务记录，支持按功能类型、状态和关键词筛选。"""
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
    """请求取消任务，并通过 Redis cancel flag 通知后台 worker 停止生成。"""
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
    """订阅任务的 SSE 流式事件，用于实时返回模型输出和终态。"""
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
            """任务已经结束时，立即返回一个终态 SSE 事件。"""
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
        """任务仍在运行时，从 Redis Pub/Sub 转发实时 SSE 事件。"""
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
