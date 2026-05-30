interface Props {
  text: string;
  error: string | null;
}

export function ResultStream({ text, error }: Props) {
  return (
    <section className="result">
      {error ? <div className="error">{error}</div> : <pre>{text || "Streaming output appears here."}</pre>}
    </section>
  );
}
