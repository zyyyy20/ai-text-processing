# AI Text Processing App Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the confirmed AI text processing app with React, FastAPI, PostgreSQL, Redis, Celery, DeepSeek streaming, CLI access, Agent skill documentation, and Docker Compose.

**Architecture:** FastAPI owns request validation, task records, cancellation, and SSE forwarding. Celery Workers call DeepSeek, publish token events through Redis, and persist final task state in PostgreSQL. React and the Python CLI both create tasks through the API and consume the same streaming endpoint.

**Tech Stack:** React, TypeScript, Vite, FastAPI, SQLAlchemy, Alembic, PostgreSQL, Redis, Celery, httpx, pytest, Vitest, Playwright, Python click, Docker Compose.

---

## Scope Check

This plan covers one integrated product. Although it spans multiple subsystems, each task is ordered so the repository remains runnable after every major milestone:

1. Project skeleton and tooling.
2. Backend domain, database, and API.
3. Celery, Redis streaming bridge, DeepSeek integration, and cancellation.
4. CLI.
5. Frontend.
6. Docker, docs, skill, and verification.

## File Map

Create this structure:

```text
ai-text-processing/
  backend/
    app/
      __init__.py
      main.py
      core/config.py
      db/session.py
      db/models.py
      db/repositories.py
      schemas/functions.py
      schemas/tasks.py
      services/functions.py
      services/prompts.py
      services/task_service.py
      services/redis_events.py
      services/deepseek_client.py
      workers/celery_app.py
      workers/tasks.py
      api/routes/functions.py
      api/routes/tasks.py
    alembic.ini
    alembic/env.py
    alembic/versions/0001_create_tasks.py
    tests/
      conftest.py
      test_functions_api.py
      test_task_validation.py
      test_records_filters.py
      test_cancellation.py
      test_sse_format.py
    pyproject.toml
    Dockerfile
  cli/
    ai_app_cli/__init__.py
    ai_app_cli/main.py
    tests/test_cli.py
    pyproject.toml
  frontend/
    index.html
    package.json
    tsconfig.json
    vite.config.ts
    src/
      main.tsx
      App.tsx
      api/client.ts
      api/sse.ts
      components/Layout.tsx
      components/TaskStatusBar.tsx
      components/ResultStream.tsx
      pages/FunctionListPage.tsx
      pages/TranslatePage.tsx
      pages/SummarizePage.tsx
      pages/RecordsPage.tsx
      styles.css
      types.ts
    tests/
      taskApi.test.ts
      pages.test.tsx
    Dockerfile
  docs/
    api.md
    demo.md
    screenshots/.gitkeep
  spec/
    product-design.md
  agent.md
  skill.md
  docker-compose.yml
  .env.example
  README.md
```

`docs/superpowers/specs/2026-05-30-ai-text-processing-product-design.md` remains the source design record. `spec/product-design.md` will be a short reviewer-facing copy linked from `README.md`.

---

## Task 1: Repository Scaffold And Tooling

**Files:**
- Create: `backend/pyproject.toml`
- Create: `cli/pyproject.toml`
- Create: `frontend/package.json`
- Create: `.env.example`
- Modify: `.gitignore`

- [ ] **Step 1: Create backend Python package config**

Add `backend/pyproject.toml`:

```toml
[project]
name = "ai-text-processing-backend"
version = "0.1.0"
requires-python = ">=3.11"
dependencies = [
  "fastapi>=0.115.0",
  "uvicorn[standard]>=0.30.0",
  "sqlalchemy>=2.0.0",
  "psycopg[binary]>=3.2.0",
  "alembic>=1.13.0",
  "pydantic-settings>=2.5.0",
  "redis>=5.0.0",
  "celery>=5.4.0",
  "httpx>=0.27.0",
  "sse-starlette>=2.1.0"
]

[project.optional-dependencies]
dev = [
  "pytest>=8.0.0",
  "pytest-asyncio>=0.23.0",
  "ruff>=0.6.0"
]

[tool.pytest.ini_options]
pythonpath = ["."]
asyncio_mode = "auto"

[tool.ruff]
line-length = 100
```

- [ ] **Step 2: Create CLI package config**

Add `cli/pyproject.toml`:

```toml
[project]
name = "ai-app-cli"
version = "0.1.0"
requires-python = ">=3.11"
dependencies = [
  "click>=8.1.0",
  "httpx>=0.27.0"
]

[project.scripts]
ai-app = "ai_app_cli.main:cli"

[project.optional-dependencies]
dev = [
  "pytest>=8.0.0",
  "respx>=0.21.0"
]

[tool.pytest.ini_options]
pythonpath = ["."]
```

- [ ] **Step 3: Create frontend package config**

Add `frontend/package.json`:

```json
{
  "name": "ai-text-processing-frontend",
  "version": "0.1.0",
  "private": true,
  "type": "module",
  "scripts": {
    "dev": "vite --host 0.0.0.0",
    "build": "tsc && vite build",
    "test": "vitest run",
    "lint": "tsc --noEmit"
  },
  "dependencies": {
    "@vitejs/plugin-react": "^5.0.0",
    "vite": "^7.0.0",
    "typescript": "^5.6.0",
    "react": "^19.0.0",
    "react-dom": "^19.0.0",
    "lucide-react": "^0.468.0"
  },
  "devDependencies": {
    "@testing-library/jest-dom": "^6.6.0",
    "@testing-library/react": "^16.0.0",
    "@types/react": "^19.0.0",
    "@types/react-dom": "^19.0.0",
    "jsdom": "^25.0.0",
    "vitest": "^3.0.0"
  }
}
```

- [ ] **Step 4: Create environment template**

Add `.env.example`:

```env
DEEPSEEK_API_KEY=
DEEPSEEK_BASE_URL=https://api.deepseek.com
DEEPSEEK_MODEL=deepseek-chat
DATABASE_URL=postgresql+psycopg://ai_app:ai_app@postgres:5432/ai_app
REDIS_URL=redis://redis:6379/0
CELERY_BROKER_URL=redis://redis:6379/1
CELERY_RESULT_BACKEND=redis://redis:6379/2
TASK_TIMEOUT_SECONDS=120
VITE_API_BASE_URL=http://localhost:8000
AI_APP_API_BASE_URL=http://localhost:8000
```

- [ ] **Step 5: Run scaffold checks**

Run:

```powershell
git status --short
```

Expected: new files listed under `backend/`, `cli/`, `frontend/`, plus `.env.example`.

- [ ] **Step 6: Commit scaffold**

Run:

```powershell
git add backend/pyproject.toml cli/pyproject.toml frontend/package.json .env.example .gitignore
git commit -m "chore: scaffold project tooling"
```

---

## Task 2: Backend Domain, Config, And Database Model

**Files:**
- Create: `backend/app/core/config.py`
- Create: `backend/app/db/session.py`
- Create: `backend/app/db/models.py`
- Create: `backend/app/db/repositories.py`
- Create: `backend/app/schemas/tasks.py`
- Create: `backend/tests/test_task_validation.py`
- Create: `backend/tests/conftest.py`

- [ ] **Step 1: Write validation tests**

Add `backend/tests/test_task_validation.py`:

```python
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
```

- [ ] **Step 2: Run validation test and confirm failure**

Run:

```powershell
cd backend
python -m pytest tests/test_task_validation.py -v
```

Expected: FAIL because `app.schemas.tasks` does not exist.

- [ ] **Step 3: Implement task schemas**

Add `backend/app/schemas/tasks.py`:

