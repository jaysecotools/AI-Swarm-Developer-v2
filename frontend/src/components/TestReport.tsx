import type { TestReport as TR } from "../types";

export default function TestReport({ report }: { report: TR }) {
  return (
    <div className="space-y-1.5">
      {report.checks.map((c) => (
        <div key={c.name} className="flex items-start gap-2 text-xs">
          <span className={c.ok ? "text-emerald-400" : "text-red-400"}>
            {c.ok ? "✓" : "✗"}
          </span>
          <div className="min-w-0">
            <div className="text-slate-300">{c.name}</div>
            {!c.ok && c.detail && (
              <div className="text-slate-500 mt-0.5 break-words">{c.detail.slice(0, 200)}</div>
            )}
          </div>
        </div>
      ))}
    </div>
  );
}