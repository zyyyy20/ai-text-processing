from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.db.models import Task
from app.schemas.tasks import TaskStatus


def create_task(db: Session, function_type: str, input_text: str, params: dict) -> Task:
    task = Task(
        function_type=function_type,
        input_text=input_text,
        params=params,
        status=TaskStatus.PENDING.value,
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


def get_task(db: Session, task_id: UUID | str) -> Task | None:
    task_uuid = task_id if isinstance(task_id, UUID) else UUID(task_id)
    return db.get(Task, task_uuid)


def mark_task_status(
    db: Session, task: Task, status: TaskStatus | str, error_message: str | None = None
) -> Task:
    now = datetime.now(timezone.utc)
    status_value = status.value if isinstance(status, TaskStatus) else status
    task.status = status_value
    if error_message is not None:
        task.error_message = error_message
    if status_value == TaskStatus.RUNNING.value and task.started_at is None:
        task.started_at = now
    if status_value in {TaskStatus.DONE.value, TaskStatus.FAILED.value, TaskStatus.CANCELLED.value}:
        task.finished_at = now
    if status_value == TaskStatus.CANCELLED.value:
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


def list_tasks(
    db: Session,
    function_type: str | None,
    status: str | None,
    keyword: str | None,
    page: int,
    page_size: int,
) -> list[Task]:
    statement = select(Task)
    if function_type is not None:
        statement = statement.where(Task.function_type == function_type)
    if status is not None:
        statement = statement.where(Task.status == status)
    if keyword:
        pattern = f"%{keyword}%"
        statement = statement.where(
            or_(Task.input_text.ilike(pattern), Task.output_text.ilike(pattern))
        )

    offset = (page - 1) * page_size
    statement = statement.order_by(Task.created_at.desc()).offset(offset).limit(page_size)
    return db.scalars(statement).all()
