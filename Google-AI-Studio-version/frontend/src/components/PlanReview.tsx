interface Props {
  plan: string;
  onApprove: () => void;
  onBack: () => void;
  busy?: boolean;
}

export default function PlanReview({ plan, onApprove, onBack, busy }: Props) {
  return (
    <div className="space-y-4">
      <div className="bg-ink-800 border border-ink-700 rounded-xl overflow-hidden">
        <div className="px-4 py-2.5 border-b border-ink-700 flex items-center justify-between">
          <span className="text-sm font-medium text-white">Proposed plan</span>
          <button
            onClick={onBack}
            className="text-xs text-slate-400 hover:text-white transition-colors"
          >
            Edit spec
          </button>
        </div>
        <pre className="p-4 text-xs text-slate-300 whitespace-pre-wrap max-h-96 overflow-y-auto scrollbar-thin font-mono">
          {plan}
        </pre>
      </div>
      <div className="flex gap-2">
        <button
          onClick={onApprove}
          disabled={busy}
          className="px-5 py-2.5 bg-accent-500 hover:bg-accent-600 disabled:opacity-50 text-white text-sm font-medium rounded-lg transition-colors"
        >
          Approve &amp; run pipeline →
        </button>
        <button
          onClick={onBack}
          className="px-5 py-2.5 bg-ink-700 hover:bg-ink-600 text-slate-200 text-sm rounded-lg transition-colors"
        >
          Back
        </button>
      </div>
    </div>
  );
}