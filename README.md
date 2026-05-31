# AI 文本处理应用

这是一个基于 DeepSeek 的 AI 文本处理应用，支持中译英、英译中和文本总结。应用通过后端调用真实 DeepSeek 流式接口，并在前端实时展示生成结果。

## 技术栈

- React + TypeScript + Vite：用于实现前端页面，代码位于 `frontend/src`。当前包含功能列表页、翻译页、总结页、任务记录筛选和详情页，通过 HTTP API 与后端交互，并通过 SSE 接收流式输出。
- FastAPI：用于实现后端 HTTP API，代码位于 `backend/app`。主要接口包括功能列表、创建任务、查询任务、任务记录筛选、取消任务和任务流式事件订阅。
- PostgreSQL：作为任务记录的持久化数据库，保存输入文本、输出结果、任务状态、耗时、错误信息和时间戳等数据。
- SQLAlchemy + Alembic：SQLAlchemy 负责 ORM 模型和数据库访问，Alembic 负责数据库迁移脚本，相关代码位于 `backend/app/db` 和 `backend/alembic`。
- Redis：用于 Celery 消息队列、任务结果后端、SSE 事件发布订阅和取消任务标记。
- Celery：用于执行后台 AI 任务，worker 代码位于 `backend/app/workers`。后端创建任务后投递到 Celery 队列，由 worker 调用 DeepSeek 并持续写入任务状态。
- DeepSeek OpenAI 兼容接口：用于真实执行翻译和总结任务，调用逻辑位于 `backend/app/services/deepseek_client.py`。
- SSE：用于把模型生成 token 和任务终态实时推送给前端，后端入口是 `GET /api/task/{task_id}/stream`。
- Python click：用于实现命令行工具，代码位于 `cli/ai_app_cli`。支持翻译、总结和中断取消。
- Docker Compose：用于一键启动 PostgreSQL、Redis、FastAPI API、Celery worker 和前端服务，配置文件是 `docker-compose.yml`。
- Pytest：用于后端和 CLI 测试，测试代码位于 `backend/tests` 和 `cli/tests`。

## 项目运行链路

用户在前端或 CLI 提交文本处理请求后，FastAPI 会先创建任务记录并写入 PostgreSQL，然后把任务投递到 Celery。Celery worker 从队列中取出任务，调用 DeepSeek 流式接口生成结果，并通过 Redis Pub/Sub 发布 token 事件。前端通过 SSE 订阅任务事件，实时展示输出；任务完成、失败或取消后，后端会更新 PostgreSQL 中的最终状态，任务记录页可继续筛选和查看详情。

## 本地运行

```bash
cp .env.example .env
# 在 .env 中填写 DEEPSEEK_API_KEY
docker compose up --build
```

如果你的 Docker 环境使用独立的 Compose 命令，请改用：

```bash
docker-compose up --build
```

启动后访问：

- 前端：http://localhost:5173
- API：http://localhost:8000

## 命令行工具

```bash
py -3.11 -m pip install -e cli
ai-app translate --text "Hello" --from en --to zh
ai-app summarize --text "Long text..." --max-points 3
```

## 文档

- 产品设计：`docs/superpowers/specs/2026-05-30-ai-text-processing-product-design.md`
- API 说明：`docs/api.md`
- Agent Skill：`skill.md`
