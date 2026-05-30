import json
from collections.abc import Iterable

from fastapi.testclient import TestClient

from app.api.routes import tasks
from app.db.repositories import create_task, mark_task_status
from app.main import app
from app.schemas.tasks import TaskStatus
from app.services.deepseek_client import _extract_delta
from app.services.prompts import build_messages
from app.services.redis_events import format_sse, subscribe_events
from app.workers.celery_app import celery_app
from app.workers.tasks import _cancel_if_requested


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


def test_extract_delta_reads_openai_compatible_chunk():
    raw = json.dumps({"choices": [{"delta": {"content": "hello"}}]})

    assert _extract_delta(raw) == "hello"


def test_stream_endpoint_returns_404_for_missing_task(db_session):
    app.dependency_overrides[tasks.get_db] = lambda: db_session
    app.dependency_overrides[tasks.get_redis] = lambda: FakeRedis([])
    try:
        response = TestClient(app).get("/api/task/11111111-1111-1111-1111-111111111111/stream")

        assert response.status_code == 404
    finally:
        app.dependency_overrides.clear()


def test_stream_endpoint_replays_terminal_done_event(db_session):
    task = create_task(
        db_session,
        function_type="translate",
        input_text="Hello",
        params={"from": "en", "to": "zh"},
    )
    task.latency_ms = 12
    db_session.commit()
    mark_task_status(db_session, task, TaskStatus.DONE.value)
    app.dependency_overrides[tasks.get_db] = lambda: db_session
    app.dependency_overrides[tasks.get_redis] = lambda: FakeRedis([])
    try:
        response = TestClient(app).get(f"/api/task/{task.id}/stream")

        assert response.status_code == 200
        assert response.text == 'event: task_done\ndata: {"status":"done","latencyMs":12}\n\n'
    finally:
        app.dependency_overrides.clear()


class FakeWorkerRedis:
    def __init__(self, cancel_value: str | None):
        self.cancel_value = cancel_value
        self.published: list[tuple[str, str]] = []

    def get(self, key: str) -> str | None:
        return self.cancel_value

    def publish(self, channel: str, payload: str) -> None:
        self.published.append((channel, payload))


def test_cancel_if_requested_marks_task_cancelled_and_publishes_event(db_session):
    task = create_task(
        db_session,
        function_type="translate",
        input_text="Hello",
        params={"from": "en", "to": "zh"},
    )
    redis_client = FakeWorkerRedis("1")

    assert _cancel_if_requested(db_session, redis_client, str(task.id)) is True

    db_session.refresh(task)
    assert task.status == TaskStatus.CANCELLED.value
    assert redis_client.published[0][0] == f"task:{task.id}:events"
    assert json.loads(redis_client.published[0][1]) == {
        "event": "task_cancelled",
        "data": {"status": "cancelled"},
    }
