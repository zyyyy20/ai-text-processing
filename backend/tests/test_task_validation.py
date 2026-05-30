from uuid import UUID

import pytest
from pydantic import ValidationError

from app.db.repositories import create_task, get_task, list_tasks, mark_task_status, update_output
from app.schemas.tasks import TaskCreate, TaskCreated, TaskRead, TaskStatus


def test_translate_requires_language_params():
    task = TaskCreate(
        functionType="translate",
        inputText="  Hello  ",
        params={"from": "en", "to": "zh"},
    )

    assert task.function_type == "translate"
    assert task.input_text == "Hello"
    assert task.params["from"] == "en"
    assert task.params["to"] == "zh"


def test_summarize_requires_max_points():
    task = TaskCreate(
        functionType="summarize",
        inputText="Long text",
        params={"maxPoints": 3},
    )

    assert task.params["maxPoints"] == 3


def test_empty_input_is_rejected():
    with pytest.raises(ValidationError):
        TaskCreate(functionType="translate", inputText=" ", params={"from": "en", "to": "zh"})


@pytest.mark.parametrize(
    "params",
    [
        {"from": "ja", "to": "zh"},
        {"from": "en", "to": "fr"},
        {"from": "en", "to": "en"},
    ],
)
def test_translate_rejects_invalid_language_params(params):
    with pytest.raises(ValidationError):
        TaskCreate(functionType="translate", inputText="Hello", params=params)


@pytest.mark.parametrize("max_points", [0, 11, "3"])
def test_summarize_rejects_invalid_max_points(max_points):
    with pytest.raises(ValidationError):
        TaskCreate(
            functionType="summarize",
            inputText="Long text",
            params={"maxPoints": max_points},
        )


def test_task_status_values_are_explicit():
    assert [status.value for status in TaskStatus] == [
        "pending",
        "running",
        "cancelling",
        "done",
        "failed",
        "cancelled",
    ]


def test_task_created_uses_task_id_alias():
    task = TaskCreated(taskId="11111111-1111-1111-1111-111111111111", status="pending")

    assert str(task.task_id) == "11111111-1111-1111-1111-111111111111"
    assert task.model_dump(by_alias=True) == {
        "taskId": task.task_id,
        "status": TaskStatus.PENDING,
    }


def test_task_read_uses_spec_fields_and_aliases():
    task = TaskRead(
        id="11111111-1111-1111-1111-111111111111",
        functionType="translate",
        inputText="Hello",
        outputText="Hello zh",
        params={"from": "en", "to": "zh"},
        status="done",
        errorMessage=None,
        latencyMs=42,
        createdAt="2026-05-30T01:00:00Z",
        startedAt="2026-05-30T01:00:01Z",
        finishedAt="2026-05-30T01:00:02Z",
        cancelledAt=None,
    )

    dumped = task.model_dump(by_alias=True)

    assert set(dumped) == {
        "id",
        "functionType",
        "inputText",
        "outputText",
        "params",
        "status",
        "errorMessage",
        "latencyMs",
        "createdAt",
        "startedAt",
        "finishedAt",
        "cancelledAt",
    }
    assert dumped["errorMessage"] is None
    assert dumped["latencyMs"] == 42


def test_task_read_requires_output_text_string():
    with pytest.raises(ValidationError):
        TaskRead(
            id="11111111-1111-1111-1111-111111111111",
            functionType="translate",
            inputText="Hello",
            outputText=None,
            params={"from": "en", "to": "zh"},
            status="pending",
            createdAt="2026-05-30T01:00:00Z",
        )


def test_repository_sets_spec_status_metadata(db_session):
    task = create_task(
        db_session,
        function_type="translate",
        input_text="Hello",
        params={"from": "en", "to": "zh"},
    )

    assert isinstance(task.id, UUID)
    assert task.output_text == ""
    assert get_task(db_session, task.id) == task
    assert get_task(db_session, str(task.id)) == task

    running_task = mark_task_status(db_session, task, TaskStatus.RUNNING.value)
    assert running_task.started_at is not None

    done_task = update_output(db_session, running_task, "Hello zh")
    assert done_task.output_text == "Hello zh"
    assert done_task.status == TaskStatus.DONE.value
    assert done_task.error_message is None
    assert done_task.finished_at is not None


def test_repository_sets_error_and_cancel_metadata(db_session):
    task = create_task(
        db_session,
        function_type="translate",
        input_text="Hello",
        params={"from": "en", "to": "zh"},
    )

    failed_task = mark_task_status(db_session, task, TaskStatus.FAILED.value, error_message="boom")
    assert failed_task.error_message == "boom"
    assert failed_task.finished_at is not None

    cancelled_task = mark_task_status(db_session, failed_task, TaskStatus.CANCELLED)
    assert cancelled_task.finished_at is not None
    assert cancelled_task.cancelled_at is not None


def test_list_tasks_filters_and_paginates(db_session):
    first = create_task(
        db_session,
        function_type="translate",
        input_text="Alpha source",
        params={"from": "en", "to": "zh"},
    )
    second = create_task(
        db_session,
        function_type="summarize",
        input_text="Beta source",
        params={"maxPoints": 3},
    )
    third = create_task(
        db_session,
        function_type="translate",
        input_text="Gamma source",
        params={"from": "zh", "to": "en"},
    )
    update_output(db_session, third, "Needle output")
    mark_task_status(db_session, second, "failed", error_message="boom")

    assert list_tasks(db_session, "translate", None, "needle", 1, 10) == [third]
    assert list_tasks(db_session, None, "failed", None, 1, 10) == [second]
    assert list_tasks(db_session, None, None, None, 2, 1) == [second]
    assert get_task(db_session, first.id) == first
