# FlowCut repository visual system

The README is intentionally a static GitHub document, not a React web application. The visual grammar is adapted from the official [shadcn/ui skill](https://github.com/shadcn-ui/ui/blob/main/skills/shadcn/SKILL.md) and [theming guide](https://ui.shadcn.com/docs/theming), particularly semantic color roles, nested card content, clear spacing, distinctive status tokens and concise headings. We also followed the [skill documentation](https://ui.shadcn.com/docs/skills), [Card](https://ui.shadcn.com/docs/components/card), [Badge](https://ui.shadcn.com/docs/components/badge) and [Separator](https://ui.shadcn.com/docs/components/separator) pattern names. No React component is executed in GitHub's README and no shadcn runtime dependencies were added to FlowCut; the actual skill is not installed here.

## Tokens

| Role | Value |
|---|---|
| background | `#0B1015` |
| card | `#131C24` |
| border | `#283744` |
| foreground | `#F2F6F8` |
| muted foreground | `#9EADB8` |
| primary | `#21CDFD` |
| secondary accent | `#9EF8E6` |

The cyan accent is a suggested repository identity, not a forced video-profile palette. SVG marks use original geometric line icons; tables form a responsive-enough card layout with local relative image references and real text labels. None of the README iconography depends on remote badge services. The nine active profile previews are larger, silent eight-second excerpts from openly licensed external videos. They appear immediately after the hero in a two-column gallery. Original aspect ratios are preserved, and each GIF and PNG fallback is credited in [media/gallery/CREDITS.md](../media/gallery/CREDITS.md). These are style-reference excerpts, not FlowCut-rendered footage. The original illustrative loops remain available in media/profiles/.

Run `python tools/generate_readme_media.py` with Pillow and the noted local DejaVu fonts to recreate the original graphics. To regenerate external clips, run `python tools/build_profile_gallery.py --optimize` with FFmpeg, gifsicle, Pillow and Internet access to Wikimedia Commons. It reads the reviewed sources and produces a contact sheet, credits, source manifest, GIFs and posters. Review footage for suitability, embedded marks and licensing before publication. These utilities affect documentation media only, never the engine. Hero, workflow and icons are SVG for scalable design, and GIFs use a compact reduced-frame count. All media has alt text.
