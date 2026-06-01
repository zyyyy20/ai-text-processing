import json
from collections.abc import Iterator
from typing import Any

import redis


TERMINAL_EVENTS = {"task_done", "task_failed", "task_cancelled"}
STREAM_MAXLEN = 1000
STREAM_BLOCK_MS = 30000
STREAM_COUNT = 10


def event_channel(task_id: str) -> str:
    """每个任务使用独立 Redis Stream，避免多个任务的 token 事件串到一起。"""
    return f"task:{task_id}:events"


def format_sse(event: str, data: dict) -> str:
    """把内部事件转换为 SSE 协议格式。

    浏览器 EventSource 依赖 `event:` 区分事件名，依赖 `data:` 接收 JSON 数据。
    末尾两个换行表示一个 SSE 事件结束。
    """
    compact = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    return f"event: {event}\ndata: {compact}\n\n"


def _decode_redis_value(value: Any) -> Any:
    if isinstance(value, bytes):
        return value.decode("utf-8")
    return value


def publish_event(redis_client: redis.Redis, task_id: str, event: str, data: dict) -> None:
    """worker 调用本函数写入事件，API 的 stream 接口会按需补读并转发给客户端。

    这里使用 Redis Streams，而不是 Pub/Sub：
    - Pub/Sub 只广播给当前在线订阅者，前端晚连会丢 token；
    - Streams 会短暂保存事件，SSE 连接从 `0-0` 开始读即可补齐已产生的事件。
    """
    redis_client.xadd(
        event_channel(task_id),
        {"payload": json.dumps({"event": event, "data": data}, ensure_ascii=False)},
        maxlen=STREAM_MAXLEN,
        approximate=True,
    )


def subscribe_events(redis_client: redis.Redis, task_id: str) -> Iterator[str]:
    """读取某个任务的 Redis Stream，并持续产出 SSE 字符串。

    FastAPI StreamingResponse 会消费这个生成器：
    1. 先从 `0-0` 开始读取，补发本任务已经写入 Stream 的历史事件；
    2. 读到最新 ID 后继续阻塞等待新事件；
    3. 收到 done/failed/cancelled 终态事件后结束，客户端连接自然关闭。
    """
    stream_name = event_channel(task_id)
    last_id: str = "0-0"

    while True:
        messages = redis_client.xread(
            {stream_name: last_id},
            block=STREAM_BLOCK_MS,
            count=STREAM_COUNT,
        )
        if not messages:
            continue

        for _stream, entries in messages:
            for message_id, fields in entries:
                last_id = _decode_redis_value(message_id)
                raw_data = fields.get("payload") or fields.get(b"payload")
                if raw_data is None:
                    continue

                payload = json.loads(_decode_redis_value(raw_data))
                yield format_sse(payload["event"], payload["data"])

                if payload["event"] in TERMINAL_EVENTS:
                    return
