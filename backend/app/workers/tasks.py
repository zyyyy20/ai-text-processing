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
        if _is_cancel_requested(db, redis_client, task_id):
            task = get_task(db, task_id)
            if task is not None:
                mark_task_status(db, task, TaskStatus.CANCELLED.value)
            publish_event(redis_client, task_id, "task_cancelled", {"status": "cancelled"})
            return

        task = get_task(db, task_id)
        if task is None:
            return
        if task.status == TaskStatus.CANCELLING.value:
            mark_task_status(db, task, TaskStatus.CANCELLED.value)
            publish_event(redis_client, task_id, "task_cancelled", {"status": "cancelled"})
            return

        mark_task_status(db, task, TaskStatus.RUNNING.value)
        publish_event(redis_client, task_id, "task_started", {"taskId": task_id, "status": "running"})
        messages = build_messages(task.function_type, task.input_text, task.params)

        async for chunk in stream_chat(messages):
            if redis_client.get(f"cancel:{task_id}") == "1":
                task = get_task(db, task_id)
                if task is not None:
                    mark_task_status(db, task, TaskStatus.CANCELLED.value)
                publish_event(redis_client, task_id, "task_cancelled", {"status": "cancelled"})
                return
            output_parts.append(chunk)
            publish_event(redis_client, task_id, "token", {"text": chunk})

        task = get_task(db, task_id)
        if task is None:
            return
        output_text = "".join(output_parts)
        update_output(db, task, output_text)
        task.latency_ms = int((datetime.now(timezone.utc) - started_at).total_seconds() * 1000)
        db.commit()
        mark_task_status(db, task, TaskStatus.DONE.value)
        publish_event(redis_client, task_id, "task_done", {"status": "done", "latencyMs": task.latency_ms})
    except Exception as exc:
        task = get_task(db, task_id)
        if task is not None:
            mark_task_status(db, task, TaskStatus.FAILED.value, str(exc))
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