```python
from datetime import datetime
from enum import Enum
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class TaskStatus(str, Enum):
    pending = "pending"
    running = "running"
    cancelling = "cancelling"
    done = "done"
    failed = "failed"
    cancelled = "cancelled"


class TaskCreate(BaseModel):
    function_type: Literal["translate", "summarize"] = Field(alias="functionType")
    input_text: str = Field(alias="inputText", min_length=1)
    params: dict[str, Any] = Field(default_factory=dict)

    model_config = ConfigDict(populate_by_name=True)

    @field_validator("input_text")
    @classmethod
    def input_text_must_not_be_blank(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("inputText must not be blank")
        return stripped

    @model_validator(mode="after")
    def validate_params(self) -> "TaskCreate":
        if self.function_type == "translate":
            if self.params.get("from") not in {"zh", "en"}:
                raise ValueError("translate params.from must be zh or en")
            if self.params.get("to") not in {"zh", "en"}:
                raise ValueError("translate params.to must be zh or en")
            if self.params.get("from") == self.params.get("to"):
                raise ValueError("translate params.from and params.to must differ")
        if self.function_type == "summarize":
            max_points = self.params.get("maxPoints")
            if not isinstance(max_points, int) or max_points < 1 or max_points > 10:
                raise ValueError("summarize params.maxPoints must be an integer from 1 to 10")
        return self


class TaskCreated(BaseModel):
    task_id: UUID = Field(alias="taskId")
    status: TaskStatus

    model_config = ConfigDict(populate_by_name=True)


class TaskRead(BaseModel):
    id: UUID
    function_type: str = Field(alias="functionType")
    input_text: str = Field(alias="inputText")
    output_text: str = Field(alias="outputText")
    params: dict[str, Any]
    status: TaskStatus
    error_message: str | None = Field(alias="errorMessage")
    latency_ms: int | None = Field(alias="latencyMs")
    created_at: datetime = Field(alias="createdAt")
    started_at: datetime | None = Field(alias="startedAt")
    finished_at: datetime | None = Field(alias="finishedAt")
    cancelled_at: datetime | None = Field(alias="cancelledAt")

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)
```

- [ ] **Step 4: Implement config**

Add `backend/app/core/config.py`:

```python
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    deepseek_api_key: str = Field(default="", alias="DEEPSEEK_API_KEY")
    deepseek_base_url: str = Field(default="https://api.deepseek.com", alias="DEEPSEEK_BASE_URL")
    deepseek_model: str = Field(default="deepseek-chat", alias="DEEPSEEK_MODEL")
    database_url: str = Field(alias="DATABASE_URL")
    redis_url: str = Field(alias="REDIS_URL")
    celery_broker_url: str = Field(alias="CELERY_BROKER_URL")
    celery_result_backend: str = Field(alias="CELERY_RESULT_BACKEND")
    task_timeout_seconds: int = Field(default=120, alias="TASK_TIMEOUT_SECONDS")

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
```

- [ ] **Step 5: Implement SQLAlchemy model and session**

Add `backend/app/db/models.py`:

```python
import uuid
from datetime import datetime

from sqlalchemy import JSON, DateTime, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Task(Base):
    __tablename__ = "tasks"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    function_type: Mapped[str] = mapped_column(String(32), index=True)
    input_text: Mapped[str] = mapped_column(Text)
    output_text: Mapped[str] = mapped_column(Text, default="")
    params: Mapped[dict] = mapped_column(JSON().with_variant(JSONB, "postgresql"), default=dict)
    status: Mapped[str] = mapped_column(String(32), index=True, default="pending")
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    latency_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
```

Add `backend/app/db/session.py`:

```python
from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings

engine = create_engine(settings.database_url, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

- [ ] **Step 6: Implement repository helpers**

Add `backend/app/db/repositories.py`:

```python
from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.db.models import Task


def create_task(db: Session, function_type: str, input_text: str, params: dict) -> Task:
    task = Task(function_type=function_type, input_text=input_text, params=params, status="pending")
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


def get_task(db: Session, task_id: UUID) -> Task | None:
    return db.get(Task, task_id)


def mark_task_status(db: Session, task: Task, status: str, error_message: str | None = None) -> Task:
    now = datetime.now(UTC)
    task.status = status
    if status == "running":
        task.started_at = now
    if status in {"done", "failed", "cancelled"}:
        task.finished_at = now
    if status == "cancelled":
        task.cancelled_at = now
    if error_message:
        task.error_message = error_message
    db.commit()
    db.refresh(task)
    return task


def update_output(db: Session, task: Task, output_text: str) -> Task:
    task.output_text = output_text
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
    statement = select(Task).order_by(Task.created_at.desc())
    if function_type:
        statement = statement.where(Task.function_type == function_type)
    if status:
        statement = statement.where(Task.status == status)
    if keyword:
        pattern = f"%{keyword}%"
        statement = statement.where(or_(Task.input_text.ilike(pattern), Task.output_text.ilike(pattern)))
    statement = statement.offset((page - 1) * page_size).limit(page_size)
    return list(db.scalars(statement))
```

- [ ] **Step 7: Run validation tests**

Run:

```powershell
cd backend
python -m pytest tests/test_task_validation.py -v
```

Expected: PASS.

- [ ] **Step 8: Commit backend domain**

Run:

```powershell
git add backend/app backend/tests
git commit -m "feat: add backend task domain"
```

---

## Task 3: Database Migration

**Files:**
- Create: `backend/alembic.ini`
- Create: `backend/alembic/env.py`
- Create: `backend/alembic/versions/0001_create_tasks.py`

- [ ] **Step 1: Create Alembic config**

Add `backend/alembic.ini`:

```ini
[alembic]
script_location = alembic
prepend_sys_path = .

[loggers]
keys = root,sqlalchemy,alembic

[handlers]
keys = console

[formatters]
keys = generic

[logger_root]
level = WARN
handlers = console

[logger_sqlalchemy]
level = WARN
handlers =
qualname = sqlalchemy.engine

[logger_alembic]
level = INFO
handlers =
qualname = alembic

[handler_console]
class = StreamHandler
args = (sys.stderr,)
level = NOTSET
formatter = generic

[formatter_generic]
format = %(levelname)-5.5s [%(name)s] %(message)s
```

- [ ] **Step 2: Create Alembic env**

Add `backend/alembic/env.py`:

```python
from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

from app.core.config import settings
from app.db.models import Base

