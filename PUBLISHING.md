# Publishing & Maintenance Guide: `chunkr`, `chunkr-rs`, `chunkr-wasm`, extensions, adapters, and MCP

This repo ships these artifacts from one codebase:

| Artifact | Registry | Install | Import |
|---|---|---|---|
| Rust crate `chunkr` | [crates.io](https://crates.io/crates/chunkr) | `cargo add chunkr` | `use chunkr::prelude::*;` |
| Python wheels `chunkr-rs` | [PyPI](https://pypi.org/project/chunkr-rs/) | `pip install chunkr-rs` | `import chunkr` |
| Wasm package `chunkr-wasm` | [npm](https://www.npmjs.com/package/chunkr-wasm) | `npm install chunkr-wasm` | `import { RecursiveChunker } from "chunkr-wasm"` |
| Python package `chunkr-pdf` (the `chunkr-rs[pdf]` extension) | [PyPI](https://pypi.org/project/chunkr-pdf/) | `pip install chunkr-pdf` | `import chunkr_pdf` |
| Python package `chunkr-tabular` (Parquet/Arrow for the dispatcher) | [PyPI](https://pypi.org/project/chunkr-tabular/) | `pip install chunkr-tabular` | `import chunkr_tabular` |
| Python package `chunkr-audio` (audio transcription for the dispatcher) | [PyPI](https://pypi.org/project/chunkr-audio/) | `pip install chunkr-audio` | `import chunkr_audio` |
| Python package `langchain-chunkr-rs` (LangChain adapter) | [PyPI](https://pypi.org/project/langchain-chunkr-rs/) | `pip install langchain-chunkr-rs` | `from langchain_chunkr_rs import ChunkrTextSplitter` |
| Python package `llama-index-node-parser-chunkr-rs` (LlamaIndex adapter) | [PyPI](https://pypi.org/project/llama-index-node-parser-chunkr-rs/) | `pip install llama-index-node-parser-chunkr-rs` | `from llama_index.node_parser.chunkr_rs import ChunkrNodeParser` |
| npm package `chunkr-mcp` (local stdio MCP server) | [npm](https://www.npmjs.com/package/chunkr-mcp) | `npx -y chunkr-mcp` | MCP client config |

Three workflows automate everything (see [.github/workflows/](.github/workflows/)):

| Workflow | Trigger | Job |
|---|---|---|
| `ci.yml` | every PR + push to `main`/`develop` (or manual dispatch) | fmt, clippy, rustdoc, Rust tests (linux/win/mac), abi3 Python binding tests (3.10-3.13), Wasm build + smoke test, PDF/tabular/audio extension tests, LangChain/LlamaIndex adapter tests, MCP server tests, version-sync check |
| `release.yml` | **tag `vX.Y.Z` only** (or manual dispatch) | version gate → build wheels/sdist/wasm → wheel smoke test → GitHub Release → PyPI (base, `chunkr-pdf`, `pypi-extras`: tabular/audio + LangChain/LlamaIndex adapters via OIDC) → crates.io → npm (`chunkr-wasm` via OIDC) → npm-mcp (manual dispatch only) |
| `docs.yml` | push to `main` touching `docs/**`/`mkdocs.yml` (or manual dispatch) | build the MkDocs site and deploy it to GitHub Pages |

> **Golden rule: tags are the release, and tags are cut from `main` only.**
> Never tag or release from `develop` or a feature/release branch, and never
> publish to a registry by hand except to recover from an incident (and then say
> so in the release notes). The one planned exception is the first manual
> `chunkr-mcp` npm bootstrap (§1c-bis). Everything that reaches PyPI / crates.io
> / npm must first exist as a git tag on `main` with a green `release.yml` run
> attached.

---

## 1. One-time setup (maintainers only)

Publishing is mixed: npm (`chunkr-wasm`, and `chunkr-mcp` once bootstrapped)
and the PyPI framework adapters (`langchain-chunkr-rs`,
`llama-index-node-parser-chunkr-rs`) use
[Trusted Publishing / OIDC](https://docs.pypi.org/trusted-publishers/) with no
rotatable secret. The base PyPI package, the three PyPI extension packages and
crates.io still use long-lived API tokens stored as GitHub environment secrets;
migrating those to OIDC remains optional (see the end of §1c-bis).

Token hygiene rules (for the token-backed tracks): scope each token to the
single package, store it as an **environment secret** (not repo-wide) so a leak
elsewhere can't publish your packages, and rotate yearly or on any suspected
exposure.

### 1a. PyPI — `PYPI_API_TOKEN`

1. PyPI → Account settings → **API tokens → Add API token**, scope it to the
   `chunkr-rs` project (not your whole account).
2. In GitHub: **Settings → Environments → New environment** named `pypi`
   (no reviewers required; optionally restrict deployment branches to tags `v*`).
3. In that environment: **Add environment secret** → `PYPI_API_TOKEN`.
4. (Recommended) Mint a second token on **TestPyPI** first and practice with
a `v…-rc.1` prerelease tag before touching production PyPI.

### 1b. crates.io — `CARGO_REGISTRY_TOKEN`

1. crates.io → Account Settings → **API Tokens → New Token**, scope: publish
   (select the `chunkr` crate if scoping is offered).
2. In GitHub create environment `crates-io`, add secret `CARGO_REGISTRY_TOKEN`.

### 1c. npm — trusted publishing (OIDC), no token

Tokens are no longer viable for npm releases: classic tokens were revoked in
December 2025, and write-enabled granular tokens now expire after **7 days by
default** (90 max). A stored `NPM_TOKEN` therefore dies between releases, and npm
reports the failure as a misleading `E404 Not Found - PUT` even though the
package exists — exactly what happened to the `v1.6.0` run, where the token was
still valid for the `v1.5.0` publish seven days earlier.

The workflow uses **trusted publishing** instead (`id-token: write`, no secret):

1. npmjs.com → the `chunkr-wasm` package → **Settings → Trusted Publisher →
   GitHub Actions**, and enter:
   - Organization or user: `d1pankarmedhi`
   - Repository: `chunkr`
   - Workflow filename: `release.yml`
   - Environment: `npm`
2. That's it — nothing to store in GitHub. Delete the `NPM_TOKEN` secret
   (`gh secret delete NPM_TOKEN --env npm`) so nothing silently falls back to it.
3. Requires npm ≥ 11.5.1, which is why the job pins Node 24.

To fall back to a token temporarily (e.g. while the trusted publisher is being
set up): create a granular token with **Read and write** for `chunkr-wasm`, set
the longest expiry offered (90 days), `gh secret set NPM_TOKEN --env npm`, and
re-add `NODE_AUTH_TOKEN: ${{ secrets.NPM_TOKEN }}` to the publish step. Set a
reminder — this is the trap described above.

Recovery for a failed npm publish is unchanged:
`gh workflow run release.yml -f dry_run=false -f target=npm`.

### 1c-bis. PyPI — `PYPI_API_TOKEN_PDF`, `PYPI_API_TOKEN_TABULAR`, `PYPI_API_TOKEN_AUDIO`

The `chunkr-pdf`, `chunkr-tabular` and `chunkr-audio` extensions are published
by the same workflow as the base package, each with its own PyPI API token
because PyPI tokens only publish the project(s) they are scoped to. All three
are already on PyPI, so every token can be scoped to its project.

1. PyPI → the project (`chunkr-pdf` / `chunkr-tabular` / `chunkr-audio`) →
   **Manage → API tokens → Add API token**, scope **Project** to that package
   (not the whole account). Requires 2FA on the account.
2. Store each as an environment secret in the GitHub `pypi` environment (shared
   with base `PYPI_API_TOKEN`):

   ```bash
   gh secret set PYPI_API_TOKEN_PDF --env pypi
   gh secret set PYPI_API_TOKEN_TABULAR --env pypi
   gh secret set PYPI_API_TOKEN_AUDIO --env pypi
   gh secret list --env pypi | grep PYPI   # verify
   ```

   Paste the `pypi-…` value (shown once) with no trailing newline.
3. Rotate yearly or on any suspected exposure: mint a new project-scoped token,
   overwrite the environment secret, and delete the old token.

Each extension maps to a base extra / floor in root `pyproject.toml`:

| package | secret | extra(s) it backs | floor |
| :--- | :--- | :--- | :--- |
| `chunkr-pdf` | `PYPI_API_TOKEN_PDF` | `chunkr-rs[pdf]` | `chunkr-pdf>=0.1` |
| `chunkr-tabular` | `PYPI_API_TOKEN_TABULAR` | `chunkr-rs[tabular]`, `chunkr-tabular` | `chunkr-tabular>=0.1` |
| `chunkr-audio` | `PYPI_API_TOKEN_AUDIO` | `chunkr-rs[audio]` | `chunkr-audio>=0.1.1` |

The extensions publish after the base package (their `chunkr-rs>=` floor has to
resolve), skip the upload with a warning when their secret is unset, and use
`skip-existing` so a base release whose extension did not change keeps the
version already on PyPI instead of failing. An extension publishes on its own
with a manual dispatch: `target=pdf`, `target=tabular` or `target=audio`.

The framework adapters (`langchain-chunkr-rs` and
`llama-index-node-parser-chunkr-rs`) publish from the same `pypi-extras` matrix
with PyPI Trusted Publishing (OIDC) instead of API tokens. Their wheels are
smoke-tested against the released base package, then uploaded by
`pypa/gh-action-pypi-publish` with `permissions: id-token: write` and no
`password:`. Both adapters are live on PyPI at 0.1.0, and their Trusted
Publishers are configured and validated:

| PyPI project | GitHub Actions environment |
| :--- | :--- |
| `langchain-chunkr-rs` | `pypi-langchain` |
| `llama-index-node-parser-chunkr-rs` | `pypi-llamaindex` |

PyPI identifies a trusted publisher by `(repository_owner, repository,
workflow_filename, environment)`, not by project name. Two projects cannot share
the same environment name; PyPI rejects the second one with *“A pending trusted
publisher matching this configuration has already been registered for a
different project name.”* Keep the distinct environment names above if
recreating or adding a publisher (owner `d1pankarmedhi`, repository `chunkr`,
workflow `release.yml`). Accounts can hold at most 3 pending publishers at a
time.

`chunkr-mcp` is an npm package versioned independently under
`packages/chunkr-mcp`. Version 0.1.0 is not yet on npm, so the first publish is
manual:

```bash
npm login
cd packages/chunkr-mcp && npm publish --access public
```

Then configure the npm Trusted Publisher for package `chunkr-mcp` (GitHub repo
`d1pankarmedhi/chunkr`, workflow `release.yml`, environment `npm`, allow direct
publish). Future versions publish via manual dispatch:
`gh workflow run release.yml -f dry_run=false -f target=mcp`. That job uses OIDC
only, runs `npm ci` + tests, and skips when the version already exists on npm.
Package metadata includes repository/homepage/bugs and `engines.node >= 20`; the
release job pins Node 24 (npm ≥ 11.5.1).

The pipeline order is fixed: `pypi` (base) → `pypi-pdf` and `pypi-extras`
(extensions and adapters), because each extension pins
`chunkr-rs>=<version>`. Until an extension secret exists, its job still builds
and smoke-tests the extension, then skips the upload with a warning. A base
release is never blocked or half-failed by a missing token. To recover a skipped
or failed extension upload, re-dispatch only that target:
`gh workflow run release.yml -f dry_run=false -f target=pdf` (or `tabular`,
`audio`, `langchain`, `llamaindex`). Do not re-run the whole workflow, because
the base version already on PyPI would be rejected as a duplicate. `target=pdf`
etc. run only `validate` + the extension job (base install taken from PyPI), so
recovery needs no local PyPI token; `twine upload dist-pdf/*` after
`python -m build packages/chunkr-pdf` remains the offline fallback. A plain dry
run (`-f dry_run=true`) builds and smoke-tests everything and skips only the
uploads. `uv.lock` no longer blocks on unpublished extensions; all three are on
PyPI now.

Moving the remaining token-backed packages to OIDC is optional. The base
package, the three extensions, and crates.io still use tokens today. Moving an
extension to PyPI Trusted Publishing means giving each its own GitHub
environment (`pypi-pdf`, `pypi-tabular`, `pypi-audio`, distinct from base
`pypi`), dropping `password:` from the publish step, and adding
`id-token: write`. A pending publisher is no longer needed because the projects
already exist. The base package and crates.io tokens remain until a similar
migration is done.

### 1d. Branch protection (do this today)

**Settings → Branches → Add rule for `main`:**
- ✅ Require a pull request before merging (1 approval)
- ✅ Require status checks to pass: `Version sync check`, `fmt + clippy`,
  `Rust tests`, `Python bindings`, `Wasm build + smoke test`
- ✅ Require branches to be up to date before merging
- ✅ Do not allow bypassing the above settings (applies to admins too)
- ✅ Block force pushes

`develop` is your integration branch; `main` is always releasable.

---

## 2. Versioning policy

`chunkr-rs` / `chunkr` / `chunkr-wasm` share one version and one tag.

`chunkr-pdf`, `chunkr-tabular`, `chunkr-audio`, `langchain-chunkr-rs` and
`llama-index-node-parser-chunkr-rs` version independently (all `0.x`) because
they are thin extensions: each pins `chunkr-rs>=<base minor>` and the matching
base extra pins the extension's floor (`chunkr-pdf>=0.1`, `chunkr-tabular>=0.1`,
`chunkr-audio>=0.1.1`, `langchain-chunkr-rs>=0.1`,
`llama-index-node-parser-chunkr-rs>=0.1`). Bump an extension only when its own
code changes; bump its `chunkr-rs>=` floor when it starts using new core API.
Uploads use `skip-existing`, so an unchanged extension keeps its already
published version and does not fail a base release. You do not need to bump an
extension before every base release. `chunkr-mcp` is also versioned
independently (`0.x`); its 0.1.0 release awaits the first manual npm publish
(see §1c-bis).

- **SemVer** (`MAJOR.MINOR.PATCH`), one version across all three manifests:
  `Cargo.toml` = `pyproject.toml` = `wasm/package.json`.
  The `version-sync` job (CI) and `validate` job (release) enforce this —
  a drifted version fails the build before anything publishes.
- Bump **before** tagging. The tag must equal the manifests exactly
  (`v1.3.0` ↔ `version = "1.3.0"`).
- Prereleases use `-rc.1`, `-beta.1` suffixes (`v1.4.0-rc.1`).
  They publish to GitHub as *prerelease* and are safe to test from TestPyPI;
  crates.io/npm accept them without polluting `latest`.
- `CHANGELOG.md` follows [Keep a Changelog](https://keepachangelog.com/).
  Every release PR moves entries from `[Unreleased]` to `[X.Y.Z] - YYYY-MM-DD`.
  The release workflow **fails if the changelog has no entry** for the tag.

---

## 3. Release checklist (the normal path, ~10 min)

```bash
# 0. Start from a green main
git checkout main && git pull

# 1. Prep PR: bump version in all three manifests + changelog
#    Cargo.toml, pyproject.toml, wasm/package.json  →  1.4.0
#    CHANGELOG.md: move [Unreleased] → [1.4.0] - 2026-09-..
#    Open PR targeting `main` → wait for ci.yml green → merge to `main`.
#    (Never merge a release PR only into `develop`; all releases come from `main`.)

# 2. Tag from `main` (ANNOTATED — carries the release title + notes) and push
git checkout main && git pull
git tag -a v1.4.0 -m "Release v1.4.0: <short title>" -m "### Highlights
- ...
- ..."
git push origin v1.4.0

# 3. Watch Actions → release.yml:
#    validate → wheels (linux/win/mac) + sdist + wasm →
#    smoke test → GitHub Release → PyPI (base, chunkr-pdf, pypi-extras:
#    chunkr-tabular/audio + LangChain/LlamaIndex adapters) → crates.io →
#    npm (chunkr-wasm) → npm-mcp (manual dispatch only, target=mcp)
#
# 4. Verify (links are in the workflow summary):
#    - GitHub Release shows wheels + sdist + wasm tarball + SHA256SUMS.txt
#    - pip install chunkr-rs==1.4.0 && python -c "import chunkr"
#    - cargo add chunkr@1.4.0 builds
#    - npm view chunkr-wasm version
#    - pip install "chunkr-rs[pdf]"==1.4.0 && python -c "import chunkr_pdf"
#    - pip install "chunkr-rs[tabular]"==1.4.0 && python -c "import chunkr_tabular"
#    - pip install "chunkr-rs[audio]"==1.4.0 && python -c "import chunkr_audio"
```

**Tag conventions:**
- Always annotated (`-a` with two `-m`: first line = title, rest = notes).
  The workflow extracts the title + notes from the tag object. Lightweight tags
  are **rejected** by the `validate` job on purpose — they carry no message and
  can't be audited later.
- Never tag `develop` or a feature branch. Always merge to `main` first and
  create the tag on `main` (then fast-forward/merge `main` back into `develop`).
- Never move or delete a published tag. A wrong release is fixed by a *new*
  patch version, not by rewriting history (registries are append-only).

**Manual dispatch** (`Actions → Release → Run workflow`) is for dry-runs
(`dry_run: true` builds everything, publishes nothing) and incident re-publishes
(`dry_run: false`, `target: all|pypi|pdf|tabular|audio|langchain|llamaindex|mcp|crates|npm|github`).
`pypi` publishes only the base package; `pypi-extras` (the
tabular/audio/langchain/llamaindex matrix) is reachable per package through its
own target name. It never replaces tagging.

---

## 4. What the release pipeline guarantees

| Property | How |
|---|---|
| No partial releases | Publish jobs (`pypi`, `crates`, `npm`) `need: [github]`; `pypi-pdf`/`pypi-extras` need base `pypi`, so registries only get artifacts already attached to a GitHub Release |
| Reproducible-ish builds | `--locked` everywhere; `Cargo.lock` committed; `uv.lock` committed |
| Supply-chain integrity | `SHA256SUMS.txt` on every GitHub Release + Sigstore build attestation (`attest-build-provenance`) + npm `--provenance` |
| Broken wheels can't ship | `smoke-wheels` installs the real built wheel and runs the Python suite **before** any publish |
| Loud failures | No `continue-on-error` on any publish step. A failed publish fails the workflow so the release is never "half-green" |
| Concurrency safety | `concurrency: release-${{ ref }}` with `cancel-in-progress: false` — two pushes of the same tag queue instead of racing; a release is never cancelled mid-publish |
| Credentials | OIDC Trusted Publishing for npm and the PyPI adapters (per-project environments `npm`, `pypi-langchain`, `pypi-llamaindex`); project-scoped API tokens as environment secrets for base PyPI, the three extensions and crates.io; per-job least-privilege `permissions` |

**Architecture matrix (deliberate, not maximal):** Linux `x86_64 + aarch64`,
Windows `x64`, macOS `x86_64 + aarch64`, plus sdist. The old matrix also built
`armv7 / s390x / ppc64le` (Linux) and 32-bit Windows — dropped because they had
zero test coverage, ~10x CI minutes, and no reported users. Re-add an arch only
with (a) a user request and (b) a smoke-test job for it. sdist covers the rest:
anyone on an exotic platform gets a source build via `pip install`.

---

## 5. Hotfixes, yanks & incident recovery

- **Hotfix:** branch from the tag (`git checkout -b hotfix/1.4.1 v1.4.0`),
  fix, bump to `1.4.1` in all three manifests + changelog, PR → merge → tag
  `v1.4.1`. Never commit directly on a tag.
- **Bad PyPI release:** `yank` it on PyPI (keeps the files but blocks new
  installs), then ship a patch version. Never delete files — deletion breaks
  lockfiles downstream.
- **Bad crate:** `cargo yank --vers 1.4.0` (same semantics), then patch release.
- **Bad npm:** `npm deprecate chunkr-wasm@1.4.0 "use >=1.4.1"` (npm has no real
  yank; deprecate + patch).
- **Manual publish** (only when CI is broken and users are blocked):
  ```bash
  uv build && uv publish            # PyPI (needs UV_PUBLISH_TOKEN)
  cargo publish --locked            # crates.io
  npm publish ./wasm --access public # npm
  ```
  Then open an issue titled `chore: manual publish of vX.Y.Z — backfill CI`
  and attach logs. Manual publishes must remain exceptional and auditable.

---

## 6. Maintaining the package (beyond releases)

The release pipeline is ~20% of open-source maintenance. The rest:

1. **Health files** — you have `LICENSE` (MIT) + `CONTRIBUTION.md`. Still missing
   and worth adding: `SECURITY.md` (how to report vulns, supported versions),
   issue templates (`.github/ISSUE_TEMPLATE/bug_report.yml`,
   `feature_request.yml`), a PR template (`.github/pull_request_template.md`
   with a changelog checkbox), and `CODEOWNERS`. These cut maintainer triage
   time more than any automation.
2. **Dependency hygiene** — `dependabot.yml` (added) opens weekly grouped PRs
   for Actions, Cargo, and pip. Merge green ones promptly; run `cargo audit`
   / `cargo deny` before each minor release to catch advisories + license drift
   (`copyleft` deps are incompatible with MIT consumers).
3. **MSRV & Python floor** — declare and test them. `requires-python = ">=3.8"`
   is only a claim until CI covers 3.8; the `test-python` matrix runs
   3.10-3.13 today and is the enforcement. Same for Rust: pick an MSRV (e.g. 1.75), pin it in
   `rust-version` in `Cargo.toml`, and add one `*-msrv` job when the user base
   grows. Bumping either floor is a **minor** (or major) version decision —
   announce it in the changelog.
4. **Docs as a release gate** — `cargo doc` with `-D warnings` already runs in
   CI, so broken intra-doc links fail PRs. Keep the README's install matrix
   (`pip`/`cargo`/`npm`) and the `chunkr.pyi` stubs in sync with every API PR;
   stale `.pyi` is the #1 papercut for Python consumers of Rust extensions.
5. **Changelog discipline** — enforce "every user-facing PR updates
   `[Unreleased]`" in review. A release where the changelog is written
   after-the-fact from `git log` reads like an apology; one curated alongside
   the code reads like a product.
6. **Issue stewardship** — label (`bug`, `enhancement`, `good first issue`,
   `wontfix`), respond within a week even if only "reproduced, queued", and
   close the loop (comment the version that fixed it). Stale-but-acknowledged
   beats silent. `good first issue` + a clear `CONTRIBUTION.md` test command is
   your contributor funnel.
7. **Release cadence** — time-box, don't scope-box: small minors every few
   weeks beat rare "big bang" majors. Keep `main` releasable (that's what
   branch protection + CI buy you) so a security fix can ship as `1.4.1` the
   same day.
8. **Trust signals** — badges already in README (PyPI/crates/license) are good;
   add CI status + docs.rs. Respond to the Big Three questions every evaluator
   asks in 30 seconds: *is it alive?* (recent release + CI green),
   *is it safe?* (license, audit, provenance), *does it work for me?*
   (per-OS wheels listed on the GitHub Release).

---

## 7. Quick reference

| Task | Command |
|---|---|
| Local Rust check (mirror of CI) | `cargo fmt --check && cargo clippy --all-targets --features python -- -D warnings && cargo test` |
| Local Python bindings | `uv run maturin develop --features python && pytest tests/test_python_bindings.py -q` |
| Local Wasm | `./scripts/build_wasm.sh && node tests/test_wasm_smoke.js` |
| Dry-run a release build | `Actions → Release → Run workflow → dry_run: true` |
| Ship a release | bump 3 manifests + changelog → merge to `main` → `git tag -a vX.Y.Z … && git push origin vX.Y.Z` |
| Recover PyPI/crates/npm incident | §5 above |

*Last reviewed: 2026-12-23. If this doc and the workflows disagree, the
workflows win — then open a PR fixing the doc.*
