<p align="center">
  <img src="media/hero.svg" width="100%" alt="FlowCut — narration-first engine. One runtime. Nine styles. Frame-accurate direction.">
</p>

<p align="center">
  <b>Audio-first, GPU-first video direction for Antigravity.</b><br>
  Turn voiceover, research and authorized footage into a deliberately paced, editable composition.
</p>

<p align="center">
  <a href="#quick-start">Quick start</a> ·
  <a href="#nine-independent-profiles">Profiles</a> ·
  <a href="#daily-workflow">Workflow</a> ·
  <a href="#verification--limitations">Verification</a> ·
  <a href="https://github.com/soulcassielx/FlowCut/releases/tag/v0.5.7">Release v0.5.7</a> ·
  <a href="https://github.com/soulcassielx/FlowCut/releases/download/v0.5.7/FlowCut_Editing_Engine.zip">Download ZIP</a>
</p>

<table>
<tr>
<td align="center" width="25%"><b>9</b><br> independent profiles</td>
<td align="center" width="25%"><b>20</b><br> motion recipes</td>
<td align="center" width="25%"><b>2,732</b><br> verified starter resources</td>
<td align="center" width="25%"><b>99/99</b><br> offline regression tests</td>
</tr>
</table>

> [!IMPORTANT]
> **v0.5.7 — integration-audited distribution (revision 7).** The engine lineage remains v0.5, with shared runtime ID `v05`. The 99 offline tests, resource and motion checks passed. Windows/NVIDIA, actual Antigravity/EGM execution and end-to-end video rendering still require target qualification. FlowCut is an agent-led authoring and verification workspace, not a standalone automatic video-rendering service.

## <img src="media/icons/flow.svg" width="26" alt=""> What FlowCut does

FlowCut coordinates existing upstream animation and rendering tools rather than reimplementing them. A project starts with your narration, research and editing choices, then moves through asset matching, frame-level scene planning, composition authoring, preview, review and final validation.

- **Create once, reuse often:** shared versioned runtime and caches across isolated video projects; no routine reinstall.
- **Project Grill Me:** ask only relevant unresolved questions, choose a style and confirm the format, palette, footage strategy and review depth before editing.
- **Professional motion:** original GSAP/frame-state helpers and HyperFrames composition authoring; optional upstream techniques when genuinely needed and approved.
- **Real assets first:** supplied footage and authorized local/Drive library before bounded open-license fallback, with genuine asset proof, rights and attribution.
- **Narration is authoritative:** actual speech timings, research-to-dialogue mapping, purposeful visuals and audio-led synchronization.
- **Continuity and evidence:** frame-indexed plans, asset hashes, hardware evidence, playback review and final verification gates.

<p align="center"><img src="media/workflow.svg" width="100%" alt="Six stages: narration, Grill Me, sourcing, direction, render, final verification."></p>

## <img src="media/icons/download.svg" width="26" alt=""> Quick start

### 1. Get the verified distribution

