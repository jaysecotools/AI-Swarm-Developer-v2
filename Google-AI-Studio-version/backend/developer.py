"""
developer.py — the Developer agent.

Given a plan and a Toolbox, iterates tool calls until:
  (a) the app builds, and
  (b) the model emits {"tool": "done"}.

The build must succeed before `done` is accepted. If the model claims
done without a passing build, the loop refuses and prompts it to build.
Writing a file after a passing build invalidates the build, forcing a
re-verify.
"""

import json
import shlex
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
  6. Only once the build passes, emit {{"tool":"done","summary":"..."}}.

IMPORTANT: you cannot emit 'done' until `npm run build` has succeeded.
If you write a file after a passing build, you must rebuild before 'done'.

Never invent file paths. Never run destructive commands.
Prefer editing existing files over creating many small ones.
"""


def develop(
    plan_text: str,
    toolbox: Toolbox,
    model: str | None = None,
    provider: str = "ollama",
    max_steps: int = 30,
) -> dict:
    system = SYSTEM_TEMPLATE.format(tool_schema=TOOL_SCHEMA)
    transcript = [f"PLAN:\n{plan_text}\n", "Begin."]
    history: list[dict] = []

    # Whether the most recent `npm run build` succeeded. Reset on write_file.
    last_build_ok = False

    for step in range(1, max_steps + 1):
        # Always keep transcript[0] (the PLAN) pinned in context.
        prompt = "\n\n".join([transcript[0], *transcript[1:][-11:]])
        try:
            raw = complete(system, prompt, model=model, provider=provider)
        except Exception as e:
            return {
                "ok": False,
                "reason": f"LLM error: {e}",
                "steps": step,
                "history": history,
                "build_ok": last_build_ok,
            }

        calls = _parse_calls(raw)
        if not calls:
            transcript.append(
                f"[step {step}] You emitted no valid JSON tool call. "
                f"Emit JSON objects with a \"tool\" key."
            )
            history.append({"step": step, "error": "no_json", "raw": raw[:400]})
            continue

        for call in calls:
            name = call.get("tool")

            if name == "done":
                if not last_build_ok:
                    transcript.append(
                        f"[step {step}] REFUSED: you cannot emit 'done' until "
                        f"`npm run build` has succeeded since your last write. "
                        f"Run it now and fix any errors."
                    )
                    history.append({"step": step, "error": "done_without_build"})
                    continue
                return {
                    "ok": True,
                    "summary": call.get("summary", ""),
                    "steps": step,
                    "history": history,
                    "build_ok": True,
                }

            if name == "abort":
                return {
                    "ok": False,
                    "reason": call.get("reason", ""),
                    "steps": step,
                    "history": history,
                    "build_ok": last_build_ok,
                }

            args = {k: v for k, v in call.items() if k != "tool"}
            result = toolbox.call(name, **args)

            # Writing a file invalidates any previous passing build.
            if name == "write_file" and result.ok:
                last_build_ok = False

            # Any run_command that runs `npm run build` updates the flag.
            if name == "run_command":
                cmd = (args.get("cmd") or "").strip()
                if _is_build_cmd(cmd):
                    last_build_ok = result.ok

            history.append({"step": step, "call": call, "result": result.to_json()})
            transcript.append(
                f"[step {step}] CALL: {json.dumps(call)}\n"
                f"RESULT: {json.dumps(result.to_json())}"
            )

    return {
        "ok": False,
        "reason": "step budget exhausted",
        "steps": max_steps,
        "history": history,
        "build_ok": last_build_ok,
    }


def _is_build_cmd(cmd: str) -> bool:
    try:
        parts = shlex.split(cmd)
    except ValueError:
        return False
    return parts[:3] == ["npm", "run", "build"] and "&&" not in parts and ";" not in parts


def _parse_calls(raw: str) -> list[dict]:
    """Extract JSON tool-call objects (single-line or multi-line) from model output."""
    calls: list[dict] = []
    decoder = json.JSONDecoder()
    idx = 0
    n = len(raw)

    while idx < n:
        start = raw.find("{", idx)
        if start == -1:
            break
        try:
            obj, end = decoder.raw_decode(raw, start)
            if isinstance(obj, dict) and "tool" in obj:
                calls.append(obj)
            idx = end
        except json.JSONDecodeError:
            idx = start + 1

    return calls