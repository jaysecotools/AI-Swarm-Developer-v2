import { useState } from "react";
import ModelPicker from "./ModelPicker";
import PlanReview from "./PlanReview";
import { previewPlan } from "../api";

interface Props {
  onStart: (runId: string) => void;
}

const EXAMPLE = `A small recipe book app. Home page lists three example recipes as cards. Clicking a card opens a detail page showing ingredients and steps. An About page explains the app. State lives in a local TypeScript module; no backend.`;

export default function SpecEditor({ onStart }: Props) {
  const [spec, setSpec] = useState("");
  const [model, setModel] = useState("");
  const [provider, setProvider] = useState("ollama");
  const [phase, setPhase] = useState<"idle" | "planning" | "preview">("idle");
  const [planPreview, setPlanPreview] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const canPreview = spec.trim().length > 10 && !!model && !busy;

  async function handlePreview() {
    setError("");
    setBusy(true);
    setPhase("planning");
    try {
      const text = await previewPlan(spec, model, provider);
      setPlanPreview(text);
      setPhase("preview");
    } catch (e: any) {
      setError(String(e));
      setPhase("idle");
    } finally {
      setBusy(false);
    }
  }

  function handleApprove() {
    setBusy(true);
    sessionStorage.setItem(
      "pending-run",
      JSON.stringify({ spec, model, provider, plan: planPreview })
    );
    onStart("new");
  }

  function handleBack() {
    setPhase("idle");
    setPlanPreview("");
  }

  return (
    <div className="space-y-6 max-w-2xl">
      <div>
        <label className="block text-xs uppercase tracking-wider text-slate-500 mb-2">
          What do you want to build?
        </label>
        <textarea
          value={spec}
          onChange={(e) => setSpec(e.target.value)}
          placeholder={EXAMPLE}
          rows={8}
          className="w-full bg-ink-800 border border-ink-700 rounded-xl px-4 py-3 text-sm text-white placeholder-slate-600 focus:outline-none focus:border-accent-500 resize-y scrollbar-thin"
        />
        <div className="flex justify-between items-center mt-2 text-xs text-slate-500">
          <span>{spec.length} chars</span>
          <button
            onClick={() => setSpec(EXAMPLE)}
            className="hover:text-accent-400 transition-colors"
          >
            Use example
          </button>
        </div>
      </div>

      <ModelPicker
        value={model}
        provider={provider}
        onChange={setModel}
        onProviderChange={setProvider}
      />

      {error && (
        <div className="text-sm text-red-400 bg-red-500/10 border border-red-500/20 rounded-lg px-3 py-2">
          {error}
        </div>
      )}

      {phase === "preview" ? (
        <PlanReview
          plan={planPreview}
          onApprove={handleApprove}
          onBack={handleBack}
          busy={busy}
        />
      ) : (
        <button
          onClick={handlePreview}
          disabled={!canPreview}
          className="px-5 py-2.5 bg-accent-500 hover:bg-accent-600 disabled:opacity-50 disabled:cursor-not-allowed text-white text-sm font-medium rounded-lg transition-colors"
        >
          {phase === "planning" ? "Planning…" : "Generate plan preview →"}
        </button>
      )}
    </div>
  );
}