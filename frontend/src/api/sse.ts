import { API_BASE_URL } from "./client";

export function openTaskStream(taskId: string, onEvent: (event: MessageEvent) => void): EventSource {
  const source = new EventSource(`${API_BASE_URL}/api/task/${taskId}/stream`);
  source.addEventListener("task_started", onEvent);
  source.addEventListener("token", onEvent);
  source.addEventListener("task_done", onEvent);
  source.addEventListener("task_failed", onEvent);
  source.addEventListener("task_cancelled", onEvent);
  return source;
}
