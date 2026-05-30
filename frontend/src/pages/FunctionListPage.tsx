import { useEffect, useState } from "react";
import { getFunctions } from "../api/client";
import type { FunctionItem } from "../types";

export function FunctionListPage({ onOpen }: { onOpen: (view: string) => void }) {
  const [items, setItems] = useState<FunctionItem[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getFunctions().then(setItems).catch((err: unknown) => setError(String(err)));
  }, []);

  return (
    <section>
      <h1>AI Text Processing</h1>
      {error && <p className="error">{error}</p>}
      <div className="function-grid">
        {items.map((item) => (
          <button className="function-card" key={item.id} onClick={() => onOpen(item.id)}>
            <strong>{item.name}</strong>
            <span>{item.description}</span>
          </button>
        ))}
      </div>
    </section>
  );
}