config = context.config
config.set_main_option("sqlalchemy.url", settings.database_url)

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    context.configure(url=settings.database_url, target_metadata=target_metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
```

- [ ] **Step 3: Create migration**

Add `backend/alembic/versions/0001_create_tasks.py`:

```python
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0001_create_tasks"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "tasks",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("function_type", sa.String(length=32), nullable=False),
        sa.Column("input_text", sa.Text(), nullable=False),
        sa.Column("output_text", sa.Text(), nullable=False, server_default=""),
        sa.Column("params", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="pending"),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("latency_ms", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("cancelled_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_tasks_function_type", "tasks", ["function_type"])
    op.create_index("ix_tasks_status", "tasks", ["status"])
    op.create_index("ix_tasks_created_at", "tasks", ["created_at"])


def downgrade() -> None:
    op.drop_index("ix_tasks_created_at", table_name="tasks")
    op.drop_index("ix_tasks_status", table_name="tasks")
    op.drop_index("ix_tasks_function_type", table_name="tasks")
    op.drop_table("tasks")
```

- [ ] **Step 4: Validate migration syntax**

Run:

```powershell
cd backend
python -m compileall app alembic
```

Expected: compilation succeeds.

- [ ] **Step 5: Commit migration**

Run:

```powershell
git add backend/alembic.ini backend/alembic
git commit -m "feat: add task database migration"
```

---

## Task 4: Functions API And FastAPI App

**Files:**
- Create: `backend/app/main.py`
- Create: `backend/app/schemas/functions.py`
- Create: `backend/app/services/functions.py`
- Create: `backend/app/api/routes/functions.py`
- Create: `backend/tests/test_functions_api.py`

- [ ] **Step 1: Write functions API test**

Add `backend/tests/test_functions_api.py`:

```python
from fastapi.testclient import TestClient

from app.main import app


def test_functions_api_returns_three_functions():
    response = TestClient(app).get("/api/functions")

    assert response.status_code == 200
    body = response.json()
    ids = [item["id"] for item in body["functions"]]
    assert ids == ["translate_zh_en", "translate_en_zh", "summarize"]
```

- [ ] **Step 2: Run test and confirm failure**

Run:

```powershell
cd backend
python -m pytest tests/test_functions_api.py -v
```

Expected: FAIL because `app.main` or route is missing.

- [ ] **Step 3: Implement functions schema and service**

Add `backend/app/schemas/functions.py`:

```python
from pydantic import BaseModel


class FunctionItem(BaseModel):
    id: str
    name: str
    description: str
    functionType: str
    params: dict[str, str]


class FunctionsResponse(BaseModel):
    functions: list[FunctionItem]
```

Add `backend/app/services/functions.py`:

```python
from app.schemas.functions import FunctionItem


def list_functions() -> list[FunctionItem]:
    return [
        FunctionItem(
            id="translate_zh_en",
            name="中译英",
            description="Translate Chinese text into natural English.",
            functionType="translate",
            params={"from": "zh", "to": "en"},
        ),
        FunctionItem(
            id="translate_en_zh",
            name="英译中",
            description="Translate English text into natural Chinese.",
            functionType="translate",
            params={"from": "en", "to": "zh"},
        ),
        FunctionItem(
            id="summarize",
            name="文本总结",
            description="Summarize long text into concise bullet points.",
            functionType="summarize",
            params={"maxPoints": "3"},
        ),
    ]
```

- [ ] **Step 4: Implement FastAPI route and app**

Add `backend/app/api/routes/functions.py`:

```python
from fastapi import APIRouter

from app.schemas.functions import FunctionsResponse
from app.services.functions import list_functions

router = APIRouter(prefix="/api", tags=["functions"])


@router.get("/functions", response_model=FunctionsResponse)
def get_functions() -> FunctionsResponse:
    return FunctionsResponse(functions=list_functions())
```

Add `backend/app/main.py`:

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import functions

app = FastAPI(title="AI Text Processing API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(functions.router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
```

- [ ] **Step 5: Run functions API test**

Run:

```powershell
cd backend
python -m pytest tests/test_functions_api.py -v
```

Expected: PASS.

- [ ] **Step 6: Commit functions API**

Run:

```powershell
git add backend/app backend/tests/test_functions_api.py
git commit -m "feat: add functions API"
```

---

## Task 5: Task Creation, Records, And Cancellation API

**Files:**
- Create: `backend/app/services/task_service.py`
- Create: `backend/app/api/routes/tasks.py`
- Modify: `backend/app/main.py`
- Create: `backend/tests/test_records_filters.py`
- Create: `backend/tests/test_cancellation.py`

- [ ] **Step 1: Write records filter unit test**

Add `backend/tests/test_records_filters.py`:

```python
from app.db.repositories import list_tasks


def test_list_tasks_filters_by_type_status_and_keyword(db_session, make_task):
    make_task(function_type="translate", status="done", input_text="Hello world", output_text="你好")
    make_task(function_type="summarize", status="failed", input_text="Other", output_text="")

    rows = list_tasks(
        db=db_session,
        function_type="translate",
        status="done",
        keyword="Hello",
        page=1,
        page_size=20,
    )

    assert len(rows) == 1
    assert rows[0].function_type == "translate"
```

- [ ] **Step 2: Add DB test fixtures**

Add `backend/tests/conftest.py`:

```python
import os
from collections.abc import Generator

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.db.models import Base, Task


@pytest.fixture()
def db_session(tmp_path) -> Generator[Session, None, None]:
    database_url = os.getenv("TEST_DATABASE_URL", f"sqlite:///{tmp_path / 'test.db'}")
    engine = create_engine(database_url)
    Base.metadata.create_all(engine)
    TestingSession = sessionmaker(bind=engine)
    session = TestingSession()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(engine)


@pytest.fixture()
def make_task(db_session: Session):
    def _make_task(**overrides):
        task = Task(
            function_type=overrides.get("function_type", "translate"),
            input_text=overrides.get("input_text", "input"),
            output_text=overrides.get("output_text", ""),
            params=overrides.get("params", {"from": "en", "to": "zh"}),
            status=overrides.get("status", "pending"),
        )
        db_session.add(task)
        db_session.commit()
        db_session.refresh(task)
        return task

    return _make_task
```

- [ ] **Step 3: Run records test**

Run:

```powershell
cd backend
python -m pytest tests/test_records_filters.py -v
```

Expected: PASS. The model uses SQLAlchemy `JSON` with a PostgreSQL `JSONB` variant, so lightweight SQLite repository tests can run while production migrations still create a PostgreSQL JSONB column.

- [ ] **Step 4: Implement task service**

Add `backend/app/services/task_service.py`:

```python
from uuid import UUID

import redis
from celery import Celery
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.models import Task
from app.db.repositories import create_task, get_task, list_tasks, mark_task_status
from app.schemas.tasks import TaskCreate


def create_and_enqueue_task(db: Session, celery_app: Celery, payload: TaskCreate) -> Task:
    task = create_task(
        db=db,
        function_type=payload.function_type,
        input_text=payload.input_text,
        params=payload.params,
    )
    celery_app.send_task("app.workers.tasks.run_ai_task", args=[str(task.id)])
    return task


def request_cancel(db: Session, redis_client: redis.Redis, task_id: UUID) -> Task:
    task = get_task(db, task_id)
    if task is None:
        raise KeyError(str(task_id))
    if task.status in {"done", "failed", "cancelled"}:
        return task
    mark_task_status(db, task, "cancelling")
    redis_client.set(f"cancel:{task_id}", "1", ex=settings.task_timeout_seconds)
    return task


def query_tasks(
    db: Session,
    function_type: str | None,
    status: str | None,
    keyword: str | None,
    page: int,
    page_size: int,
) -> list[Task]:
    return list_tasks(db, function_type, status, keyword, page, page_size)
```

- [ ] **Step 5: Implement task routes**

Add `backend/app/api/routes/tasks.py`:

```python
from typing import Annotated
from uuid import UUID

import redis
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.repositories import get_task
from app.db.session import get_db
from app.schemas.tasks import TaskCreate, TaskCreated, TaskRead
from app.services.task_service import create_and_enqueue_task, query_tasks, request_cancel
from app.workers.celery_app import celery_app

router = APIRouter(prefix="/api", tags=["tasks"])


def get_redis() -> redis.Redis:
    return redis.Redis.from_url(settings.redis_url, decode_responses=True)


@router.post("/task", response_model=TaskCreated)
def post_task(payload: TaskCreate, db: Annotated[Session, Depends(get_db)]) -> TaskCreated:
    task = create_and_enqueue_task(db, celery_app, payload)
    return TaskCreated(taskId=task.id, status=task.status)


@router.get("/task/{task_id}", response_model=TaskRead)
def get_task_detail(task_id: UUID, db: Annotated[Session, Depends(get_db)]) -> TaskRead:
    task = get_task(db, task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return TaskRead.model_validate(task)


@router.get("/tasks", response_model=list[TaskRead])
def get_tasks(
    db: Annotated[Session, Depends(get_db)],
    function_type: Annotated[str | None, Query(alias="functionType")] = None,
    status: str | None = None,
    keyword: str | None = None,
    page: int = 1,
    page_size: Annotated[int, Query(alias="pageSize", le=100)] = 20,
) -> list[TaskRead]:
    tasks = query_tasks(db, function_type, status, keyword, page, page_size)
    return [TaskRead.model_validate(task) for task in tasks]


@router.delete("/task/{task_id}", response_model=TaskRead)
def delete_task(
    task_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    redis_client: Annotated[redis.Redis, Depends(get_redis)],
) -> TaskRead:
    try:
        task = request_cancel(db, redis_client, task_id)
    except KeyError:
        raise HTTPException(status_code=404, detail="Task not found") from None
    return TaskRead.model_validate(task)
```

- [ ] **Step 6: Wire task routes and add Celery app placeholder**

Add `backend/app/workers/celery_app.py`:

```python
from celery import Celery

from app.core.config import settings

celery_app = Celery(
    "ai_text_processing",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
)
celery_app.conf.task_routes = {"app.workers.tasks.run_ai_task": {"queue": "ai_tasks"}}
```

Modify `backend/app/main.py`:

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import functions, tasks

app = FastAPI(title="AI Text Processing API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(functions.router)
app.include_router(tasks.router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
```

- [ ] **Step 7: Run backend tests**

Run:

```powershell
cd backend
python -m pytest tests/test_task_validation.py tests/test_functions_api.py -v
```

Expected: PASS.

- [ ] **Step 8: Commit task APIs**

Run:

```powershell
git add backend/app backend/tests
git commit -m "feat: add task APIs"
```

---

## Task 6: DeepSeek Client And Prompt Builder

**Files:**
- Create: `backend/app/services/prompts.py`
- Create: `backend/app/services/deepseek_client.py`
- Create: `backend/tests/test_sse_format.py`

- [ ] **Step 1: Write prompt builder tests**

Add `backend/tests/test_sse_format.py`:

```python
from app.services.prompts import build_messages
from app.services.redis_events import format_sse


def test_translate_prompt_contains_language_direction():
    messages = build_messages("translate", "Hello", {"from": "en", "to": "zh"})

    assert messages[0]["role"] == "system"
    assert "English to Chinese" in messages[0]["content"]
    assert messages[1]["content"] == "Hello"


def test_sse_format_uses_event_and_json_data():
    event = format_sse("token", {"text": "Hi"})

    assert event == 'event: token\\ndata: {"text":"Hi"}\\n\\n'
```

- [ ] **Step 2: Run tests and confirm failure**

Run:

```powershell
cd backend
python -m pytest tests/test_sse_format.py -v
```

Expected: FAIL because prompt and event modules do not exist.

- [ ] **Step 3: Implement prompts**

Add `backend/app/services/prompts.py`:

```python
def build_messages(function_type: str, input_text: str, params: dict) -> list[dict[str, str]]:
    if function_type == "translate":
        direction = _direction_label(params["from"], params["to"])
        return [
            {
                "role": "system",
                "content": (
                    f"You are a professional translator. Translate {direction}. "
                    "Return only the translation, without explanations."
                ),
            },
            {"role": "user", "content": input_text},
        ]
    if function_type == "summarize":
        max_points = params["maxPoints"]
        return [
            {
                "role": "system",
                "content": (
                    f"Summarize the text into no more than {max_points} concise bullet points. "
                    "Keep key facts and avoid adding information not present in the source."
                ),
            },
            {"role": "user", "content": input_text},
        ]
    raise ValueError(f"Unsupported function type: {function_type}")


def _direction_label(source: str, target: str) -> str:
    labels = {"en": "English", "zh": "Chinese"}
    return f"{labels[source]} to {labels[target]}"
```

- [ ] **Step 4: Implement DeepSeek streaming client**

Add `backend/app/services/deepseek_client.py`:

```python
from collections.abc import AsyncIterator

import httpx

from app.core.config import settings


class DeepSeekConfigError(RuntimeError):
    pass


async def stream_chat(messages: list[dict[str, str]]) -> AsyncIterator[str]:
    if not settings.deepseek_api_key:
        raise DeepSeekConfigError("DEEPSEEK_API_KEY is required for real model calls")

    payload = {
        "model": settings.deepseek_model,
        "messages": messages,
        "stream": True,
    }
    headers = {
        "Authorization": f"Bearer {settings.deepseek_api_key}",
        "Content-Type": "application/json",
    }
    timeout = httpx.Timeout(settings.task_timeout_seconds)
    url = f"{settings.deepseek_base_url.rstrip('/')}/chat/completions"

    async with httpx.AsyncClient(timeout=timeout) as client:
        async with client.stream("POST", url, json=payload, headers=headers) as response:
            response.raise_for_status()
            async for line in response.aiter_lines():
                if not line.startswith("data: "):
                    continue
                data = line.removeprefix("data: ").strip()
                if data == "[DONE]":
                    break
                chunk = _extract_delta(data)
                if chunk:
                    yield chunk


def _extract_delta(raw_json: str) -> str:
    import json

    data = json.loads(raw_json)
    choices = data.get("choices") or []
    if not choices:
        return ""
    delta = choices[0].get("delta") or {}
    return delta.get("content") or ""
```

- [ ] **Step 5: Run prompt tests**

Run:

```powershell
cd backend
python -m pytest tests/test_sse_format.py -v
```

Expected: still FAIL until Redis event formatter is added in the next task.

---

## Task 7: Redis Events, SSE Endpoint, And Worker

**Files:**
- Create: `backend/app/services/redis_events.py`
- Create: `backend/app/workers/tasks.py`
- Modify: `backend/app/api/routes/tasks.py`
- Modify: `backend/tests/test_sse_format.py`

- [ ] **Step 1: Implement Redis event formatter and publisher**

Add `backend/app/services/redis_events.py`:

```python
import json
from collections.abc import Iterator

import redis


def event_channel(task_id: str) -> str:
    return f"task:{task_id}:events"


def format_sse(event: str, data: dict) -> str:
    compact = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    return f"event: {event}\\ndata: {compact}\\n\\n"


def publish_event(redis_client: redis.Redis, task_id: str, event: str, data: dict) -> None:
    redis_client.publish(event_channel(task_id), json.dumps({"event": event, "data": data}, ensure_ascii=False))


def subscribe_events(redis_client: redis.Redis, task_id: str) -> Iterator[str]:
    pubsub = redis_client.pubsub()
    pubsub.subscribe(event_channel(task_id))
    try:
        for message in pubsub.listen():
            if message["type"] != "message":
                continue
            payload = json.loads(message["data"])
            yield format_sse(payload["event"], payload["data"])
            if payload["event"] in {"task_done", "task_failed", "task_cancelled"}:
                break
    finally:
        pubsub.close()
```

- [ ] **Step 2: Run SSE formatter test**

Run:

```powershell
cd backend
python -m pytest tests/test_sse_format.py -v
```

Expected: PASS.

- [ ] **Step 3: Implement Celery worker task**

Add `backend/app/workers/tasks.py`:

```python
import asyncio
from datetime import UTC, datetime

import redis

from app.core.config import settings
from app.db.repositories import get_task, mark_task_status, update_output
from app.db.session import SessionLocal
from app.services.deepseek_client import stream_chat
from app.services.prompts import build_messages
from app.services.redis_events import publish_event
from app.workers.celery_app import celery_app


@celery_app.task(name="app.workers.tasks.run_ai_task")
def run_ai_task(task_id: str) -> None:
    asyncio.run(_run_ai_task(task_id))


async def _run_ai_task(task_id: str) -> None:
    redis_client = redis.Redis.from_url(settings.redis_url, decode_responses=True)
    db = SessionLocal()
    output_parts: list[str] = []
    started_at = datetime.now(UTC)

    try:
        task = get_task(db, task_id)
        if task is None:
            return
        if task.status == "cancelling":
            mark_task_status(db, task, "cancelled")
            publish_event(redis_client, task_id, "task_cancelled", {"status": "cancelled"})
            return

        mark_task_status(db, task, "running")
        publish_event(redis_client, task_id, "task_started", {"taskId": task_id, "status": "running"})
        messages = build_messages(task.function_type, task.input_text, task.params)

        async for chunk in stream_chat(messages):
            if redis_client.get(f"cancel:{task_id}") == "1":
                task = get_task(db, task_id)
                if task is not None:
                    mark_task_status(db, task, "cancelled")
                publish_event(redis_client, task_id, "task_cancelled", {"status": "cancelled"})
                return
            output_parts.append(chunk)
            publish_event(redis_client, task_id, "token", {"text": chunk})

        task = get_task(db, task_id)
        if task is None:
            return
        output_text = "".join(output_parts)
        update_output(db, task, output_text)
        task.latency_ms = int((datetime.now(UTC) - started_at).total_seconds() * 1000)
        db.commit()
        mark_task_status(db, task, "done")
        publish_event(redis_client, task_id, "task_done", {"status": "done", "latencyMs": task.latency_ms})
    except Exception as exc:
        task = get_task(db, task_id)
        if task is not None:
            mark_task_status(db, task, "failed", str(exc))
        publish_event(redis_client, task_id, "task_failed", {"status": "failed", "error": str(exc)})
    finally:
        db.close()
```

- [ ] **Step 4: Add SSE route**

Append to `backend/app/api/routes/tasks.py`:

```python
from fastapi.responses import StreamingResponse
from app.services.redis_events import subscribe_events


@router.get("/task/{task_id}/stream")
def stream_task_events(
    task_id: UUID,
    redis_client: Annotated[redis.Redis, Depends(get_redis)],
) -> StreamingResponse:
    return StreamingResponse(
        subscribe_events(redis_client, str(task_id)),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
```

- [ ] **Step 5: Run backend unit tests**

Run:

```powershell
cd backend
python -m pytest tests/test_task_validation.py tests/test_functions_api.py tests/test_sse_format.py -v
```

Expected: PASS.

- [ ] **Step 6: Commit streaming worker**

Run:

```powershell
git add backend/app backend/tests
git commit -m "feat: add redis streaming worker"
```

---

## Task 8: CLI Client

**Files:**
- Create: `cli/ai_app_cli/__init__.py`
- Create: `cli/ai_app_cli/main.py`
- Create: `cli/tests/test_cli.py`

- [ ] **Step 1: Write CLI tests**

Add `cli/tests/test_cli.py`:

```python
from click.testing import CliRunner

from ai_app_cli.main import cli


def test_translate_requires_text():
    result = CliRunner().invoke(cli, ["translate"])

    assert result.exit_code != 0
    assert "Missing option" in result.output


def test_help_lists_commands():
    result = CliRunner().invoke(cli, ["--help"])

    assert result.exit_code == 0
    assert "translate" in result.output
    assert "summarize" in result.output
```

- [ ] **Step 2: Run CLI test and confirm failure**

Run:

```powershell
cd cli
python -m pytest tests/test_cli.py -v
```

Expected: FAIL because CLI package does not exist.

- [ ] **Step 3: Implement CLI**

Add `cli/ai_app_cli/__init__.py`:

```python
__all__ = ["main"]
```

Add `cli/ai_app_cli/main.py`:

```python
import json
import os
import sys

import click
import httpx


def api_base_url() -> str:
    return os.getenv("AI_APP_API_BASE_URL", "http://localhost:8000").rstrip("/")


@click.group()
def cli() -> None:
    """Call the AI text processing backend."""


@cli.command()
@click.option("--text", required=True)
@click.option("--from", "source", required=True, type=click.Choice(["en", "zh"]))
@click.option("--to", "target", required=True, type=click.Choice(["en", "zh"]))
def translate(text: str, source: str, target: str) -> None:
    task_id = create_task("translate", text, {"from": source, "to": target})
    stream_task(task_id)


@cli.command()
@click.option("--text", required=True)
@click.option("--max-points", required=True, type=click.IntRange(1, 10))
def summarize(text: str, max_points: int) -> None:
    task_id = create_task("summarize", text, {"maxPoints": max_points})
    stream_task(task_id)


def create_task(function_type: str, input_text: str, params: dict) -> str:
    response = httpx.post(
        f"{api_base_url()}/api/task",
        json={"functionType": function_type, "inputText": input_text, "params": params},
        timeout=10,
    )
    response.raise_for_status()
    return response.json()["taskId"]


def stream_task(task_id: str) -> None:
    try:
        with httpx.stream("GET", f"{api_base_url()}/api/task/{task_id}/stream", timeout=None) as response:
            response.raise_for_status()
            for line in response.iter_lines():
                if not line.startswith("data: "):
                    continue
                data = json.loads(line.removeprefix("data: "))
                if "text" in data:
                    click.echo(data["text"], nl=False)
                    sys.stdout.flush()
                if data.get("status") in {"done", "failed", "cancelled"}:
                    click.echo()
                    return
    except KeyboardInterrupt:
        httpx.delete(f"{api_base_url()}/api/task/{task_id}", timeout=5)
        click.echo("\\nCancelled.", err=True)
```

- [ ] **Step 4: Run CLI tests**

Run:

```powershell
cd cli
python -m pytest tests/test_cli.py -v
```

Expected: PASS.

- [ ] **Step 5: Commit CLI**

Run:

```powershell
git add cli
git commit -m "feat: add ai app CLI"
```

---

## Task 9: Frontend Shell, API Client, And Routes

**Files:**
- Create: `frontend/index.html`
- Create: `frontend/tsconfig.json`
- Create: `frontend/vite.config.ts`
- Create: `frontend/src/main.tsx`
- Create: `frontend/src/App.tsx`
- Create: `frontend/src/types.ts`
- Create: `frontend/src/api/client.ts`
- Create: `frontend/src/api/sse.ts`
- Create: `frontend/src/components/Layout.tsx`
- Create: `frontend/src/styles.css`

- [ ] **Step 1: Create Vite config files**

Add `frontend/index.html`:

```html
<div id="root"></div>
<script type="module" src="/src/main.tsx"></script>
```

Add `frontend/tsconfig.json`:

```json
{
  "compilerOptions": {
    "target": "ES2022",
    "useDefineForClassFields": true,
    "lib": ["DOM", "DOM.Iterable", "ES2022"],
    "allowJs": false,
    "skipLibCheck": true,
    "esModuleInterop": true,
    "allowSyntheticDefaultImports": true,
    "strict": true,
    "forceConsistentCasingInFileNames": true,
    "module": "ESNext",
    "moduleResolution": "Node",
    "resolveJsonModule": true,
    "isolatedModules": true,
    "noEmit": true,
    "jsx": "react-jsx"
  },
  "include": ["src"]
}
```

Add `frontend/vite.config.ts`:

```ts
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
  },
});
```

- [ ] **Step 2: Create frontend types and API client**

Add `frontend/src/types.ts`:

```ts
export type TaskStatus = "pending" | "running" | "cancelling" | "done" | "failed" | "cancelled";

export interface FunctionItem {
  id: string;
  name: string;
  description: string;
  functionType: "translate" | "summarize";
  params: Record<string, string>;
}

export interface TaskRecord {
  id: string;
  functionType: string;
  inputText: string;
  outputText: string;
  params: Record<string, unknown>;
  status: TaskStatus;
  errorMessage: string | null;
  latencyMs: number | null;
  createdAt: string;
  startedAt: string | null;
  finishedAt: string | null;
  cancelledAt: string | null;
}
```

Add `frontend/src/api/client.ts`:

```ts
import type { FunctionItem, TaskRecord } from "../types";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";

export async function getFunctions(): Promise<FunctionItem[]> {
  const response = await fetch(`${API_BASE_URL}/api/functions`);
  if (!response.ok) throw new Error("Failed to load functions");
  const body = await response.json();
  return body.functions;
}

export async function createTask(functionType: string, inputText: string, params: Record<string, unknown>) {
  const response = await fetch(`${API_BASE_URL}/api/task`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ functionType, inputText, params }),
  });
  if (!response.ok) throw new Error(await response.text());
  return response.json() as Promise<{ taskId: string; status: string }>;
}

