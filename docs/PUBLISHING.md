# Maintainer publishing

The prepared archive is a local Git repository with `main` and annotated tag `v0.5.7`. No GitHub credentials are included. Publish only if you own/are authorized to distribute the contents. The chosen visibility is public; third-party notices are retained and no new blanket project code license is asserted.

## Publish from an authenticated local GitHub CLI (PowerShell)

Open this repository (with the hidden `.git` directory intact) after extracting. Confirm that the current authenticated account is the intended owner and that the repo name is free. The following commands create a new public repo; do not run them over an existing project. If the repository already exists, inspect it and use its actual remote instead of recreating or force-pushing.

```powershell
gh auth status
gh api user --jq .login
git status
git log -1 --oneline
git tag --list
# Proceed only if the owner really is soulcassielx and FlowCut does not already exist.
gh repo create soulcassielx/FlowCut --public --source=. --remote=origin --push --description "Narration-first, GPU-first video direction for Antigravity"
git push origin v0.5.7
gh release create v0.5.7 release/FlowCut_Editing_Engine.zip release/FlowCut_Integration_Audit.md release/FlowCut_File_Verification.csv release/SHA256SUMS.txt --verify-tag --title "FlowCut v0.5.7 — Integration-audited release" --notes-file release/RELEASE_NOTES.md
gh repo view soulcassielx/FlowCut --web
gh release view v0.5.7 --repo soulcassielx/FlowCut
```

If authentication is absent, use the official `gh auth login` interactive flow locally; never paste credentials into a chat or commit. Do not rerun creation if it may have succeeded. Verify the repository and release with `gh repo view` and `gh release view` first.

The GitHub CLI command semantics are documented in [gh repo create](https://cli.github.com/manual/gh_repo_create) and [gh release create](https://cli.github.com/manual/gh_release_create). Actual remote creation/publication and release asset upload must be verified after authentication; local Git state alone does not prove that GitHub has received anything.
