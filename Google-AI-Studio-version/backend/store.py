"""
store.py — JSON-file run store. One file per run.
"""

import json
import time
import uuid
from pathlib import Path

RUNS_DIR = Path(__file__).resolve().parent / "runs"


def new_run_id() -> str:
    return time.strftime("%Y%m%d-%H%M%S-") + uuid.uuid4().hex[:6]


def save_run(run_id: str, data: dict) -> None:
    RUNS_DIR.mkdir(parents=True, exist_ok=True)
    (RUNS_DIR / f"{run_id}.json").write_text(
        json.dumps(data, indent=2), encoding="utf-8"
    )


def load_run(run_id: str) -> dict | None:
    p = RUNS_DIR / f"{run_id}.json"
    if not p.exists():
        return None
    return json.loads(p.read_text(encoding="utf-8"))


def list_runs() -> list[dict]:
    RUNS_DIR.mkdir(parents=True, exist_ok=True)
    out = []
    for p in sorted(RUNS_DIR.glob("*.json"), reverse=True):
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
            out.append({
                "id": p.stem,
                "title": d.get("title", p.stem),
                "status": d.get("status", "unknown"),
                "created_at": d.get("created_at", ""),
                "model": d.get("model", ""),
            })
        except Exception:
            continue
    return out