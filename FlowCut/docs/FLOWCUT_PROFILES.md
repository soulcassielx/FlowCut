# FlowCut — Profile Selector

**FlowCut v0.5 | 1 January 2027 | 9 bundled selectable profiles**

Use one profile for each new video. All profiles are independent, and every new project runs its own **Project Grill Me** before editing begins. The seven general style families remain unchanged; two purpose-built channel choices are available.

## Quick selection

| ID to select | Profile name | What it is best for | Selection mode |
|---|---|---|---|
| `github-clean-product` | GitHub Clean Product | 30-second repository and free-tool showcases, real authorized product demos, dimensional icon cards, kinetic copy, keyword-to-DM CTA | Saved / observed |
| `how-things-work` | How Things Work — Everyday Technology Explainer | 30–45-second faceless reels explaining the hidden mechanisms of everyday technology, using original diagrams, paths, cutaways and plain narration | Built-in channel preset |
| `documentary` | Investigative Documentary | Evidence-led history, mysteries, long-form explanations; archival photos, documents, timelines and calm camera motion | Built-in |
| `business` | Business & Editorial Documentary | Business case studies, finance/economics, company stories, data comparisons and editorial grids | Built-in |
| `tech` | Technology & Product Editorial | Software and technology explanations, actual screenshots, cursor-guided demos, original feature diagrams | Built-in |
| `education` | Educational & Science | Educational subjects, scientific concepts, clear pathways, simple maps and illustrated mechanisms | Built-in |
| `cinematic` | Cinematic & Speculative | What-if topics, science fiction, atmospheric storytelling, carefully chosen 3D/cinematic hero shots | Built-in |
| `minimal` | Minimal Editorial | Premium typographic motion, sparse compositions, limited palette and graceful visual movement | Built-in |
| `short-form` | Fast Short-Form | General reels/shorts, punchy hooks, concise kinetic text and purposeful rapid edits | Built-in |

The names above are the exact IDs understood by the engine. This is the complete bundled inventory verified from `python -m flowcut list-styles` in the updated package. Your already-installed machine can also contain extra saved/observed profiles under your shared style directory; use the CLI to see those. The existing Biznez Stories reference note is only a partial observation, **not a separate selectable profile**.

## Select in Antigravity

With the FlowCut workspace open, give it the narration audio, research.md and optional footage. Then type:

```text
New project — use profile github-clean-product.
```

or:

```text
New project — use profile how-things-work.
```

or any exact ID, e.g. `New project — use profile cinematic.`

To choose interactively:

```text
New project — show all available profiles, let me select one,
then run Project Grill Me for that profile before editing.
```

Antigravity first inspects your supplied inputs and actual available styles, asks only missing creative decisions, and waits for approval. No need to reinstall FlowCut or repeat global setup for a new video. You can list the current machine's styles directly from the FlowCut root with your existing runtime Python:

```powershell
python -m flowcut list-styles
```

For programmatic approval, use your existing `templates/project-grill.example.json`:
- General presets and `how-things-work`: `style_mode: "builtin"`, exact selected `style_id`.
- `github-clean-product`: `style_mode: "saved"`, `style_id: "github-clean-product"`.
- Set `aspect: "9:16"` (or `"16:9"` / `"1:1"`) when explicitly confirmed; blank preserves the existing canvas. The selected canvas is snapshotted with approval and later checked.
- A custom look: `style_mode: "custom"`, `style_id: "custom"` (not a saved profile).
- Previously approved shared defaults: `style_mode: "saved-defaults"`, `style_id: "saved-defaults"`, only when actually approved.
These last two are selection modes, not additional entries in the count of nine. Always run `approve-project JOB answers.json --confirmed` only after real project confirmation.

---

## Channel profile 1 — GitHub Clean Product

- **Audience:** General tech users who want useful free tools, not technical installation tutorials.
- **Length and output:** Around 30 seconds, vertical 9:16, recommended 1080 × 1920 at 30fps when approved.
- **Visual language:** Clean raised icons, soft dimensional shadows, neutral canvas with chosen accent, bold kinetic phrases, real authorized product screenshots/demos and proof-led feature motion.
- **Content:** One repository or concise roundup; demonstrate benefits, verified free/open-source terms, accurate star counts if useful, canonical repo links.
- **CTA:** Comment a relevant keyword and the creator sends the repo link.
- **Grill Me:** Actual repo scope, hook/proof, palette, type/language, real asset strategy, duration, motion/sound, keyword and delivery, cost and review if unresolved. No fixed palette or mandatory fake demo.
- **Where:** `style-profiles/github-clean-product.json`; detailed reference notes in `style-profiles/notes/github-clean-product.md`. It is an observed reference-based style, not a pre-approved project.

