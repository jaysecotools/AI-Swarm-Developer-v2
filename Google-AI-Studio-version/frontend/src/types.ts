export interface OllamaModel {
  name: string;
  size: number;
  modified_at: string;
  provider: string;
}

export interface Provider {
  id: string;
  label: string;
}

export interface RunSummary {
  id: string;
  title: string;
  status: string;
  created_at: string;
  model: string;
}

export type Phase =
  | "idle"
  | "plan"
  | "scaffold"
  | "develop"
  | "test"
  | "review"
  | "done";

export interface ToolEvent {
  type: "tool_call";
  tool: string;
  args: Record<string, unknown>;
  result: { ok: boolean; output: string; error: string };
}

export interface TestCheck {
  name: string;
  ok: boolean;
  detail: string;
}

export interface TestReport {
  checks: TestCheck[];
  passed: boolean;
}

export type StreamEvent =
  | { type: "phase"; name: string }
  | { type: "plan"; text: string; run_id: string }
  | { type: "scaffold_done"; path: string }
  | ToolEvent
  | {
      type: "dev_result";
      ok: boolean;
      steps: number;
      reason?: string;
      build_ok?: boolean;
    }
  | { type: "test_report"; report: TestReport }
  | { type: "review"; text: string }
  | {
      type: "done";
      status: "passed" | "failed";
      run_id: string;
      project_dir: string;
      developer_ok?: boolean;
      tester_ok?: boolean;
    }
  | { type: "error"; message: string }
  | { type: "stream_end" };