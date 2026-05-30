# AI Text Processing App Product Design

Date: 2026-05-30

## 1. Background

The assignment asks for an AI text processing application with Chinese-to-English translation, English-to-Chinese translation, and text summarization. It must include a frontend, backend streaming API, cancellation, CLI access, and an Agent-facing `skill.md`.

We will build a production-style prototype rather than a minimal direct-call demo. The chosen architecture is:

- Frontend: React + TypeScript + Vite
- Backend API: FastAPI
- Model provider: DeepSeek OpenAI-compatible API
- Task queue: Celery
- Queue broker and streaming bridge: Redis
- Persistence: PostgreSQL
- CLI: Python `click`

## 2. Product Goal

Create a reviewer-friendly AI Native text processing platform that makes the full task lifecycle visible:

1. Choose a function from the function list.
2. Submit translation or summarization input.
3. Watch model output stream into the result area.
4. Cancel a running task when needed.
5. Review previous task records, filtered by type, status, or keyword.
6. Call the same backend through a CLI and Agent skill.

The product should feel complete enough to demonstrate engineering depth, while keeping the first version focused.

## 3. First-Version Scope

### Included

- Function list page.
- Translation page for Chinese-to-English and English-to-Chinese.
- Summarization page with max points or length control.
- Real DeepSeek API integration.
- Asynchronous task execution through Celery.
- SSE streaming from FastAPI to the browser.
- Redis pub/sub for Worker-to-API token events.
- Redis cancel flags for running tasks.
- PostgreSQL task records.
- Task records page with filtering and detail view.
- Python CLI for translation and summarization.
- `skill.md` explaining Agent usage of the CLI.
- Docker Compose for frontend, API, worker, Redis, and PostgreSQL.
- README with setup, API docs, CLI usage, and demo steps.

### Deferred

- Theme switching.
- Virtual scrolling for very large text.
- Charts and analytics dashboards.
- User accounts and authentication.
- Batch processing.
- Complex retry workflows.
- Multi-provider model routing beyond the DeepSeek-compatible abstraction.

## 4. Pages

### 4.1 Function List Page

Purpose: Let reviewers immediately see all supported functions.

Content:

- Cards for Chinese-to-English translation, English-to-Chinese translation, and summarization.
- Each card shows a short description and opens the corresponding function page.
- A navigation entry to task records.

Data source:

- `GET /api/functions`

### 4.2 Translation Page

Purpose: Translate text with visible streaming and cancellation.

Controls:

- Text input.
- Language direction selector.
- Submit button.
- Stop/cancel button while task is active.

Display:

- Current task id.
- Status: `pending`, `running`, `cancelling`, `done`, `failed`, `cancelled`.
- Streaming result area with typewriter-style rendering.
- Error message area.

### 4.3 Summarization Page

Purpose: Summarize long text with simple output control.

Controls:

- Long text input.
- Max points input.
- Optional target length selector.
- Submit and stop/cancel actions.

Display:

- Same task status and streaming result pattern as translation.

### 4.4 Task Records Page

Purpose: Show the data loop and make backend persistence visible.

Filtering:

- Function type.
- Status.
- Keyword search across input/output text.

Table columns:

- Task id.
- Function type.
- Status.
- Latency.
- Created time.
- Short input/output preview.

Detail view:

- Full input.
- Full output.
- Params.
- Error message.
- Timeline: created, started, finished/cancelled/failed.

## 5. Architecture

High-level flow:

```text
Web UI / CLI
  -> FastAPI API service
  -> PostgreSQL creates task record
  -> Celery enqueues task through Redis
  -> Celery Worker calls DeepSeek streaming API
  -> Worker publishes token chunks to Redis pub/sub
  -> FastAPI SSE endpoint subscribes and forwards chunks
  -> Browser renders streaming output
  -> Worker persists final task result in PostgreSQL
```

Core components:

- `frontend`: React pages, task hooks, SSE client, records UI.
- `api`: FastAPI routers, request validation, task creation, SSE stream, cancellation, records query.
- `worker`: Celery tasks, DeepSeek client, cancellation checks, result persistence.
- `db`: PostgreSQL schema and migrations.
- `redis`: Celery broker, cancel flags, token pub/sub.
- `cli`: Python command-line client that calls the API.
- `skill.md`: Agent instruction file for discovering and using the CLI.

## 6. Streaming Design

The assignment requires streaming output. Because the task is executed by a Celery Worker, the stream is bridged through Redis:

1. `POST /api/task` creates a task and enqueues a Celery job.
2. The frontend receives `taskId`.
3. The frontend opens `GET /api/task/{taskId}/stream`.
4. FastAPI subscribes to a Redis channel such as `task:{taskId}:events`.
5. The Worker calls DeepSeek with streaming enabled.
6. For each token chunk, the Worker:
   - appends it to an in-memory buffer,
   - publishes a Redis event,
   - periodically updates partial output in PostgreSQL.
7. FastAPI forwards Redis events as SSE.
8. The frontend renders chunks incrementally.
9. On completion, failure, or cancellation, the Worker publishes a terminal event.

SSE event examples:

