# FlowCut — Professional Motion & Documentary Blueprint

**v0.5 | Implemented workflow and source-selection document | 1 January 2027**

## 1. Goal

Make FlowCut create original, professionally designed videos with continuous visual storytelling: documentary, editorial, tech demonstrations, education, science, cinematic and short-form motion graphics. The user supplies audio and research; a per-video Project Grill Me chooses the style. Reuse proven upstream animation techniques and properly licensed assets before inventing new systems.

FlowCut v0.5 implements project-specific Grill Me, shared runtime layout, 20 recipe records (17 original local frame-state and GSAP adapters, three optional upstream routes), continuity validation and a bounded review policy for newly created jobs. HyperFrames remains primary. Actual Windows installation, GPU rendering and EGM host integration still require target proof. Existing v0.4 jobs retain their previous gates.

## 2. Recommended engine strategy

| Layer | Best starting source | Role |
|---|---|---|
| Main motion timeline | [HyperFrames](https://github.com/heygen-com/hyperframes) and [GSAP integration](https://github.com/heygen-com/hyperframes/blob/main/docs/guides/gsap-animation.mdx) | Primary project composition, one master playhead, text, footage, overlays, masks and motion. |
| Existing editable templates | [HyperFrames registry skill](https://github.com/heygen-com/hyperframes/blob/main/skills/hyperframes-registry/SKILL.md), [registry discovery](https://github.com/heygen-com/hyperframes/blob/main/skills/hyperframes-registry/references/discovery.md) | Search actual installed-version examples for camera moves, parallax, type, titles, charts, maps, transitions and overlays. Adapt rather than load everything. |
| Continuous motion | [GSAP Flip](https://gsap.com/docs/v3/Plugins/Flip/), [MotionPath](https://gsap.com/docs/v3/Plugins/MotionPathPlugin/), [DrawSVG](https://gsap.com/docs/v3/Plugins/DrawSVGPlugin/), [MorphSVG](https://gsap.com/docs/v3/Plugins/MorphSVGPlugin/), [plugin catalogue](https://gsap.com/docs/v3/Plugins/) | Match an object's position and size; animate routes, lines, diagrams, shape changes and text. Check usage terms, version compatibility and frame seeking. |
| Explanatory motion | [Motion Canvas animation flow](https://motioncanvas.io/docs/flow/), [transitions](https://motioncanvas.io/docs/transitions/) | Optional reusable diagram examples, coordinate-based explainer scenes and educational animation. |
| 3D product/scene graphics | [Three.js official examples](https://threejs.org/examples/) | Use original lightweight camera moves, interactive-looking scenes and 3D objects when appropriate. Render separately if timeline seeking isn't compatible. |
| Advanced cinematic plates | [Blender EEVEE](https://docs.blender.org/manual/en/latest/render/eevee/index.html) | Optional GPU-rendered 3D camera moves, objects and environments for selected hero shots; not a mandatory dependency for every video. |
| Optional React animation | [Remotion interpolate](https://www.remotion.dev/docs/interpolate), [motion blur](https://www.remotion.dev/docs/motion-blur) | Use when an existing React composition genuinely warrants it. Do not run a second live master clock. Check license eligibility. |
| Maps and geography | [D3 geo](https://d3js.org/d3-geo), [D3 geoPath](https://d3js.org/d3-geo/path), [Natural Earth](https://www.naturalearthdata.com/about/terms-of-use/) | Correct map projection and route/region animation; Natural Earth's dataset is public domain. Check factual map boundaries and data appropriateness. |
| 3D textures, props and lighting | [Poly Haven license](https://polyhaven.com/license) | CC0 textures, models and HDRIs; verify every asset is actually from the indicated source. |
| Existing FlowCut craft and assets | Current YTB Edit Kit, Shotcraft, Talkcraft, resource catalogue, permanent user asset library and open-asset fallbacks | Retain tested upstream recipes and source routing. Check versions, license and strict GPU constraints. |

Implementation rule: discover individual upstream recipes relevant to a shot. Pin and cache the compatible source once, adapt it to the selected visual language, then test it. No fetching the entire internet or installing a new renderer for each project. Do not use video references as footage or music sources without appropriate authorization.

## 3. Built-in style families to select during Grill Me

| Style | Motion language | Best use |
|---|---|---|
| Investigative documentary | Archival photos, restrained slow zoom, layered depth, timelines, document highlights, restrained lower thirds | History, mystery, true stories, evidence-led explainers |
| Business and editorial documentary | Clean grids, article reveals, quiet camera moves, comparative charts, portrait cutouts | Company stories, economics, facts and case studies |
| Tech and product editorial | Original interface callouts, screen reveals, cursor guides, zoom into real product highlights, animated feature cards | FlowCut repo promotions and software explainers |
| Educational and science | Illustrated diagrams, pathways, how-it-works animations, simple maps and numbered explanations where needed | Clear explanation of complex ideas |
| Cinematic / speculative | Atmosphere, depth, selective 3D, smooth camera travel, dramatic lighting and hero shots | What-if, science-fiction and future scenarios |
| Minimal aesthetic | Large type, sparse screens, useful contrast, elegant motion and careful negative space | Premium brand, short promos and calm explainers |
| Fast short-form | Punchy hooks, one clear focal point per beat, concise animated captions, deliberate cuts | Reels and Shorts |

A user may choose an approved saved style, a new reference or a custom style. Profiles remain separate. Mix only deliberately chosen traits with explicit project approval. Let audio and subject determine pacing rather than applying a fixed cut-every-N-seconds rule.

## 4. Animation recipe library

The 17 low-cost recipes now have original local frame-state and seekable GSAP adapters; three cinematic routes remain optional upstream plates. These helpers are deliberately content-neutral. They need scene-specific design, real assets and target visual testing. They are not finished documentary templates or copied videos.

| Recipe | What the viewer sees | Primary approach | Cost band |
|---|---|---|---|
| `doc.parallax` | Photo foreground separates gently from background | Layered images + camera transforms | Low |
| `doc.archive_reveal` | Document or photo appears with a purposeful focus highlight | Crop/mask, paper layers, subtle texture | Low |
| `doc.timeline` | Events enter along a continuous line | DrawSVG, markers, dates | Low |
| `doc.evidence_board` | Related evidence connects without a cluttered screen | Shared grid, paths, matched icons | Low |
| `map.route` | Camera follows a route as it draws | D3 geo + GSAP path motion | Low |
| `map.region_focus` | Regions reveal, highlight and zoom in | Geographic projection + masks | Low |
| `data.comparison` | Accurate visual comparison grows from clear baselines | Chart geometry + labels | Low |
| `flow.network` | Nodes, dotted links and signals illustrate a process | Vector paths and shape motion | Low |
| `type.kinetic` | Key words appear in rhythm with speech | GSAP timeline, language-aware text splitting | Low |
| `type.editorial` | Headlines move cleanly through a consistent layout | Typography, clip reveals and stagger | Low |
| `tech.screen_demo` | A real product screenshot or authorized recording receives a guided zoom and highlight | Recorded/simulated pointer and camera tracking | Low |
| `tech.feature_morph` | A feature icon becomes a related visual | GSAP MorphSVG/Flip or equivalent seek-safe motion | Low |
| `camera.match_move` | One element guides the eye into another scene | Shared anchor plus matched camera motion | Low |
| `camera.object_follow` | Camera tracks a moving subject or key object | MotionPath, position/scale continuity | Low |
| `transition.shape_bridge` | A shape or line carries the story between scenes | Mask, shared object or shape morph | Low |
| `transition.reveal` | A real foreground object or edge reveals the next view | Motivated wipe/mask | Low |
| `transition.optical_match` | Two related shots change at the same place/direction | Intentional match cut; color and composition match | Low |
| `cinema.depth_plate` | Special shot feels spatial and cinematic | Selective Three.js or Blender plate | Medium/high |
| `cinema.atmosphere` | Original environment gets depth, light or weather atmosphere | Optional GPU effect/plate | Medium/high |
| `cinema.hero` | Rare complex cinematic shot supports an important narration beat | Approved user-provided or authorized AI-generated plate | High; optional |

Each recipe manifest should record: stable ID, intent, inputs, duration range, style compatibility, source URL/version/license, local path, dependency, aspect ratios, preview, frame-seek test result, estimated GPU/render cost and fallback. Add compatibility metadata for Tamil/English type, subtitle-safe areas and reference style. Only recipes tested on the pinned runtime become production-ready. High-cost recipes are opt-in if additional credits or significant render time are involved.

## 5. Seamless flow system — not just transitions

Every shot must explain a sentence or advance a story. Before creating an animation, generate a simple storyboard with visual states at the start and end of each shot.

- **Shared focal point:** carry the important object or position into the next scene when the story supports it.
- **Matched motion:** maintain camera direction, speed and easing through adjacent shots, instead of abrupt resets.
- **Visual bridges:** a line can become a graph axis, an icon becomes a diagram node, or a photo zooms into an evidence detail. Only use a bridge when meanings connect.
- **Design continuity:** consistent typography, margins, scale, color, texture and visual depth within the chosen style.
- **Narration continuity:** emphasize words when they are spoken; allow important text and evidence enough reading time. Let sound lead or follow a cut naturally where appropriate. Use only owned/licensed sound effects and permitted music.
- **Restraint:** a plain cut, gentle dissolve or static breathing space is often stronger than a flashy transition. Motion blur and heavy 3D shaders only for shots that need them.
- **One timeline:** one authoritative set of absolute frame numbers and continuous voiceover timing; the HyperFrames playhead seeks paused animations deterministically. No independent wall-clock timers, unstable random effects or competing live engine clocks.

Required shot plan fields: narration start/end, visual purpose, approved asset IDs, recipe ID, camera/element entry state, exit state, transition to next shot, sound cues, text and lettering, safe area, cost tier, source attribution and fallback. Maintain a continuity ledger between adjacent scenes. In quality checks, inspect frames immediately before and after each planned transition, plus motion playback (stills alone cannot establish smoothness).

### Example: 20-second tech/documentary short (illustrative)

| Time | Narration intent | Visual flow |
|---|---|---|
| 0–3s | Pose the problem | Bold key phrase, moving focal point towards a product/evidence image |
| 3–7s | Show the real solution | The same motion settles into an authorized screenshot; useful details highlight |
| 7–12s | Explain how it helps | A highlight line extends into a simple animated feature diagram |
| 12–17s | Give proof or comparison | Diagram resolves into a sourced chart or actual feature demonstration |
| 17–20s | Conclude | One clear benefit and an optional requested CTA, on a calm readable end card |

The editor should choose a different pattern whenever the actual voice, evidence or style needs it. Do not duplicate a reference video's exact sequence.

## 6. Efficient project workflow

| Stage | Simple English status | What is saved |
|---|---|---|
| 1. Start | “Let's choose how this video should look.” | Project Grill Me, selected style and input snapshot |
| 2. Understand | “I'm listening to your voice and finding the important ideas.” | Audio timings and research-to-sentence mapping |
| 3. Style | “I'm learning the look you want and choosing suitable movement.” | Approved style snapshot, reference observations and limits |
| 4. Plan | “I'm deciding what to show and how each scene should lead into the next.” | Directed storyboard and continuity plan |
| 5. Source | “I'm finding real visuals, then making graphics for what is missing.” | Asset rights/provenance, approved local assets, recipe selections |
| 6. Create | “I'm bringing the pictures, words and scenes to life.” | Compositions and selective secondary plates |
| 7. Preview | “I'm checking the first version for timing and smoothness.” | Lower-resolution full preview; transition and readability evidence |
| 8. Improve | “I'm fixing anything that feels wrong or difficult to understand.” | Targeted scene repairs and rechecks |
| 9. Finish | “I'm making the final high-quality video and checking it.” | Final output, hardware/quality proof, licensing log and reusable project files |

If a user supplies fresh references, analyze only what can actually be accessed and save reusable observations. If video access fails or only limited evidence is available, state that and use the user's supplied clip or approved previous style; never pretend to have viewed the complete reference. The next project runs a short creative Grill Me even if a saved profile exists. Ask only the decisions that affect the new video.

## 7. Global installation and credit control

Implemented shared layout: one user-level FlowCut runtime directory containing pinned tool environments, documented upstream skills, verified recipe library, user asset index/cache, style profiles, tool inventory and hardware capability record. An Antigravity master skill provides the entry point. Do not globally install all npm/Python packages unversioned; use shared versioned runtime environments and project-specific manifests/lockfiles. Keep audio, footage, research, scene decisions and outputs isolated per project.

- **Initial setup:** detect existing tools, install missing essential tools once, run local tests and a representative short render. Don't launch an AI reviewer per package. Additional renderers are optional, installed only when needed and approved.
- **Routine creation:** prefer one editing agent; use local scripts for transcription, file integrity, timing, frame-boundary checks, resolution, asset references, render and hardware verification. Ask an AI for creative judgment, not for repeated mechanical checks.
- **EGM policy:** no default multi-round parallel Goldfish team. Choose no extra reviewer for a quick iteration, one independent reviewer for normal release, and two reviewers for complex or critical projects; a failed review triggers targeted repair and only necessary re-review. Implemented for new v0.5 jobs; legacy v0.4 gates remain unchanged. Reuse the same genuine independent contexts from plan to final, not a new agent per checkpoint. Never label a local script as an independent agent.
- **Reference cost:** store a style's analyzed observations and recipe mapping; reanalyze only new/changed references.
- **Render cost:** reuse assets and unchanged clips by content/version key; preview with draft quality and a 720p preset only if the installed renderer explicitly supports it; re-use unchanged verified full renders, inspect and repair affected scenes; partial scene re-rendering remains an authoring task, not an automatic feature; final full-quality render after approval. Use stable settings and record the actual resolution, frame rate and encoder.
- **Hardware:** preserve the existing strict NVIDIA GPU checks for accelerated heavy stages. The user's RTX 3050/16 GB laptop benefits from serial heavy rendering, measured VRAM usage, selective 3D and modest preview sizes. CPU-assisted file I/O, codecs and bookkeeping remain normal. Do not claim GPU acceleration without evidence.
- **Credits:** account for AI model/agent calls separately from local compute and paid external generation. Local deterministic work avoids unnecessary AI calls, but it consumes machine time. Antigravity's exact credit cost depends on its model and quotas; improvement must be measured, not promised.

## 8. Target verification before production use

1. Install once; run `check engine` twice and prove no reinstall or duplicate environment occurs.
2. Create a documentary sample and a tech sample with different styles. Verify that project audio, preferences and outputs remain isolated.
3. Test a small set of low-cost recipes across 16:9 and 9:16, including Tamil narration/text, with random-seek reproducibility and actual GPU runtime evidence.
4. Verify continuity at every planned scene boundary, audio sync, typography/readability, source-grounded visuals, no accidental reused reference assets and no bad frames. Review actual playback as well as stills.
5. Interrupt a project, resume it and verify only unfinished/invalidated stages run again.
6. Compare AI calls, independent reviewer rounds, elapsed time, cache hit rate and render workload against a comparable previous project. No unsupported percentage-saving claims.
7. Keep previous v0.4 projects unchanged. Complete target qualification before claiming production-ready.
