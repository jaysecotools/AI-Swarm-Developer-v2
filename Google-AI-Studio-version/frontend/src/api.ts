import type { OllamaModel, Provider, RunSummary, StreamEvent } from "./types";

const BASE = import.meta.env.DEV ? "http://localhost:8000" : "";

export async function fetchModels(): Promise<{ models: OllamaModel[]; providers: Provider[] }> {
  const r = await fetch(`${BASE}/api/models`);
  if (!r.ok) throw new Error("Failed to load models");
  return r.json();
}

export async function fetchRuns(): Promise<RunSummary[]> {
  const r = await fetch(`${BASE}/api/runs`);
  if (!r.ok) throw new Error("Failed to load runs");
  const data = await r.json();
  return data.runs;
}

export async function fetchRun(id: string): Promise<any> {
  const r = await fetch(`${BASE}/api/runs/${encodeURIComponent(id)}`);
  if (!r.ok) throw new Error(`Run not found (${r.status})`);
  return r.json();
}

export async function previewPlan(spec: string, model: string, provider: string): Promise<string> {
  const r = await fetch(`${BASE}/api/plan`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ spec, model, provider }),
  });
  if (!r.ok) throw new Error(await r.text());
  const data = await r.json();
  return data.plan;
}

export function streamRun(
  spec: string,
  model: string,
  provider: string,
  plan: string | undefined,
  onEvent: (ev: StreamEvent) => void
): { close: () => void } {
  const controller = new AbortController();

  (async () => {
    const response = await fetch(`${BASE}/api/runs`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ spec, model, provider, plan }),
      signal: controller.signal,
    });
    if (!response.ok) throw new Error(await response.text());
    if (!response.body) throw new Error("No response body");

    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";

    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      const parts = buffer.split("\n\n");
      buffer = parts.pop() || "";
      for (const part of parts) {
        const line = part.trim();
        if (!line.startsWith("data: ")) continue;
        try {
          const ev = JSON.parse(line.slice(6)) as StreamEvent;
          onEvent(ev);
        } catch {}
      }
    }
  })().catch((err) => {
    if (err.name !== "AbortError") onEvent({ type: "error", message: String(err) });
  });

  return { close: () => controller.abort() };
}