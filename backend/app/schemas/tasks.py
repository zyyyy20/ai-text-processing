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
        if not value.strip():
            raise ValueError("inputText must not be empty")
        return value

    @model_validator(mode="after")
    def validate_params_for_function(self) -> "TaskCreate":
        if self.function_type == "translate":
            missing = {"from", "to"} - self.params.keys()
            if missing:
                raise ValueError("translate requires params.from and params.to")

        if self.function_type == "summarize" and "maxPoints" not in self.params:
            raise ValueError("summarize requires params.maxPoints")

        return self


class TaskCreated(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: UUID
    status: TaskStatus


class TaskRead(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: UUID
    function_type: str = Field(alias="functionType")
    input_text: str = Field(alias="inputText")
    params: dict[str, Any]
    status: TaskStatus
    output_text: str | None = Field(default=None, alias="outputText")
    error: str | None = None
    created_at: datetime = Field(alias="createdAt")
    updated_at: datetime = Field(alias="updatedAt")
