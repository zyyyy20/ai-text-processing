import { useState } from "react";
import { Layout } from "./components/Layout";
import { FunctionListPage } from "./pages/FunctionListPage";
import { RecordsPage } from "./pages/RecordsPage";
import { SummarizePage } from "./pages/SummarizePage";
import { TranslatePage } from "./pages/TranslatePage";

export default function App() {
  const [view, setView] = useState("home");

  return (
    <Layout view={view} onViewChange={setView}>
      {view === "home" && <FunctionListPage onOpen={setView} />}
      {view === "translate_zh_en" && <TranslatePage source="zh" target="en" />}
      {view === "translate_en_zh" && <TranslatePage source="en" target="zh" />}
      {view === "summarize" && <SummarizePage />}
      {view === "records" && <RecordsPage />}
    </Layout>
  );
}
