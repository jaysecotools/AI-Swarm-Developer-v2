#!/usr/bin/env python3
"""
start.py — fail-safe launcher for AI Swarm Developer.

Does the boring-but-critical things so you don't have to remember them:

  1. Checks Python version.
  2. Checks Node / npm are on PATH.
  3. Checks Ollama is reachable, lists your models.
  4. Creates backend/.venv and installs requirements if missing.
  5. Runs `npm install` in frontend/ if node_modules is missing.
  6. Builds the frontend if frontend/dist is missing or older than src/.
  7. Verifies web_app_generator.py is in place.
  8. Patches MAX_COMMAND_SECONDS in backend/tools.py to 600 (idempotent).
  9. Starts uvicorn and opens the browser.

Run:
    python start.py

Any check that can be auto-fixed is auto-fixed. Anything that can't is
printed clearly with the exact command to run.
"""

import os
import re
import shutil
import socket
import subprocess
import sys
import time
import urllib.request
import webbrowser
from pathlib import Path


ROOT = Path(__file__).resolve().parent
BACKEND = ROOT / "backend"
FRONTEND = ROOT / "frontend"
GENERATOR = ROOT / "web_app_generator.py"
HOST = "127.0.0.1"
PORT = 8000
MIN_PY = (3, 10)
MIN_NODE_MAJOR = 18


# ---------- small utilities ------------------------------------------------

def say(msg: str) -> None:
    print(f"[start] {msg}")

def ok(msg: str) -> None:
    print(f"[start]   \u2713 {msg}")

def warn(msg: str) -> None:
    print(f"[start]   ! {msg}")

def fail(msg: str, hint: str = "") -> None:
    print(f"\n[start] \u2717 {msg}")
    if hint:
        print(f"[start]   {hint}")
    sys.exit(1)


def which(cmd: str) -> str | None:
    return shutil.which(cmd)


def port_in_use(host: str, port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.3)
        return s.connect_ex((host, port)) == 0


def http_ok(url: str, timeout: float = 2.0) -> bool:
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return 200 <= r.status < 300
    except Exception:
        return False


# ---------- checks --------------------------------------------------------

def check_python() -> None:
    if sys.version_info < MIN_PY:
        fail(
            f"Python {MIN_PY[0]}.{MIN_PY[1]}+ required, found {sys.version.split()[0]}",
            "Install a newer Python from https://python.org",
        )
    ok(f"Python {sys.version.split()[0]}")


def check_node() -> None:
    node = which("node")
    npm = which("npm")
    if not node:
        fail(
            "Node.js not found on PATH",
            "Install from https://nodejs.org/ and reopen your terminal.",
        )
    if not npm:
        fail(
            "npm not found on PATH",
            "Reinstall Node.js from https://nodejs.org/ — npm ships with it.",
        )
    try:
        v = subprocess.check_output([node, "--version"], text=True).strip()
        major = int(v.lstrip("v").split(".")[0])
    except Exception:
        fail("Could not read node --version")
    if major < MIN_NODE_MAJOR:
        fail(
            f"Node {v} is too old (need >= {MIN_NODE_MAJOR})",
            "Install a newer Node from https://nodejs.org/",
        )
    ok(f"Node {v}")


def check_ollama() -> None:
    url = os.environ.get("OLLAMA_URL", "http://localhost:11434").rstrip("/") + "/api/tags"
    if not http_ok(url):
        print()
        warn("Ollama is not reachable at " + url)
        warn("The UI will load, but the model picker will be empty and runs will fail.")
        warn("Start Ollama in another terminal with: ollama serve")
        print()
        # Not fatal — the user may just be viewing the UI.
        return
    try:
        import json
        with urllib.request.urlopen(url, timeout=3) as r:
            data = json.loads(r.read())
        names = [m.get("name", "?") for m in data.get("models", [])]
        if not names:
            warn("Ollama is running, but no models are pulled.")
            warn("Pull one with: ollama pull qwen2.5-coder:7b")
        else:
            ok(f"Ollama reachable — {len(names)} model(s): {', '.join(names[:3])}"
               + (" …" if len(names) > 3 else ""))
    except Exception as e:
        warn(f"Ollama reachable but listing models failed: {e}")


