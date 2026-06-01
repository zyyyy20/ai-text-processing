import { API_BASE_URL } from "./client";

export function openTaskStream(taskId: string, onEvent: (event: MessageEvent) => void): EventSource {
  // EventSource 会保持一个 HTTP 长连接，对应后端 GET /api/task/{taskId}/stream。
  // 后端每 yield 一条 SSE，浏览器就触发下面注册的同名事件监听器。
  const source = new EventSource(`${API_BASE_URL}/api/task/${taskId}/stream`);
  source.addEventListener("task_started", onEvent);
  source.addEventListener("token", onEvent);
  source.addEventListener("task_done", onEvent);
  source.addEventListener("task_failed", onEvent);
  source.addEventListener("task_cancelled", onEvent);
  return source;
}
