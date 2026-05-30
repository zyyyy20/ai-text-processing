import pytest
from pydantic import ValidationError

from app.schemas.tasks import TaskCreate, TaskStatus


def test_translate_requires_language_params():
    task = TaskCreate(
        functionType="translate",
        inputText="Hello",
        params={"from": "en", "to": "zh"},
    )

    assert task.function_type == "translate"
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


def test_task_status_values_are_explicit():
    assert [status.value for status in TaskStatus] == [
        "pending",
        "running",
        "cancelling",
        "done",
        "failed",
        "cancelled",
    ]