```text
event: task_started
data: {"taskId":"...","status":"running"}

event: token
data: {"text":"hello"}

event: task_done
data: {"status":"done","latencyMs":2810}
```

## 7. Cancellation Design

Cancellation is distributed because the frontend, API service, queue, worker, Redis, and database are separate.

Flow:

1. User clicks stop.
2. Frontend calls `DELETE /api/task/{taskId}`.
3. FastAPI updates PostgreSQL status from `pending` or `running` to `cancelling`.
4. FastAPI writes a Redis cancel flag, for example `cancel:{taskId}=1`.
5. If the task has not started, the Worker skips it when it sees the cancelled status.
6. If the task is running, the Worker checks the cancel flag between DeepSeek stream chunks.
7. The Worker closes the upstream model stream, persists status `cancelled`, and publishes a terminal SSE event.
8. The frontend closes the stream and shows the partial output as cancelled.

The final states are:

- `done`
- `failed`
- `cancelled`

Temporary states are:

- `pending`
- `running`
- `cancelling`

## 8. API Design

### `GET /api/functions`

Returns all supported functions.

### `POST /api/task`

Creates a task and enqueues work.

Request:

```json
{
  "functionType": "translate",
  "inputText": "Hello",
  "params": {
    "from": "en",
    "to": "zh"
  }
}
```

Response:

```json
{
  "taskId": "uuid",
  "status": "pending"
}
```

### `GET /api/task/{taskId}/stream`

SSE endpoint for live task events.

### `GET /api/task/{taskId}`

Returns one task detail.

### `GET /api/tasks`

Returns task records with filters:

- `functionType`
- `status`
- `keyword`
- `page`
- `pageSize`

### `DELETE /api/task/{taskId}`

Requests task cancellation.

## 9. Data Model

Primary table: `tasks`

Fields:

- `id`: UUID primary key.
- `function_type`: `translate` or `summarize`.
- `input_text`: original user input.
- `output_text`: generated result or partial result.
- `params`: JSONB.
- `status`: task status.
- `error_message`: nullable text.
- `latency_ms`: nullable integer.
- `created_at`: timestamp.
- `started_at`: nullable timestamp.
- `finished_at`: nullable timestamp.
- `cancelled_at`: nullable timestamp.

Indexes:

- `status`
- `function_type`
- `created_at`
- optional full-text index for keyword search after v1 if needed.

## 10. CLI Design

Commands:

```bash
ai-app translate --text "Hello" --from en --to zh
ai-app summarize --text "long text..." --max-points 3
```

Behavior:

- Calls `POST /api/task`.
- Subscribes to `GET /api/task/{taskId}/stream`.
- Prints streamed chunks to stdout.
- Supports interruption with Ctrl+C, which calls `DELETE /api/task/{taskId}`.

## 11. Agent Skill Design

`skill.md` will describe:

- What the CLI does.
- Required environment variables, such as API base URL.
- How an Agent should invoke translation.
- How an Agent should invoke summarization.
- Expected outputs and failure cases.

The repository should include a screenshot showing an Agent discovering and running the CLI.

## 12. Configuration

Environment variables:

- `DEEPSEEK_API_KEY`
- `DEEPSEEK_BASE_URL`, default `https://api.deepseek.com`
- `DEEPSEEK_MODEL`, configurable
- `DATABASE_URL`
- `REDIS_URL`
- `CELERY_BROKER_URL`
- `CELERY_RESULT_BACKEND`
- `TASK_TIMEOUT_SECONDS`

The implementation should fail clearly when `DEEPSEEK_API_KEY` is missing, because this project is intentionally designed for real API calls instead of local mock output.

## 13. Error Handling

Common errors:

- Missing or invalid API key.
- DeepSeek API timeout.
- DeepSeek rate limit.
- Invalid request params.
- Redis unavailable.
- PostgreSQL unavailable.
- Task not found.
- Task already completed when cancellation is requested.

User-facing behavior:

- Show concise error messages in the page.
- Persist failed task status and error message.
- Emit `task_failed` SSE event where possible.

## 14. Verification Criteria

The first version is acceptable when:

- `GET /api/functions` returns all three functions.
- Translation tasks stream real DeepSeek output to the browser.
- Summarization tasks stream real DeepSeek output to the browser.
- Stop/cancel changes a running task to `cancelled`.
- Completed, failed, and cancelled tasks appear in the records page.
- Records can be filtered by type, status, and keyword.
- CLI can run translation and summarization through the backend.
- `skill.md` explains how Agents invoke the CLI.
- Docker Compose starts frontend, API, worker, Redis, and PostgreSQL.

## 15. References

- DeepSeek API docs: https://api-docs.deepseek.com/
- DeepSeek Chat Completion API: https://api-docs.deepseek.com/api/create-chat-completion
- FastAPI custom responses and streaming responses: https://fastapi.tiangolo.com/advanced/custom-response/
- MDN Server-sent events: https://developer.mozilla.org/en-US/docs/Web/API/Server-sent_events
- MDN ReadableStream: https://developer.mozilla.org/en-US/docs/Web/API/ReadableStream