def check_generator() -> None:
    if not GENERATOR.exists():
        fail(
            "web_app_generator.py not found at project root",
            f"Expected: {GENERATOR}",
        )
    ok("web_app_generator.py present")


def ensure_backend_venv() -> Path:
    """Create backend/.venv and install requirements if needed. Returns python path."""
    venv = BACKEND / ".venv"
    is_windows = sys.platform.startswith("win")
    py = venv / ("Scripts/python.exe" if is_windows else "bin/python")

    if not py.exists():
        say("Creating backend virtualenv…")
        subprocess.check_call([sys.executable, "-m", "venv", str(venv)])

    req = BACKEND / "requirements.txt"
    marker = venv / ".requirements-installed"
    if req.exists() and not marker.exists():
        say("Installing backend requirements…")
        subprocess.check_call([str(py), "-m", "pip", "install", "--upgrade", "pip", "-q"])
        subprocess.check_call([str(py), "-m", "pip", "install", "-r", str(req), "-q"])
        marker.write_text("ok")
    ok("Backend environment ready")
    return py


def ensure_frontend() -> None:
    npm_cmd = which("npm") or "npm"
    node_modules = FRONTEND / "node_modules"
    if not node_modules.exists():
        say("Installing frontend dependencies (first run, ~1 min)…")
        subprocess.check_call([npm_cmd, "install"], cwd=FRONTEND)
    ok("Frontend dependencies installed")

    dist = FRONTEND / "dist"
    src = FRONTEND / "src"
    needs_build = not dist.exists()
    if not needs_build:
        newest_src = max((p.stat().st_mtime for p in src.rglob("*") if p.is_file()), default=0)
        oldest_dist = min((p.stat().st_mtime for p in dist.rglob("*") if p.is_file()), default=0)
        needs_build = newest_src > oldest_dist

    if needs_build:
        say("Building frontend…")
        subprocess.check_call([npm_cmd, "run", "build"], cwd=FRONTEND)
        ok("Frontend built")
    else:
        ok("Frontend build is up to date")


def patch_timeout() -> None:
    """Make sure MAX_COMMAND_SECONDS in backend/tools.py is at least 600."""
    tools = BACKEND / "tools.py"
    if not tools.exists():
        return
    text = tools.read_text(encoding="utf-8")
    m = re.search(r"^MAX_COMMAND_SECONDS\s*=\s*(\d+)", text, re.MULTILINE)
    if not m:
        return
    current = int(m.group(1))
    if current >= 600:
        ok(f"Command timeout: {current}s")
        return
    text = re.sub(
        r"^MAX_COMMAND_SECONDS\s*=\s*\d+",
        "MAX_COMMAND_SECONDS = 600",
        text,
        count=1,
        flags=re.MULTILINE,
    )
    tools.write_text(text, encoding="utf-8")
    ok(f"Raised command timeout {current}s → 600s")

# ---------- run ----------------------------------------------------------

def start_server(py: Path) -> None:
    if port_in_use(HOST, PORT):
        fail(
            f"Port {PORT} is already in use",
            f"Stop whatever is on {HOST}:{PORT}, or change PORT in start.py.",
        )

    print()
    say(f"Starting server at http://{HOST}:{PORT}")
    say("Press Ctrl+C to stop.")
    print()

    env = os.environ.copy()
    env["PYTHONUNBUFFERED"] = "1"

    # Open the browser slightly after uvicorn boots.
    def _open_later():
        time.sleep(2.0)
        try:
            webbrowser.open(f"http://{HOST}:{PORT}")
        except Exception:
            pass

    import threading
    threading.Thread(target=_open_later, daemon=True).start()

    try:
        subprocess.run(
            [str(py), "-m", "uvicorn", "app:app", "--host", HOST, "--port", str(PORT)],
            cwd=BACKEND,
            env=env,
        )
    except KeyboardInterrupt:
        print("\n[start] Stopped.")


def main() -> None:
    print()
    print("=" * 60)
    print("  AI Swarm Developer — launcher")
    print("=" * 60)
    print()

    check_python()
    check_node()
    check_generator()
    check_ollama()

    py = ensure_backend_venv()
    ensure_frontend()
    patch_timeout()

    print()
    start_server(py)


if __name__ == "__main__":
    main()
