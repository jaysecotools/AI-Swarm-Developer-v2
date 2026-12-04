"""
swarm_runner.py — the pipeline as an async event generator.

Events (dicts) yielded:
  {"type": "phase",   "name": "plan"|"scaffold"|"develop"|"test"|"review"}
  {"type": "plan",    "text": "...", "run_id": "..."}
  {"type": "scaffold_done", "path": "..."}
  {"type": "tool_call", ...}                          # from Toolbox
  {"type": "dev_result", "ok": ..., "steps": ..., "build_ok": ...}
  {"type": "test_report", "report": {...}}
  {"type": "review",  "text": "..."}
  {"type": "done",    "status": "passed"|"failed",
                      "developer_ok": bool, "tester_ok": bool, ...}
  {"type": "error",   "message": "..."}

A run is "passed" only if BOTH the Developer and the Tester succeed.
"""

import asyncio
import datetime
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


async def run_pipeline(
    spec: str,
    model: str,
    provider: str = "ollama",
    approved_plan: str | None = None,
):
    run_id = new_run_id()
    state = {
        "id": run_id,
        "title": _title_from_spec(spec),
        "status": "running",
        "model": model,
        "provider": provider,
        "spec": spec,
        "plan": approved_plan.strip() if approved_plan else "",
        "created_at": _now(),
    }
    save_run(run_id, state)

    try:
        # ---- PLAN -----------------------------------------------------
        yield {"type": "phase", "name": "plan"}
        if approved_plan and approved_plan.strip():
            plan_text = approved_plan.strip()
        else:
            plan_text = await asyncio.to_thread(make_plan, spec, model, provider)
            state["plan"] = plan_text
            save_run(run_id, state)
        yield {"type": "plan", "text": plan_text, "run_id": run_id}

        # ---- SCAFFOLD -------------------------------------------------
        yield {"type": "phase", "name": "scaffold"}
        app_name = _slugify(_title_from_plan(plan_text))
        project_dir = WORKSPACES / app_name
        if project_dir.exists():
            project_dir = WORKSPACES / f"{app_name}-{run_id[-6:]}"
        one_line_desc = " ".join(spec.split())[:200]
        await asyncio.to_thread(_run_generator, project_dir.name, one_line_desc)
        (project_dir / "plan.md").write_text(plan_text, encoding="utf-8")
        yield {"type": "scaffold_done", "path": str(project_dir)}

        # ---- DEVELOP --------------------------------------------------
        yield {"type": "phase", "name": "develop"}
        loop = asyncio.get_running_loop()
        _bridge: asyncio.Queue = asyncio.Queue()

        def _progress(ev: dict):
            loop.call_soon_threadsafe(_bridge.put_nowait, ev)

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

        (project_dir / "developer-log.json").write_text(
            json.dumps(dev_result["history"], indent=2),
            encoding="utf-8",
        )
        yield {
            "type": "dev_result",
            "ok": dev_result["ok"],
            "steps": dev_result["steps"],
            "reason": dev_result.get("reason", ""),
            "build_ok": dev_result.get("build_ok", False),
        }

        # ---- TEST -----------------------------------------------------
        yield {"type": "phase", "name": "test"}
        report = await asyncio.to_thread(test, toolbox, _routes_from_plan(plan_text))
        (project_dir / "test-report.json").write_text(
            json.dumps(report, indent=2),
            encoding="utf-8",
        )
        yield {"type": "test_report", "report": report}

        # ---- REVIEW ---------------------------------------------------
        yield {"type": "phase", "name": "review"}
        try:
            verdict = await asyncio.to_thread(
                review,
                plan_text,
                dev_result,
                report,
                Workspace(project_dir),
                model,
                provider,
            )
        except Exception as e:
            verdict = f"Reviewer failed: {e}"
        (project_dir / "review.md").write_text(verdict, encoding="utf-8")
        yield {"type": "review", "text": verdict}

        # ---- DONE -----------------------------------------------------
        developer_ok = bool(dev_result["ok"])
        tester_ok = bool(report["passed"])
        status = "passed" if (developer_ok and tester_ok) else "failed"

        state.update({
            "status": status,
            "project_dir": str(project_dir),
            "developer_ok": developer_ok,
            "tester_ok": tester_ok,
            "test_passed": tester_ok,
            "test_report": report,
            "review": verdict,
        })
        if status == "failed":
            state["error"] = (
                f"Run failed: developer={'ok' if developer_ok else 'failed'}, "
                f"tester={'ok' if tester_ok else 'failed'}"
            )
        save_run(run_id, state)
        yield {
            "type": "done",
            "status": status,
            "run_id": run_id,
            "project_dir": str(project_dir),
            "developer_ok": developer_ok,
            "tester_ok": tester_ok,
        }

    except Exception as e:
        state["status"] = "failed"
        state["error"] = str(e)
        save_run(run_id, state)
        yield {"type": "error", "message": str(e)}


# ---- helpers ---------------------------------------------------------

def _now() -> str:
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
        text=True,
        encoding="utf-8",
        capture_output=True,
    )
    if proc.returncode != 0:
        raise RuntimeError(
            f"web_app_generator failed:\n{proc.stdout}\n{proc.stderr}"
        )