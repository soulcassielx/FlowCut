<p align="center">
  <img src="media/hero.svg" width="100%" alt="FlowCut — narration-first video editing engine">
</p>

<p align="center">
  <b>Turn narration, research and footage into professionally directed videos with Antigravity.</b>
</p>

<p align="center">
  <a href="https://github.com/soulcassielx/FlowCut/releases/download/v0.5.7/FlowCut_Editing_Engine.zip"><b>Download FlowCut</b></a> ·
  <a href="#choose-your-profile">Profiles</a> ·
  <a href="#quick-start">Quick start</a> ·
  <a href="#use-flowcut-every-day">Commands</a> ·
  <a href="https://github.com/soulcassielx/FlowCut/releases/tag/v0.5.7">Release v0.5.7</a>
</p>

## Choose your profile

One profile per video. Select the style that suits your content; FlowCut asks the project-specific creative questions before editing.

<!-- GALLERY_START -->
<table>
<tr>
<td width="50%" valign="top">
<img src="media/gallery/github-clean-product.gif" width="100%" alt="Actual Inkscape product feature demonstration">
<h3>GitHub Clean Product</h3>
<code>github-clean-product</code><br>
30-second reels showcasing useful free tools, real demos and keyword-to-DM CTAs.
</td>
<td width="50%" valign="top">
<img src="media/gallery/how-things-work.gif" width="100%" alt="Animated mechanism in The Rube Goldberg Idea Machine">
<h3>How Things Work</h3>
<code>how-things-work</code><br>
Explain everyday mechanisms with visual cause, effect and a satisfying reveal.
</td>
</tr>
<tr>
<td width="50%" valign="top">
<img src="media/gallery/documentary.gif" width="100%" alt="Edited footage from the documentary WEB">
<h3>Investigative Documentary</h3>
<code>documentary</code><br>
Evidence, interviews, archive footage and deliberate editorial rhythm.
</td>
<td width="50%" valign="top">
<img src="media/gallery/business.gif" width="100%" alt="Animated data comparison with a bar chart">
<h3>Business Editorial</h3>
<code>business</code><br>
Case studies, comparisons, data-led stories and clean information graphics.
</td>
</tr>
<tr>
<td width="50%" valign="top">
<img src="media/gallery/tech.gif" width="100%" alt="Kdenlive software feature demonstration">
<h3>Technology &amp; Product</h3>
<code>tech</code><br>
Show product interfaces, feature demos and technical concepts clearly.
</td>
<td width="50%" valign="top">
<img src="media/gallery/education.gif" width="100%" alt="NASA scientific visualization excerpt">
<h3>Educational &amp; Science</h3>
<code>education</code><br>
Diagrams, clear explanations and carefully timed scientific visuals.
</td>
</tr>
<tr>
<td width="50%" valign="top">
<img src="media/gallery/cinematic.gif" width="100%" alt="Cinematic excerpt from Blender's open movie Spring">
<h3>Cinematic &amp; Speculative</h3>
<code>cinematic</code><br>
Atmospheric storytelling, visual depth and dramatic camera language.
</td>
<td width="50%" valign="top">
<img src="media/gallery/minimal.gif" width="100%" alt="Kinetic typography editing example">
<h3>Minimal Editorial</h3>
<code>minimal</code><br>
Focused typography, intentional negative space and restrained motion.
</td>
</tr>
<tr>
<td colspan="2" align="center">
<img src="media/gallery/short-form.gif" width="720" alt="Rapidly changing animated typography excerpt">
<h3>Fast Short-Form</h3>
<code>short-form</code><br>
Fast hooks, purposeful cuts and clear, concise takeaways.
</td>
</tr>
</table>
<!-- GALLERY_END -->

These GIFs are silent excerpts from real, externally published videos and motion studies, selected as **style references**, not output rendered by FlowCut. [Sources, creator credits and individual licenses](media/gallery/CREDITS.md) · [Full profile catalogue](FlowCut/docs/FLOWCUT_PROFILES.md).

## Quick start

### 1. Download and extract