Download [FlowCut_Editing_Engine.zip](https://github.com/soulcassielx/FlowCut/releases/download/v0.5.7/FlowCut_Editing_Engine.zip) from the [published v0.5.7 release](https://github.com/soulcassielx/FlowCut/releases/tag/v0.5.7) (the exact audited engine archive). The browsable source is also under [FlowCut/](FlowCut/). To check the archive in Windows PowerShell:

```powershell
Get-FileHash .\FlowCut_Editing_Engine.zip -Algorithm SHA256
```

Compare with [SHA256SUMS.txt](release/SHA256SUMS.txt). Extract into a new directory; the root that contains `MASTER_INITIALIZATION.md`, `flowcut/`, and `scripts/` is your editing workspace. If you already have FlowCut, **do not extract over your working projects or installed runtime**. Follow [UPGRADE.md](FlowCut/UPGRADE.md) to merge only the changed engine files.

### 2. Prepare your workstation once

| Requirement | What to check |
| --- | --- |
| Antigravity | Open the FlowCut folder as a workspace; use the available agent and relevant upstream skills. |
| Windows | Target setup uses Windows PowerShell; the installer is not certified here. |
| Python | Python 3.11 x64 for the first installation. |
| Node + Git | Supported Node LTS, Git installed; the runtime pins primary dependency versions. |
| NVIDIA | Compatible driver and actual CUDA-capable GPU. Confirm CUDA, NVENC, NVDEC and hardware browser rendering; no silent CPU fallback. |
| Media | FFmpeg/FFprobe with the required hardware support. |
| Disk | Space for shared model, browser and media caches; first true inference may require model data downloads. |

See [setup notes](FlowCut/scripts/setup-windows-notes.md) and [global runtime](FlowCut/docs/GLOBAL_RUNTIME.md). Select CUDA/TorchIndex and CTranslate2 dependencies using the official compatibility documentation for your actual device. Do not blindly install every optional tool.

### 3. Run the one-time initialization

Open PowerShell **inside the extracted FlowCut root**, not the parent repository:

```powershell
python -m flowcut check-engine
python -m flowcut initialize --register-skill
```

A fresh machine may correctly report missing tools. Initialization only creates shared directories and seeds verified assets. It does **not** install GPU dependencies. If the selected runtime is missing, after checking compatibility:

```powershell
.\scripts\setup-windows.ps1 -RuntimeId v05
$env:FLOWCUT_RUNTIME_ID = 'v05'
$py = Join-Path $HOME '.flowcut/runtimes/v05/venv/Scripts/python.exe'
& $py -m flowcut check-engine
```

If you use a custom `FLOWCUT_HOME`, use that path instead. If there is a different existing global skill, inspect and update it deliberately instead of overwriting it. Use the existing qualified runtime Python on every new project.

When the required tools are present, run:

```powershell
& $py -m flowcut motion-check
& $py -m flowcut resource-check
& $py -m flowcut doctor --deep
```

The deep diagnostic is an explicit real-model test and may require missing model data. A successful offline test does not substitute for target GPU qualification. Stop and repair the missing dependency if the device check fails.

### 4. Initialize Antigravity

Open the FlowCut workspace in Antigravity and paste the content of [MASTER_INITIALIZATION.md](FlowCut/MASTER_INITIALIZATION.md) once. After the master skill is registered, the natural-language command is:

```text
initialize flowcut
```

The agent should check the existing runtime, reuse it and avoid unnecessary package installs. The detailed orchestration prompt lives in [INITIALIZE_ANTIGRAVITY.md](FlowCut/prompts/INITIALIZE_ANTIGRAVITY.md).

### 5. Create your first video

Give Antigravity:

- A locally available narration audio file (your own or authorized).
- `research.md` with accurate facts, dialogue-aligned visual suggestions and source links.
- Optional genuine footage, approved logos/screenshots, and your reference clips or links.

Example research structure: [research.example.md](FlowCut/templates/research.example.md). Use [the NotebookLM prompt](FlowCut/prompts/INITIALIZE_NOTEBOOKLM.md) to help prepare research; it is optional.

Then type:

```text
New project — use profile github-clean-product.
```

Or choose the explainer:

```text
New project — use profile how-things-work.
```

The agent inspects your inputs and opens Project Grill Me. Confirm the target audience, video goal, duration, aspect, visual identity, narration language, asset strategy, CTA, sound and review/cost budget. Do not approve a synthetic fixture as a real project decision.

## <img src="media/icons/profiles.svg" width="26" alt=""> Nine independent profiles

The short loops below are **original illustrative motion studies**. They demonstrate the intended visual language, not actual output from the Windows GPU engine or copied reference footage. Each profile has its own creative choices; never blend all presets by default.

<table>
<tr>
<td width="33%">
<img src="media/profiles/github-clean-product.gif" width="100%" alt="Original animation: dimensional repository tile and feature demonstration">
<b>GitHub Clean Product</b><br>
<code>github-clean-product</code><br>30s, vertical; show real free-tool benefits and a keyword-to-DM CTA.
</td>
<td width="33%">
<img src="media/profiles/how-things-work.gif" width="100%" alt="Original animation: stepwise flowing mechanism">
<b>How Things Work</b><br>
<code>how-things-work</code><br>30–45s; explain a hidden everyday mechanism with a clear visual result.
</td>
<td width="33%">
<img src="media/profiles/documentary.gif" width="100%" alt="Original animation: highlighted archival-style document">
<b>Investigative Documentary</b><br>
<code>documentary</code><br>Evidence, chronology, document reveals and restrained motion.
</td>
</tr>
<tr>
<td width="33%">
<img src="media/profiles/business.gif" width="100%" alt="Original animation: labeled comparison bars">
<b>Business Editorial</b><br>
<code>business</code><br>Case studies, sourced data and clear editorial visual comparisons.
</td>
<td width="33%">
<img src="media/profiles/tech.gif" width="100%" alt="Original animation: feature cards and a moving cursor">
<b>Technology & Product</b><br>
<code>tech</code><br>Actual product evidence, focused screenshots and feature diagrams.
</td>
<td width="33%">
<img src="media/profiles/education.gif" width="100%" alt="Original animation: orbital conceptual diagram">
<b>Educational & Science</b><br>
<code>education</code><br>Accessible diagrams, step-by-step demonstrations and clear labels.
</td>
</tr>
<tr>
<td width="33%">
<img src="media/profiles/cinematic.gif" width="100%" alt="Original animation: dimensional landscape silhouette">
<b>Cinematic & Speculative</b><br>
<code>cinematic</code><br>Atmospheric, story-led visual depth; optional expensive hero scenes.
</td>
<td width="33%">
<img src="media/profiles/minimal.gif" width="100%" alt="Original animation: sparse typography and a drawn underline">
<b>Minimal Editorial</b><br>
<code>minimal</code><br>One idea at a time, elegant type and purposeful negative space.
</td>
<td width="33%">
<img src="media/profiles/short-form.gif" width="100%" alt="Original animation: successive hook, idea, and takeaway">
<b>Fast Short-Form</b><br>
<code>short-form</code><br>Concise, punchy pacing; clear hook, proof and takeaway.
</td>
</tr>
</table>

List current IDs using the shared runtime:

```powershell
& $py -m flowcut list-styles
& $py -m flowcut motion-search --style github-clean-product
& $py -m flowcut motion-search --style how-things-work
```

See [complete profile catalogue](FlowCut/docs/FLOWCUT_PROFILES.md), [style profile format](FlowCut/docs/STYLE_PROFILES.md) and [GitHub style notes](FlowCut/style-profiles/notes/github-clean-product.md). The first two profiles target specific content channels; their defaults are suggestions, not preapproval. The Github profile is an observed saved style (`style_mode: "saved"`); How Things Work and the seven other profiles are built-in (`style_mode: "builtin"`).

To request an additional profile, provide actual reference material and say `add style`. The agent must observe it, document limitations, and save a distinct profile ID. An approved custom profile cannot replace a built-in.

## <img src="media/icons/timeline.svg" width="26" alt=""> Daily workflow

| Antigravity chat command | What happens |
| --- | --- |
| `new project` | Creates an isolated job; asks only applicable creative questions and waits for confirmation. |
| `resume project` | Checks saved fingerprints and resumes at the first invalid or unfinished checkpoint; does not blindly restart. |
| `add style` | Saves genuine reference observations or an approved original style as a separate reusable profile. |
| `check engine` | Diagnoses the installed runtime and resource integrity without installing or upgrading. |
| `update tools` | Prepares a separate versioned runtime candidate only on explicit request; promote after real qualification. |
| `initialize flowcut` | One-time shared layout / master skill route. |

Full command reference: [FLOWCUT_COMMANDS.md](FlowCut/docs/FLOWCUT_COMMANDS.md).

<details>
<summary><b>Manual CLI route (advanced)</b></summary>

Use the previously initialized shared runtime Python. The normal workflow is driven by Antigravity, because the CLI does not invent creative direction or author a complete composition on its own.

```powershell
& $py -m flowcut new-project demo-reel --aspect 9:16 --audio "C:\media\narration.wav" --research "C:\media\research.md"
& $py -m flowcut project-grill demo-reel
```

Copy [project-grill.example.json](FlowCut/templates/project-grill.example.json) to a separate answers file, then fill every required field with the actual confirmed choices. Set `style_mode`, `style_id`, `aspect` (blank keeps initial canvas), `review_mode`, `allow_high_cost`, and any additional project-specific details.

Only after real user confirmation:

```powershell
& $py -m flowcut approve-project demo-reel "C:\media\answers.json" --confirmed
& $py -m flowcut transcribe demo-reel "C:\your-workspace\FlowCut\projects\demo-reel\input\voiceover\narration.wav"
& $py -m flowcut prepare-research demo-reel
& $py -m flowcut auto-source demo-reel
```

The narration argument must match the copied file's actual extension. The editor must inspect source candidates, approve rights and rematch; the agent must finalize the plan markdown, frame-indexed timeline and actual composition. Read [WORKFLOW.md](FlowCut/docs/WORKFLOW.md) and [VERIFICATION.md](FlowCut/docs/VERIFICATION.md) before invoking these guarded stages:

```powershell
& $py -m flowcut validate demo-reel
& $py -m flowcut review-brief demo-reel plan
# Actual editor/reviewer evidence must be saved before proceeding.
& $py -m flowcut stage-assets demo-reel
# Author and lint composition/index.html using installed HyperFrames skills.
& $py -m flowcut render demo-reel --phase preview
```

Review actual GPU evidence and rendered playback, fix issues and satisfy preview gates before a final render. Do not copy example reports as fabricated passes. Use `review-brief` for failing drafts with actual fingerprints at each applicable phase; the final gate is only passed with real evidence.

</details>

## <img src="media/icons/research.svg" width="26" alt=""> Research, assets and motion

FlowCut works even when you only have audio + research. Use purposeful original graphics to explain missing visuals. The asset priority is supplied approved assets, authorized local/Drive assets, bounded open-license retrieval where applicable, then original visuals.

- **Local/Drive:** configure [google-drive.json](FlowCut/config/google-drive.json) with a user-authorized mount or read-only rclone. Leave disabled if not using a library. Do not put tokens or passwords into the configuration.
- **Starter resources:** 2,732 actual verified cached media assets, with notices; 1,109 catalogue records and 45 optional pinned packs. Catalogue entries are not all installed. [Resource manager](FlowCut/docs/RESOURCE_MANAGER.md) · [Resource catalogue](FlowCut/docs/RESOURCE_CATALOGUE.md)
- **Music and effects:** do not retrieve external copyrighted music. Approved local music and legitimate non-musical SFX only when selected and authorized.
- **Motion:** 17 original helpers + 3 optional upstream routes. Use semantic intent, deterministic frame state and a coherent motion bridge, not random transitions. [Animation blueprint](FlowCut/docs/FLOWCUT_ANIMATION_BLUEPRINT.md) · [Motion documentation](FlowCut/animation-library/README.md)

## <img src="media/icons/runtime.svg" width="26" alt=""> Repository layout

```text
FlowCut/                         # exact audited extraction
  .agents/skills/master-editor/  # skill routing
  flowcut/                       # Python orchestration and gates
  config/                        # shipped defaults, edit locally
  registry/                      # upstream, style and resource records
  style-profiles/                # independent reusable profiles
  animation-library/             # original helpers and recipe registry
  asset-library/                 # staged starter assets and notices
  scripts/                       # explicit setup + offline audit
  templates/                     # per-job approval, planning and reports
  prompts/                       # Antigravity and NotebookLM prompts
  projects/                      # empty job directory in this distribution
  tests/                         # offline regression and motion tests
  reports/                       # actual historical audit evidence
media/                           # original README SVG icons and GIFs
release/                         # exact ZIP, checksum and verification ledger
tools/                           # reproducible README media generator
docs/                            # README design and release guide
```

The shared installation lives outside projects, under `%USERPROFILE%\.flowcut` or your own `FLOWCUT_HOME`. Preserve actual runtime locks and never commit private project audio, footage, model caches, credentials or private configuration.

## <img src="media/icons/check.svg" width="26" alt=""> Verification & limitations

| Offline check | Result |
| --- | --- |
| Engine archive | 2,871 files checked; SHA-256/CRC and safe file paths verified |
| File formats | 2,870 pass; PowerShell setup script static-only |
| Python suite | 99/99 pass |
| JavaScript motion suite | 17 helpers, 1,530 sequential samples and 136 random seeks |
| Starter cache | 2,732 assets verified, including manifest and license integrity |
| Two channel-profile CLI paths | Synthetic intake, confirmation, 9:16 snapshot and independent selection pass |
| Target GPU/Antigravity/Drive/EGM | **Pending actual workstation qualification** |

Three review modes: quick (editor self-review), standard (one independent context), and deep (two independent contexts). Reuse the allocated contexts across plan, hardware and playback reviews. Local checks validate the evidence bindings, not the identity or quality of independent reviewers.

Read [Integration audit](release/FlowCut_Integration_Audit.md) and [file-by-file verification CSV](release/FlowCut_File_Verification.csv). Existing engine audit reports are in [FlowCut/reports/](FlowCut/reports/). To rerun the logic tests inside the extracted engine root:

```powershell
& $py -m unittest discover -s tests -v
node --test tests/test_motion.mjs
& $py -m flowcut motion-check
& $py -m flowcut resource-check
```

The extended file-format audit script uses additional media inspection tools; see [audit report](FlowCut/reports/V05_INTEGRATION_AUDIT.md). It is not an installer and does not need real GPU access. The target acceptance checklist in that report is mandatory for a claim of production readiness.

## <img src="media/icons/settings.svg" width="26" alt=""> Troubleshooting

<details>
<summary><b>check-engine reports an incomplete runtime</b></summary>

Use your existing runtime ID and its installed Python. Check which component is missing; complete only the explicit installation for that runtime, or prepare a new candidate if the old setup is already qualified. Do not switch or reinstall automatically.
</details>
<details>
<summary><b>My editing style is not applied or the canvas is incorrect</b></summary>

Use the exact ID from `list-styles`. Re-open Project Grill Me and confirm the project-specific aspect (9:16, 16:9 or 1:1). Saved approval binds the canvas and style; changed answers invalidate old matching and planning.
</details>
<details>
<summary><b>No assets or poor matches</b></summary>

Check authorized roots, sidecar metadata and whether research queries are meaningful. Re-index when the source inventory changes. Approve selected rights, then rematch. Use original directed graphics for genuine gaps instead of unrelated stock footage.
</details>
<details>
<summary><b>The preview or final render is blocked</b></summary>

Inspect the actual failed checkpoint using `resume project` or `resume-project JOB`. Check current plan review, staging, hardware receipt, playback evidence and selected reviewer budget. Do not disable GPU safeguards.
</details>

## <img src="media/icons/book.svg" width="26" alt=""> Credits and licensing

FlowCut includes original orchestration and motion-helper code plus precisely documented third-party resources. Upstream projects include HyperFrames, GSAP, Grill Me, EGM, Remotion and other selected tools; see [upstream registry](FlowCut/registry/upstreams.json). Their licenses remain their own. Starter assets include source and license notices; review each before production use.

This distribution does not assert a new blanket open-source license for the author's code or for third-party components. A repository owner may choose a code license separately after reviewing rights. The visual README previews are original illustrative graphics and do not contain reference footage or audio.

Design notes: [documentation visual system](docs/README_DESIGN.md). Release details: [release notes](release/RELEASE_NOTES.md).
