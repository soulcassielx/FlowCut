# Asset library and per-job inputs
Drive is optional and disabled by default. If available, edit config/google-drive.json with your folder link. If not, use docs/OPEN_ASSETS.md for bounded licensed web retrieval and graphics fallback. Recommended: authorize Google Drive for Desktop on your own computer and point local_folder to the mounted synced folder; mode=local. No public sharing or credential file needed.
Alternatively configure a read-only rclone remote yourself using official rclone docs; mode=rclone, folder_url and rclone_remote name (no colon). `python -m flowcut sync-drive` copies that authorized folder to your local cache without remote writes or deletions. Do not store credentials in the project. Local mode only verifies access to the mount, it does not fetch the URL automatically.

Folders may contain B-roll, GIF, footage, SFX, music, fonts, icons and components. Asset matching uses GPU CLIP on sampled visual frames and GPU CLAP on audio excerpts against narration-derived visual/sound queries. Indexed vectors cached by content hash and model/sampling policy in the shared FLOWCUT_HOME/cache/embeddings after initialization (legacy/local asset-library/embedding-cache). Assets with mixed audio/video are indexed visually; separately supply authorized audio tracks for CLAP. Not all codecs support CUDA extraction; mark failures and transcode on compatible hardware or exclude after user review. Non-media components/font files are metadata indexed only; place a preview PNG next to motion assets and link it in sidecar tags when useful. Never execute untrusted scripts from storage.

Each asset may have a sidecar with filename + .json containing tags, rights, rights_basis and source_url. Rights default pending unless supplied footage (confirm explicitly). Use `python -m flowcut rights JOB ID owned --basis "User confirms ownership"` only after user actually confirms. For persistent rights, add sidecar alongside authorized local copy manually. Library/stock material must be properly licensed; do not fetch protected music from external sources. Only authorized existing audio, original or clearly permitted audio.
 
Per-video root:
- input/voiceover/ (one finalized audio)
- input/footage/ (user clips, screenshots, images; recursive)
- input/researched/ (licensed visual gap-fill assets; add source/rights sidecars)
- input/BRIEF.md
- input/RESEARCH.md (NotebookLM research, optional; recommended for audio-only projects).

Absolute paths are written to local project catalog, while staged asset-map has relative composition paths. User-created visual footage ranks ahead of library if above score floor. Low similarity is a cue for a human-like editorial decision, not permission to fill with unrelated clips. Validate sampled source timestamps against actual continuity. For Tamil, generate grounded English text visual queries for CLIP, preserve Tamil narration and captions. Formats without semantic preview remain searchable by filenames/tags; don't claim embeddings for them.

## Design resources and source catalogue
Use docs/RESOURCE_MANAGER.md and RESOURCE_CATALOGUE.md/CSV. Design-resource matching is role aware; mounted or supplied candidates are prioritized, and selected SFX enter CUDA CLAP. Only reviewed IDs can enter the timeline; resource-cache is not scanned blindly as B-roll.
