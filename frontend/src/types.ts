export type TaskStatus = "pending" | "running" | "cancelling" | "done" | "failed" | "cancelled";

export interface FunctionItem {
  id: string;
  name: string;
  description: string;
  functionType: "translate" | "summarize";
  params: Record<string, string>;
}

export interface TaskRecord {
  id: string;
  functionType: string;
  inputText: string;
  outputText: string;
  params: Record<string, unknown>;
  status: TaskStatus;
  errorMessage: string | null;
  latencyMs: number | null;
  createdAt: string;
  startedAt: string | null;
  finishedAt: string | null;
  cancelledAt: string | null;
}