export async function cancelTask(taskId: string): Promise<TaskRecord> {
  const response = await fetch(`${API_BASE_URL}/api/task/${taskId}`, { method: "DELETE" });
  if (!response.ok) throw new Error(await response.text());
  return response.json();
}

export async function getTasks(params: URLSearchParams): Promise<TaskRecord[]> {
  const response = await fetch(`${API_BASE_URL}/api/tasks?${params.toString()}`);
  if (!response.ok) throw new Error("Failed to load records");
  return response.json();
}

export { API_BASE_URL };
```

Add `frontend/src/api/sse.ts`:

```ts
import { API_BASE_URL } from "./client";

export function openTaskStream(taskId: string, onEvent: (event: MessageEvent) => void): EventSource {
  const source = new EventSource(`${API_BASE_URL}/api/task/${taskId}/stream`);
  source.addEventListener("task_started", onEvent);
  source.addEventListener("token", onEvent);
  source.addEventListener("task_done", onEvent);
  source.addEventListener("task_failed", onEvent);
  source.addEventListener("task_cancelled", onEvent);
  return source;
}
```

- [ ] **Step 3: Create app shell**

Add `frontend/src/components/Layout.tsx`:

```tsx
import { FileText, History, Home } from "lucide-react";
import type { ReactNode } from "react";

