import json
from collections.abc import Iterable

from app.services.prompts import build_messages
from app.services.redis_events import format_sse, subscribe_events
from app.workers.celery_app import celery_app


def test_translate_prompt_contains_language_direction():
    messages = build_messages("translate", "Hello", {"from": "en", "to": "zh"})

    assert messages[0]["role"] == "system"
    assert "English to Chinese" in messages[0]["content"]
    assert messages[1]["content"] == "Hello"


def test_summarize_prompt_contains_max_points():
    messages = build_messages("summarize", "Long text", {"maxPoints": 3})

    assert "no more than 3" in messages[0]["content"]
    assert messages[1]["content"] == "Long text"


def test_sse_format_uses_event_and_json_data():
    event = format_sse("token", {"text": "Hi"})

    assert event == 'event: token\ndata: {"text":"Hi"}\n\n'


class FakePubSub:
    def __init__(self, messages: Iterable[dict]):
        self.messages = list(messages)
        self.subscribed_to: str | None = None
        self.closed = False

    def subscribe(self, channel: str) -> None:
        self.subscribed_to = channel

    def listen(self):
        yield from self.messages

    def close(self) -> None:
        self.closed = True


class FakeRedis:
    def __init__(self, messages: Iterable[dict]):
        self.pubsub_instance = FakePubSub(messages)

    def pubsub(self) -> FakePubSub:
        return self.pubsub_instance


def redis_message(event: str, data: dict) -> dict:
    return {
        "type": "message",
        "data": json.dumps({"event": event, "data": data}, ensure_ascii=False),
    }


def test_subscribe_events_formats_messages_and_stops_on_terminal_event():
    redis_client = FakeRedis(
        [
            {"type": "subscribe", "data": 1},
            redis_message("token", {"text": "A"}),
            redis_message("task_done", {"status": "done"}),
            redis_message("token", {"text": "B"}),
        ]
    )

    events = list(subscribe_events(redis_client, "task-1"))

    assert redis_client.pubsub_instance.subscribed_to == "task:task-1:events"
    assert events == [
        'event: token\ndata: {"text":"A"}\n\n',
        'event: task_done\ndata: {"status":"done"}\n\n',
    ]
    assert redis_client.pubsub_instance.closed is True


def test_celery_app_includes_worker_task_module():
    assert "app.workers.tasks" in celery_app.conf.include
