"""
swarm_runner.py — the pipeline as an async event generator.

Events (dicts) yielded:
  {"type": "phase",   "name": "plan"|"scaffold"|"develop"|"test"|"review"}
  {"type": "token",   "phase": ..., "text": ...}      # LLM streaming (future)
  {"type": "plan",    "text": "..."}
  {"type": "tool_call", ...}                          # from Toolbox
  {"type": "dev_result", "ok": ..., "steps": ...}
  {"type": "test_report", ...}
  {"type": "review", "text": "..."}
  {"type": "done",   "status": "passed"|"failed"|"aborted"}
  {"type": "error",  "message": "..."}
"""

import asyncio
import json
import re
import subprocess
import sys
from pathlib import Path

from orchestrator import plan as make_plan
from developer import develop
from tester import test
from reviewer import review
from tools import Toolbox, Workspace
from store import new_run_id, save_run

ROOT = Path(__file__).resolve().parent.parent
GENERATOR = ROOT / "web_app_generator.py"
WORKSPACES = ROOT / "workspaces"
WORKSPACES.mkdir(exist_ok=True)


async def run_pipeline(spec: str, model: str, provider: str = "ollama"):
    run_id = new_run_id()
    state = {
        "id": run_id,
        "title": _title_from_spec(spec),
        "status": "running",
        "model": model,
        "provider": provider,
        "spec": spec,
        "plan": "",
        "created_at": _now(),
    }
    save_run(run_id, state)

    try:
        # ---- PLAN -----------------------------------------------------
        yield {"type": "phase", "name": "plan"}
        plan_text = await asyncio.to_thread(make_plan, spec, model, provider)
        state["plan"] = plan_text
        save_run(run_id, state)
        yield {"type": "plan", "text": plan_text, "run_id": run_id}

        # ---- SCAFFOLD -------------------------------------------------
        yield {"type": "phase", "name": "scaffold"}
        app_name = _slugify(_title_from_plan(plan_text))
        project_dir = WORKSPACES / app_name
        if project_dir.exists():
            # append suffix to avoid collision
            project_dir = WORKSPACES / f"{app_name}-{run_id[-6:]}"
        await asyncio.to_thread(_run_generator, project_dir.name, spec[:200])
        (project_dir / "plan.md").write_text(plan_text)
        yield {"type": "scaffold_done", "path": str(project_dir)}

        # ---- DEVELOP --------------------------------------------------
        yield {"type": "phase", "name": "develop"}
        loop = asyncio.get_running_loop()

        def _progress(ev: dict):
            loop.call_soon_threadsafe(_bridge.put_nowait, ev)

        # Simple bridge: run develop() in thread, poll an asyncio.Queue.
        _bridge: asyncio.Queue = asyncio.Queue()

        toolbox = Toolbox(Workspace(project_dir), progress=_progress)
        fut = asyncio.ensure_future(
            asyncio.to_thread(develop, plan_text, toolbox, model, provider)
        )

        dev_result = None
        while True:
            if fut.done() and _bridge.empty():
                dev_result = fut.result()
                break
            try:
                ev = await asyncio.wait_for(_bridge.get(), timeout=0.2)
                yield ev
            except asyncio.TimeoutError:
                continue

        (project_dir / "developer-log.json").write_text(json.dumps(dev_result["history"], indent=2))
        yield {"type": "dev_result", "ok": dev_result["ok"],
               "steps": dev_result["steps"], "reason": dev_result.get("reason", "")}

        # ---- TEST -----------------------------------------------------
        yield {"type": "phase", "name": "test"}
        report = await asyncio.to_thread(test, toolbox, _routes_from_plan(plan_text))
        (project_dir / "test-report.json").write_text(json.dumps(report, indent=2))
        yield {"type": "test_report", "report": report}

        # ---- REVIEW ---------------------------------------------------
        yield {"type": "phase", "name": "review"}
        try:
            verdict = await asyncio.to_thread(review, plan_text, dev_result, report, model, provider)
        except Exception as e:
            verdict = f"Reviewer failed: {e}"
        (project_dir / "review.md").write_text(verdict)
        yield {"type": "review", "text": verdict}

        # ---- DONE -----------------------------------------------------
        status = "passed" if report["passed"] else "failed"
        state.update({"status": status, "project_dir": str(project_dir),
                      "test_passed": report["passed"]})
        save_run(run_id, state)
        yield {"type": "done", "status": status, "run_id": run_id,
               "project_dir": str(project_dir)}

    except Exception as e:
        state["status"] = "failed"
        state["error"] = str(e)
        save_run(run_id, state)
        yield {"type": "error", "message": str(e)}


# ---- helpers ---------------------------------------------------------

def _now() -> str:
    import datetime
    return datetime.datetime.now().isoformat(timespec="seconds")

def _slugify(s: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
    return s or "app"

def _title_from_plan(plan_text: str) -> str:
    m = re.search(r"^#\s*Plan:\s*(.+)$", plan_text, re.MULTILINE)
    return m.group(1).strip() if m else "swarm-app"

def _title_from_spec(spec: str) -> str:
    first = spec.strip().splitlines()[0] if spec.strip() else "Untitled"
    return first[:80]

def _routes_from_plan(plan_text: str) -> list[str]:
    routes = re.findall(r"^-\s*(/[^\s—-]*)", plan_text, re.MULTILINE)
    return routes or ["/"]

def _run_generator(app_name: str, description: str) -> None:
    proc = subprocess.run(
        [sys.executable, str(GENERATOR)],
        cwd=WORKSPACES,
        input=f"{app_name}\n{description}\n",
        text=True, capture_output=True,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"web_app_generator failed:\n{proc.stdout}\n{proc.stderr}")