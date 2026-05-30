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
