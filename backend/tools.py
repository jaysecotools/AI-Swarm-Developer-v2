"""
tools.py — sandbox + tool interface.

Every agent action flows through Toolbox.call(). The progress callback
lets the UI stream tool events without changing agent code.

IMPORTANT: this is a controlled workspace, not a security sandbox.
- Paths are constrained to the workspace root and symlinks are rejected.
- Binaries are allowlisted.
- But the *behaviour* of those binaries is not constrained. `python`,
  `node`, and `npm` can run arbitrary code. Treat this as a guardrail
  against accidental damage from a well-behaved agent, not isolation
  against a hostile one.
"""

import json
import shlex
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable


ALLOWED_COMMANDS = {"npm", "npx", "node", "python", "python3", "ls", "cat", "pwd", "git"}
FORBIDDEN_SUBSTRINGS = ["rm -rf /", "sudo", "curl | sh", "wget | sh", "> /dev/", "chmod 777"]
MAX_COMMAND_SECONDS = 600
MAX_FILE_BYTES = 512_000


class ToolError(Exception):
    pass


@dataclass
class Workspace:
    """A sandboxed project directory agents may act inside."""
    root: Path

    def __post_init__(self):
        # Canonicalise the root exactly once. Every subsequent resolve()
        # compares against this fixed target.
        object.__setattr__(self, "root", self.root.resolve())

    def resolve(self, rel_path: str) -> Path:
        """Resolve a path inside the workspace, rejecting escapes and symlinks."""
        if rel_path.startswith("/") or ".." in Path(rel_path).parts:
            raise ToolError(f"Path escapes workspace: {rel_path}")

        candidate = self.root / rel_path
        try:
            resolved = candidate.resolve(strict=False)
        except OSError as e:
            raise ToolError(f"Could not resolve path {rel_path}: {e}")

        # Path.relative_to is boundary-safe: '/workspace-other' is not
        # considered a child of '/workspace'.
        try:
            resolved.relative_to(self.root)
        except ValueError:
            raise ToolError(f"Path escapes workspace (symlink): {rel_path}")

        return resolved


@dataclass
class ToolResult:
    ok: bool
    output: str = ""
    error: str = ""

    def to_json(self) -> dict:
        return {"ok": self.ok, "output": self.output, "error": self.error}


