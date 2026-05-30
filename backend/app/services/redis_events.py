import json
from collections.abc import Iterator

import redis


TERMINAL_EVENTS = {"task_done", "task_failed", "task_cancelled"}


def event_channel(task_id: str) -> str:
    return f"task:{task_id}:events"


def format_sse(event: str, data: dict) -> str:
    compact = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    return f"event: {event}\ndata: {compact}\n\n"


def publish_event(redis_client: redis.Redis, task_id: str, event: str, data: dict) -> None:
    redis_client.publish(
        event_channel(task_id),
        json.dumps({"event": event, "data": data}, ensure_ascii=False),
    )


def subscribe_events(redis_client: redis.Redis, task_id: str) -> Iterator[str]:
    pubsub = redis_client.pubsub()
    pubsub.subscribe(event_channel(task_id))
    try:
        for message in pubsub.listen():
            if message["type"] != "message":
                continue
            raw_data = message["data"]
            if isinstance(raw_data, bytes):
                raw_data = raw_data.decode("utf-8")
            payload = json.loads(raw_data)
            yield format_sse(payload["event"], payload["data"])
            if payload["event"] in TERMINAL_EVENTS:
                break
    finally:
        pubsub.close()