interface LayoutProps {
  view: string;
  onViewChange: (view: string) => void;
  children: ReactNode;
}

export function Layout({ view, onViewChange, children }: LayoutProps) {
  return (
    <div className="app">
      <aside className="sidebar">
        <div className="brand">AI Text Studio</div>
        <button className={view === "home" ? "active" : ""} onClick={() => onViewChange("home")}>
          <Home size={18} /> Functions
        </button>
        <button className={view === "records" ? "active" : ""} onClick={() => onViewChange("records")}>
          <History size={18} /> Records
        </button>
        <div className="sidebar-note">
          <FileText size={16} /> DeepSeek streaming tasks
        </div>
      </aside>
      <main className="main">{children}</main>
    </div>
  );
}
```

Add `frontend/src/App.tsx`:

```tsx
import { useState } from "react";
import { Layout } from "./components/Layout";
import { FunctionListPage } from "./pages/FunctionListPage";
import { RecordsPage } from "./pages/RecordsPage";
import { SummarizePage } from "./pages/SummarizePage";
import { TranslatePage } from "./pages/TranslatePage";

export default function App() {
  const [view, setView] = useState("home");

  return (
    <Layout view={view} onViewChange={setView}>
      {view === "home" && <FunctionListPage onOpen={setView} />}
      {view === "translate_zh_en" && <TranslatePage source="zh" target="en" />}
      {view === "translate_en_zh" && <TranslatePage source="en" target="zh" />}
      {view === "summarize" && <SummarizePage />}
      {view === "records" && <RecordsPage />}
    </Layout>
  );
}
```

Add `frontend/src/main.tsx`:

```tsx
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import App from "./App";
import "./styles.css";

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
```

- [ ] **Step 4: Commit frontend shell**

Run:

```powershell
git add frontend
git commit -m "feat: add frontend shell"
```

---

## Task 10: Frontend Function, Task, And Records Pages

**Files:**
- Create: `frontend/src/pages/FunctionListPage.tsx`
- Create: `frontend/src/pages/TranslatePage.tsx`
- Create: `frontend/src/pages/SummarizePage.tsx`
- Create: `frontend/src/pages/RecordsPage.tsx`
- Create: `frontend/src/components/TaskStatusBar.tsx`
- Create: `frontend/src/components/ResultStream.tsx`
- Modify: `frontend/src/styles.css`

- [ ] **Step 1: Create reusable result components**

Add `frontend/src/components/TaskStatusBar.tsx`:

```tsx
import type { TaskStatus } from "../types";

