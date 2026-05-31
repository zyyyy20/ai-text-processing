# AI 文本处理应用

这是一个基于 DeepSeek 的 AI 文本处理应用，支持中译英、英译中和文本总结。应用通过后端调用真实 DeepSeek 流式接口，并在前端实时展示生成结果。

## 技术栈

- React + TypeScript + Vite
- FastAPI
- PostgreSQL
- Redis
- Celery
- DeepSeek OpenAI 兼容接口
- Python click 命令行工具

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
pip install -e cli
ai-app translate --text "Hello" --from en --to zh
ai-app summarize --text "Long text..." --max-points 3
```

## 文档

- 产品设计：`docs/superpowers/specs/2026-05-30-ai-text-processing-product-design.md`
- API 说明：`docs/api.md`
- Agent Skill：`skill.md`
