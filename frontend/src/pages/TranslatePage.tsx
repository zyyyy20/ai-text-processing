import { useState } from "react";
import { cancelTask, createTask } from "../api/client";
import { openTaskStream } from "../api/sse";
import { ResultStream } from "../components/ResultStream";
import { TaskStatusBar } from "../components/TaskStatusBar";
import type { TaskStatus } from "../types";

export function TranslatePage({ source, target }: { source: "zh" | "en"; target: "zh" | "en" }) {
  const [input, setInput] = useState("");
  const [output, setOutput] = useState("");
  const [taskId, setTaskId] = useState<string | null>(null);
  const [status, setStatus] = useState<TaskStatus | "idle">("idle");
  const [error, setError] = useState<string | null>(null);

  async function submit() {
    setOutput("");
    setError(null);
    const created = await createTask("translate", input, { from: source, to: target });
    setTaskId(created.taskId);
    setStatus("pending");
    // 创建任务只返回 taskId；真正的模型输出通过 SSE 流实时返回。
    // token 事件用于追加结果，终态事件用于更新状态并关闭连接。
    const stream = openTaskStream(created.taskId, (event) => {
      const data = JSON.parse(event.data);
      if (event.type === "token") setOutput((current) => current + data.text);
      if (event.type === "task_started") setStatus("running");
      if (event.type === "task_done") {
        setStatus("done");
        stream.close();
      }
      if (event.type === "task_failed") {
        setStatus("failed");
        setError(data.error);
        stream.close();
      }
      if (event.type === "task_cancelled") {
        setStatus("cancelled");
        stream.close();
      }
    });
  }

  async function stop() {
    if (!taskId) return;
    setStatus("cancelling");
    await cancelTask(taskId);
  }

  return (
    <section>
      <h1>{source === "zh" ? "中译英" : "英译中"}</h1>
      <textarea value={input} onChange={(event) => setInput(event.target.value)} placeholder="请输入或粘贴待翻译文本" />
      <div className="actions">
        <button onClick={submit} disabled={!input.trim()}>
          开始生成
        </button>
      </div>
      <TaskStatusBar taskId={taskId} status={status} onCancel={stop} />
      <ResultStream text={output} error={error} />
    </section>
  );
}