## Channel profile 2 — How Things Work

- **Audience:** Global tech-curious everyday users, beginner/intermediate; earlier proposed core audience age 18–30. Use simple conversational English unless another narration language is chosen.
- **Topic scope:** One familiar everyday tech mechanism per reel.
- **Positioning:** Making the technology you use every day ridiculously easy to understand.
- **Length and output:** Suggested 30–45 seconds, 9:16, 1080 × 1920 at 30fps when approved.
- **Visual language:** Faceless editorial explainer, clean original animated pathways, network/flow diagrams, kinetic keyword typography, step-by-step transformations, cutaways or selective 3D where useful. Use actual real-world footage/photos when appropriate rather than filler. 
- **Suggested visual identity:** Black/white or neutral base plus a single vivid accent such as #21CDFD; the user decides actual colors during each project.
- **CTA:** Resolve the question with a useful takeaway, then optional follow/save/comment question or loop. No GitHub repo-link CTA by default.

### Initial content pillars (suggested, adjustable)

| Niche | Mix | Example topics |
|---|---:|---|
| Hidden internet mechanisms | 35% | VPN, Wi-Fi, DNS, sending a message |
| Phones & computers | 30% | Touchscreen, QR code, SSD, fingerprint sensor |
| Everyday electronics | 20% | Wireless charging, noise cancellation, NFC, cooling |
| AI & emerging technology | 15% | AI responses, recommendations, translation, recognition |

Keep early content focused on everyday tech; broader science, history, space and conspiracy topics can use other profiles rather than dilute this channel. Percentages are editorial suggestions, not an automation or quota.

### Example 35-second pacing (adapt to the actual narration)

| Time | Intent |
|---|---|
| 0–3s | Hook with a familiar question or unexpected result |
| 3–8s | Introduce the ordinary device or service |
| 8–23s | Reveal the hidden mechanism with meaningful step-by-step animation |
| 23–30s | Reconnect the mechanism to the real-life result |
| 30–35s | Resolve the opening question; optional brief CTA or loop |

### How Things Work — Project Grill Me

The profile asks only unresolved questions for this video:
1. Technology, exact mechanism, desired takeaway and hook.
2. Audience specificity, narration language/typography/caption choice.
3. Strict 30 seconds, 30–45 seconds, or narration-led custom duration.
4. Palette/accent HEX and light/dark design.
5. Visual approach: 2D diagrams, 2.5D layers, optional 3D/cutaways, real footage plus graphic overlays.
6. Source strategy and best verified illustration/example or analogy.
7. Speech, subtle licensed/original SFX, or permitted music.
8. Brief CTA, loop or none, and review/high-cost permission.

Research in NotebookLM or your research.md should map claims and evidence to narration sentences. Check authoritative sources, then pair every meaningful claim with an accurate licensed visual or original explanatory diagram. Label conceptual illustrations and simplified diagrams honestly. Use FlowCut's existing HyperFrames/GSAP tools and tested recipe routing; optional Blender/Three.js plates only when necessary and approved. Do not install a second runtime. Actual production GPU and visual review gates remain required.

**Where:** `registry/styles.json`, entry ID `how-things-work`. This is an original built-in preset derived from the prior channel-planning discussion, not a frame-by-frame analysis of the Instagram VPN reference. The reference was not inspected in this update. Ask for an accessible authorized reference if the next project requires exact style evidence.

---

## Safe update of an existing Antigravity workspace

The updated FlowCut package already contains the profile catalogue, both channel profiles and the extended Project Grill Me routing. To update an already-working workspace without disturbing projects, shared settings, other profiles or runtime, use the standalone new `how-things-work.profile.json` as a **registry entry** (not `add-style` input). Tell Antigravity:

```text
Merge the new how-things-work.profile.json object into registry/styles.json
as one built-in education-family preset. Keep every existing entry and the
github-clean-product saved profile unchanged. If the ID already exists,
inspect it instead of overwriting it. Place FLOWCUT_PROFILES.md under docs/.
Update prompts/NEW_PROJECT.md to read profile-specific grill_me questions
from either the selected built-in registry entry or saved profile, and
require actual per-project approval. Do not reinstall or reset the engine.
Run python -m flowcut list-styles and verify both channel profiles.
```

Never replace an existing workspace wholesale. The full updated ZIP is a snapshot for an additive upgrade or fresh installation only, following UPGRADE.md. 

## Profile selection checks

- Both channel styles are separately selectable; built-in families and saved styles are preserved.
- A new project must confirm its own choices. Preset defaults are suggestions only.
- A profile defines creative direction, not permission to copy existing videos, designs or music.
- **Local/shared inventory:** Check `list-styles` each time new saved styles are added; the Markdown list is a bundled catalogue snapshot.
