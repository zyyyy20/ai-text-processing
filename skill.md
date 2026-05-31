# AI 文本处理命令行 Skill

当 Agent 需要通过本地 AI 文本处理后端执行翻译或总结任务时，使用这个 skill。

## 使用前提

- 后端 API 已经启动。
- `AI_APP_API_BASE_URL` 指向 API 地址，默认值为 `http://localhost:8000`。
- 命令行工具已经安装：`pip install -e cli`。

## 翻译

```bash
ai-app translate --text "Hello" --from en --to zh
```

如果需要中译英，使用 `--from zh --to en`。

## 总结

```bash
ai-app summarize --text "Long text..." --max-points 3
```

## 取消任务

如果生成时间过长，可以在命令行中按 `Ctrl+C` 中断。CLI 会向后端发送 `DELETE /api/task/{taskId}`，请求取消正在运行的任务。

## 输出

命令会把模型输出以流式方式打印到标准输出。任务失败时，会打印 API 错误或流式连接错误。
