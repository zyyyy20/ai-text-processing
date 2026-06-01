import asyncio
from datetime import datetime, timezone

import redis

from app.core.config import settings
from app.db.repositories import get_task, mark_task_status, update_output
from app.db.session import SessionLocal
from app.schemas.tasks import TaskStatus
from app.services.deepseek_client import stream_chat
from app.services.prompts import build_messages
from app.services.redis_events import publish_event
from app.workers.celery_app import celery_app


@celery_app.task(name="app.workers.tasks.run_ai_task")
def run_ai_task(task_id: str) -> None:
    asyncio.run(_run_ai_task(task_id))


async def _run_ai_task(task_id: str) -> None:
    redis_client = redis.Redis.from_url(settings.redis_url, decode_responses=True)
    db = SessionLocal()
    output_parts: list[str] = []
    started_at = datetime.now(timezone.utc)

    try:
        if _cancel_if_requested(db, redis_client, task_id):
            return

        task = get_task(db, task_id)
        if task is None:
            return
        if task.status == TaskStatus.CANCELLING.value:
            mark_task_status(db, task, TaskStatus.CANCELLED.value)
            # 如果任务在 worker 开始前就被取消，也要发布终态事件，让已连接的 SSE 客户端停止等待。
            publish_event(redis_client, task_id, "task_cancelled", {"status": "cancelled"})
            return

        mark_task_status(db, task, TaskStatus.RUNNING.value)
        # 通知 SSE 客户端：任务已经从 pending 进入 running，前端状态条会随之更新。
        publish_event(redis_client, task_id, "task_started", {"taskId": task_id, "status": "running"})
        messages = build_messages(task.function_type, task.input_text, task.params)

        async for chunk in stream_chat(messages):
            if _cancel_if_requested(db, redis_client, task_id):
                return
            output_parts.append(chunk)
            # DeepSeek 每返回一段 token，就立即写入 Redis Stream；API stream 接口会转成 SSE 给前端。
            publish_event(redis_client, task_id, "token", {"text": chunk})

        if _cancel_if_requested(db, redis_client, task_id):
            return

        task = get_task(db, task_id)
        if task is None:
            return
        output_text = "".join(output_parts)
        update_output(db, task, output_text)
        task.latency_ms = int((datetime.now(timezone.utc) - started_at).total_seconds() * 1000)
        db.commit()
        mark_task_status(db, task, TaskStatus.DONE.value)
        # 终态事件会让 subscribe_events 退出循环，前端收到后关闭 EventSource。
        publish_event(redis_client, task_id, "task_done", {"status": "done", "latencyMs": task.latency_ms})
    except Exception as exc:
        task = get_task(db, task_id)
        if task is not None:
            mark_task_status(db, task, TaskStatus.FAILED.value, str(exc))
        # 失败也走同一条 SSE 链路，前端会展示 error 并关闭连接。
        publish_event(redis_client, task_id, "task_failed", {"status": "failed", "error": str(exc)})
    finally:
        redis_client.close()
        db.close()


def _is_cancel_requested(db, redis_client: redis.Redis, task_id: str) -> bool:
    if redis_client.get(f"cancel:{task_id}") == "1":
        return True
    db.expire_all()
    task = get_task(db, task_id)
    return task is not None and task.status == TaskStatus.CANCELLING.value


def _cancel_if_requested(db, redis_client: redis.Redis, task_id: str) -> bool:
    if not _is_cancel_requested(db, redis_client, task_id):
        return False
    task = get_task(db, task_id)
    if task is not None:
        mark_task_status(db, task, TaskStatus.CANCELLED.value)
    # 取消是终态事件，stream 接口收到后会结束 SSE 响应。
    publish_event(redis_client, task_id, "task_cancelled", {"status": "cancelled"})
    return True
