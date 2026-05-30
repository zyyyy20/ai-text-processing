from collections.abc import Sequence
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Task
from app.schemas.tasks import TaskCreate, TaskStatus


def create_task(db: Session, task_create: TaskCreate) -> Task:
    task = Task(
        function_type=task_create.function_type,
        input_text=task_create.input_text,
        params=task_create.params,
        status=TaskStatus.PENDING.value,
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


def get_task(db: Session, task_id: UUID | str) -> Task | None:
    return db.get(Task, str(task_id))


def mark_task_status(
    db: Session, task: Task, status: TaskStatus, error_message: str | None = None
) -> Task:
    now = datetime.now(timezone.utc)
    task.status = status.value
    if error_message is not None:
        task.error_message = error_message
    if status == TaskStatus.RUNNING and task.started_at is None:
        task.started_at = now
    if status in {TaskStatus.DONE, TaskStatus.FAILED, TaskStatus.CANCELLED}:
        task.finished_at = now
    if status == TaskStatus.CANCELLED:
        task.cancelled_at = now
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


def update_output(db: Session, task: Task, output_text: str) -> Task:
    task.output_text = output_text
    task.status = TaskStatus.DONE.value
    task.error_message = None
    task.finished_at = datetime.now(timezone.utc)
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


def list_tasks(db: Session, limit: int = 100, offset: int = 0) -> Sequence[Task]:
    statement = select(Task).order_by(Task.created_at.desc()).offset(offset).limit(limit)
    return db.scalars(statement).all()
