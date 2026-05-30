from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.api.routes import tasks
from app.db.repositories import create_task, mark_task_status
from app.main import app
from app.schemas.tasks import TaskStatus
from app.services.task_service import request_cancel


class FakeRedis:
    def __init__(self) -> None:
        self.set_calls: list[tuple[str, str, int | None]] = []

    def set(self, key: str, value: str, ex: int | None = None) -> None:
        self.set_calls.append((key, value, ex))


def test_request_cancel_marks_non_terminal_task_and_sets_redis_flag(db_session):
    redis_client = FakeRedis()
    task = create_task(
        db_session,
        function_type="translate",
        input_text="Hello",
        params={"from": "en", "to": "zh"},
    )

    cancelled = request_cancel(db_session, redis_client, task.id)

    assert cancelled.status == TaskStatus.CANCELLING.value
    assert redis_client.set_calls == [(f"cancel:{task.id}", "1", 120)]


def test_request_cancel_leaves_terminal_task_without_redis_flag(db_session):
    redis_client = FakeRedis()
    task = create_task(
        db_session,
        function_type="translate",
        input_text="Hello",
        params={"from": "en", "to": "zh"},
    )
    mark_task_status(db_session, task, TaskStatus.DONE)

    result = request_cancel(db_session, redis_client, task.id)

    assert result.status == TaskStatus.DONE.value
    assert redis_client.set_calls == []


def test_request_cancel_missing_task_raises_key_error(db_session):
    missing_id = uuid4()

    with pytest.raises(KeyError, match=str(missing_id)):
        request_cancel(db_session, FakeRedis(), missing_id)


def test_cancel_missing_task_returns_404_from_api(db_session):
    app.dependency_overrides[tasks.get_db] = lambda: db_session
    app.dependency_overrides[tasks.get_redis] = lambda: FakeRedis()
    try:
        response = TestClient(app).delete(f"/api/task/{uuid4()}")

        assert response.status_code == 404
        assert response.json() == {"detail": "Task not found"}
    finally:
        app.dependency_overrides.clear()
