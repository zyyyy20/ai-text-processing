import { FileText, History, Home } from "lucide-react";
import type { ReactNode } from "react";

interface LayoutProps {
  view: string;
  onViewChange: (view: string) => void;
  children: ReactNode;
}

export function Layout({ view, onViewChange, children }: LayoutProps) {
  return (
    <div className="app">
      <aside className="sidebar">
        <div className="brand">AI Text Studio</div>
        <button className={view === "home" ? "active" : ""} onClick={() => onViewChange("home")}>
          <Home size={18} /> Functions
        </button>
        <button
          className={view === "records" ? "active" : ""}
          onClick={() => onViewChange("records")}
        >
          <History size={18} /> Records
        </button>
        <div className="sidebar-note">
          <FileText size={16} /> DeepSeek streaming tasks
        </div>
      </aside>
      <main className="main">{children}</main>
    </div>
  );
}
