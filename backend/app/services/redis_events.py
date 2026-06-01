import json
from collections.abc import Iterator

import redis


TERMINAL_EVENTS = {"task_done", "task_failed", "task_cancelled"}


def event_channel(task_id: str) -> str:
    """每个任务使用独立频道，避免多个任务的 token 事件串到一起。"""
    return f"task:{task_id}:events"


def format_sse(event: str, data: dict) -> str:
    """把内部事件转换为 SSE 协议格式。

    浏览器 EventSource 依赖 `event:` 区分事件名，依赖 `data:` 接收 JSON 数据。
    末尾两个换行表示一个 SSE 事件结束。
    """
    compact = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    return f"event: {event}\ndata: {compact}\n\n"


def publish_event(redis_client: redis.Redis, task_id: str, event: str, data: dict) -> None:
    """worker 调用本函数发布事件，API 的 stream 接口会订阅并转发给客户端。"""
    redis_client.publish(
        event_channel(task_id),
        json.dumps({"event": event, "data": data}, ensure_ascii=False),
    )


def subscribe_events(redis_client: redis.Redis, task_id: str) -> Iterator[str]:
    """订阅某个任务的 Redis 频道，并持续产出 SSE 字符串。

    这个生成器被 FastAPI StreamingResponse 消费：
    Redis Pub/Sub 收到一条 message，就 yield 一条 SSE；
    收到终态事件后 break，客户端连接自然结束。
    """
    pubsub = redis_client.pubsub()
    pubsub.subscribe(event_channel(task_id))
    try:
        for message in pubsub.listen():
            # Redis 订阅时会先收到 subscribe 等控制消息，只有 message 才是 worker 发来的业务事件。
            if message["type"] != "message":
                continue
            raw_data = message["data"]
            if isinstance(raw_data, bytes):
                raw_data = raw_data.decode("utf-8")
            payload = json.loads(raw_data)
            yield format_sse(payload["event"], payload["data"])
            # done/failed/cancelled 之后不会再有 token，及时关闭 Pub/Sub 和 SSE 连接。
            if payload["event"] in TERMINAL_EVENTS:
                break
    finally:
        pubsub.close()
