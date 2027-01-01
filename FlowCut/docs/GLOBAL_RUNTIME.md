# One global FlowCut runtime, many isolated video projects

## Shared layout
`%USERPROFILE%\.flowcut` (cross-platform `~/.flowcut`), or set `FLOWCUT_HOME` to your chosen persistent path. The CLI uses:

```
.flowcut/
  layout.json
  active.json                      # active runtime ID for new projects
  runtimes/v05/                     # versioned venv, node_modules, package-lock.json
    upstream/                       # original pinned checkouts
    upstreams-lock.json
    python-freeze.txt
    install-receipt.json
  cache/resources/                  # verified starter/optional media packs
  cache/embeddings/                 # semantic embeddings by existing cache key
  cache/models/                     # HF models
  cache/browsers/                   # Playwright binaries
  cache/recipes/                    # content-addressed local helpers
  styles/                           # global reference profiles
```

Project folders remain separate under `FlowCut/projects/JOB/`: inputs, decisions, exact runtime ID, snapshots, reports, composition and output. You can extract another FlowCut workspace without reinstalling the dependencies, if both point to the same FLOWCUT_HOME/runtime ID. Use the shared Python from each workspace root so the local FlowCut code is imported. On Windows:

```
python -m flowcut check-engine
python -m flowcut initialize --register-skill
# Only if missing tools, after checking real CUDA/driver needs:
.\scripts\setup-windows.ps1 -RuntimeId v05
$env:FLOWCUT_RUNTIME_ID = 'v05'
$py = Join-Path $HOME '.flowcut/runtimes/v05/venv/Scripts/python.exe'
& $py -m flowcut check-engine
```

If FLOWCUT_HOME was customized, use that path instead of `$HOME/.flowcut`. Configure first-time `TorchIndex` only after consulting official PyTorch and CTranslate2 compatibility instructions. The setup script is explicitly invoked; `initialize` only seeds the layout and registers a user-level skill if requested. A successful folder initialization is not a claim that tools are installed. The script records dependency versions once installed. The package manifest pins the primary HyperFrames/GSAP/Playwright versions as a target candidate (verified package listings, actual install/compatibility pending). Python ranges are resolved during first installation, then actual exact versions are recorded; subsequent setup does not upgrade the runtime. Do not overwrite a previously qualified runtime just to adopt this candidate. Browser and models are shared; first true model inference may require download and disk space. `check-engine --deep` only uses cached models and never initiates download.

Antigravity personal skills are discovered under `~/.gemini/config/skills/` for both App and CLI: https://antigravity.google/docs/customization-discovery/ . `initialize --register-skill` writes the FlowCut global route only if absent/identical; inspect an existing different version before explicitly replacing it. Global skill still locates the correct FlowCut workspace. Read original upstream skill paths and validate the current installed documentation and runtime. Do not clone all registry entries. Global setup includes only primary engine and required speech/matching dependencies; other skills and tools are lazily used by approved projects.

## Update explicitly; preserve old tools
1. `python -m flowcut update-tools` reports the current runtime; no change.
2. Review current upstream release notes, choose a NEW ID (e.g. `v05-new`), `python -m flowcut update-tools v05-new` prepares an isolated candidate. Do not modify the existing runtime.
3. `$env:FLOWCUT_RUNTIME_ID='v05-new'`; explicitly run `scripts/setup-windows.ps1 -RuntimeId v05-new` and install only version-compatible primary upstream tools. A different runtime ID is needed for tool upgrades. Do not overwrite old package locks or upstream checkout.
4. Using candidate Python run offline Python/JS tests, actual deep GPU diagnostics and a genuine representative GPU render (examples/hyperframes-demo.html plus original or authorized test audio; follow version-specific HyperFrames docs). Inspect rendered motion, layout and hardware evidence. Record proof and exact hashes in candidate `qualification.json` (template in templates/qualification.example.json); `update-tools v05-new --promote` checks recorded attestations and lock hashes. The tool cannot authenticate a human/agent attestation by itself; only genuinely tested candidates may be promoted. Clear or reset FLOWCUT_RUNTIME_ID as needed; active.json governs default runtime for new jobs. No automatic deletion/upgrade.
5. Old projects specify their original ID; set FLOWCUT_RUNTIME_ID accordingly and use its Python. For pre-v0.5 workspaces, set `FLOWCUT_LEGACY_LOCAL=1` before invoking the old `.venv`/local upstream tools. No migration of old review policies or existing completed jobs unless user opts into a separate new project.

## Diagnostics and cost
`check-engine` is read-only with respect to tool installs; it checks paths, registered recipe/resource hashes, cached runtime and GPU capability. Its GPU probes may perform small local test operations in temporary files; no installs, network model downloads or updates. `doctor --deep` is the explicit target setup test and may download missing model data. No silent CPU fallback. Actual target GPU/renderer and EGM review still need verification. Never use shared credentials in project files. Use one render worker/RAM-aware heavy stages on the RTX 3050 laptop.
