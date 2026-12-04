import { useEffect, useRef, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { fetchRun, streamRun } from "../api";
import LogStream from "./LogStream";
import TestReport from "./TestReport";
import type { Phase, StreamEvent, TestReport as TR } from "../types";

export default function RunView() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [phase, setPhase] = useState<Phase>("idle");
  const [events, setEvents] = useState<StreamEvent[]>([]);
  const [planText, setPlanText] = useState("");
  const [report, setReport] = useState<TR | null>(null);
  const [reviewText, setReviewText] = useState("");
  const [runId, setRunId] = useState<string>("");
  const [projectDir, setProjectDir] = useState<string>("");
  const [error, setError] = useState<string>("");
  const [loadingSaved, setLoadingSaved] = useState(false);
  const [status, setStatus] = useState<"running" | "passed" | "failed" | "idle">("idle");
  const started = useRef(false);

  useEffect(() => {
    if (id && id !== "new") {
      setLoadingSaved(true);
      fetchRun(id)
        .then((d) => {
          setRunId(d.id || id);
          setPlanText(d.plan || "");
          setProjectDir(d.project_dir || "");
          setReport(d.test_report || null);
          setReviewText(d.review || "");
          if (d.error) setError(d.error);
          const nextStatus =
            d.status === "passed" ? "passed" :
            d.status === "failed" ? "failed" : "idle";
          setStatus(nextStatus);
          setPhase(nextStatus === "passed" || nextStatus === "failed" ? "done" : "idle");
        })
        .catch((e) => setError(String(e)))
        .finally(() => setLoadingSaved(false));
      return;
    }

    if (started.current) return;
    started.current = true;

    const raw = sessionStorage.getItem("pending-run");
    if (!raw) {
      setError("No pending run");
      return;
    }
    sessionStorage.removeItem("pending-run");
    const { spec, model, provider, plan } = JSON.parse(raw) as {
      spec: string;
      model: string;
      provider: string;
      plan?: string;
    };

    setStatus("running");

    const { close } = streamRun(spec, model, provider, plan, (ev: StreamEvent) => {
      setEvents((prev) => [...prev, ev]);
      switch (ev.type) {
        case "phase":
          setPhase(ev.name as Phase);
          break;
        case "plan":
          setPlanText(ev.text);
          setRunId(ev.run_id);
          break;
        case "test_report":
          setReport(ev.report);
          break;
        case "review":
          setReviewText(ev.text);
          break;
        case "done": {
          setStatus(ev.status);
          setRunId(ev.run_id);
          setProjectDir(ev.project_dir);
          setPhase("done");
          if (ev.status === "failed") {
            const dev = ev.developer_ok ? "ok" : "failed";
            const test = ev.tester_ok ? "ok" : "failed";
            setError(`Run failed: developer=${dev}, tester=${test}`);
          }
          break;
        }
        case "error":
          setError(ev.message);
          setStatus("failed");
          break;
      }
    });

    return () => close();
  }, [id]);

  if (loadingSaved) {
    return <div className="p-8 text-slate-400">Loading run…</div>;
  }

  return (
    <div className="flex-1 grid grid-cols-1 lg:grid-cols-[420px_minmax(0,1fr)] w-full">
      <aside className="border-r border-ink-700 bg-ink-800/30 flex flex-col overflow-hidden">
        <div className="px-6 py-4 border-b border-ink-700">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-medium text-white">Run</h2>
            <StatusBadge status={status} />
          </div>
          {runId && (
            <div className="text-xs text-slate-500 mt-1 font-mono">{runId}</div>
          )}
        </div>
        <div className="flex-1 overflow-y-auto scrollbar-thin p-6 space-y-6">
          <PhaseIndicator current={phase} />
          {planText && (
            <div>
              <div className="text-xs uppercase tracking-wider text-slate-500 mb-2">Plan</div>
              <pre className="text-xs text-slate-300 whitespace-pre-wrap font-mono bg-ink-900 border border-ink-700 rounded-lg p-3 max-h-72 overflow-y-auto scrollbar-thin">
                {planText}
              </pre>
            </div>
          )}
          {report && (
            <div>
              <div className="text-xs uppercase tracking-wider text-slate-500 mb-2">Tests</div>
              <TestReport report={report} />
            </div>
          )}
          {projectDir && (
            <div>
              <div className="text-xs uppercase tracking-wider text-slate-500 mb-2">Project</div>
              <div className="text-xs font-mono text-slate-400 break-all bg-ink-900 border border-ink-700 rounded-lg p-3">
                {projectDir}
              </div>
              <button
                onClick={() => navigate("/")}
                className="mt-3 w-full px-4 py-2 bg-accent-500 hover:bg-accent-600 text-white text-sm rounded-lg transition-colors"
              >
                New run
              </button>
            </div>
          )}
        </div>
      </aside>
      <main className="flex flex-col overflow-hidden">
        <div className="px-6 py-4 border-b border-ink-700 flex items-center justify-between">
          <h2 className="text-sm font-medium text-white">Activity</h2>
          <div className="text-xs text-slate-500">{events.length} events</div>
        </div>
        <div className="flex-1 overflow-hidden">
          <LogStream events={events} />
        </div>
        {error && (
          <div className="border-t border-red-500/30 bg-red-500/10 px-6 py-3 text-xs text-red-300">
            {error}
          </div>
        )}
        {reviewText && (
          <div className="border-t border-ink-700 max-h-72 overflow-y-auto scrollbar-thin p-6 bg-ink-800/30">
            <div className="text-xs uppercase tracking-wider text-slate-500 mb-2">Reviewer</div>
            <pre className="text-xs text-slate-300 whitespace-pre-wrap font-mono">
              {reviewText}
            </pre>
          </div>
        )}
      </main>
    </div>
  );
}

function StatusBadge({ status }: { status: string }) {
  const map: Record<string, string> = {
    idle: "bg-ink-700 text-slate-400",
    running: "bg-blue-500/20 text-blue-300 border border-blue-500/30",
    passed: "bg-emerald-500/20 text-emerald-300 border border-emerald-500/30",
    failed: "bg-red-500/20 text-red-300 border border-red-500/30",
  };
  return (
    <span className={`px-2 py-0.5 text-xs rounded-full ${map[status] || map.idle}`}>
      {status}
    </span>
  );
}

function PhaseIndicator({ current }: { current: Phase }) {
  const phases: { id: Phase; label: string }[] = [
    { id: "plan", label: "Plan" },
    { id: "scaffold", label: "Scaffold" },
    { id: "develop", label: "Develop" },
    { id: "test", label: "Test" },
    { id: "review", label: "Review" },
  ];
  const order = phases.map((p) => p.id);
  const currentIndex = order.indexOf(current);

  return (
    <div className="space-y-2">
      {phases.map((p, i) => {
        const done = currentIndex > i || current === "done";
        const active = current === p.id;
        return (
          <div key={p.id} className="flex items-center gap-3">
            <div
              className={`w-5 h-5 rounded-full flex items-center justify-center text-[10px] ${
                done ? "bg-emerald-500 text-white" :
                active ? "bg-accent-500 text-white animate-pulse" :
                "bg-ink-700 text-slate-500"
              }`}
            >
              {done ? "✓" : i + 1}
            </div>
            <span
              className={`text-sm ${
                active ? "text-white font-medium" :
                done ? "text-slate-300" : "text-slate-500"
              }`}
            >
              {p.label}
            </span>
          </div>
        );
      })}
    </div>
  );
}