interface Props {
  taskId: string | null;
  status: TaskStatus | "idle";
  onCancel: () => void;
}

export function TaskStatusBar({ taskId, status, onCancel }: Props) {
  const active = status === "pending" || status === "running" || status === "cancelling";
  return (
    <div className="status-bar">
      <span>Task: {taskId ?? "none"}</span>
      <span className={`status status-${status}`}>{status}</span>
      <button disabled={!active || status === "cancelling"} onClick={onCancel}>
        Stop
      </button>
    </div>
  );
}
```

Add `frontend/src/components/ResultStream.tsx`:

```tsx
interface Props {
  text: string;
  error: string | null;
}

export function ResultStream({ text, error }: Props) {
  return (
    <section className="result">
      {error ? <div className="error">{error}</div> : <pre>{text || "Streaming output appears here."}</pre>}
    </section>
  );
}
```

- [ ] **Step 2: Create function list page**

Add `frontend/src/pages/FunctionListPage.tsx`:

```tsx
import { useEffect, useState } from "react";
import { getFunctions } from "../api/client";
import type { FunctionItem } from "../types";

export function FunctionListPage({ onOpen }: { onOpen: (view: string) => void }) {
  const [items, setItems] = useState<FunctionItem[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getFunctions().then(setItems).catch((err) => setError(String(err)));
  }, []);

  return (
    <section>
      <h1>AI Text Processing</h1>
      {error && <p className="error">{error}</p>}
      <div className="function-grid">
        {items.map((item) => (
          <button className="function-card" key={item.id} onClick={() => onOpen(item.id)}>
            <strong>{item.name}</strong>
            <span>{item.description}</span>
          </button>
        ))}
      </div>
    </section>
  );
}
```

- [ ] **Step 3: Create translate page**

Add `frontend/src/pages/TranslatePage.tsx`:

```tsx
import { useState } from "react";
import { cancelTask, createTask } from "../api/client";
import { openTaskStream } from "../api/sse";
import { ResultStream } from "../components/ResultStream";
import { TaskStatusBar } from "../components/TaskStatusBar";
import type { TaskStatus } from "../types";

export function TranslatePage({ source, target }: { source: "zh" | "en"; target: "zh" | "en" }) {
  const [input, setInput] = useState("");
  const [output, setOutput] = useState("");
  const [taskId, setTaskId] = useState<string | null>(null);
  const [status, setStatus] = useState<TaskStatus | "idle">("idle");
  const [error, setError] = useState<string | null>(null);

  async function submit() {
    setOutput("");
    setError(null);
    const created = await createTask("translate", input, { from: source, to: target });
    setTaskId(created.taskId);
    setStatus("pending");
    const stream = openTaskStream(created.taskId, (event) => {
      const data = JSON.parse(event.data);
      if (event.type === "token") setOutput((current) => current + data.text);
      if (event.type === "task_started") setStatus("running");
      if (event.type === "task_done") {
        setStatus("done");
        stream.close();
      }
      if (event.type === "task_failed") {
        setStatus("failed");
        setError(data.error);
        stream.close();
      }
      if (event.type === "task_cancelled") {
        setStatus("cancelled");
        stream.close();
      }
    });
  }

  async function stop() {
    if (!taskId) return;
    setStatus("cancelling");
    await cancelTask(taskId);
  }

  return (
    <section>
      <h1>{source === "zh" ? "中译英" : "英译中"}</h1>
      <textarea value={input} onChange={(event) => setInput(event.target.value)} placeholder="Paste text" />
      <div className="actions">
        <button onClick={submit} disabled={!input.trim()}>
          Generate
        </button>
      </div>
      <TaskStatusBar taskId={taskId} status={status} onCancel={stop} />
      <ResultStream text={output} error={error} />
    </section>
  );
}
```

- [ ] **Step 4: Create summarize page**

Add `frontend/src/pages/SummarizePage.tsx`:

```tsx
import { useState } from "react";
import { cancelTask, createTask } from "../api/client";
import { openTaskStream } from "../api/sse";
import { ResultStream } from "../components/ResultStream";
import { TaskStatusBar } from "../components/TaskStatusBar";
import type { TaskStatus } from "../types";

export function SummarizePage() {
  const [input, setInput] = useState("");
  const [maxPoints, setMaxPoints] = useState(3);
  const [output, setOutput] = useState("");
  const [taskId, setTaskId] = useState<string | null>(null);
  const [status, setStatus] = useState<TaskStatus | "idle">("idle");
  const [error, setError] = useState<string | null>(null);

  async function submit() {
    setOutput("");
    setError(null);
    const created = await createTask("summarize", input, { maxPoints });
    setTaskId(created.taskId);
    setStatus("pending");
    const stream = openTaskStream(created.taskId, (event) => {
      const data = JSON.parse(event.data);
      if (event.type === "token") setOutput((current) => current + data.text);
      if (event.type === "task_started") setStatus("running");
      if (event.type === "task_done") {
        setStatus("done");
        stream.close();
      }
      if (event.type === "task_failed") {
        setStatus("failed");
        setError(data.error);
        stream.close();
      }
      if (event.type === "task_cancelled") {
        setStatus("cancelled");
        stream.close();
      }
    });
  }

  async function stop() {
    if (!taskId) return;
    setStatus("cancelling");
    await cancelTask(taskId);
  }

  return (
    <section>
      <h1>文本总结</h1>
      <textarea value={input} onChange={(event) => setInput(event.target.value)} placeholder="Paste long text" />
      <label>
        Max points
        <input type="number" min={1} max={10} value={maxPoints} onChange={(event) => setMaxPoints(Number(event.target.value))} />
      </label>
      <div className="actions">
        <button onClick={submit} disabled={!input.trim()}>
          Generate
        </button>
      </div>
      <TaskStatusBar taskId={taskId} status={status} onCancel={stop} />
      <ResultStream text={output} error={error} />
    </section>
  );
}
```

- [ ] **Step 5: Create records page**

Add `frontend/src/pages/RecordsPage.tsx`:

```tsx
import { useEffect, useMemo, useState } from "react";
import { getTasks } from "../api/client";
import type { TaskRecord } from "../types";

