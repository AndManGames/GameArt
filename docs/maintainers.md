# Repository and release policy

These are **target settings**, not an assertion about the live repository. GitHub does not apply JSON from a checkout automatically. Review the [rulesets](../.github/rulesets) before importing. They name the AndManGames account (GitHub user ID `60507629`) and are **not** suitable for forks as-is.

## Migrating from 0.1

1. Open a PR containing the new workflows. Confirm **Verify GameArt** has succeeded for the current PR head in GitHub Actions. Its name is stable even when the OS/Python matrix changes.
2. In Settings → Rules → Rulesets, import `main.json` and `main-owner.json`. Verify both are active for `main`. Everyone needs an up-to-date PR, resolved conversations and the GitHub Actions check. Only the owner may update `main`, via PR; that exception applies only to the separate update restriction, not the checks. No force pushes, deletions or bot self-approval. A solo maintainer cannot approve their own PR, hence zero required separate reviewers.
3. **Only after verification**, retire the overlapping classic branch protection. Its `build (3.10)`, `build (3.11)`, `build (3.12)` and `check_if_version_updated` contexts no longer exist. Leaving both protections active blocks the migration PR. Recheck effective rules before merging. Do not push directly or temporarily allow force pushes.
4. Import `immutable-tags.json` and `release-creation.json`. Protect both `v*` and historical `0.*` releases against replacement and deletion. Check owner-only creation before tagging anything.
5. Keep issues on. Use merge commits only, auto-delete merged branches, no auto-merge, wiki or projects. Suggested topics: `generative-art`, `mouse-tracking`, `gaming`, `print`, `python`, `pyside6`. Set Actions defaults to read-only, no PR approval and require approval for external contributors. Enable private vulnerability reporting, secret scanning with push protection and Dependabot alerts. Review weekly grouped updates.

Read-only checks: `gh api repos/AndManGames/GameArt/rules/branches/main`, `gh api repos/AndManGames/GameArt/rulesets` and `gh api repos/AndManGames/GameArt/actions/permissions/workflow`. Classic branch protection is separate from rulesets.

## Cut a release

1. Update `pyproject.toml` in a reviewed PR. Run the checks in [CONTRIBUTING](../CONTRIBUTING.md). Install `.[release]` in a clean Python 3.14 environment and run `python tools/desktop.py` on each target platform. Keep the entire `dist/GameArt` directory together. Linux builds target the runner’s glibc and X11.
2. Manually check the demo, recording/stop/restart with consent, a locked-cursor game on Windows, legacy CSV import, headless CLI and a full-size export with wrap. Check bundled licenses and provide required third-party notices, license texts and corresponding source for the distributed versions, including dynamically linked Qt/PySide (LGPLv3). Do not publish unverified builds.
3. The owner tags the checked `main` commit `vX.Y.Z` matching the package. Pushing that tag runs CI and builds a **draft** GitHub release with desktop archives and SHA-256 checksums. Inspect the draft, test unpacked downloads and write release notes. Do not move an existing tag.
4. Publishing a stable draft as the owner runs the tests again, builds the sdist and wheel, and uploads them to PyPI. A prerelease skips PyPI. Check the Release run, the files on [PyPI](https://pypi.org/project/gameart/) and a fresh install. A failed PyPI upload does not undo the GitHub release. Diagnose the failure before retrying; never replace an existing version.

## PyPI Trusted Publishing

Before tagging a version that uses this workflow:

1. In GitHub → Settings → Environments, restrict `pypi` to **tags** matching `v*` only. Keep the owner-only tag creation rule active.
2. In [gameart → Publishing](https://pypi.org/manage/project/gameart/settings/publishing/) on PyPI, add a GitHub publisher with owner `AndManGames`, repository `GameArt`, workflow filename `releases.yml` (no directory) and environment `pypi`. All four values must match. See the [PyPI setup guide](https://docs.pypi.org/trusted-publishers/adding-a-publisher/).
3. Only the isolated `pypi` job can request an OIDC identity. It downloads the distributions from the same run without checking out or building project code. The PyPA action exchanges that identity for a short-lived credential and generates provenance attestations. No password is passed and there is no token fallback.

**Transition:** `v0.2.0` was tagged with the previous workflow. Publishing that draft still uses `PYPI_API_TOKEN`; merging a workflow change does not rewrite a tag. After the last token-based release and a successful Trusted Publishing upload, delete the GitHub secret and revoke its token on PyPI, checking first that it is not shared with other projects.
