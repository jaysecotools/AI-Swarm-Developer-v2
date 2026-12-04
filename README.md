
# AI Swarm Developer v2.2

A small, local-first AI development team that turns a plain-language spec into a
working React + TypeScript app. Four agents, one human approval gate, no cloud
required.

> Describe what you want → approve the plan → watch it get built, tested, and
> reviewed.

---

## What it actually is

A pipeline of four cooperating agents sharing a sandboxed tool interface:

1. **Orchestrator** — reads your spec, produces a Markdown plan. Stops here.
2. **You** — review the plan. Nothing runs until you approve it.
3. **Developer** — reads the project tree, edits files, runs `npm run build`,
   iterates until it passes or its step budget runs out.
4. **Tester** — runs the build, checks `dist/`, checks the JS bundle is present,
   checks the routes named in the plan exist in the source.
5. **Reviewer** — an independent second opinion. Reads the developer log and
   test report and produces a short Markdown verdict. Advisory, not blocking.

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
| Develop   | plan + tree   | file writes, build pass | build log              |
| Test      | app dir       | `test-report.json`      | structured checks      |
| Review    | log + report  | `review.md`             | independent model      |

The design bet: if the loop above reliably produces a buildable app from a spec,
everything else (worktrees, parallel agents, release automation) is additive
decoration on a working spine. So v2.1 deliberately ships **without** those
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

Installation

1. Place the files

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
├── web_app_generator.py     ← your existing scaffolder, copied here
└── workspaces/              ← created at runtime
```

web_app_generator.py is your original scaffolder. The swarm calls it as the
"scaffold" step of every run. It must be at the project root.

2. Backend dependencies

```bash
cd backend
python -m venv .venv

# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt
```

3. Frontend dependencies and build

```bash
cd ../frontend
npm install
npm run build
```

npm run build produces frontend/dist/, which FastAPI serves at /. You only
need to rebuild after frontend changes.

---

Running it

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
   bottom when it finishes.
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
            │  Developer   │──► tool calls ──┐
            └──────────────┘                 │
                   │                         ▼
                   │                  ┌────────────┐
                   │                  │  Toolbox   │ ← sandbox
                   │                  └────────────┘
                   ▼
            ┌──────────────┐
            │   Tester     │──► test-report.json
            └──────────────┘
                   │
                   ▼
            ┌──────────────┐
            │   Reviewer   │──► review.md
            └──────────────┘
```

The Toolbox is the whole safety story. Every file write and every command
an agent runs goes through backend/tools.py::Toolbox.call(). Paths are
resolved inside the workspace and rejected if they escape it. Commands are
whitelisted to npm, npx, node, python, python3, ls, cat, pwd, git. Forbidden
substrings (sudo, rm -rf /, curl | sh, …) are rejected outright. A single
timeout (MAX_COMMAND_SECONDS, default 300) caps every command.

Adding a fifth agent does not grant it new power — it gets the same Toolbox.
That is deliberate.

---

What this version does not have

These are intentional omissions, not oversights. Each one is a good v2.3+
candidate only after the current loop is boring and reliable.

· No parallel agents. One workspace, one Developer, sequential. Git
  worktrees and true multi-agent coordination are a later stage.
· No autonomous reviewer. The Reviewer reads logs and reports. It has no
  tools. An autonomous reviewer with tools is a second Developer with no
  accountability.
· No token streaming. Each agent step completes fully before tools fire.
  This is what the design wants.
· No release or deployment agent. npm run build in the workspace is the
  release.
· No server-side conversation state. Everything persists on disk
  (backend/runs/*.json), so killing the server is safe.
· No database. JSON files, one directory per run.

---

## A note on the sandbox

The Toolbox restricts *where* files can be written and *which binaries* can be
invoked. It does **not** restrict *what those binaries do*. `python`, `node`, and
`npm` can execute arbitrary code via their arguments — the allowlist is a
guardrail against accidental damage from a well-behaved agent, not isolation
against a hostile one.

If you ever intend to run specs you did not write yourself, run the whole
backend inside a container or VM. This is the v3.0 isolation story; v2.2 is
single-user, local, and trusts the person at the keyboard.

---

Troubleshooting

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

npm run build times out on the first run.
First-time node_modules install inside a new workspace can exceed the default
300-second command timeout. Raise MAX_COMMAND_SECONDS in tools.py.

The approval gate didn't fire.
It always fires. SpecEditor calls /api/plan (preview only) before it can
reach /api/runs (pipeline start). If you see a run start without a preview,
that's a bug — check PlanReview.tsx is wired into SpecEditor.tsx.

---

Extending it

Places that are designed to grow:

· A fifth agent. Subclass or copy reviewer.py. Give it Toolbox and a
  prompt. It automatically gets the same sandbox and audit trail. To give it
  new powers, you must add them to Toolbox, which is a feature, not a bug.
· A new tool. Add a method to Toolbox and register it in
  Toolbox.call()'s handler dict. Then mention it in TOOL_SCHEMA in the same
  file so the Developer can see it.
· A different scaffolder. web_app_generator.py is replaceable. As long as
  it produces a runnable React app under workspaces/<slug>/, the pipeline
  doesn't care.
· A different stack. Change the Orchestrator's Stack guidance in
  orchestrator.py. The Developer will follow whatever plan you approve.

---

License

Educational and personal use. No warranty. Run it on projects you can afford to
regenerate.
