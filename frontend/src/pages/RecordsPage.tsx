import { useEffect, useMemo, useState } from "react";
import { getTasks } from "../api/client";
import type { TaskRecord } from "../types";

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
      <h1>Task Records</h1>
      <div className="filters">
        <select value={functionType} onChange={(event) => setFunctionType(event.target.value)}>
          <option value="">All functions</option>
          <option value="translate">Translate</option>
          <option value="summarize">Summarize</option>
        </select>
        <select value={status} onChange={(event) => setStatus(event.target.value)}>
          <option value="">All statuses</option>
          <option value="done">Done</option>
          <option value="failed">Failed</option>
          <option value="cancelled">Cancelled</option>
        </select>
        <input value={keyword} onChange={(event) => setKeyword(event.target.value)} placeholder="Keyword" />
      </div>
      {error && <p className="error">{error}</p>}
      <div className="records-layout">
        <table>
          <thead>
            <tr>
              <th>ID</th>
              <th>Type</th>
              <th>Status</th>
              <th>Latency</th>
              <th>Created</th>
            </tr>
          </thead>
          <tbody>
            {records.map((record) => (
              <tr key={record.id} onClick={() => setSelected(record)}>
                <td>{record.id.slice(0, 8)}</td>
                <td>{record.functionType}</td>
                <td>{record.status}</td>
                <td>{record.latencyMs ?? "-"}</td>
                <td>{new Date(record.createdAt).toLocaleString()}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <aside className="detail">
          {selected ? (
            <>
              <h2>{selected.id}</h2>
              <h3>Input</h3>
              <pre>{selected.inputText}</pre>
              <h3>Output</h3>
              <pre>{selected.outputText}</pre>
              <h3>Error</h3>
              <pre>{selected.errorMessage ?? "none"}</pre>
            </>
          ) : (
            <p>Select a task to inspect details.</p>
          )}
        </aside>
      </div>
    </section>
  );
}
