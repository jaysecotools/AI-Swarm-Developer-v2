"""
app.py — FastAPI server.

Routes:
  GET  /api/models              -> {"models": [...], "providers": [...]}
  GET  /api/runs                -> list of runs
  GET  /api/runs/{id}           -> single run
  POST /api/plan                -> {plan: "..."} (preview only, no run)
  POST /api/runs                -> creates a run, returns SSE stream
  GET  /                        -> frontend (dist/) if present
"""

import json
import os
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from llm import list_ollama_models
from orchestrator import plan as make_plan
from swarm_runner import run_pipeline
from store import load_run, list_runs

app = FastAPI(title="AI Swarm Developer")
app.add_middleware(
    CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"],
)

ROOT = Path(__file__).resolve().parent.parent
FRONTEND_DIST = ROOT / "frontend" / "dist"


class PlanRequest(BaseModel):
    spec: str
    model: str | None = None
    provider: str = "ollama"


class RunRequest(BaseModel):
    spec: str
    model: str
    provider: str = "ollama"
    plan: str | None = None


@app.get("/api/models")
def models():
    ollama = list_ollama_models()
    providers = [{"id": "ollama", "label": "Ollama (local)"}]
    if os.environ.get("OPENAI_API_KEY"):
        providers.append({"id": "openai", "label": "OpenAI"})
    return {"models": ollama, "providers": providers}


@app.get("/api/runs")
def runs():
    return {"runs": list_runs()}


@app.get("/api/runs/{run_id}")
def get_run(run_id: str):
    r = load_run(run_id)
    if not r:
        raise HTTPException(404, "run not found")
    return r


@app.post("/api/plan")
def preview_plan(req: PlanRequest):
    if not req.spec.strip():
        raise HTTPException(400, "empty spec")
    try:
        text = make_plan(req.spec, req.model, req.provider)
    except Exception as e:
        raise HTTPException(500, str(e))
    return {"plan": text}


@app.post("/api/runs")
async def create_run(req: RunRequest):
    if not req.spec.strip():
        raise HTTPException(400, "empty spec")
    if not req.model.strip():
        raise HTTPException(400, "model is required")

    async def event_stream():
        async for event in run_pipeline(
            req.spec, req.model, req.provider, approved_plan=req.plan
        ):
            yield f"data: {json.dumps(event)}\n\n"
        yield 'data: {"type": "stream_end"}\n\n'

    return StreamingResponse(event_stream(), media_type="text/event-stream")


# Static frontend (only if built)
if FRONTEND_DIST.exists():
    app.mount("/assets", StaticFiles(directory=FRONTEND_DIST / "assets"), name="assets")

    @app.get("/")
    def index():
        return FileResponse(FRONTEND_DIST / "index.html")

    @app.get("/{path:path}")
    def spa(path: str):
        if path == "api" or path.startswith("api/"):
            raise HTTPException(404, "not found")
        candidate = FRONTEND_DIST / path
        if candidate.is_file():
            return FileResponse(candidate)
        return FileResponse(FRONTEND_DIST / "index.html")