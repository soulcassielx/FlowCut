# FlowCut — complete package integrity and workflow integration audit
Date: 1 January 2027 | Engine contract: v0.5 | Scope: delivered archive, not the user's installed Windows runtime.

## Verdict and verification limits
The audit checks the precise contents of the updated archive, every file in the tree, and the cross-file workflow contracts. The per-file ledger is delivered separately (one row per file, exact relative path, size, SHA-256, format result, and integration group). Offline Python and JavaScript tests use real local files and explicitly synthetic fixtures where production tools are unavailable. **No actual production video, target CUDA execution, authenticated Google Drive, Antigravity skill invocation, or independent EGM reviewer identity was certified.** No installation, dependency upgrade, global profile overwrite, or existing-project modification was performed. The Windows PowerShell setup script has a static text check only because a PowerShell parser was unavailable in this Linux environment. The qualification gate remains blocked on the actual target rather than claiming a pass.

## Results
| Offline verification | Result |
|---|---|
| Input archive | 2,867 files inspected |
| Updated package | 2,871 files (all original files retained; four additions) |
| Python regression tests | 99/99 pass (88 prior tests + 11 new integration regression cases) |
| Motion test suite | Pass: 17 local helpers, 1,530 sequential frame samples, 136 out-of-order seeks; GSAP role and timeline adapters |
| Registry links | 9 profiles, 20 motion recipes, 22 upstream routes/entries, 1,109 catalogue records, 45 pinned packs |
| Starter cache | 2,732 individual resources, 14 manifests, all verified |
| Installer | Static only; Windows PowerShell execution pending |

Actual Python, Node, motion and resource command outputs: `FlowCut/reports/V05_INTEGRATION_TESTS.txt` inside the accompanying ZIP. The separately delivered ledger and summary represent final archive format and byte checks.

## Original design principles: audit findings and corrections
| Principle | Verification / correction | Result |
|---|---|---|
| One reusable runtime; no per-video setup or silent upgrades | Shared runtime ID stays pinned; installed-runtime Python must be used; missing pinned HyperFrames executable refuses to auto-fetch through the wrapper. Explicit initialize only copies missing verified resource packs, never overwrites existing packs. | Offline pass; target install pending |
| Separate profiles, no accidental blending | Nine bundled profiles checked (seven general, two channel-specific). Exact profile IDs now resolve to motion family; malformed files / ID collisions rejected. A saved profile must match its filename and may not shadow a built-in. | Pass |
| Grill Me on each project | Actual approval required; snapshot binds selected profile and confirmed canvas, detects changed decisions. Optional aspect field supports 9:16, 16:9, 1:1; blank retains current canvas. Channel defaults are suggestions, never automatic approval. | Pass |
| Narration and research first | ASR metadata reuse requires original audio to exist and match digest; changed voiceover and research invalidate matching. Narration duration and frame-index timeline are validated. | Offline logic pass; real ASR pending |
| Real assets and selected reusable cache | Supplied footage then authorized local library/Drive; matching before bounded open-license fallback. Read-only/authorized Drive flags enforced even while indexing; inventory detects added/removed paths, modified media metadata, sidecars, rights approvals, model/sampling configuration; resume hashes original indexed media/components; staging still checks exact chosen bytes. | Offline pass; real Drive/CLIP/CLAP pending |
| No unnecessary heavy stages | Cached embeddings do not instantiate a model on cache hits; identical hashed direction/timeline revalidation preserves downstream passes for v0.5. Actual changes invalidate later stages. No automatic partial render claim. | Pass |
| Source integrity, licensing and sound | 2,732 bundled resources checked against manifests/notices; raw and intermediate symlinks rejected; audio matching restricted to explicit SFX/ambience roles. External music still not fetched; only approved local music is permitted. | Pass; actual project rights still need review |
| Professional motion and clear typography | Existing 20 recipes and 17 local helpers retained, alongside 3 optional routes. Profile mappings and upstream route IDs resolve, continuity and frame bounds tested. | Logic pass; actual visual judgment pending |
| One primary rendering engine | v0.5 timeline validator now rejects a primary Remotion timeline when the installed launcher only supports HyperFrames. Optional engine remains separate, explicitly selected upstream workflow. | Pass |
| EGM review without uncontrolled agent fanout | Existing quick/standard/deep 0/1/2 independent-context budget retained. Later reviews must agree with bound reviewer assignment, not a possibly changed plan report. Actual playback, rights, evidence, hardware gates retained. | Structural pass; real reviewer context and video pending |
| Project isolation and legacy safety | Old v0.4 review policy preserved, new inventory invalidation and idempotence limited to v0.5 jobs. Existing content/assets unchanged; no dependency on a previous channel. | Pass |
| Clear commands and deliverables | README, profiles catalogue, prompt, approval template and CLI agree on selectable IDs and aspect binding. Report, audit script and one-row-per-file external ledger added. | Pass |

