import { useEffect, useState } from "react";
import { Routes, Route, useNavigate, useParams } from "react-router-dom";
import Header from "./components/Header";
import SpecEditor from "./components/SpecEditor";
import RunView from "./components/RunView";
import RunList from "./components/RunList";

export default function App() {
  return (
    <div className="min-h-screen flex flex-col">
      <Header />
      <Routes>
        <Route path="/" element={<Home />} />
        <Route path="/runs" element={<RunList />} />
        <Route path="/runs/:id" element={<RunView />} />
      </Routes>
    </div>
  );
}

function Home() {
  const navigate = useNavigate();
  return (
    <main className="flex-1 flex items-stretch">
      <div className="grid grid-cols-1 lg:grid-cols-[minmax(0,1fr)_420px] w-full">
        <div className="p-8 lg:p-12 overflow-y-auto scrollbar-thin">
          <Intro />
          <SpecEditor
            onStart={(runId) => navigate(`/runs/${runId}`)}
          />
        </div>
        <aside className="border-l border-ink-700 bg-ink-800/50 p-8 lg:p-12 overflow-y-auto scrollbar-thin">
          <HowItWorks />
        </aside>
      </div>
    </main>
  );
}

function Intro() {
  return (
    <div className="max-w-2xl mb-8">
      <h1 className="text-3xl font-semibold text-white mb-3">
        Build an app with a small AI team.
      </h1>
      <p className="text-slate-400 leading-relaxed">
        Describe what you want. The <span className="text-accent-400">Orchestrator</span> plans it.
        You approve the plan. The <span className="text-accent-400">Developer</span> writes the code,
        the <span className="text-accent-400">Tester</span> verifies it, and an independent{" "}
        <span className="text-accent-400">Reviewer</span> gives a second opinion. Everything runs
        locally against your chosen model.
      </p>
    </div>
  );
}

function HowItWorks() {
  const steps = [
    ["1", "Plan", "A short markdown plan, presented for your approval."],
    ["2", "Scaffold", "A real React + TS + Tailwind app, produced by your generator."],
    ["3", "Develop", "The developer agent reads the tree, edits files, runs builds."],
    ["4", "Test", "Build, dist check, route check. Structured pass/fail."],
    ["5", "Review", "Independent reviewer reads the diff and test report."],
  ];
  return (
    <div>
      <h2 className="text-sm uppercase tracking-wider text-slate-500 mb-4">Pipeline</h2>
      <ol className="space-y-4">
        {steps.map(([n, title, desc]) => (
          <li key={n} className="flex gap-4">
            <div className="w-7 h-7 rounded-full bg-ink-700 border border-ink-600 flex items-center justify-center text-xs text-slate-300 font-mono">
              {n}
            </div>
            <div>
              <div className="text-white text-sm font-medium">{title}</div>
              <div className="text-slate-400 text-sm mt-0.5">{desc}</div>
            </div>
          </li>
        ))}
      </ol>
    </div>
  );
}