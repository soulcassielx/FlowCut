# Maintainer publishing

FlowCut is published at [soulcassielx/FlowCut](https://github.com/soulcassielx/FlowCut). The immutable [v0.5.7 release](https://github.com/soulcassielx/FlowCut/releases/tag/v0.5.7) points to the audited distribution commit and includes the exact engine ZIP, file-verification ledger, integration audit and SHA-256 checksums.

The release was created by a narrow, version-specific GitHub Actions workflow that verifies the asset checksums before publication. It never embeds credentials in the repository and leaves an existing release unchanged. The workflow targets the audited commit, so later documentation edits do not change the released engine.

Third-party notices are retained. No new blanket project-code license is asserted; review the relevant licensing and rights before redistributing.

## Future versions

Clone the existing repository (do not create another repository or force-push over its history):

```powershell
gh auth status
gh api user --jq .login
git clone https://github.com/soulcassielx/FlowCut.git
cd FlowCut
git status
git log -1 --oneline
git tag --list
```

For a new version, update the engine, run its offline verification and the actual target-machine qualification, build a new distribution archive and regenerate the SHA-256 ledger and release notes. Review the files, secret scanning, third-party notices and version identifiers before committing. Publish a new unique version tag and release rather than replacing a verified release in place.

Use the documented [GitHub CLI release command](https://cli.github.com/manual/gh_release_create) or a new version-specific checksum-verifying workflow. Verify publication using:

```powershell
gh repo view soulcassielx/FlowCut --web
gh release view v0.5.7 --repo soulcassielx/FlowCut
```

Do not paste credentials into chats or commit them to Git. Never treat the existence of a Git tag alone as proof that release assets have been uploaded.