## Dependency map
1. User intake / narration + research + authorized optional media → project folder, original voice SHA and settings.
2. Reference preparation → project Grill Me (confirmed profile, per-project canvas, review mode, recipe snapshot).
3. CUDA ASR → transcript → aligned research queries → local catalogue / resources → ranked candidate matches; inventory and context hashes invalidate stale work.
4. Approved original/reference-informed art direction → DIRECTION.md / ASSET_PLAN.md → frame-indexed timeline and motion constraints → plan review.
5. Stage selected assets + rights notices and motion helper → original HyperFrames/GSAP composition → pinned runtime, GPU telemetry and preview render.
6. Hardware check → decoded frames + playback review → intended repairs → final render → final hardware + playback + frame evidence → final gate.
7. Resume checks actual fingerprints and identifies first invalid stage. Runtime updates remain explicit and independent of normal editing.

## Exact audit procedure
- CRC test, safe unique case-insensitive archive paths, absence of symlink archive members, archive-to-extraction byte equality and SHA-256 per file.
- JSON syntax and duplicate-key checks, Python AST, JS module syntax, HTML and inline module syntax, Markdown UTF-8 and explicit relative Markdown links, CSV column width and catalogue ID equality, text UTF-8.
- Each SVG parsed and checked against safe-tag/attribute policy; each PNG/JPEG verified and decoded; each WAV's full PCM frame count checked; each OGG probed and fully decoded; each WOFF2 length and font face scanned; all starter manifests, notices and bytes verified.
- Profile IDs/recipe references, upstream routing IDs, resource/pin IDs, catalogue CSV membership, asset manifest identities and actual motion component hash; prior source URLs/rights notices retained. No fresh HTTP requests to optional repository URLs or source links; their availability and current terms are not independently recertified.
- The example HyperFrames demo intentionally references the local GSAP vendor and motion helper staged into a test composition using the installed runtime and local snapshot; the source example is not a standalone production composition. Actual browser playback depends on the installed runtime.
- Audit script: `python scripts/audit-package.py --csv PATH --summary PATH --zip ARCHIVE` from an extracted package, in a clean profile scope. Audit tool requirements: Python/Pillow, Node, fontconfig and FFmpeg/FFprobe; optional PowerShell parser. It does not install or download anything. On Windows, equivalent font inspection or an available fontconfig executable is needed to repeat this extended media audit. Normal FlowCut editing does not require audit-only tools.

## Target acceptance checklist (still required)
1. On the existing Windows Antigravity workspace, back up project directories/config/preferences/style library; follow UPGRADE.md for merging updated engine files; do not extract over existing projects or tools.
2. Run existing shared runtime Python: `python -m flowcut check-engine`. If the installed runtime is incomplete, repair only missing approved tools using docs/GLOBAL_RUNTIME.md, never silently upgrade.
3. Run `python -m flowcut list-styles`, `python -m flowcut motion-check`, `python -m flowcut resource-check`.
4. Run `python -m flowcut doctor --deep` only after confirming actual model/runtime requirements; test real CUDA ASR/CLIP/CLAP, browser hardware rendering, NVENC and NVDEC.
5. Start a short original proof project with either channel profile and supplied/authorized narration. Ask and approve its actual Grill Me, verify correct canvas and voice sync, inspect authorized source demonstration or factual original diagram, validate, render, perform required real review/evidence checks, repair as necessary, then pass the final gate.
6. Repeat a second project using the other profile; confirm the first project's choices are unchanged and cached resources/runtime reused. Do not call either a final production-ready path until the relevant render and review gates pass.

## Final archive proof
- Archive CRC, path safety, case-collision and byte-to-ledger verification: **PASS**.
- Files: **2,871**; 2,870 format checks passed, 1 PowerShell static-only check, zero failures.
- Original asset bytes: unchanged; 18 existing files modified, 4 new files, 0 removed.
- Archive SHA-256 at delivery: `d9468072736b861322be2c0749086f2556530728f75b896f93e50d172db5e835`.
- Ledger SHA-256: `e4207b6e3eef81b5133115415f63173c52a5fb189af0e8ecbca03d2ff94d6710`.
- Extracted archive CLI smoke: nine profiles discovered; GitHub and How Things Work fixture projects separately approved (unconfirmed approval blocked), both recorded 9:16 canvas, separate selected styles, valid motion lookup and correct resume-to-intake. No real GPU or narration processing used.
