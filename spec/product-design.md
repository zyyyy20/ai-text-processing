# 产品设计摘要

本项目实现一个 AI 文本处理平台，提供中译英、英译中和文本总结三个核心功能。

第一版采用 React、FastAPI、PostgreSQL、Redis、Celery 和 DeepSeek 流式接口。用户可以从 Web 前端或 CLI 提交文本处理任务，实时接收流式输出，取消正在执行的任务，并在任务记录页查看已持久化的输入、输出、耗时、状态和错误信息。

完整设计记录维护在 `docs/superpowers/specs/2026-05-30-ai-text-processing-product-design.md`。
