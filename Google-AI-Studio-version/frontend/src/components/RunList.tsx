import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { fetchRuns } from "../api";
import type { RunSummary } from "../types";

export default function RunList() {
  const [runs, setRuns] = useState<RunSummary[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchRuns().then(setRuns).finally(() => setLoading(false));
  }, []);

  return (
    <main className="flex-1 p-8 lg:p-12 max-w-5xl w-full mx-auto">
      <h1 className="text-2xl font-semibold text-white mb-6">Runs</h1>
      {loading ? (
        <div className="text-slate-500">Loading…</div>
      ) : runs.length === 0 ? (
        <div className="text-slate-500">
          No runs yet. <Link to="/" className="text-accent-400 hover:underline">Start one →</Link>
        </div>
      ) : (
        <div className="space-y-2">
          {runs.map((r) => (
            <Link
              key={r.id}
              to={`/runs/${r.id}`}
              className="block bg-ink-800 border border-ink-700 hover:border-ink-600 rounded-lg px-4 py-3 transition-colors"
            >
              <div className="flex items-center justify-between">
                <div className="min-w-0">
                  <div className="text-white text-sm font-medium truncate">{r.title}</div>
                  <div className="text-xs text-slate-500 mt-0.5 font-mono">{r.id} · {r.model}</div>
                </div>
                <span className={`px-2 py-0.5 text-xs rounded-full ${
                  r.status === "passed" ? "bg-emerald-500/20 text-emerald-300" :
                  r.status === "failed" ? "bg-red-500/20 text-red-300" :
                  "bg-ink-700 text-slate-400"
                }`}>{r.status}</span>
              </div>
            </Link>
          ))}
        </div>
      )}
    </main>
  );
}