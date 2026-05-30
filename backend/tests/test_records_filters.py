from fastapi.testclient import TestClient

from app.api.routes import tasks
from app.db.repositories import create_task, mark_task_status, update_output
from app.main import app


class FakeCelery:
    def __init__(self) -> None:
        self.sent_tasks: list[tuple[str, list[str]]] = []

    def send_task(self, name: str, args: list[str]) -> None:
        self.sent_tasks.append((name, args))


def test_task_creation_enqueues_and_records_can_filter_by_api(db_session):
    celery_app = FakeCelery()
    app.dependency_overrides[tasks.get_db] = lambda: db_session
    app.dependency_overrides[tasks.get_celery_app] = lambda: celery_app
    try:
        client = TestClient(app)

        create_response = client.post(
            "/api/task",
            json={
                "functionType": "translate",
                "inputText": " Alpha source ",
                "params": {"from": "en", "to": "zh"},
            },
        )

        assert create_response.status_code == 200
        created = create_response.json()
        assert created["status"] == "pending"
        assert len(celery_app.sent_tasks) == 1
        assert celery_app.sent_tasks[0] == (
            "app.workers.tasks.run_ai_task",
            [created["taskId"]],
        )

        failed = create_task(
            db_session,
            function_type="summarize",
            input_text="Beta source",
            params={"maxPoints": 3},
        )
        mark_task_status(db_session, failed, "failed", error_message="boom")
        done = create_task(
            db_session,
            function_type="translate",
            input_text="Gamma source",
            params={"from": "zh", "to": "en"},
        )
        update_output(db_session, done, "Needle output")

        response = client.get(
            "/api/tasks",
            params={"functionType": "translate", "status": "done", "keyword": "needle"},
        )

        assert response.status_code == 200
        body = response.json()
        assert [item["id"] for item in body] == [str(done.id)]
        assert body[0]["functionType"] == "translate"
        assert body[0]["outputText"] == "Needle output"
    finally:
        app.dependency_overrides.clear()
