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

If your Docker installation exposes Compose as the standalone command, use:

```bash
docker-compose up --build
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
