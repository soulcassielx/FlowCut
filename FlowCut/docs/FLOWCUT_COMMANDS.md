# FlowCut — Master commands (v0.5)

Type these phrases in Antigravity. They are chat commands routed by the master skill, not bare shell executables. The CLI column describes actual implemented local commands. Use the global runtime's Python executable when ready; `python` is abbreviated below.

| Command | Purpose | Local route |
|---|---|---|
| `initialize flowcut` | One-time global setup | `check-engine`, `initialize --register-skill`, explicit setup script only if needed |
| `new project` | Start a video with Project Grill Me | `new-project JOB --audio PATH --research PATH --aspect 16:9`, `project-grill JOB`, `approve-project JOB ANSWERS --confirmed` |
| `resume project` | Continue from the last completed stage | `resume-project JOB` checks last valid checkpoint; then continue that stage |
| `add style` | Analyse and save a new reference style | `add-style PROFILE.json [--confirmed]`; `list-styles` |
| `update tools` | Update shared dependencies only when requested | `update-tools NEW_RUNTIME_ID`; explicit tested installation then `update-tools NEW_RUNTIME_ID --promote` |
| `check engine` | Diagnose existing tools without reinstalling | `check-engine [--deep]` |

All local commands are prefixed by `python -m flowcut`. `new` is also accepted; v0.5 new jobs always need per-video approval. Old `reference-select` is for legacy jobs. `resume-project` diagnoses and routes; it does not execute unfinished creative work without the agent. `add-style` validates/saves observations; actual video analysis is done by the agent using accessible references, never downloaded without authorization. `initialize` sets up shared files, not a magical dependency installer; the skill invokes the explicit installation only when needed.

Everyday: initialize once → provide audio + research.md → `new project` → choose style and approve the project → edit → if interrupted, `resume project`. `add style`, `check engine` and `update tools` are optional on demand. Do not reinstall during routine creation or overwrite finished projects. Every stage includes simple English progress. See MASTER_INITIALIZATION.md, prompts/NEW_PROJECT.md and docs/GLOBAL_RUNTIME.md.
