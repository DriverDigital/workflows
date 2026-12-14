# DriverDigital/workflows

The GitHub side of Driver's agentic pipeline. Two products live here:

- **Reusable workflows** in `.github/workflows/` (`workflow_call` only): the implementer that turns a
  ticket into a pull request, the three Dependabot rails, and the Shopify theme rail.
- **The onboarding kit** in [`templates/github/`](templates/github/README.md): the caller stubs and
  whole-file workflows a client repo installs, plus the house standards every repo's `CLAUDE.md`
  imports.

Each fleet repo carries thin caller stubs that pin a reusable here by **immutable commit SHA**.
`tools/fleet-wave.sh` repins them after each release and keeps every kit file current;
`tools/fleet-pin-audit.sh` reports drift. The repo is **public** so a cross-repo `uses:` resolves from
any client repo (the org allows only selected actions).

State of play, open decisions and next steps: [`docs/HANDOFF.md`](docs/HANDOFF.md). The agent-facing
subset of these conventions: [`CLAUDE.md`](CLAUDE.md).

## Where it sits in the pipeline

| Repo | Role |
|---|---|
| **workflows** (this repo, public) | The GitHub rails the fleet runs (the implementer, Dependabot, platform deploys) and the kit each repo takes by its tier. |
| [**driver-agents**](https://github.com/DriverDigital/driver-agents) (private) | The pipeline dispatcher, the Shopify admin-tool wrapper and the canonical Shopify instructions (the implementer clones its `main`), the read-only Figma and Bonsai MCP servers, Macroscope's policy (`.macroscope/`: the ignore file and Check Run agents every repo inherits) and the nightly audit publisher (disabled for now). |
| [**driver-engineering-app**](https://github.com/DriverDigital/driver-engineering-app) (private) | The "Driver Engineering" Shopify app: the implementer's store tooling mints Admin API tokens from its client id and secret, and its app home shows clients what the agents did. It is installed on no store until its Admin API gate ships (#169). |

How a ticket becomes a merged change:

1. A Bonsai task assigned to **Agents** and set to *Ready for Dev / Design* enters the pipeline.
2. The **dispatcher** (driver-agents `pipeline-dispatch.yml`, hourly) triages it, picks the repo (and,
   on Palmers, the branch) from driver-agents' project-repo map, opens a GitHub issue as `driver-digital-agents` with
   `@claude` in the body, and moves the task to *In Progress*. Anything it cannot route goes to a
   person with a `⚠️ Needs a human:` comment.
3. The repo's **`claude.yml`** (the implementer, on private repos with the `agents-pipeline` topic) branches `issue-<n>` from the issue's
   `Target branch:` line, else the repo's default branch, implements, pre-reviews its own diff with `/code-review`, and opens a PR whose
   body carries `Closes #n`, `Bonsai task: <url>`, a `Figma:` line when the issue links a design, a
   `How to QA` section when the issue states acceptance criteria, and a `Pre-review:` line.
4. **Macroscope** reviews every PR in the org except Dependabot's, whose review is
   `dependabot-report`'s verdict. Otherwise Claude reviews a PR only when a person `@claude`s it.
5. The dispatcher runs the **revise loop**: while Macroscope has unresolved findings it posts a
   tag-mode `@claude` on the PR, up to three turns, and hands anything still flagged to a person.
6. The dispatcher moves the task to **Internal Review**, assigns it to the reviewer the ticket names
   and, when driver-agents `pipeline/reviewers.json` lists them, requests their review on GitHub. An
   issue a person opens with `@claude` and no Bonsai task skips the dispatcher: the implementer
   requests its author when `reviewers.json` lists them, else the repo's `PR_REVIEWER_HANDLE`
   (default `mcarter-astronautdev`). The model itself requests no one, since a request at PR open
   lands while the revise loop is still changing the PR.
7. A reviewer who sets **Revisions Requested** and assigns the task to Agents gets their comments
   forwarded to the PR as `@claude`; the task returns to Internal Review after the push. People own
   merging and every status after Internal Review.

### Macroscope on a PR

- Its bot is `macroscopeapp[bot]`. It posts two non-blocking check runs (Approvability and
  Correctness), an approvability verdict comment, and one review carrying its inline findings.
- The verdict comment is edited in place as the PR changes, so read its current body. It reads
  `Approved at <sha>` once nothing is left.
- It resolves its own threads when a push addresses them.
- Approval follows risk, not file type: a low-risk code change can get a formal `APPROVED`, while a
  behaviour-changing PR or a fleet-changing kit release gets "not approved" with zero findings. Read
  the verdict, not the diff, and gate any status mapping on the actor.
- It runs at most three automatic correctness reviews per PR. Later pushes get a skipped check reading
  "Maximum runs reached" with no findings, which looks like a clean pass. Post
  `@macroscope-app review this PR` to run one more on the current head.
- A spending-limit stall ("Monthly spending limit reached") looks identical to a refusal on the code.
  Tell the two apart before treating "not approved" as a verdict.
- Answer an accepted residual once in its thread, with the decision, and leave it.

## What's here

| Reusable (`.github/workflows/`) | Privilege | Caller trigger | Job |
|---|---|---|---|
| `claude.yml` | OAuth token, PAT, read-only org token, optional store, alert and Figma secrets; write token | `issues` opened, `issue_comment` created, `pull_request_review` submitted, `pull_request_review_comment` created | The implementer, on private repos only (it fails the run on a public one). An `@claude`'d issue becomes a dev-linked branch and a PR; `@claude` on a PR runs tag mode on its branch. |
| `dependabot-validate.yml` | **none** (credential-less) | `pull_request` | Install, build, typecheck, test (plus optional theme check and dev smoke) and npm registry facts → an inert artifact. Non-Dependabot PRs pass green. |
| `dependabot-report.yml` | PAT + OAuth token; write token (approval, check) | `workflow_run` on `Dependabot validate` | Reads the artifact, posts a verdict comment and a `Dependabot verdict` check. A safe verdict on a patch or minor npm update approves the PR and enables auto-merge, except on a Vercel site; anything else requests a human reviewer and assigns them. |
| `dependabot-keep-current.yml` | PAT (its token is read-only) | `pull_request` closed; `workflow_dispatch`, which the wave sends after its pushes | After a merge or a wave push, asks Dependabot to rebase its PRs on that base that conflict, or that fell behind on a branch requiring up-to-date merges. Inert otherwise. |
| `shopify-theme.yml` | theme token; GitHub token with `pull-requests: write` (the PR description link) and `read` (the preview gate) | `pull_request` to and `push` on `main` / `main-*` | Shopify sites: an unpublished preview theme `DRIVER/<branch>` per PR (none for a PR that changes no theme files) and per release branch. The build runs in a job with no secrets. On PRs, the `rules` job runs the static a11y/SEO rules in a repo that opts in (*Theme rules* below). |

The kit — every stub, whole-file workflow and standards file, where each goes and how to install it —
is documented in [`templates/github/README.md`](templates/github/README.md).

Two files in `.github/workflows/` are **this repo's own CI** and never ship:

- `lint.yml` (job `actionlint`, the required check on `main`): actionlint and shellcheck over the
  reusables and the kit, the placeholder-pin guard, the `claude_args` tokenization and `prompt:` brace
  checks, the Shopify blockquote against driver-agents `main` (on PRs), and a schema check of
  the `dependabot/` variants. It is a different file from the kit's `templates/github/lint.yml`, which
  lints only the installing repo's own workflows; both use the job id `actionlint`.
- `dependabot-auto-merge.yml`: auto-merges this repo's `github-owned` Dependabot bumps.
  `claude-code-action` majors land by hand.

`main` here requires `actionlint`, up-to-date branches and one approval, with `enforce_admins: false`: release commits are
pushed directly. Branch protection details: [`docs/fleet-operations.md`](docs/fleet-operations.md#branch-protection).

## How a repo takes the kit

- **Topics and visibility decide everything.** `driver-kit` enrolls a repo; the wave touches nothing
  without it. Its tier is the most of the kit it may carry:

  | Tier | Repos | Kit files |
  |---|---|---|
  | standards | every `driver-kit` repo | `claude-standards.md`, `lint.yml`, `dependabot.yml`, `.node-version`, `close-linked-issues.yml`, `dependabot-validate.yml`, the `.claude/settings.json` attribution keys |
  | private | private repos | the standards, plus `dependabot-report.yml`, `dependabot-keep-current.yml` and the platform stubs |
  | pipeline | private repos with `agents-pipeline` | everything, adding `claude.yml`, `shopify-tool-smoke.yml`, `pr-bonsai-link.yml` and the PR template |

  A platform topic (`shopify-theme`, `vercel-site`, `wordpress-site`) decides which platform files a
  repo may carry and its `.node-version`; a repo with none (the internal tools) takes no Node
  version. A repo with two platform topics, a public repo with `agents-pipeline`, or a file above a
  repo's tier blocks the wave, and the audit reports each as drift. The lists live in `tools/kit-platforms.sh`; the standards and the
  per-repo cutover in [`docs/branch-model.md`](docs/branch-model.md).
- **Stubs pin by SHA.** Every `uses: DriverDigital/workflows/...@<sha> # vX.Y.Z` names the release in
  its trailer. The pin and the trailer are one value and always move together.
- **The wave keeps it current.** `tools/fleet-wave.sh` replaces each kit file a target branch
  carries and adds every file the tier and platform allow that it lacks: `.github/dependabot.yml`
  from the variant `tools/kit-platforms.sh` picks (and the Dependabot stubs with it), except on a
  `maintenance-paused` repo, where it deletes the file so Dependabot stays off, the root
  `.node-version` from `templates/github/node-version/<platform>`, the `.claude/settings.json`
  attribution keys. It deletes the retired check-run agent copies from Shopify repos: Macroscope's
  check-run agents and ignore file reach every repo from driver-agents, its policy repo, and a copy
  in the repo would override them. It never adds a platform stub or `shopify-tool-smoke.yml`, which need the repo's secrets
  first; those arrive with the repo's canary or cutover commit. It never deletes a file above a
  repo's tier either: that is a PR on the repo.
- **Dependabot is the backstop.** Each `dependabot.yml` variant carries a `github-actions` block, so
  Dependabot also bumps the stub pins on a repo the wave skipped. It scans the default branch only.
  A pin bump moves only the SHA, so a release that changes a stub's permissions or secrets (v1.22.0's
  report stub did) must go by the wave: close Dependabot's bump of that stub rather than merge it.
- **The audit proves convergence.** `tools/fleet-pin-audit.sh` compares every deployed pin and kit
  file against the latest tag and `templates/`, and exits non-zero on any drift.

Install steps, the required checks and the multi-branch (Palmers) setup:
[`templates/github/README.md`](templates/github/README.md). Wave mechanics and what the
audit cannot see: [`docs/fleet-operations.md`](docs/fleet-operations.md).

## Release + repin order

Do the steps in order. A wave is safe only once all three are done.

1. **Merge to `main`, cut the tag and push it.** The wave reads the tag locally and the audit reads it
   from GitHub, so an unpushed tag waves clean and then audits as stale everywhere.
2. **Repin every stub in `templates/github/`** to the tag's SHA and its `# vX.Y.Z` trailer in one sed,
   then commit. A reusable added in this release gets its stub here: its tag is cut in step 1, so it
   cannot be pinned earlier. `lint.yml` fails on a placeholder pin and `fleet-wave.sh` refuses an
   unrepinned kit, so this step cannot be skipped silently.
3. **Wave, then audit.** `tools/fleet-wave.sh --dry-run`, then for real: one direct `[skip ci]` commit
   per branch. Then `tools/fleet-pin-audit.sh --stale` must report converged.

The wave writes every kit file whole from `templates/`, stubs included, so a deployed stub ends up
byte-identical to the kit whatever SHA it held before. It never patches a file in place; the one merge is `.claude/settings.json`, where it writes only the
kit's `attribution` keys.

**A kit-only change needs no tag and no wave.** If no reusable changed and no pin moved, nothing
deployed has to move, and the change rides with the next release. Cutting a tag is what creates the
obligation to wave, because the audit compares every stub against the latest tag. The audit also
compares each deployed kit file against `templates/`, so between a kit-only merge and the next wave
it reports content drift on the changed files; that is expected and clears with the wave. A
check-run agent change merged in driver-agents reaches every repo through Macroscope's policy
inheritance, with no wave.

## Action refs

Nothing bumps a pin inside `templates/` (Dependabot scans only `.github/workflows/`), while a fleet
repo's Dependabot bumps its deployed copy. So the reusables and the kit's whole-file workflows
reference third-party actions by **major tag** (`actions/checkout@v7`,
`anthropics/claude-code-action@v1`): each run resolves the latest minor and patch, and the only action
bump that ever gets a PR is a new major. When one ships, bump the kit's major to match.

Two refs stay manual: the `DriverDigital/workflows` stub pins (the wave) and the actionlint
`VERSION` + `SHA256` pair in `lint.yml`, which move together. driver-agents is read at `main`.

## Identities and secrets

- **`claude[bot]`** (the Claude GitHub App, installed org-wide) implements: it authors branches,
  commits and PRs.
- **`driver-digital-agents`** (`AGENTS_GH_PAT`) dispatches: it authors the dispatcher's issues and
  revise-loop `@claude` comments, `dependabot-report`'s reviewer request, and
  `dependabot-keep-current`'s rebase requests. The implementer uses it in its store-provisioning
  step, to clone driver-agents and read the issue for the audit's ticket context, and to request a
  reviewer on an issue with no Bonsai task; `shopify-tool-smoke.yml` uses it for the same clone.
  The implementer's actor gate keys on this split, so keep the two apart.
- **The default `GITHUB_TOKEN`** is used where a post must not trigger another run and where the PAT
  is not needed: `claude.yml`'s trusted-authors check, its no-PR check, its `figma` label step and its failed-run notice, the
  kit's `close-linked-issues.yml`, the `shopify-theme.yml` reusable's preview gate and PR description link,
  `dependabot-report`'s verdict comment, check and approval, and this repo's `dependabot-auto-merge.yml`.

Org-level Actions secrets, visible to every private repo and to no public one, so a new private repo
needs no secret setup: `CLAUDE_CODE_OAUTH_TOKEN` (subscription billing), `AGENTS_GH_PAT`,
`FIGMA_MCP_SECRET`, `SHOPIFY_ALERT_WEBHOOK`, `DEPENDABOT_MERGE_TOKEN` and `AGENTS_GH_READ_ONLY_PAT`.
`DEPENDABOT_MERGE_TOKEN` is a second `driver-digital-agents` fine-grained PAT with Contents and Pull
requests write, so it can merge; only the `dependabot-report` stub passes it, to enable auto-merge on
a safe verdict, and `AGENTS_GH_PAT` stays unable to push code. `AGENTS_GH_READ_ONLY_PAT` reads
Contents, Issues and Pull requests on every private org repo and writes nothing. The implementer's
Claude step holds it, to read linked pages in other DriverDigital repos, except on a run an outside
collaborator wrote or asked for; that step never holds `AGENTS_GH_PAT`, which writes issues as the
dispatcher the actor gate trusts. `BONSAI_API_KEY` (the dispatcher's) goes to selected
repos only. Store repos add their own store
secrets and the `SHOPIFY_STORE_NAME` variable (kit README, install step 2). This repo's own
`lint.yml` reads driver-agents with `DRIVER_AGENTS_READ_TOKEN`, a repository secret: a fine-grained
token with Contents read on driver-agents only. **Never set
`anthropic_api_key`**: it overrides the OAuth token and bills at API rates.

## The Dependabot security split

`dependabot-validate` runs untrusted Dependabot code (install and a PR-modifiable build) and holds **no
secrets**, by three independent layers: Dependabot forces a read-only token and no Actions secrets, the
stub passes no `secrets:`, and the reusable declares none.

`dependabot-report` holds the secrets and **never checks out or runs PR code**. It first asserts
provenance (event `pull_request`, actor `dependabot[bot]`, a PR number, a same-repo head, and a
validate run that was not cancelled or skipped), then its agent reads only the inert
artifact (`build.log`, `result.json`, `registry.json`) and Dependabot's PR body and commit message
with `Read`, `Glob`, `Grep` and `Write` and no `gh`. Artifact content is never interpolated into a
`run:` line. **Never use `pull_request_target`.**

The agent's verdict alone never merges. A trusted step approves the PR (as github-actions[bot],
pinned to the validated commit) and enables auto-merge (with `DEPENDABOT_MERGE_TOKEN`, so the merge
commit's push workflows run) only when validate succeeded, the verdict is exactly `safe`, every bump is a
patch or minor npm update, and the repo is not a `vercel-site`. It reads the bumps from Dependabot's
own commit message and branch name through the API, never from the artifact, which install scripts
could rewrite, and never from the PR body, which Dependabot truncates on a large group. A 0.x minor,
any 0.0.x change and a prerelease count as majors, and a message whose bump lines do not match its
dependency list is not eligible. A Vercel site waits because Vercel blocks the build of a merge by
`driver-digital-agents`, which has no seat on the team (#157). Majors and every other case wait for
the reviewer, who is also assigned; Dependabot itself assigns no one. A `maintenance-paused` repo has
no Dependabot at all ([branch model](docs/branch-model.md)). The `Dependabot verdict` check
is not required in branch protection: human PRs never get one.

The validate stub's `name:` stays byte-identical (`Dependabot validate`) in every repo, because
`dependabot-report`'s `workflow_run` trigger matches it by name and a drift silently stops the report:
no verdict, no approval, no auto-merge and no reviewer request. The reviewer is `mcarter-astronautdev` unless the repo sets the `PR_REVIEWER_HANDLE`
variable, which also names the implementer's reviewer on an issue with no Bonsai task.

### Per-repo validation override (`.github/agent-validate.json`)

```json
{
  "install": "npm ci",
  "build": "npm run build",
  "typecheck": "npm run typecheck",
  "test": "npm test",
  "themeCheck": "npx @shopify/cli theme check --fail-level error",
  "dev": "npm run dev",
  "devTimeoutSeconds": 90,
  "devReadyRegex": "compiled|ready|built in|Local:"
}
```

All keys are optional. Node comes from `.node-version`, else `.nvmrc`, else `package.json`
(`volta.node`, then `engines.node`), else the runner's default. The package manager comes from the lockfile (`pnpm`,
`yarn`, else npm, the house default). `build`, `typecheck` and `test` run only if those `package.json`
scripts exist unless the override sets them; `themeCheck` and `dev` run only if configured.

### Theme rules (`.github/theme-rules.json`)

The `shopify-theme.yml` reusable's `rules` job runs `tools/theme-rules/assert-a11y-seo.py` on every
PR that changes theme files or this config, in a repo that has the file; without it the job skips
with a notice. The file is the checker's own config: which files are the repo's (`ours_prefixes`,
`ours_dirs`), each rule's mode, accepted `known` findings and the rest, documented at the top of the
script. The job checks out this repo at `job.workflow_sha`, the commit the caller's stub pins, so a
rule change reaches a repo only with a release and repin. It is report-only: the job passes
whatever it finds (a `block` rule's findings add a run warning, a `warn` rule's only reach the log),
while a checker that cannot run (a bad config, exit 2) fails it. `lint.yml` runs the
mutation suite, `tools/theme-rules/test-a11y-seo.py`.

## Required checks

The `dependabot-validate` job **always runs and branches internally**; never `if:`-skip it. A caller
job skipped by `if:` never starts the reusable, so the nested `validate / validate` context is never
created, and a required context with no check run for the head commit blocks the merge forever.
GitHub does accept a check run that concludes `skipped`; what matters is whether a check run exists for
the head SHA.

The org ruleset requires `validate / validate`, up-to-date branches and one approving review on every
kit branch: [fleet operations](docs/fleet-operations.md#branch-protection).
