# AI Swarm Developer

> A local-first AI development team that turns a plain-language spec into a
> working React + TypeScript app. Four agents, one human approval gate, runs on
> Ollama. No cloud required.

[![Status](https://img.shields.io/badge/status-v2.2--dev-blue)]()
[![Local-first](https://img.shields.io/badge/local--first-Ollama-4B8BBE)]()
[![License](https://img.shields.io/badge/license-personal%20use-lightgrey)]()

**AI Swarm Developer** is not another "agents talking to each other" demo. It's
a controlled pipeline where four specialized agents produce **real artifacts** —
files on disk, a passing build, a test report, an independent review — and you
approve the plan before anything runs.

The bet behind the project: if a small team of agents can reliably turn a spec
into a buildable app, with verifiable outputs at every step, everything else
(parallel agents, worktrees, deployment) is additive decoration on a working
spine. So v2.2 ships deliberately **without** those things, and focuses on
making the loop boring and trustworthy instead.

### At a glance

| | |
|---|---|
| **Agents** | Orchestrator · Developer · Tester · Reviewer |
| **Human gate** | You approve the plan before any code is written |
| **Default model** | Ollama (local). OpenAI supported via one env var. |
| **Output** | A runnable React + TS app in `workspaces/`, plus `plan.md`, `developer-log.json`, `test-report.json`, `review.md` |
| **Not included** | Parallel agents, worktrees, deployment, container isolation — all deferred by design |

### The one thing to understand

Every agent action flows through a single `Toolbox` in `backend/tools.py`. Paths
are constrained to the workspace, binaries are allowlisted, and each tool call
is streamed to the UI as it happens. **Adding a fifth agent does not grant it new
power** — it gets the same `Toolbox`. That chokepoint is the whole safety story.

---

## What it actually is

A pipeline of four cooperating agents sharing a sandboxed tool interface:

1. **Orchestrator** — reads your spec, produces a Markdown plan. Stops here.
2. **You** — review the plan. Nothing runs until you approve it.
3. **Developer** — reads the project tree, edits files, runs `npm run build`,
   and **must have a passing build** before it can declare itself done.
   Iterates until that's true or its step budget runs out.
4. **Tester** — re-runs the build, checks `dist/`, checks the JS bundle is
   present, checks the routes named in the plan exist in the source. The
   Tester is the last word — it does not trust the Developer's claim.
5. **Reviewer** — an independent second opinion. Reads the **actual source
   files** (`src/`, `public/`), the developer log, and the test report, and
   produces a short Markdown verdict citing file paths. Advisory, not blocking.

A run is `passed` only if **both** the Developer and the Tester succeed. If
either fails, the run is `failed`, and the UI shows which side failed and why.

The default model provider is **Ollama**, running locally. If you have ten
models pulled, the UI shows all ten and lets you pick. OpenAI is a drop-in
alternative if you set `OPENAI_API_KEY` — the provider toggle appears
automatically.

The output of a successful run is a real, runnable React project inside
`workspaces/`, plus `plan.md`, `developer-log.json`, `test-report.json`, and
`review.md` alongside it.

---

## Why it's shaped this way

Most "AI agent" projects fail for the same reason: agents exchange *text*, and
text is not a result. This project is built around **artifacts** instead:

| Stage     | Input         | Output                  | Verified by            |
|-----------|---------------|-------------------------|------------------------|
| Plan      | your spec     | `plan.md`               | you, before anything runs |
| Scaffold  | approved plan | working React app       | `npm run build` exits 0 |
| Develop   | plan + tree   | file writes, build pass | build log (mandatory)   |
| Test      | app dir       | `test-report.json`      | structured checks      |
| Review    | source + log  | `review.md`             | independent model      |

The design bet: if the loop above reliably produces a buildable app from a spec,
everything else (worktrees, parallel agents, release automation) is additive
decoration on a working spine. So v2.2 deliberately ships **without** those
things.

---

## Requirements

- **Python 3.10+**
- **Node.js 18+** (for the generated apps; the frontend also needs it once to build)
- **Ollama** running locally, with at least one coder-friendly model pulled

Check:

```bash
python --version
node --version
ollama list
```

If you don't have a coder model yet:

```bash
ollama pull qwen2.5-coder:7b
```

---

Quick start

From the project root:

```bash
python start.py
```

That's it. The launcher checks your environment, installs dependencies if
missing, builds the frontend if needed, raises the command timeout to 600s, and
opens your browser at http://127.0.0.1:8000.

If a check fails, it tells you exactly what's wrong and what to run. It will
not install Node or Ollama for you — those need system installers — but it
will stop early with a clear message rather than letting you get three minutes
into a build before discovering a missing binary.

What the launcher does

Step Auto-fixes if possible
Checks Python 3.10+ —
Checks Node 18+ and npm on PATH —
Checks Ollama is reachable, lists your models — (warns but continues; UI still works)
Verifies web_app_generator.py is at project root — (fails clearly if missing)
Creates backend/.venv and installs requirements ✓
Runs npm install in frontend/ ✓
Builds frontend/dist if missing or stale ✓
Raises MAX_COMMAND_SECONDS in backend/tools.py to 600 ✓
Starts uvicorn, opens browser ✓

Convenience wrappers

Windows — save as start.bat next to start.py, then double-click:

```bat
@echo off
python "%~dp0start.py"
pause
```

macOS / Linux — save as start.sh, then chmod +x start.sh once:

```bash
#!/usr/bin/env bash
cd "$(dirname "$0")"
python3 start.py
```

Run with ./start.sh.

If you'd rather do it manually

The long-form steps are below under Manual installation.
The launcher and the manual path produce the same result; use whichever you
prefer.

---

Project layout

```
ai-swarm/
├── backend/
│   ├── app.py
│   ├── llm.py
│   ├── tools.py
│   ├── orchestrator.py
│   ├── developer.py
│   ├── tester.py
│   ├── reviewer.py
│   ├── swarm_runner.py
│   ├── store.py
│   └── requirements.txt
├── frontend/
│   ├── index.html
│   ├── package.json
│   ├── vite.config.ts
│   ├── tailwind.config.js
│   ├── postcss.config.js
│   ├── tsconfig.json
│   └── src/
│       ├── main.tsx
│       ├── index.css
│       ├── App.tsx
│       ├── api.ts
│       ├── types.ts
│       └── components/
│           ├── Header.tsx
│           ├── ModelPicker.tsx
│           ├── SpecEditor.tsx
│           ├── PlanReview.tsx
│           ├── RunView.tsx
│           ├── LogStream.tsx
│           ├── TestReport.tsx
│           └── RunList.tsx
├── web_app_generator.py      ← your existing scaffolder, copied here
├── start.py                  ← launcher
├── start.bat                 ← Windows double-click wrapper (optional)
├── start.sh                  ← macOS/Linux wrapper (optional)
└── workspaces/               ← created at runtime
```

web_app_generator.py is your original scaffolder. The swarm calls it as the
"scaffold" step of every run. It must be at the project root.

---

Manual installation

1. Backend dependencies

```bash
cd backend
python -m venv .venv

# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt
```

2. Frontend dependencies and build

```bash
cd ../frontend
npm install
npm run build
```

npm run build produces frontend/dist/, which FastAPI serves at /. You only
need to rebuild after frontend changes.

---

Running it

Using the launcher? Skip this section. python start.py starts the
backend and opens the browser for you. You only need the steps below if
you're doing it manually or debugging.

Two terminals:

Terminal 1 — Ollama (if not already running as a service):

```bash
ollama serve
```

Terminal 2 — the swarm server:

```bash
cd backend
uvicorn app:app --reload --port 8000
```

Open http://localhost:8000 in a browser.

For frontend development with hot reload, run npm run dev inside frontend/
as well (it opens http://localhost:5173 and proxies /api to port 8000).

---

Using it

1. Paste a spec into the textarea. Short is fine — a paragraph describing
   what the app is for, what pages it has, what state it needs.
2. Pick a model from the dropdown. Every model Ollama has pulled is listed,
   with a ★ next to coder-friendly names and the size in GB. The provider toggle
   (Ollama / OpenAI) appears only when OPENAI_API_KEY is set.
3. Click "Generate plan preview". This calls the Orchestrator only. Nothing
   is scaffolded, no files are touched.
4. Read the plan. It appears in the PlanReview panel with the routes,
   components, state model, out-of-scope list, and acceptance criteria. If it's
   wrong, click Edit spec and try again.
5. Click "Approve & run pipeline". The Run view opens and streams every
   Developer tool call live: read_tree, write_file src/App.tsx,
   run_command npm run build, and the actual output of each.
6. Watch the phases complete. Plan → Scaffold → Develop → Test → Review.
   The test report shows ✓/✗ per check. The reviewer's verdict appears at the
   bottom when it finishes. If the run fails, a red band under the stream
   shows whether the Developer or the Tester (or both) failed, and why.
7. The finished app is in workspaces/<slug>/. To run it:
   ```bash
   cd workspaces/<slug>
   npm run dev
   ```

Every run is saved as JSON in backend/runs/. The Runs tab in the header
lists them, and clicking one reopens its plan and test report.

---

Configuration

Environment variables (all optional):

Variable Default Purpose
OLLAMA_URL http://localhost:11434 Where to find Ollama
SWARM_MODEL qwen2.5-coder:7b Fallback model if UI sends none
SWARM_PROVIDER ollama Default provider
OPENAI_API_KEY (unset) Enables the OpenAI provider toggle

Set them in your shell before starting uvicorn, or use a .env file with your
own loader. The backend does not require any of them to boot.

---

Architecture

```
            ┌──────────────┐
spec.md ───►│ Orchestrator │──► plan.md
            └──────────────┘
                   │
             [you approve]
                   │
                   ▼
            ┌──────────────┐
            │  Scaffold    │  (web_app_generator.py)
            └──────────────┘
                   │
                   ▼
            ┌──────────────┐
            │  Developer   │──► tool calls ──┐   (must pass build)
            └──────────────┘                 │
                   │                         ▼
                   │                  ┌────────────┐
                   │                  │  Toolbox   │ ← controlled workspace
                   │                  └────────────┘
                   ▼
            ┌──────────────┐
            │   Tester     │──► test-report.json
            └──────────────┘
                   │
                   ▼
            ┌──────────────┐
            │   Reviewer   │──► review.md (reads source)
            └──────────────┘
```

The Toolbox is the whole safety story. Every file write and every command
an agent runs goes through backend/tools.py::Toolbox.call(). Paths are
resolved inside the workspace, symlinks are rejected, and the resolved path
must be a child of the workspace root (via Path.relative_to, not a string
prefix check). Commands are whitelisted to npm, npx, node, python, python3,
ls, cat, pwd, git. Forbidden substrings (sudo, rm -rf /, curl | sh, …)
are rejected outright. A single timeout (MAX_COMMAND_SECONDS, default 300,
raised to 600 by the launcher) caps every command.

Adding a fifth agent does not grant it new power — it gets the same Toolbox.
That is deliberate.

---

What this version does not have

These are intentional omissions, not oversights. Each one is a good v2.3+
candidate only after the current loop is boring and reliable.

· No parallel agents. One workspace, one Developer, sequential. Git
  worktrees and true multi-agent coordination are a later stage.
· No autonomous reviewer with tools. The Reviewer reads logs and source.
  It cannot write or run anything. An autonomous reviewer with tools is a
  second Developer with no accountability.
· No token streaming. Each agent step completes fully before tools fire.
  This is what the design wants.
· No release or deployment agent. npm run build in the workspace is the
  release.
· No browser-based testing. The Tester is a smoke test: build succeeds,
  dist/ exists, HTML references a JS bundle, routes appear in source. It
  does not open a browser. Playwright is a v2.3 addition.
· No container isolation. The Toolbox is a controlled workspace, not a
  security sandbox (see below).
· No server-side conversation state. Everything persists on disk
  (backend/runs/*.json), so killing the server is safe.
· No database. JSON files, one directory per run.

---

A note on the sandbox

The Toolbox restricts where files can be written and which binaries can be
invoked. It does not restrict what those binaries do. python, node, and
npm can execute arbitrary code via their arguments — the allowlist is a
guardrail against accidental damage from a well-behaved agent, not isolation
against a hostile one.

If you ever intend to run specs you did not write yourself, run the whole
backend inside a container or VM. This is the v3.0 isolation story; v2.2 is
single-user, local, and trusts the person at the keyboard.

---

Troubleshooting

python start.py fails on the first check.
The launcher stops at the first missing prerequisite and prints exactly what's
wrong. Common causes: Python is older than 3.10 (python --version), Node is
missing or too old (node --version), or npm isn't on PATH even though node
is. Fix the named issue and re-run — the launcher is safe to run repeatedly;
it re-checks everything each time.

"Failed to load models" in the picker.
Ollama isn't reachable at OLLAMA_URL. Start it with ollama serve, or set
OLLAMA_URL to wherever it's listening.

The picker shows models but the run stalls at "Plan".
The first call to a cold model can take 30–90 seconds while Ollama loads it into
memory. Subsequent calls are much faster. Watch ollama ps in another terminal.

web_app_generator failed at the scaffold step.
The generator is interactive and expects two inputs (app name and
description). If you've changed its prompts, update the input= string in
swarm_runner._run_generator().

Developer keeps hitting the step budget.
Raise max_steps in the develop() call in swarm_runner.py, or pick a
stronger coder model. Qwen 2.5 Coder 7B is a good baseline; 14B or 32B if your
PC can run them.

Developer refuses to emit done.
This is working as intended. The Developer cannot finish until npm run build
has succeeded since its last file write. If it loops without ever building,
the model may be struggling — try a stronger coder model, or check the tool
call stream in the UI for the specific build error it's not fixing.

npm run build times out on the first run.
First-time node_modules install inside a new workspace can exceed the default
command timeout. The launcher raises MAX_COMMAND_SECONDS to 600 automatically.
If you're running manually, raise it in tools.py.

The launcher rebuilt the frontend but the browser shows an old version.
Hard-refresh (Ctrl+F5 / Cmd+Shift+R). Vite's dist/ output is fingerprinted,
but the HTML is not, and the browser caches it aggressively. If that doesn't
help, rm -rf frontend/dist && python start.py.

The approval gate didn't fire.
It always fires. SpecEditor calls /api/plan (preview only) before it can
reach /api/runs (pipeline start). If you see a run start without a preview,
that's a bug — check PlanReview.tsx is wired into SpecEditor.tsx.

---

Extending it

Places that are designed to grow:

· A fifth agent. Subclass or copy reviewer.py. Give it a prompt and
  (optionally) a Toolbox. It automatically gets the same audit trail. To give
  it new powers, you must add them to Toolbox, which is a feature, not a bug.
· A new tool. Add a method to Toolbox and register it in
  Toolbox.call()'s handler dict. Then mention it in TOOL_SCHEMA in the same
  file so the Developer can see it.
· A different scaffolder. web_app_generator.py is replaceable. As long as
  it produces a runnable React app under workspaces/<slug>/, the pipeline
  doesn't care.
· A different stack. Change the Orchestrator's Stack guidance in
  orchestrator.py. The Developer will follow whatever plan you approve.
· Per-agent model selection. Thread a models: dict[str, str] through the
  pipeline; each agent call already takes a model argument.

---

Roadmap

The current version is a foundation. The next stages, in order:

Version Focus
v2.2 Foundation fixes — symlink-safe paths, mandatory build gate, Developer+Tester status pair, Reviewer reads source. (this version)
v2.3 Modernise the scaffolder (Tailwind 4); add Playwright browser testing
v2.4 Project Evolution Mode — point the swarm at an existing project and a change request; preserve what works, implement the change, prove it
v2.5+ Parallel agents (git worktrees), per-agent model selection, release/deploy agent

The milestone that matters is v2.4: can the swarm take one of your existing,
reasonably substantial apps, implement a feature you've requested, preserve
everything that already works, and demonstrate the result is correct? If it
can do that reliably, the project has earned its reason to exist.

---

License

Educational and personal use. No warranty. Run it on projects you can afford to
regenerate.

```
