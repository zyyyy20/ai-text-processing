interface Props {
  text: string;
  error: string | null;
}

export function ResultStream({ text, error }: Props) {
  return (
    <section className="result">
      {error ? <div className="error">{error}</div> : <pre>{text || "流式输出会显示在这里。"}</pre>}
    </section>
  );
}
