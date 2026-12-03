import { useEffect, useRef } from "react";
import type { StreamEvent } from "../types";

export default function LogStream({ events }: { events: StreamEvent[] }) {
  const scrollRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [events.length]);

  return (
    <div
      ref={scrollRef}
      className="h-full overflow-y-auto scrollbar-thin p-6 space-y-2 font-mono text-xs"
    >
      {events.length === 0 && (
        <div className="text-slate-500">Waiting for pipeline…</div>
      )}
      {events.map((ev, i) => (
        <EventRow key={i} ev={ev} />
      ))}
    </div>
  );
}

function EventRow({ ev }: { ev: StreamEvent }) {
  switch (ev.type) {
    case "phase":
      return (
        <div className="flex items-center gap-2 pt-3 first:pt-0">
          <div className="h-px flex-1 bg-ink-700" />
          <span className="text-accent-400 uppercase tracking-wider text-[10px] px-2">
            {ev.name}
          </span>
          <div className="h-px flex-1 bg-ink-700" />
        </div>
      );
    case "plan":
      return (
        <Line icon="◇" color="text-blue-400">
          plan produced ({ev.text.length} chars)
        </Line>
      );
    case "scaffold_done":
      return (
        <Line icon="◇" color="text-blue-400">
          scaffold → {ev.path}
        </Line>
      );
    case "tool_call": {
      const ok = ev.result.ok;
      const detail = ev.result.ok ? ev.result.output : ev.result.error;
      return (
        <div className="space-y-0.5">
          <Line icon={ok ? "●" : "✗"} color={ok ? "text-emerald-400" : "text-red-400"}>
            {ev.tool}
            {ev.args.path && <span className="text-slate-500"> {String(ev.args.path)}</span>}
            {ev.args.cmd && <span className="text-slate-500"> `{String(ev.args.cmd)}`</span>}
          </Line>
          {detail && (
            <pre className="ml-4 text-[10px] text-slate-500 whitespace-pre-wrap break-all max-h-32 overflow-hidden">
              {String(detail).slice(0, 800)}
            </pre>
          )}
        </div>
      );
    }
    case "dev_result":
      return (
        <Line
          icon={ev.ok ? "✓" : "✗"}
          color={ev.ok ? "text-emerald-400" : "text-red-400"}
        >
          develop{" "}
          {ev.ok
            ? `complete in ${ev.steps} steps (build ok)`
            : `failed: ${ev.reason || "unknown"}`}
        </Line>
      );
    case "test_report":
      return (
        <Line
          icon={ev.report.passed ? "✓" : "✗"}
          color={ev.report.passed ? "text-emerald-400" : "text-red-400"}
        >
          tests {ev.report.passed ? "passed" : "failed"} ({ev.report.checks.length} checks)
        </Line>
      );
    case "review":
      return (
        <Line icon="◇" color="text-blue-400">
          review complete
        </Line>
      );
    case "done":
      return (
        <Line
          icon={ev.status === "passed" ? "✓" : "✗"}
          color={ev.status === "passed" ? "text-emerald-400" : "text-red-400"}
        >
          run {ev.status}
        </Line>
      );
    case "error":
      return (
        <Line icon="✗" color="text-red-400">
          {ev.message}
        </Line>
      );
    case "stream_end":
      return null;
    default:
      return null;
  }
}

function Line({
  icon,
  color,
  children,
}: {
  icon: string;
  color: string;
  children: React.ReactNode;
}) {
  return (
    <div className="flex gap-2 items-start">
      <span className={`${color} flex-shrink-0`}>{icon}</span>
      <span className="text-slate-300 break-all">{children}</span>
    </div>
  );
}