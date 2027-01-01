# FlowCut 0.5 — Professional documentary & motion-graphics editing

FlowCut is a reusable, GPU-first Antigravity workspace for original narration-led editing. It orchestrates existing HyperFrames + GSAP and specialist skills, with local Python tools for CUDA transcription, asset matching, frame-accurate planning, verified rendering and review. It is not a one-click replacement renderer; the agent directs and authors actual compositions.

## Start once, create many videos
1. Extract into a new workspace, or safely upgrade your existing workspace using UPGRADE.md. Never overwrite previous projects, preferences, assets or installed runtimes.
2. Open FlowCut in Antigravity, paste MASTER_INITIALIZATION.md once (or say `initialize flowcut` after the skill is registered). Check tools first. Shared runtime under ~/.flowcut (custom FLOWCUT_HOME) gets installed only when necessary. Read docs/GLOBAL_RUNTIME.md.
3. Give narration audio + research.md, then say **new project**. Project Grill Me always confirms style and choices for this video, not a complete repeated global interview. Reference links/footage optional. Choose any current profile in docs/FLOWCUT_PROFILES.md (or list-styles), an observed/approved saved style or custom. The two channel-specific choices are github-clean-product and how-things-work; each has its own Project Grill Me. Save only genuine reference observations.
4. Follow the actual editing stages: align narration/research, source assets and original motion, plan and stage, author using original HyperFrames/GSAP, preview, correct, final render and check. Every stage reports simple English. `resume project` continues from the last valid checkpoint.
5. Read [docs/FLOWCUT_COMMANDS.md](docs/FLOWCUT_COMMANDS.md) for the six chat commands. `add style` saves reusable independent profiles; `check engine` diagnoses without reinstalling; `update tools` only on explicit request, preserving old runtime versions.

## What's new
- Shared runtime and cache initialization, explicit candidate update/promotion, global master skill registration. Target installation still needs actual tools/driver and compatibility checks. No global package upgrades during ordinary projects.
- Every project has its own Grill Me gate, style/recipe snapshot and reviewer budget. Standard = 1 independent context reused, quick = no extra reviewer with actual editor review, deep = 2 reused. Old projects retain v0.4 gates. No mandatory mass fanout.
- 20 professional motion recipe records (17 original local frame-state/GSAP helpers and 3 optional high-cost cinematic routes); 7 style families. Continuity ledger validates shot entry/exit/bridge anchors. Actual artistic composition and GPU/visual tests still required. See animation-library/README.md and docs/FLOWCUT_ANIMATION_BLUEPRINT.md. Local code is original; official source references guide advanced techniques. No copying reference videos.
- Checkpoint detection for changed audio, sources, matches, direction, timeline and verified renders. Reuse unchanged transcription/matches/render/evidence when current; batch sampling avoids launching FFmpeg for every sample. Draft-quality preview if installed CLI supports it, 720p only for explicit CLI preset support. No forced render downscale or automatic partial-scene render engine.
- Local source/rights, GPU and final gate stay mandatory. Consolidated reports use exact hashes; current actual playback is required. No fabricated reviewers.

## Resource and research workflow retained
Audio + RESEARCH.md works without Drive. Actual ASR timings align research beats; CUDA CLIP/CLAP match user footage/authorized local library first, bounded licensed Commons retrieval for real gaps, and original motion graphics for the rest. Optional user-approved Drive mount/read-only rclone, external music never fetched, owned/licensed local music only. See docs/OPEN_ASSETS.md, docs/RESOURCE_MANAGER.md and optional prompts/INITIALIZE_NOTEBOOKLM.md.

The ZIP retains 2,732 verified starter assets (Lucide icons, Tamil/English fonts, non-musical SFX, textures, original overlays/backgrounds), 1,109 source catalogue records and 45 optional pinned packs. Optional sources are not all bundled; check source URLs/licenses and permissions. `resource-check` verifies hashes and license notices. Global cache seeds missing bundled assets; project asset staging keeps exact selected local bytes and provenance. Original resource manager docs/CSV remain intact.

## Test and runtime status
`python -m unittest discover -s tests -v` and `node tests/test_motion.mjs` verify offline logic. `python -m flowcut motion-check`, `resource-check`, `check-engine`, `doctor --deep` (explicit real model test) and actual target GPU test render are required for production. The included build was made on Linux without NVIDIA GPU, the user's Windows Antigravity, authenticated Drive, installed HyperFrames or actual EGM. No claim of complete target rendering or measured credit savings. Upstream URLs/docs research is not checkout/runtime verification. Historical build reports remain; see the [complete integration audit](reports/V05_INTEGRATION_AUDIT.md) for the latest checks, corrections and target acceptance checklist. Do not bypass TLS or use CPU inference/render fallback.

## Main files
- MASTER_INITIALIZATION.md — one-time user prompt; prompts/INITIALIZE_ANTIGRAVITY.md — internal setup
- docs/FLOWCUT_COMMANDS.md, docs/GLOBAL_RUNTIME.md, docs/WORKFLOW.md, docs/VERIFICATION.md
- docs/FLOWCUT_ANIMATION_BLUEPRINT.md, animation-library/manifest.json, original helper code + examples
- flowcut/ — Python CLI and validation, project routing, resource/cache/source/runtime management
- registry/ — source URLs, resources/recipe/style definitions, exact actual lock files created on target
- templates/ — project decisions, plans, evidence drafts; old templates preserved for legacy jobs
- projects/ — isolated video jobs; style-profiles/ — optional local profiles; ~/.flowcut/styles — new shared style library
