"""
reviewer.py — independent review of the developer's work.

Reads the developer log + the final file tree, produces a short
markdown verdict. Advisory, not blocking.
"""

import json
from llm import complete
from tools import Toolbox

SYSTEM = """You are an independent Reviewer in a small AI software-development team.

You did not write the code. You are shown:
  - the plan that was approved
  - a condensed log of the Developer's tool calls
  - a test report

Your job: identify problems the Tester would miss.

Focus on:
  - Architectural problems (wrong file layout, duplicated logic).
  - Security issues in the code that was written (XSS, secrets, dangerous
    HTML injection, unsanitized input in a user-facing form).
  - Correctness issues the tests can't see (off-by-one, wrong route path,
    state that never resets).
  - Deviations from the approved plan.

Do NOT re-run tests. Do NOT list style nits. Be concise.

Output Markdown, exactly these sections:

## Verdict
APPROVE / APPROVE WITH NOTES / REQUEST CHANGES

## Findings
- [severity: high|medium|low] short description

## Recommended changes
- short description (skip if APPROVE)

If you have nothing to say in a section, write "None."
"""

def review(plan_text: str, developer_result: dict, test_report: dict,
           model: str | None = None, provider: str = "ollama") -> str:
    condensed = _condense(developer_result)
    user = (
        f"PLAN:\n{plan_text}\n\n"
        f"DEVELOPER LOG (condensed):\n{condensed}\n\n"
        f"TEST REPORT:\n{json.dumps(test_report, indent=2)}\n\n"
        "Produce the review now."
    )
    return complete(SYSTEM, user, model=model, provider=provider)

def _condense(result: dict) -> str:
    lines = [f"ok={result.get('ok')} steps={result.get('steps')} reason={result.get('reason','')}"]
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