# FlowCut original motion library

`manifest.json` lists 20 stable recipe IDs, 17 local frame-state/GSAP helpers, 3 optional upstream cinematic plate routes. Source links are official documentation/examples, not copied third-party compositions. The local code is original and lightweight. `python -m flowcut motion-check` verifies manifest code hash and entries. `motion-search "archive" --style documentary` searches actual recipe records. `node tests/test_motion.mjs` tests deterministic sampling, random/backward seek and compact timeline adapter calls; no GPU or actual GSAP renderer is implied by these tests.

For v0.5 new projects, the approved project receives a snapshot under `analysis/motion-library/` and the `stage-assets` command copies the exact code and manifest into `composition/flowcut-motion/`. When the shared runtime is installed, stage-assets also copies its exact pinned local GSAP distribution into composition/vendor/ with a hash record (not bundled in this ZIP; inspect GSAP terms). Use the local source from your composition with the **upstream paused GSAP timeline**; choose assets, typography, scene layers and accurate values yourself. These helpers don't author all layouts or synthesize footage. The `tech.feature_morph` helper is a positional cross-match; true path morph uses the verified upstream MorphSVG plugin. Map routes require geographically accurate SVG geometry from D3/Natural Earth or appropriate data. Optional 3D/AI plates require actual separately rendered/authorized asset, source and cost approval; no fake integration.

Example:
```js
import {appendGsapRecipe} from './flowcut-motion/motion.mjs';
const tl = gsap.timeline({paused:true});
appendGsapRecipe(tl, 'doc.archive_reveal', 0, 90, 30, {
  paper: document.querySelector('#paper'),
  highlight: document.querySelector('#highlightPath'),
});
window.__timelines = window.__timelines || {};
window.__timelines[compositionId] = tl;
```

The adapter uses explicit endpoints and bounded knots on the same paused timeline (no timer/event-loop dependence). HyperFrames controls clip visibility and media. Use elements with scoped IDs and actual local font/media assets. `sampleRecipe(id, frame, startFrame, endFrame, options)` returns deterministic per-role transforms at an integer frame; `renderRecipe` applies them to existing DOM/SVG roles for offline preview. Local motion examples: `examples/motion-preview.html`, served from FlowCut root using `python -m http.server 8765 --bind 127.0.0.1` then open `/examples/motion-preview.html`; `examples/hyperframes-demo.html` is an original authoring sample, copy it to a test composition and supply local pinned `vendor/gsap.min.js` plus `flowcut-motion/motion.mjs`, audio and actual HyperFrames CLI. No network dependency is fetched by these examples. Use tested installed version docs. The latter is NOT asserted to render without target runtime verification.

Every shot `motion` has `recipe_id`, `entry`, `exit`, `bridge_to_next`. Entry/exit has `anchor`, normalized x/y in [0,1], positive scale (.1–10) and direction `left/right/up/down/in/out/still`. Bridge type `cut`, `match`, `reveal`, `dissolve`, or `end` only on last shot; include actual story reason. Matched bridges require compatible anchor/pixel-relative position, scale and motion direction. Use simple cuts when meaningful rather than forced transitions. This catches planned discontinuities, not actual artistic playback. Inspect frames and real movement. No automatic interpolation of unrelated scenes, no copying finished copyrighted edits.
