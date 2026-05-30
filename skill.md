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
