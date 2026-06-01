# API 说明

后端服务基于 FastAPI 实现，默认地址为 `http://localhost:8000`。所有业务接口都以 `/api` 为前缀。

## GET /api/functions

获取前端可展示的 AI 文本处理功能列表。

响应示例：

```json
{
  "functions": [
    {
      "id": "translate_en_zh",
      "name": "英译中",
      "description": "将英文文本翻译成自然流畅的中文。",
      "functionType": "translate",
      "params": { "from": "en", "to": "zh" }
    }
  ]
}
```

## POST /api/task

创建 AI 处理任务。后端会先写入任务记录，再投递到 Celery 队列异步执行。

请求示例：

```json
{
  "functionType": "translate",
  "inputText": "Hello",
  "params": { "from": "en", "to": "zh" }
}
```

总结任务示例：

```json
{
  "functionType": "summarize",
  "inputText": "Long text...",
  "params": { "maxPoints": 3 }
}
```

响应示例：

```json
{
  "taskId": "24974bc1-3672-44a2-a0e9-3b56e5a809a1",
  "status": "pending"
}
```

## GET /api/task/{taskId}/stream

订阅任务的 SSE 流式事件。前端和 CLI 使用该接口实时接收模型 token、任务完成、失败或取消事件。

后端事件链路使用 Redis Streams：worker 会把每个任务的事件写入 `task:{taskId}:events`，SSE 接口从 `0-0` 开始读取该 Stream，先补发已产生的事件，再阻塞等待新事件。这样可以避免传统 Pub/Sub 在“前端还没连上、worker 已经开始发布”时丢失 token。任务已结束时，接口会用数据库里的终态信息兜底返回 `task_done`、`task_failed` 或 `task_cancelled`。

可能的事件：

- `task_started`：任务开始执行。
- `token`：模型生成的一段文本。
- `task_done`：任务执行完成。
- `task_failed`：任务执行失败。
- `task_cancelled`：任务已取消。

SSE 示例：

```text
event: token
data: {"text":"你好"}

event: task_done
data: {"status":"done","latencyMs":1352}
```

## GET /api/task/{taskId}

根据任务 ID 获取单条任务详情。

响应字段包括：

- `id`：任务 ID。
- `functionType`：功能类型，当前支持 `translate` 和 `summarize`。
- `inputText`：输入文本。
- `outputText`：输出文本。
- `params`：任务参数。
- `status`：任务状态。
- `errorMessage`：失败原因，成功时为空。
- `latencyMs`：任务耗时，单位毫秒。
- `createdAt`、`startedAt`、`finishedAt`、`cancelledAt`：任务时间戳。

## GET /api/tasks

查询任务记录列表，支持筛选和分页。

查询参数：

- `functionType`：按功能类型筛选，例如 `translate`、`summarize`。
- `status`：按任务状态筛选，例如 `done`、`failed`、`cancelled`。
- `keyword`：按输入文本关键词筛选。
- `page`：页码，默认 `1`。
- `pageSize`：每页数量，默认 `20`，最大 `100`。

示例：

```text
GET /api/tasks?functionType=translate&status=done&keyword=Hello&page=1&pageSize=20
```

## DELETE /api/task/{taskId}

请求取消任务。后端会把任务状态标记为 `cancelling`，并通过 Redis cancel flag 通知 Celery worker 停止生成。

如果任务已经完成、失败或取消，则返回当前任务状态，不会重复取消。
