import type { FunctionItem, TaskRecord } from "../types";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";

export async function getFunctions(): Promise<FunctionItem[]> {
  const response = await fetch(`${API_BASE_URL}/api/functions`);
  if (!response.ok) throw new Error("Failed to load functions");
  const body = await response.json();
  return body.functions;
}

export async function createTask(
  functionType: string,
  inputText: string,
  params: Record<string, unknown>,
) {
  const response = await fetch(`${API_BASE_URL}/api/task`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ functionType, inputText, params }),
  });
  if (!response.ok) throw new Error(await response.text());
  return response.json() as Promise<{ taskId: string; status: string }>;
}

export async function cancelTask(taskId: string): Promise<TaskRecord> {
  const response = await fetch(`${API_BASE_URL}/api/task/${taskId}`, { method: "DELETE" });
  if (!response.ok) throw new Error(await response.text());
  return response.json();
}

export async function getTasks(params: URLSearchParams): Promise<TaskRecord[]> {
  const response = await fetch(`${API_BASE_URL}/api/tasks?${params.toString()}`);
  if (!response.ok) throw new Error("Failed to load records");
  return response.json();
}

export { API_BASE_URL };
