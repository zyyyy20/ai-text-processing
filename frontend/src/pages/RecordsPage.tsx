import { useEffect, useMemo, useState } from "react";
import { getTasks } from "../api/client";
import type { TaskRecord } from "../types";

const functionTypeText: Record<string, string> = {
  translate: "翻译",
  summarize: "总结",
};

const statusText: Record<string, string> = {
  pending: "排队中",
  running: "处理中",
  cancelling: "取消中",
  done: "已完成",
  failed: "失败",
  cancelled: "已取消",
};

export function RecordsPage() {
  const [functionType, setFunctionType] = useState("");
  const [status, setStatus] = useState("");
  const [keyword, setKeyword] = useState("");
  const [records, setRecords] = useState<TaskRecord[]>([]);
  const [selected, setSelected] = useState<TaskRecord | null>(null);
  const [error, setError] = useState<string | null>(null);

  const params = useMemo(() => {
    const search = new URLSearchParams();
    if (functionType) search.set("functionType", functionType);
    if (status) search.set("status", status);
    if (keyword) search.set("keyword", keyword);
    return search;
  }, [functionType, status, keyword]);

  useEffect(() => {
    getTasks(params)
      .then((items) => {
        setRecords(items);
        setError(null);
      })
      .catch((err: unknown) => setError(String(err)));
  }, [params]);

  return (
    <section>
      <h1>任务记录</h1>
      <div className="filters">
        <select value={functionType} onChange={(event) => setFunctionType(event.target.value)}>
          <option value="">全部功能</option>
          <option value="translate">翻译</option>
          <option value="summarize">总结</option>
        </select>
        <select value={status} onChange={(event) => setStatus(event.target.value)}>
          <option value="">全部状态</option>
          <option value="done">已完成</option>
          <option value="failed">失败</option>
          <option value="cancelled">已取消</option>
        </select>
        <input value={keyword} onChange={(event) => setKeyword(event.target.value)} placeholder="关键词" />
      </div>
      {error && <p className="error">{error}</p>}
      <div className="records-layout">
        <table>
          <thead>
            <tr>
              <th>ID</th>
              <th>类型</th>
              <th>状态</th>
              <th>耗时</th>
              <th>创建时间</th>
            </tr>
          </thead>
          <tbody>
            {records.map((record) => (
              <tr key={record.id} onClick={() => setSelected(record)}>
                <td>{record.id.slice(0, 8)}</td>
                <td>{functionTypeText[record.functionType] ?? record.functionType}</td>
                <td>{statusText[record.status] ?? record.status}</td>
                <td>{record.latencyMs ? `${record.latencyMs} ms` : "-"}</td>
                <td>{new Date(record.createdAt).toLocaleString()}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <aside className="detail">
          {selected ? (
            <>
              <h2>{selected.id}</h2>
              <h3>输入</h3>
              <pre>{selected.inputText}</pre>
              <h3>输出</h3>
              <pre>{selected.outputText}</pre>
              <h3>错误</h3>
              <pre>{selected.errorMessage ?? "无"}</pre>
            </>
          ) : (
            <p>选择一条任务记录查看详情。</p>
          )}
        </aside>
      </div>
    </section>
  );
}
