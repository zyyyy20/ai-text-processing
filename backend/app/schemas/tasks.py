from datetime import datetime
from enum import Enum
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class TaskStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    CANCELLING = "cancelling"
    DONE = "done"
    FAILED = "failed"
    CANCELLED = "cancelled"


class TaskCreate(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    function_type: Literal["translate", "summarize"] = Field(alias="functionType")
    input_text: str = Field(alias="inputText")
    params: dict[str, Any] = Field(default_factory=dict)

    @field_validator("input_text")
    @classmethod
    def input_text_must_not_be_empty(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("inputText must not be empty")
        return stripped

    @model_validator(mode="after")
    def validate_params_for_function(self) -> "TaskCreate":
        if self.function_type == "translate":
            missing = {"from", "to"} - self.params.keys()
            if missing:
                raise ValueError("translate requires params.from and params.to")
            source_language = self.params["from"]
            target_language = self.params["to"]
            if source_language not in {"zh", "en"} or target_language not in {"zh", "en"}:
                raise ValueError("translate params.from and params.to must be zh or en")
            if source_language == target_language:
                raise ValueError("translate params.from and params.to must differ")

        if self.function_type == "summarize":
            max_points = self.params.get("maxPoints")
            if max_points is None:
                raise ValueError("summarize requires params.maxPoints")
            if type(max_points) is not int or not 1 <= max_points <= 10:
                raise ValueError("summarize params.maxPoints must be an integer from 1 to 10")

        return self


class TaskCreated(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    task_id: UUID = Field(alias="taskId")
    status: TaskStatus


class TaskRead(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: UUID
    function_type: str = Field(alias="functionType")
    input_text: str = Field(alias="inputText")
    params: dict[str, Any]
    status: TaskStatus
    output_text: str | None = Field(default=None, alias="outputText")
    error_message: str | None = Field(default=None, alias="errorMessage")
    latency_ms: int | None = Field(default=None, alias="latencyMs")
    created_at: datetime = Field(alias="createdAt")
    started_at: datetime | None = Field(default=None, alias="startedAt")
    finished_at: datetime | None = Field(default=None, alias="finishedAt")
    cancelled_at: datetime | None = Field(default=None, alias="cancelledAt")
