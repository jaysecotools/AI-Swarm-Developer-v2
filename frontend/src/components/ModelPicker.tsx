import { useEffect, useState } from "react";
import { fetchModels } from "../api";
import type { OllamaModel, Provider } from "../types";

interface Props {
  value: string;
  provider: string;
  onChange: (model: string) => void;
  onProviderChange: (provider: string) => void;
}

export default function ModelPicker({ value, provider, onChange, onProviderChange }: Props) {
  const [models, setModels] = useState<OllamaModel[]>([]);
  const [providers, setProviders] = useState<Provider[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    fetchModels()
      .then((d) => {
        setModels(d.models);
        setProviders(d.providers);
        if (!value && d.models.length > 0) onChange(d.models[0].name);
      })
      .catch((e) => setError(String(e)))
      .finally(() => setLoading(false));
  }, []);

  const coderFriendly = (name: string) =>
    /coder|code|deepseek|qwen|llama3/i.test(name);

  return (
    <div className="space-y-3">
      {providers.length > 1 && (
        <div>
          <label className="block text-xs uppercase tracking-wider text-slate-500 mb-1.5">
            Provider
          </label>
          <div className="flex gap-1 p-1 bg-ink-800 rounded-lg border border-ink-700">
            {providers.map((p) => (
              <button
                key={p.id}
                onClick={() => onProviderChange(p.id)}
                className={`flex-1 px-3 py-1.5 text-sm rounded-md transition-colors ${
                  provider === p.id
                    ? "bg-ink-600 text-white"
                    : "text-slate-400 hover:text-white"
                }`}
              >
                {p.label}
              </button>
            ))}
          </div>
        </div>
      )}

      <div>
        <label className="block text-xs uppercase tracking-wider text-slate-500 mb-1.5">
          Model
        </label>
        {loading ? (
          <div className="text-sm text-slate-500 py-2">Loading models…</div>
        ) : error ? (
          <div className="text-sm text-red-400 py-2">
            {error}. Is Ollama running? <code className="text-xs">ollama serve</code>
          </div>
        ) : (
          <div className="relative">
            <select
              value={value}
              onChange={(e) => onChange(e.target.value)}
              className="w-full appearance-none bg-ink-800 border border-ink-700 rounded-lg px-3 py-2.5 text-sm text-white focus:outline-none focus:border-accent-500"
            >
              {models.map((m) => (
                <option key={m.name} value={m.name}>
                  {m.name}
                  {coderFriendly(m.name) ? "  ★ coder" : ""}
                  {"  · "}
                  {(m.size / 1e9).toFixed(1)}GB
                </option>
              ))}
              {models.length === 0 && (
                <option value="">No models found — run `ollama pull qwen2.5-coder:7b`</option>
              )}
            </select>
            <div className="pointer-events-none absolute right-3 top-1/2 -translate-y-1/2 text-slate-500 text-xs">
              ▼
            </div>
          </div>
        )}
      </div>
    </div>
  );
}