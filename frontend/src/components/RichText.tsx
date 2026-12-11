import type { ReactNode } from "react";

/** Renders text that may contain ```fenced``` code blocks and `inline code`. */
function inline(text: string, keyBase: string): ReactNode[] {
  return text.split(/(`[^`\n]+`)/g).map((part, i) =>
    part.startsWith("`") && part.endsWith("`") && part.length > 2 ? (
      <code
        key={`${keyBase}-${i}`}
        className="rounded bg-white/10 px-1 py-0.5 font-mono text-[0.85em]"
      >
        {part.slice(1, -1)}
      </code>
    ) : (
      <span key={`${keyBase}-${i}`}>{part}</span>
    )
  );
}

export default function RichText({ text }: { text: string }) {
  const parts = text.split(/```[a-zA-Z0-9+#-]*\n?([\s\S]*?)```/g);
  // split with one capture group alternates: text, code, text, code, ...
  return (
    <>
      {parts.map((part, i) =>
        i % 2 === 1 ? (
          <pre
            key={i}
            className="my-2 overflow-x-auto rounded-[var(--radius-md)] bg-black/40 p-3 font-mono text-xs text-[var(--color-text)]"
          >
            {part.replace(/\n$/, "")}
          </pre>
        ) : (
          <span key={i} className="whitespace-pre-wrap">
            {inline(part, String(i))}
          </span>
        )
      )}
    </>
  );
}