# 演示流程

本文档用于笔试评审或录屏演示，建议按下面顺序展示项目能力。

## 1. 启动服务

在项目根目录执行：

```bash
docker-compose up --build
```

启动后确认：

- 前端：http://localhost:5173
- API：http://localhost:8000/health

## 2. 展示功能列表

打开前端首页，展示三个功能入口：

- 中译英
- 英译中
- 文本总结

说明：功能列表来自 `GET /api/functions`，不是前端硬编码的纯静态页面。

## 3. 演示英译中流式输出

进入“英译中”页面，输入：

```text
Hello world, this is a streaming translation demo.
```

点击“开始生成”，观察页面实时输出中文翻译结果。

演示重点：

- 前端创建任务。
- 后端投递 Celery worker。
- worker 调用 DeepSeek。
- worker 把 token 写入 Redis Streams，后端 SSE 接口可从头补读并实时转发给前端。

## 4. 演示文本总结和取消任务

进入“文本总结”页面，粘贴一段较长文本，点击“开始生成”。

在生成过程中点击“取消任务”，展示任务状态从“处理中”进入“取消中/已取消”。

演示重点：

- 前端调用 `DELETE /api/task/{taskId}`。
- 后端写入取消状态。
- Redis cancel flag 通知 worker 停止继续生成。

## 5. 演示任务记录筛选和详情

打开“任务记录”页面，演示：

- 按功能类型筛选。
- 按状态筛选。
- 输入关键词筛选。
- 点击任务行查看输入、输出和错误详情。

说明：任务记录来自 PostgreSQL，支持刷新后继续查看历史任务。

## 6. 演示 CLI 工具

在项目根目录安装 CLI：

```bash
py -3.11 -m pip install -e cli
```

执行翻译：

```bash
ai-app translate --text "Hello" --from en --to zh
```

执行总结：

```bash
ai-app summarize --text "Long text..." --max-points 3
```

如果终端中文乱码，可先执行：

```bash
chcp 65001
```

## 7. 展示 Agent Skill

打开根目录 `skill.md`，说明其他 Agent 可以根据该 skill 调用本地 `ai-app` CLI 完成翻译和总结任务。

也可以展示项目内安装示例：

```text
.codex/skills/ai-text-processing/SKILL.md
```