export function RecordsPage() {
  const [functionType, setFunctionType] = useState("");
  const [status, setStatus] = useState("");
  const [keyword, setKeyword] = useState("");
  const [records, setRecords] = useState<TaskRecord[]>([]);
  const [selected, setSelected] = useState<TaskRecord | null>(null);

  const params = useMemo(() => {
    const search = new URLSearchParams();
    if (functionType) search.set("functionType", functionType);
    if (status) search.set("status", status);
    if (keyword) search.set("keyword", keyword);
    return search;
  }, [functionType, status, keyword]);

  useEffect(() => {
    getTasks(params).then(setRecords);
  }, [params]);

  return (
    <section>
      <h1>Task Records</h1>
      <div className="filters">
        <select value={functionType} onChange={(event) => setFunctionType(event.target.value)}>
          <option value="">All functions</option>
          <option value="translate">Translate</option>
          <option value="summarize">Summarize</option>
        </select>
        <select value={status} onChange={(event) => setStatus(event.target.value)}>
          <option value="">All statuses</option>
          <option value="done">Done</option>
          <option value="failed">Failed</option>
          <option value="cancelled">Cancelled</option>
        </select>
        <input value={keyword} onChange={(event) => setKeyword(event.target.value)} placeholder="Keyword" />
      </div>
      <div className="records-layout">
        <table>
          <thead>
            <tr><th>ID</th><th>Type</th><th>Status</th><th>Latency</th><th>Created</th></tr>
          </thead>
          <tbody>
            {records.map((record) => (
              <tr key={record.id} onClick={() => setSelected(record)}>
                <td>{record.id.slice(0, 8)}</td>
                <td>{record.functionType}</td>
                <td>{record.status}</td>
                <td>{record.latencyMs ?? "-"}</td>
                <td>{new Date(record.createdAt).toLocaleString()}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <aside className="detail">
          {selected ? (
            <>
              <h2>{selected.id}</h2>
              <h3>Input</h3>
              <pre>{selected.inputText}</pre>
              <h3>Output</h3>
              <pre>{selected.outputText}</pre>
              <h3>Error</h3>
              <pre>{selected.errorMessage ?? "none"}</pre>
            </>
          ) : (
            <p>Select a task to inspect details.</p>
          )}
        </aside>
      </div>
    </section>
  );
}
```

- [ ] **Step 6: Add CSS**

Add `frontend/src/styles.css` with restrained dashboard styling:

```css
* { box-sizing: border-box; }
body { margin: 0; font-family: Inter, ui-sans-serif, system-ui, sans-serif; color: #172033; background: #f7f8fa; }
button, input, textarea, select { font: inherit; }
.app { display: grid; grid-template-columns: 240px 1fr; min-height: 100vh; }
.sidebar { background: #111827; color: white; padding: 20px; display: flex; flex-direction: column; gap: 10px; }
.brand { font-weight: 700; margin-bottom: 18px; }
.sidebar button { border: 0; background: transparent; color: white; display: flex; gap: 8px; align-items: center; padding: 10px; border-radius: 6px; cursor: pointer; }
.sidebar button.active, .sidebar button:hover { background: #263244; }
.sidebar-note { margin-top: auto; color: #b6c2d2; display: flex; gap: 8px; align-items: center; font-size: 13px; }
.main { padding: 28px; max-width: 1200px; width: 100%; }
.function-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 16px; }
.function-card { text-align: left; border: 1px solid #d9dee8; background: white; padding: 18px; border-radius: 8px; display: grid; gap: 8px; cursor: pointer; }
textarea { width: 100%; min-height: 220px; resize: vertical; border: 1px solid #ccd4e0; border-radius: 6px; padding: 12px; background: white; }
.actions, .filters, .status-bar { display: flex; gap: 12px; align-items: center; margin: 14px 0; }
.actions button, .status-bar button { border: 0; border-radius: 6px; padding: 9px 14px; background: #2563eb; color: white; cursor: pointer; }
button:disabled { opacity: 0.5; cursor: not-allowed; }
.status { padding: 4px 8px; border-radius: 999px; background: #e5e7eb; }
.status-running { background: #dbeafe; color: #1d4ed8; }
.status-done { background: #dcfce7; color: #166534; }
.status-failed { background: #fee2e2; color: #991b1b; }
.status-cancelled, .status-cancelling { background: #fef3c7; color: #92400e; }
.result, .detail { border: 1px solid #d9dee8; background: white; border-radius: 8px; padding: 16px; min-height: 180px; }
pre { white-space: pre-wrap; word-break: break-word; margin: 0; }
.error { color: #b91c1c; }
.records-layout { display: grid; grid-template-columns: minmax(0, 1fr) 360px; gap: 16px; }
table { width: 100%; border-collapse: collapse; background: white; border: 1px solid #d9dee8; }
th, td { border-bottom: 1px solid #e5e7eb; padding: 10px; text-align: left; }
tr { cursor: pointer; }
tr:hover { background: #f1f5f9; }
@media (max-width: 800px) {
  .app { grid-template-columns: 1fr; }
  .sidebar { position: static; }
  .records-layout { grid-template-columns: 1fr; }
}
```

- [ ] **Step 7: Build frontend**

Run:

```powershell
cd frontend
npm install
npm run build
```

Expected: build completes without TypeScript errors.

- [ ] **Step 8: Commit frontend pages**

Run:

```powershell
git add frontend
git commit -m "feat: add frontend task pages"
```

---

## Task 11: Docker Compose And Runtime Scripts

**Files:**
- Create: `backend/Dockerfile`
- Create: `frontend/Dockerfile`
- Create: `docker-compose.yml`

- [ ] **Step 1: Create backend Dockerfile**

Add `backend/Dockerfile`:

```dockerfile
FROM python:3.12-slim

WORKDIR /app
COPY pyproject.toml ./
RUN pip install --no-cache-dir -e ".[dev]"
COPY . .

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

- [ ] **Step 2: Create frontend Dockerfile**

Add `frontend/Dockerfile`:

```dockerfile
FROM node:22-slim AS build
WORKDIR /app
COPY package.json package-lock.json* ./
RUN npm install
COPY . .
RUN npm run build

FROM node:22-slim
WORKDIR /app
RUN npm install -g serve
COPY --from=build /app/dist ./dist
CMD ["serve", "-s", "dist", "-l", "5173"]
```

- [ ] **Step 3: Create Docker Compose**

Add `docker-compose.yml`:

```yaml
services:
  postgres:
    image: postgres:16
    environment:
      POSTGRES_USER: ai_app
      POSTGRES_PASSWORD: ai_app
      POSTGRES_DB: ai_app
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data

  redis:
    image: redis:7
    ports:
      - "6379:6379"

  api:
    build: ./backend
    env_file: .env
    depends_on:
      - postgres
      - redis
    ports:
      - "8000:8000"
    command: >
      sh -c "alembic upgrade head &&
             uvicorn app.main:app --host 0.0.0.0 --port 8000"

  worker:
    build: ./backend
    env_file: .env
    depends_on:
      - postgres
      - redis
    command: celery -A app.workers.celery_app.celery_app worker -Q ai_tasks --loglevel=info

  frontend:
    build: ./frontend
    environment:
      VITE_API_BASE_URL: http://localhost:8000
    depends_on:
      - api
    ports:
      - "5173:5173"

volumes:
  postgres_data:
```

- [ ] **Step 4: Validate Compose config**

Run:

```powershell
docker compose config
```

Expected: Compose prints merged configuration without errors.

- [ ] **Step 5: Commit Docker files**

Run:

```powershell
git add backend/Dockerfile frontend/Dockerfile docker-compose.yml
git commit -m "chore: add docker compose runtime"
```

---

## Task 12: README, Agent Documentation, And Skill

**Files:**
- Create: `agent.md`
- Create: `skill.md`
- Create: `docs/api.md`
- Create: `docs/demo.md`
- Create: `docs/screenshots/.gitkeep`
- Create: `spec/product-design.md`
- Modify: `README.md`

- [ ] **Step 1: Create Agent role doc**

Add `agent.md`:

```markdown
# Agent Collaboration Notes

The AI Agent acts as a pair developer for this project. It maintains the spec, implementation plan, code changes, test verification, and meaningful Git commits.

The Agent should:

- Follow the product design in `docs/superpowers/specs/2026-05-30-ai-text-processing-product-design.md`.
- Prefer small, reviewable commits.
- Run relevant tests before claiming a milestone is complete.
- Keep CLI and web behavior aligned with the backend API.
- Record implementation decisions in docs when they affect reviewers.
```

- [ ] **Step 2: Create Agent skill file**

Add `skill.md`:

```markdown
# AI Text Processing CLI Skill

Use this skill when an Agent needs to translate or summarize text through the local AI Text Processing backend.

## Requirements

- Backend API is running.
- `AI_APP_API_BASE_URL` points to the API, default `http://localhost:8000`.
- CLI package is installed with `pip install -e cli`.

## Translate

```bash
ai-app translate --text "Hello" --from en --to zh
```

Use `--from zh --to en` for Chinese-to-English translation.

## Summarize

```bash
ai-app summarize --text "Long text..." --max-points 3
```

## Cancellation

If generation is running too long, interrupt the CLI with `Ctrl+C`. The CLI sends `DELETE /api/task/{taskId}` to request backend cancellation.

## Output

The command streams model output to stdout. Failed tasks print an API or stream error.
```

- [ ] **Step 3: Create API docs**

Add `docs/api.md`:

```markdown
# API Reference

## GET /api/functions

Returns available functions.

## POST /api/task

Creates and enqueues a task.

```json
{
  "functionType": "translate",
  "inputText": "Hello",
  "params": { "from": "en", "to": "zh" }
}
```

## GET /api/task/{taskId}/stream

Streams SSE events: `task_started`, `token`, `task_done`, `task_failed`, `task_cancelled`.

## GET /api/task/{taskId}

Returns task detail.

## GET /api/tasks

Filters records by `functionType`, `status`, `keyword`, `page`, and `pageSize`.

## DELETE /api/task/{taskId}

Requests cancellation.
```

- [ ] **Step 4: Create README**

Add `README.md`:

```markdown
# AI Text Processing App

AI Text Processing App provides Chinese-to-English translation, English-to-Chinese translation, and text summarization with real DeepSeek streaming calls.

## Stack

- React + TypeScript + Vite
- FastAPI
- PostgreSQL
- Redis
- Celery
- DeepSeek OpenAI-compatible API
- Python click CLI

## Run Locally

```bash
cp .env.example .env
# Fill DEEPSEEK_API_KEY in .env
docker compose up --build
```

Open:

- Web: http://localhost:5173
- API: http://localhost:8000

## CLI

```bash
pip install -e cli
ai-app translate --text "Hello" --from en --to zh
ai-app summarize --text "Long text..." --max-points 3
```

## Docs

- Product design: `docs/superpowers/specs/2026-05-30-ai-text-processing-product-design.md`
- API reference: `docs/api.md`
- Agent skill: `skill.md`
```

- [ ] **Step 5: Create reviewer-facing product design copy**

Add `spec/product-design.md`:

```markdown
# Product Design Summary

This project implements an AI text processing platform for Chinese-to-English translation, English-to-Chinese translation, and text summarization.

The first version uses React, FastAPI, PostgreSQL, Redis, Celery, and the DeepSeek streaming API. Users submit tasks from the web app or CLI, receive streaming output, cancel running tasks, and inspect persisted task records.

The full design record is maintained at `docs/superpowers/specs/2026-05-30-ai-text-processing-product-design.md`.
```

- [ ] **Step 6: Keep screenshots directory tracked**

Add `docs/screenshots/.gitkeep` as an empty file.

- [ ] **Step 7: Commit docs**

Run:

```powershell
git add README.md agent.md skill.md docs spec
git commit -m "docs: add reviewer and agent docs"
```

---

## Task 13: End-To-End Verification

**Files:**
- Modify: `docs/demo.md`
- Add screenshots under `docs/screenshots/` after manual Agent or app verification.

- [ ] **Step 1: Build and start services**

Run:

```powershell
copy .env.example .env
docker compose up --build
```

Expected:

- PostgreSQL starts.
- Redis starts.
- API starts after migrations.
- Worker connects to Redis.
- Frontend serves at `http://localhost:5173`.

- [ ] **Step 2: Verify functions API**

Run:

```powershell
curl http://localhost:8000/api/functions
```

Expected: JSON contains `translate_zh_en`, `translate_en_zh`, and `summarize`.

- [ ] **Step 3: Verify translation stream**

Run:

```powershell
$body = @{ functionType="translate"; inputText="Hello"; params=@{ from="en"; to="zh" } } | ConvertTo-Json
$task = Invoke-RestMethod -Method Post -Uri http://localhost:8000/api/task -Body $body -ContentType "application/json"
$task.taskId
```

Open:

```text
http://localhost:8000/api/task/<taskId>/stream
```

Expected: SSE events include `task_started`, `token`, and `task_done`.

- [ ] **Step 4: Verify cancellation**

Submit a long summarization task from the frontend, then click Stop.

Expected:

- UI status moves through `cancelling`.
- Final status becomes `cancelled`.
- Records page shows the cancelled task with partial output.

- [ ] **Step 5: Verify CLI**

Run:

```powershell
cd cli
pip install -e .
ai-app translate --text "Hello" --from en --to zh
```

Expected: translated text streams to stdout.

- [ ] **Step 6: Verify frontend build**

Run:

```powershell
cd frontend
npm run build
```

Expected: build succeeds.

- [ ] **Step 7: Verify backend tests**

Run:

```powershell
cd backend
python -m pytest -v
```

Expected: tests pass.

- [ ] **Step 8: Write demo notes**

Add `docs/demo.md`:

```markdown
# Demo Script

1. Open the function list page.
2. Run English-to-Chinese translation and show streaming output.
3. Run summarization and stop the task while it is generating.
4. Open task records and filter by status.
5. Run `ai-app translate --text "Hello" --from en --to zh`.
6. Show `skill.md` and Agent invocation screenshot.
```

- [ ] **Step 9: Commit verification docs**

Run:

```powershell
git add docs/demo.md docs/screenshots
git commit -m "docs: add demo verification guide"
```

---

## Self-Review

Spec coverage:

- Function list page: Task 4 and Task 10.
- Translation and summarization pages: Task 10.
- Real DeepSeek API: Task 6 and Task 7.
- SSE streaming: Task 7 and Task 10.
- Cancellation: Task 5, Task 7, and Task 10.
- PostgreSQL records: Task 2, Task 3, Task 5, and Task 10.
- Redis and Celery: Task 5, Task 7, and Task 11.
- CLI: Task 8.
- `skill.md` and Agent notes: Task 12.
- Docker Compose: Task 11.
- README and API docs: Task 12.

Known implementation risks to watch during execution:

- Celery Worker cancellation depends on checking Redis between DeepSeek chunks; very long upstream stalls still rely on HTTP timeout.
- Browser `EventSource` uses `GET`, so task creation and stream subscription are intentionally split into `POST /api/task` and `GET /api/task/{taskId}/stream`.
