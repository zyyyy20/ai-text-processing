# AI 文本处理应用

这是一个基于 DeepSeek 的 AI 文本处理应用，支持中译英、英译中和文本总结。应用通过后端调用真实 DeepSeek 流式接口，并在前端实时展示生成结果。

## 技术栈

- React + TypeScript + Vite：用于实现前端页面，代码位于 `frontend/src`。当前包含功能列表页、翻译页、总结页、任务记录筛选和详情页，通过 HTTP API 与后端交互，并通过 SSE 接收流式输出。
- FastAPI：用于实现后端 HTTP API，代码位于 `backend/app`。主要接口包括功能列表、创建任务、查询任务、任务记录筛选、取消任务和任务流式事件订阅。
- PostgreSQL：作为任务记录的持久化数据库，保存输入文本、输出结果、任务状态、耗时、错误信息和时间戳等数据。
- SQLAlchemy + Alembic：SQLAlchemy 负责 ORM 模型和数据库访问，Alembic 负责数据库迁移脚本，相关代码位于 `backend/app/db` 和 `backend/alembic`。
- Redis：用于 Celery 消息队列、任务结果后端、SSE 事件流缓存回放和取消任务标记；任务事件使用 Redis Streams 保存短期事件，避免前端晚连接时丢失 token。
- Celery：用于执行后台 AI 任务，worker 代码位于 `backend/app/workers`。后端创建任务后投递到 Celery 队列，由 worker 调用 DeepSeek 并持续写入任务状态。
- DeepSeek OpenAI 兼容接口：用于真实执行翻译和总结任务，调用逻辑位于 `backend/app/services/deepseek_client.py`。
- SSE：用于把模型生成 token 和任务终态实时推送给前端，后端入口是 `GET /api/task/{task_id}/stream`。
- Python click：用于实现命令行工具，代码位于 `cli/ai_app_cli`。支持翻译、总结和中断取消。
- Docker Compose：用于一键启动 PostgreSQL、Redis、FastAPI API、Celery worker 和前端服务，配置文件是 `docker-compose.yml`。
- Pytest：用于后端和 CLI 测试，测试代码位于 `backend/tests` 和 `cli/tests`。

## 项目目录结构

```text
ai-text-processing/
├── backend/                 # FastAPI 后端服务
│   ├── app/
│   │   ├── api/routes/      # HTTP API 路由，包括功能、任务、记录、取消和 SSE 接口
│   │   ├── core/            # 配置读取和全局设置
│   │   ├── db/              # SQLAlchemy 模型、数据库会话和仓储查询
│   │   ├── schemas/         # Pydantic 请求/响应模型
│   │   ├── services/        # DeepSeek 调用、Prompt 构建、Redis 事件、任务编排
│   │   └── workers/         # Celery 应用和后台任务执行逻辑
│   ├── alembic/             # 数据库迁移脚本
│   └── tests/               # 后端单元测试和接口测试
├── frontend/                # React + TypeScript 前端应用
│   ├── src/
│   │   ├── api/             # 前端请求后端 API 和 SSE 的封装
│   │   ├── components/      # 通用页面组件，如布局、状态栏、结果展示
│   │   └── pages/           # 功能列表、翻译、总结、任务记录页面
│   └── package.json         # 前端依赖和构建脚本
├── cli/                     # Python click 命令行工具
│   ├── ai_app_cli/          # CLI 命令实现
│   └── tests/               # CLI 测试
├── docs/                    # API 说明、演示流程和开发过程文档
├── res/                     # README 和答辩演示使用的功能截图
├── spec/                    # 产品设计摘要
├── docker-compose.yml       # 一键启动 PostgreSQL、Redis、API、worker、frontend
├── skill.md                 # 给 Agent 使用的本地 AI 文本处理 skill
├── agent.md                 # Agent 协作说明
├── .env.example             # 环境变量模板
└── README.md                # 项目说明文档
```

## 项目运行链路

用户在前端或 CLI 提交文本处理请求后，FastAPI 会先创建任务记录并写入 PostgreSQL，然后把任务投递到 Celery。Celery worker 从队列中取出任务，调用 DeepSeek 流式接口生成结果，并把 token、完成、失败、取消等事件写入该任务专属的 Redis Stream，例如 `task:{task_id}:events`。前端通过 SSE 连接 `GET /api/task/{task_id}/stream`，后端会从 Redis Stream 的 `0-0` 开始补读事件并继续等待新事件，因此即使前端略晚建立 SSE 连接，也能尽量补齐已经产生的 token；任务完成、失败或取消后，后端会更新 PostgreSQL 中的最终状态，任务记录页可继续筛选和查看详情。

## 功能演示

### 功能列表

首页通过 `GET /api/functions` 获取可用 AI 文本处理功能，用户可以进入中译英、英译中或文本总结页面。

![功能列表](res/功能列表图.png)

### 中译英

中译英页面支持文本输入、语言方向展示、任务状态反馈和 SSE 流式结果渲染。

![中译英](res/中译英.png)

### 英译中

英译中页面复用同一套任务创建与流式事件链路，只通过参数区分源语言和目标语言。

![英译中](res/英译中.png)

### 文本总结

文本总结页面支持长文本输入和要点数控制，结果由 DeepSeek 流式返回并实时展示。

![文本总结](res/任务总结.png)

### 取消任务

生成过程中点击取消后，前端调用 `DELETE /api/task/{task_id}`，后端写入取消标记，worker 检测到后停止继续生成并推送 `task_cancelled`。

![任务中止-文本总结](res/任务中止-文本总结.png)

### 任务记录

任务记录页从 PostgreSQL 查询历史任务，支持按功能类型、状态和关键词筛选，并可查看输入、输出、耗时和错误信息。

![任务记录](res/任务记录图.png)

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
