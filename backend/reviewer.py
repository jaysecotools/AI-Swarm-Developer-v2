"""
reviewer.py — independent review of the developer's work.

The reviewer sees the actual source files in src/ and public/, not just
a condensed developer log. It has no tools; it only reads. Giving it a
Toolbox would make it a second Developer with no accountability.
"""

import json
from pathlib import Path
from llm import complete
from tools import Workspace


REVIEWABLE_SUFFIXES = {".ts", ".tsx", ".js", ".jsx", ".css", ".html", ".json"}
REVIEWABLE_DIRS = {"src", "public"}
SKIP_FILES = {"package-lock.json", "pnpm-lock.yaml", "yarn.lock"}
MAX_REVIEW_BYTES = 40_000


SYSTEM = """You are an independent Reviewer in a small AI software-development team.

You did not write the code. You are shown:
  - the plan that was approved
  - the actual source files in the project (src/ and public/)
  - a condensed log of the Developer's tool calls
  - a test report

Your job: identify problems the Tester would miss.

Focus on:
  - Architectural problems (wrong file layout, duplicated logic).
  - Security issues in the code that was written (XSS via
    dangerouslySetInnerHTML, unsanitized user input rendered as HTML,
    secrets in source, unsafe hrefs).
  - Correctness issues the tests can't see (wrong route path, state that
    never resets, useEffect without cleanup that leaks a listener).
  - Deviations from the approved plan.

Do NOT re-run tests. Do NOT list style nits. Be concise. Cite the file
path for every finding.

Output Markdown, exactly these sections:

## Verdict
APPROVE / APPROVE WITH NOTES / REQUEST CHANGES

## Findings
- [severity: high|medium|low] path/to/file.tsx — short description

## Recommended changes
- short description (skip if APPROVE)

If you have nothing to say in a section, write "None."
"""


def review(
    plan_text: str,
    developer_result: dict,
    test_report: dict,
    workspace: Workspace,
    model: str | None = None,
    provider: str = "ollama",
) -> str:
    sources = _read_sources(workspace)
    user = (
        f"PLAN:\n{plan_text}\n\n"
        f"SOURCE FILES:\n{sources}\n\n"
        f"DEVELOPER LOG (condensed):\n{_condense(developer_result)}\n\n"
        f"TEST REPORT:\n{json.dumps(test_report, indent=2)}\n\n"
        "Produce the review now."
    )
    return complete(SYSTEM, user, model=model, provider=provider)


def _read_sources(workspace: Workspace) -> str:
    """Concatenate project source files into a single labelled blob."""
    chunks: list[str] = []
    total = 0

    for subdir in REVIEWABLE_DIRS:
        root = workspace.root / subdir
        if not root.exists():
            continue
        for path in sorted(root.rglob("*")):
            if not path.is_file():
                continue
            if path.suffix not in REVIEWABLE_SUFFIXES:
                continue
            if path.name in SKIP_FILES:
                continue
            rel = path.relative_to(workspace.root)
            try:
                text = path.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue

            if total + len(text) > MAX_REVIEW_BYTES:
                chunks.append(f"\n--- {rel} (truncated, budget reached) ---\n")
                return "".join(chunks)

            chunks.append(f"\n--- {rel} ---\n{text}")
            total += len(text)

    return "".join(chunks) or "(no source files found)"


def _condense(result: dict) -> str:
    lines = [
        f"ok={result.get('ok')} steps={result.get('steps')} "
        f"build_ok={result.get('build_ok')} reason={result.get('reason','')}"
    ]
    for entry in result.get("history", []):
        call = entry.get("call", {})
        tool = call.get("tool", "?")
        res = entry.get("result", {})
        brief = f"[step {entry.get('step')}] {tool} -> ok={res.get('ok')}"
        if tool == "write_file":
            brief += f" path={call.get('path')}"
        if tool == "run_command":
            brief += f" cmd={call.get('cmd')}"
        lines.append(brief)
    return "\n".join(lines[-80:])