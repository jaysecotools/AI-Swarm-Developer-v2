import json
from tools import Toolbox, TOOL_SCHEMA
from llm import complete

SYSTEM_TEMPLATE = """You are the Developer in a small AI software-development team.

You are given:
  (a) a plan for a web app
  (b) a project workspace, already scaffolded with a working
      React + TypeScript + Vite + Tailwind + React Router app
  (c) a set of tools

Implement the plan by emitting tool calls, ONE PER LINE.
Do not write prose. Do not write markdown fences. Emit JSON objects.

{tool_schema}

Strategy:
  1. read_tree to see the scaffold.
  2. read_file on the files you'll change.
  3. write_file the new versions.
  4. run_command "npm run build" to verify.
  5. If build fails, read the error, fix, re-build.
  6. When build passes, emit {{"tool":"done","summary":"..."}}.

Never invent file paths. Never run destructive commands.
Prefer editing existing files over creating many small ones.
"""

def develop(plan_text: str, toolbox: Toolbox, model: str | None = None,
            provider: str = "ollama", max_steps: int = 30) -> dict:
    system = SYSTEM_TEMPLATE.format(tool_schema=TOOL_SCHEMA)
    transcript = [f"PLAN:\n{plan_text}\n", "Begin."]
    history: list[dict] = []

    for step in range(1, max_steps + 1):
        prompt = "\n\n".join(transcript[-12:])
        try:
            raw = complete(system, prompt, model=model, provider=provider)
        except Exception as e:
            return {"ok": False, "reason": f"LLM error: {e}", "steps": step, "history": history}

        calls = _parse_calls(raw)
        if not calls:
            transcript.append(f"[step {step}] You emitted no JSON. Emit exactly one JSON object per line.")
            history.append({"step": step, "error": "no_json", "raw": raw[:400]})
            continue

        for call in calls:
            name = call.get("tool")
            if name == "done":
                return {"ok": True, "summary": call.get("summary", ""),
                        "steps": step, "history": history}
            if name == "abort":
                return {"ok": False, "reason": call.get("reason", ""),
                        "steps": step, "history": history}
            args = {k: v for k, v in call.items() if k != "tool"}
            result = toolbox.call(name, **args)
            history.append({"step": step, "call": call, "result": result.to_json()})
            transcript.append(
                f"[step {step}] CALL: {json.dumps(call)}\n"
                f"RESULT: {json.dumps(result.to_json())}"
            )

    return {"ok": False, "reason": "step budget exhausted", "steps": max_steps, "history": history}

def _parse_calls(raw: str) -> list[dict]:
    calls = []
    for line in raw.splitlines():
        line = line.strip()
        if not line or not line.startswith("{"):
            continue
        try:
            obj = json.loads(line)
            if isinstance(obj, dict) and "tool" in obj:
                calls.append(obj)
        except json.JSONDecodeError:
            continue
    return calls