class Toolbox:
    """Executes tool calls emitted by agents."""

    def __init__(self, workspace: Workspace, progress: Callable[[dict], None] | None = None):
        self.ws = workspace
        self.log: list[dict] = []
        self.progress = progress or (lambda _e: None)

    # ---- tool: write_file -------------------------------------------------
    def write_file(self, path: str, content: str) -> ToolResult:
        try:
            target = self.ws.resolve(path)
            data = content.encode("utf-8")
            if len(data) > MAX_FILE_BYTES:
                return ToolResult(False, error=f"File too large: {len(data)} bytes")
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
            self._log("write_file", path=path, bytes=len(data))
            return ToolResult(True, output=f"Wrote {len(data)} bytes to {path}")
        except ToolError as e:
            return ToolResult(False, error=str(e))
        except OSError as e:
            return ToolResult(False, error=f"OSError: {e}")

    # ---- tool: read_file --------------------------------------------------
    def read_file(self, path: str) -> ToolResult:
        try:
            target = self.ws.resolve(path)
            if not target.exists():
                return ToolResult(False, error=f"Not found: {path}")
            return ToolResult(True, output=target.read_text(encoding="utf-8", errors="replace"))
        except ToolError as e:
            return ToolResult(False, error=str(e))
        except OSError as e:
            return ToolResult(False, error=f"OSError: {e}")

    # ---- tool: read_tree --------------------------------------------------
    def read_tree(self, path: str = ".", max_depth: int = 3) -> ToolResult:
        try:
            root = self.ws.resolve(path)
            if not root.is_dir():
                return ToolResult(False, error=f"Not a directory: {path}")
            lines = []
            for p in sorted(root.rglob("*")):
                rel = p.relative_to(self.ws.root)
                if len(rel.parts) > max_depth:
                    continue
                if "node_modules" in rel.parts or ".git" in rel.parts:
                    continue
                kind = "/" if p.is_dir() else ""
                lines.append(f"{rel}{kind}")
            return ToolResult(True, output="\n".join(lines))
        except ToolError as e:
            return ToolResult(False, error=str(e))

    # ---- tool: run_command ------------------------------------------------
    def run_command(self, cmd: str, cwd: str = ".") -> ToolResult:
        try:
            workdir = self.ws.resolve(cwd)
        except ToolError as e:
            return ToolResult(False, error=str(e))

        if not workdir.is_dir():
            return ToolResult(False, error=f"cwd is not a directory: {cwd}")

        lower = cmd.lower()
        for bad in FORBIDDEN_SUBSTRINGS:
            if bad in lower:
                return ToolResult(False, error=f"Forbidden command pattern: {bad}")

        try:
            parts = shlex.split(cmd)
        except ValueError as e:
            return ToolResult(False, error=f"Could not parse command: {e}")

        if not parts:
            return ToolResult(False, error="Empty command")

        if parts[0] not in ALLOWED_COMMANDS:
            return ToolResult(False, error=f"Command not allowed: {parts[0]}")

        try:
            proc = subprocess.run(
                parts,
                cwd=workdir,
                capture_output=True,
                text=True,
                timeout=MAX_COMMAND_SECONDS,
            )
            output = (proc.stdout or "") + (proc.stderr or "")
            self._log("run_command", cmd=cmd, cwd=cwd, code=proc.returncode)
            return ToolResult(
                ok=(proc.returncode == 0),
                output=output[-8000:],
                error="" if proc.returncode == 0 else f"exit {proc.returncode}",
            )
        except subprocess.TimeoutExpired:
            return ToolResult(False, error=f"Timeout after {MAX_COMMAND_SECONDS}s")
        except FileNotFoundError:
            return ToolResult(False, error=f"Binary not found: {parts[0]}")

    # ---- dispatch ---------------------------------------------------------
    def call(self, name: str, **kwargs: Any) -> ToolResult:
        handlers = {
            "write_file": self.write_file,
            "read_file": self.read_file,
            "read_tree": self.read_tree,
            "run_command": self.run_command,
        }
        if name not in handlers:
            result = ToolResult(False, error=f"Unknown tool: {name}")
        else:
            try:
                result = handlers[name](**kwargs)
            except TypeError as e:
                result = ToolResult(False, error=f"Bad arguments for {name}: {e}")

        self.progress({
            "type": "tool_call",
            "tool": name,
            "args": _redact(kwargs),
            "result": result.to_json(),
        })
        return result

    def _log(self, tool: str, **fields: Any) -> None:
        self.log.append({"tool": tool, **fields})


def _redact(args: dict) -> dict:
    """Trim large content fields before sending to the UI."""
    out = {}
    for k, v in args.items():
        if isinstance(v, str) and len(v) > 400:
            out[k] = v[:200] + f"... [{len(v)} chars]"
        else:
            out[k] = v
    return out


TOOL_SCHEMA = """
Available tools (emit exactly one JSON object per line):

  {"tool": "read_tree",   "path": "."}
  {"tool": "read_file",   "path": "src/App.tsx"}
  {"tool": "write_file",  "path": "src/components/Foo.tsx", "content": "..."}
  {"tool": "run_command", "cmd": "npm run build", "cwd": "."}

Rules:
  - One JSON object per line. No prose, no markdown fences.
  - Paths are relative to the project workspace root.
  - Allowed binaries: npm, npx, node, python, python3, ls, cat, pwd, git.
  - When finished, emit: {"tool": "done", "summary": "..."}
  - If blocked, emit:  {"tool": "abort", "reason": "..."}
"""