Download [FlowCut_Editing_Engine.zip](https://github.com/soulcassielx/FlowCut/releases/download/v0.5.7/FlowCut_Editing_Engine.zip) and extract it to a folder on your PC.

The extracted folder must contain `MASTER_INITIALIZATION.md`, `flowcut/` and `scripts/`. If upgrading an existing workspace, follow [UPGRADE.md](FlowCut/UPGRADE.md) instead of overwriting your projects.

### 2. Open in Antigravity

You need Windows, a compatible NVIDIA GPU with current drivers, Python 3.11, Node.js LTS, Git and GPU-capable FFmpeg.

Open the extracted FlowCut folder as a workspace in Antigravity. Open [MASTER_INITIALIZATION.md](FlowCut/MASTER_INITIALIZATION.md), copy its contents into the Antigravity chat, and let the agent initialize the shared runtime.

Follow the agent's prompts for the one-time installation of missing dependencies. Do not reinstall working dependencies on every video. If setup is blocked, see the [Windows setup guide](FlowCut/scripts/setup-windows-notes.md).

### 3. Add your video inputs

| Input | Required? |
| --- | --- |
| Narration audio | Yes |
| Research or script in `research.md` | Yes |
| Your own clips, screenshots and images | Optional |
| Style reference videos | Optional |

Use the [research template](FlowCut/templates/research.example.md) or the [NotebookLM prompt](FlowCut/prompts/INITIALIZE_NOTEBOOKLM.md) if you need help preparing research.

### 4. Choose a profile and start

Type a message like this in Antigravity:

```text
New project — use profile github-clean-product.
```

For an informational explainer, use:

```text
New project — use profile how-things-work.
```

Answer the Project Grill Me questions about your audience, format, duration, fonts, color, footage and CTA. Approve the choices before editing begins.

### 5. Review and export

FlowCut maps visuals to the narration, selects relevant authorized assets, prepares an editing timeline and builds the composition. Review the preview, request any adjustments, then approve the final export.

A compatible GPU and qualified shared runtime are required for real rendering. FlowCut is an agent-led editing workspace, not a standalone automatic rendering application. 

<p align="center"><img src="media/workflow.svg" width="100%" alt="FlowCut workflow: narration, creative decisions, sourcing, direction, render, review"></p>

## Use FlowCut every day

After the one-time setup, open your workspace, add the inputs for the next video and use the following Antigravity chat commands:

| Command | Purpose |
| --- | --- |
| `new project` | Start a new video and choose a profile |
| `resume project` | Continue an unfinished video |
| `add style` | Analyze a reference and save a separate style |
| `check engine` | Diagnose your current installation |
| `update tools` | Update the shared runtime only when requested |

[All commands](FlowCut/docs/FLOWCUT_COMMANDS.md) · [Workflow guide](FlowCut/docs/WORKFLOW.md) · [Shared runtime](FlowCut/docs/GLOBAL_RUNTIME.md)

## What makes FlowCut different

- **Narration first:** edits follow the actual voiceover and research.
- **Independent profiles:** each project gets its own visual style, not a mixture of all presets.
- **Real assets first:** your own footage and authorized local/Drive library come before open-license fallback.
- **High-quality motion:** scene-specific typography, transitions, diagrams and motion recipes.
- **Review before rendering:** approve the creative direction and preview rather than blindly exporting.
- **Reusable setup:** one shared runtime, isolated projects and no unnecessary reinstalls.

## Resources and credits

[Profile catalogue](FlowCut/docs/FLOWCUT_PROFILES.md) · [Animation blueprint](FlowCut/docs/FLOWCUT_ANIMATION_BLUEPRINT.md) · [Resource manager](FlowCut/docs/RESOURCE_MANAGER.md) · [Drive configuration](FlowCut/config/google-drive.json)

FlowCut coordinates existing tools including HyperFrames, GSAP, Grill Me and selected upstream resources. Third-party source notices and licenses remain in their respective files. The gallery media is separately attributed in [media/gallery/CREDITS.md](media/gallery/CREDITS.md). No blanket project-code license is asserted.

[Release notes](release/RELEASE_NOTES.md) · [Maintainer guide](docs/PUBLISHING.md)
