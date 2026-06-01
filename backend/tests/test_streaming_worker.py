import json
from collections.abc import Iterable
import asyncio

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.api.routes import tasks
from app.db.models import Base
from app.db.repositories import create_task, mark_task_status
from app.main import app
from app.schemas.tasks import TaskStatus
from app.services.deepseek_client import _extract_delta
from app.services.prompts import build_messages
from app.services.redis_events import format_sse, subscribe_events
from app.workers.celery_app import celery_app
from app.workers import tasks as worker_tasks
from app.workers.tasks import _cancel_if_requested, _run_ai_task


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


class FakeRedis:
    def __init__(self, messages: Iterable[tuple[str | bytes, dict]]):
        self.messages = list(messages)
        self.xread_calls: list[dict] = []
        self.closed = False

    def xread(self, streams: dict, block: int, count: int):
        self.xread_calls.append({"streams": streams, "block": block, "count": count})
        if not self.messages:
            return []
        message_id, fields = self.messages.pop(0)
        stream_name = next(iter(streams.keys()))
        return [(stream_name, [(message_id, fields)])]

    def close(self) -> None:
        self.closed = True


def redis_stream_entry(message_id: str, event: str, data: dict) -> tuple[str, dict]:
    return (
        message_id,
        {"payload": json.dumps({"event": event, "data": data}, ensure_ascii=False)},
    )


def test_subscribe_events_replays_stream_entries_and_stops_on_terminal_event():
    redis_client = FakeRedis(
        [
            redis_stream_entry("1-0", "token", {"text": "A"}),
            redis_stream_entry("2-0", "task_done", {"status": "done"}),
            redis_stream_entry("3-0", "token", {"text": "B"}),
        ]
    )

    events = list(subscribe_events(redis_client, "task-1"))

    assert redis_client.xread_calls == [
        {"streams": {"task:task-1:events": "0-0"}, "block": 30000, "count": 10},
        {"streams": {"task:task-1:events": "1-0"}, "block": 30000, "count": 10},
    ]
    assert events == [
        'event: token\ndata: {"text":"A"}\n\n',
        'event: task_done\ndata: {"status":"done"}\n\n',
    ]


def test_subscribe_events_handles_byte_payloads_from_redis_stream():
    redis_client = FakeRedis(
        [
            (
                b"1-0",
                {
                    b"payload": json.dumps(
                        {"event": "task_cancelled", "data": {"status": "cancelled"}}
                    ).encode()
                },
            )
        ]
    )

    events = list(subscribe_events(redis_client, "task-1"))

    assert events == ['event: task_cancelled\ndata: {"status":"cancelled"}\n\n']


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
        self.stream_entries: list[tuple[str, dict, int, bool]] = []

    def get(self, key: str) -> str | None:
        return self.cancel_value

    def xadd(self, name: str, fields: dict, maxlen: int, approximate: bool) -> None:
        self.stream_entries.append((name, fields, maxlen, approximate))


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
    assert redis_client.stream_entries[0][0] == f"task:{task.id}:events"
    assert json.loads(redis_client.stream_entries[0][1]["payload"]) == {
        "event": "task_cancelled",
        "data": {"status": "cancelled"},
    }
    assert redis_client.stream_entries[0][2:] == (1000, True)


def test_worker_honors_cancel_after_stream_exhaustion(monkeypatch, tmp_path):
    database_path = tmp_path / "worker.db"
    engine = create_engine(f"sqlite:///{database_path}")
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)
    setup_db = TestingSessionLocal()
    task = create_task(
        setup_db,
        function_type="translate",
        input_text="Hello",
        params={"from": "en", "to": "zh"},
    )
    setup_db.close()

    class RaceRedis(FakeWorkerRedis):
        def __init__(self):
            super().__init__(None)
            self.get_calls = 0
            self.closed = False

        @classmethod
        def from_url(cls, *_args, **_kwargs):
            return redis_client

        def get(self, key: str) -> str | None:
            self.get_calls += 1
            return "1" if self.get_calls >= 2 else None

        def close(self) -> None:
            self.closed = True

    redis_client = RaceRedis()

    async def fake_stream_chat(_messages):
        yield "final"

    monkeypatch.setattr(worker_tasks, "SessionLocal", TestingSessionLocal)
    monkeypatch.setattr(worker_tasks.redis, "Redis", RaceRedis)
    monkeypatch.setattr(worker_tasks, "stream_chat", fake_stream_chat)

    asyncio.run(_run_ai_task(str(task.id)))

    verify_db = TestingSessionLocal()
    try:
        verify_task = verify_db.get(type(task), task.id)
        assert verify_task.status == TaskStatus.CANCELLED.value
        assert verify_task.output_text == ""
        assert any(
            "task_cancelled" in fields["payload"]
            for _stream, fields, _maxlen, _approximate in redis_client.stream_entries
        )
        assert not any(
            "task_done" in fields["payload"]
            for _stream, fields, _maxlen, _approximate in redis_client.stream_entries
        )
        assert redis_client.closed is True
    finally:
        verify_db.close()
        Base.metadata.drop_all(bind=engine)


def test_live_stream_endpoint_owns_and_closes_redis_client(monkeypatch, db_session):
    task = create_task(
        db_session,
        function_type="translate",
        input_text="Hello",
        params={"from": "en", "to": "zh"},
    )
    redis_client = FakeRedis([redis_stream_entry("1-0", "task_cancelled", {"status": "cancelled"})])

    class RedisFactory:
        @classmethod
        def from_url(cls, *_args, **_kwargs):
            return redis_client

    monkeypatch.setattr(tasks.redis, "Redis", RedisFactory)
    app.dependency_overrides[tasks.get_db] = lambda: db_session
    try:
        response = TestClient(app).get(f"/api/task/{task.id}/stream")

        assert response.status_code == 200
        assert response.text == 'event: task_cancelled\ndata: {"status":"cancelled"}\n\n'
        assert redis_client.closed is True
    finally:
        app.dependency_overrides.clear()
