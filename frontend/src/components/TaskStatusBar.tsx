import type { TaskStatus } from "../types";

interface Props {
  taskId: string | null;
  status: TaskStatus | "idle";
  onCancel: () => void;
}

export function TaskStatusBar({ taskId, status, onCancel }: Props) {
  const active = status === "pending" || status === "running" || status === "cancelling";
  return (
    <div className="status-bar">
      <span>Task: {taskId ?? "none"}</span>
      <span className={`status status-${status}`}>{status}</span>
      <button disabled={!active || status === "cancelling"} onClick={onCancel}>
        Stop
      </button>
    </div>
  );
}
