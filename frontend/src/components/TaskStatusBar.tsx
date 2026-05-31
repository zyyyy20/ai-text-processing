import type { TaskStatus } from "../types";

interface Props {
  taskId: string | null;
  status: TaskStatus | "idle";
  onCancel: () => void;
}

export function TaskStatusBar({ taskId, status, onCancel }: Props) {
  const active = status === "pending" || status === "running" || status === "cancelling";
  const statusText: Record<TaskStatus | "idle", string> = {
    idle: "未开始",
    pending: "排队中",
    running: "处理中",
    cancelling: "取消中",
    done: "已完成",
    failed: "失败",
    cancelled: "已取消",
  };

  return (
    <div className="status-bar">
      <span>任务：{taskId ?? "暂无"}</span>
      <span className={`status status-${status}`}>{statusText[status]}</span>
      <button disabled={!active || status === "cancelling"} onClick={onCancel}>
        取消任务
      </button>
    </div>
  );
}
