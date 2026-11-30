# Branch model and the two platform standards

Driver sites are hosted on Shopify, Vercel or WordPress. Shopify and Vercel each have their own CI/CD
standard; WordPress has none, so its repos take the shared kit and a
`.node-version` only. The kit is waved to enrolled repos as far as each repo's tier allows (README,
*How a repo takes the kit*). A platform's files go only to private repos of that platform, and each
platform topic also brings a root `.node-version` from `templates/github/node-version/<platform>`.

## Which repos get what

Five GitHub topics on each repo and its visibility decide it; a sixth, `maintenance-paused`, switches Dependabot off. `tools/kit-platforms.sh` lists the files
each platform and each tier adds.

| Topic | Means |
|---|---|
| `driver-kit` | The repo takes the kit. `tools/fleet-wave.sh` targets nothing without it, so a stale repo receives nothing further without being archived. |
| `agents-pipeline` | The repo takes Bonsai tickets: adds the implementer. Private repos only; the wave refuses a public repo that carries it. |
| `shopify-theme` | A Shopify site: adds the Shopify files on a private repo. |
| `vercel-site` | A Vercel site: the shared kit plus the root `.node-version`. |
| `wordpress-site` | A WordPress site: the shared kit plus the root `.node-version`. |
| `maintenance-paused` | Driver has no maintenance agreement for the site, so nothing runs there. The repo is archived too, which the wave and the audit skip, unless it is the only home of a live site's code (the Vercel sites). That repo stays on the kit without Dependabot: the wave deletes its `.github/dependabot.yml`, and its Dependabot alerts and security updates are off in its settings. Driver-Digital-Website runs the same stack with alerts on, so its alerts stand in for theirs. To resume: unarchive the repo, remove the topic, wave, and attach the `Dependabot only` code security configuration, which turns alerts and security updates back on. |

A repo carries at most one platform topic; the wave stops on a repo with two.

The platform topics describe the repo, and `driver-kit` opts it in, so a dormant theme can carry
`shopify-theme` and still receive nothing. The audit scans every repo regardless. It lists kit
workflow files on a repo without `driver-kit` in their own `unenrolled` section, which never fails the
audit, so a dormant repo keeps its old files until it is archived. A platform file on a repo of
another platform or of none, and a file above the repo's tier, are drift, and the wave refuses to
write one there.

| Topics | Repos |
|---|---|
| `driver-kit` + `shopify-theme` | Avara, foundrae-blackridge, LaPointe, Kissy-Kissy, LittleMe, Palmers, R-Finds, savannahfriedkin, indie-ridge, Anduril-Gear |
| `driver-kit` + `vercel-site` | Team-Laird, Driver-Digital-Website, studio-sulzer, thegathery-rcyc |
| `driver-kit` + `wordpress-site` | The-Gathery |
| `driver-kit` only | vite-plugin-shopify-clean, plugins, client-workspaces, driver-onboarding, driver-engineering-app, driver-agents |

vite-plugin-shopify-clean is public, so it takes the standards tier only. `agents-pipeline` goes on
the private repos that take Bonsai tickets.
Driver-Shopify-Eurus and Driver-Shopify-Prestige are archived and get nothing.

## The standards

| | Shopify sites | Vercel sites |
|---|---|---|
| Topic | `shopify-theme` | `vercel-site` |
| Long-lived branches | `main` only; Palmers keeps `main` plus `main-<country>` | `main` only |
| Production | Publish a theme in the Shopify admin. No branch backs a live theme. | Promote a staged deployment in Vercel. No push reaches production. |
| Platform stub | `shopify-theme.yml` → reusable `shopify-theme.yml` | None: Vercel's GitHub app builds pushes and PRs |
| What it deploys | PR preview `DRIVER/<head branch>`: pushed on open and every push, draft or ready, deleted on close; none for a PR that changes no theme files. A push to `main`/`main-*` updates `DRIVER/<branch>`. Never a live theme, never published. | A staged production deployment for each push to `main` and a preview for each PR commit, when the commit's author has a seat on the project's Vercel team. Previews of commits by GitHub App bots (`dependabot[bot]`, `claude[bot]`) build too. |
| Secrets | `SHOPIFY_CLI_THEME_TOKEN`, and the store as `SHOPIFY_STORE` (or `SHOPIFY_FLAG_STORE`) | None |
| Variables | `SHOPIFY_ENVIRONMENT_PER_BRANCH=true` where store secrets live in one environment per branch (Palmers) | None |

Vercel builds a commit only when its author has a seat on the project's team, and blocks any other
user's with a failing `Vercel` status. Previews of commits by GitHub App bots build too; a production
build of a bot's commit has not been seen. Since about May 2026 it applies the same
check to deploy hooks and CLI deploys, so neither can build a commit the GitHub app blocked. Anyone
can open a PR, but a team member merges into `main`, with a merge commit, so the commit Vercel
builds is theirs. A team member can redeploy a blocked preview in Vercel. Dependabot's safe updates
wait for that person too (README, *The Dependabot security split*).

On Vercel, `main` stays the project's production branch with "Auto-assign Custom Production
Domains" off (Settings → Environments → Production). A push builds with production environment
variables and data, which is what staging should show, and its own deployment URL is the staging
link. Promoting it (the deployment's Promote action, or `vercel promote <url>`) puts that exact build
live without rebuilding. Undoing an Instant Rollback (Undo Rollback, or `vercel promote` during a
rollback) turns auto-assign back on; turn it off again right after.

Every long-lived branch, on every platform, requires branches to be up to date before merging. Up to
date compares only against required checks, so it does nothing on a branch with none. The org ruleset
*Driver branch rules* enforces it on the default branch and every `main-*`
branch, with `validate / validate` as the required check
([fleet operations](fleet-operations.md#branch-protection)).

An enrolled repo with no platform topic takes no platform files and no `.node-version`, as the
internal tools do. The-Gathery
is a WordPress theme with no deploy automation; `wordpress-site` adds only the root
`.node-version`.

No repo branch is ever connected to a store's live theme. Repos back unpublished preview themes
only, so a branch rename never touches a live storefront.

## Where branch names are hard-coded

This repo names branches only where a standard does. The Shopify stub filters on `main`/`main-*`,
and `templates/github/lint.yml` runs on `push: [main]`. Nothing else does:
the implementer bases its branch and PR on the repo's default branch, or on the `Target branch:` line
the dispatcher writes when the ticket or its map entry names a branch (only Palmers' entries do); the Dependabot reusables follow the PR; and the wave and the
audit follow each repo's default branch, plus every Palmers branch named `main*`. On Palmers the
client identifies the branch (a Palmers Morocco ticket is `main-ma`), and the dispatcher resolves it
to the map entry's branch; a `branch:` line on the ticket is optional.

Elsewhere:

| Where | What names a branch |
|---|---|
| driver-agents `pipeline/project-repo-map.json` | Palmers only: `main` and each `main-<country>`. The dispatcher writes that branch on line 1 of the issue. No other entry names a branch, so a rename needs no map change. An open issue whose first line names `develop` or `staging` (foundrae #193) keeps it until edited. |
| Theme deploy workflows | Avara, Kissy-Kissy, LaPointe, LittleMe, R-Finds: a feature workflow on PRs to `develop` and a develop deploy on push to `develop` → `DRIVER/develop` (Kissy-Kissy: `Kissy-2.0/develop`). The production deploy on Avara, LaPointe and R-Finds is unused: the wave deletes it from Avara's and LaPointe's default branch, and R-Finds, which the wave cannot reach, loses it at its kit install or cutover. foundrae: `Feature-*` and `Staging-Deploy` on `staging`/`dev-staging` → `DRIVER/<branch>`. The repos already on `main` carry `Feature-*` and `Staging-Deploy`. |
| Vercel `deploy.yml` | Team-Laird, Driver-Digital-Website: `refs/heads/main` → production hook, `refs/heads/develop` → preview hook, skipped for the Vercel team's logins (`mcarter-astronautdev`; Driver-Digital-Website also `jadewang425`). studio-sulzer has none. |
| Vercel project settings | Production branch `main`, with production domains auto-assigned, and Team-Laird's custom `staging` environment, which follows `develop`. Set in Vercel, not in git. |
| `dependabot.yml` `target-branch: develop` | Team-Laird ×2, Driver-Digital-Website, studio-sulzer: redundant, since `develop` is the default. sandbox-vite-plugin-shopify-clean ×2 points at a branch that doesn't exist. The waved file sets none. |
| GitHub environments | foundrae: `main-development` holds the development store's secrets; `main` holds none, so its jobs use the repository's. Palmers: one per branch. None of them has a deployment branch policy. |
| Protection | `develop` requires 1 review in Avara, The-Gathery, studio-sulzer, Driver-Digital-Website. `main` requires 0 in Avara and on every Palmers `main*` branch, and 1 in foundrae; every cutover repo's `main` has `allow_deletions` off. Team-Laird `develop` is unprotected. Up to date before merging is enforced (strict plus a required check) only on indie-ridge, savannahfriedkin, LittleMe, Kissy-Kissy, R-Finds and LaPointe; foundrae `staging` and `main`, studio-sulzer and Team-Laird `main` set strict with no required check, and the other site branches, all of Palmers' included, set neither. studio-sulzer's ruleset "Restrict main and develop" names both branches (disabled). |

## Cutover, one repo at a time

The same steps serve every platform: tag and delete the old `main`, then rename the working branch to
`main`, which keeps its open PRs and its protection. Merging it into `main` instead would close every
PR based on it.

**Shopify repos to cut over:** Avara, LaPointe, Kissy-Kissy, LittleMe and R-Finds (from `develop`),
and foundrae-blackridge (from `staging`).

**Vercel repos to cut over:** Driver-Digital-Website, studio-sulzer and Team-Laird (from `develop`).

**WordPress repo to cut over:** The-Gathery (from `develop`). Nothing in GitHub deploys it, so it
takes steps 1, 3, 4, 7 and 8, and a step-6 PR that only adds the shared kit files it lacks and
rewrites its CLAUDE.md branch lines.

**Shopify repos already on `main`:** Palmers, savannahfriedkin, indie-ridge and Anduril-Gear. They take steps 1, 6 and 7 only. Step 6's commit deletes their `Feature-*` and
`Staging-Deploy` files. On Palmers the commit lands on every `main*` branch, with
`SHOPIFY_ENVIRONMENT_PER_BRANCH=true` set first. The store handle the implementer and the smoke test
use is the `SHOPIFY_STORE_NAME` repository variable, one per repo, so a Palmers country branch cannot
have its own.

**Before each cutover:**
- The repo carries the shared kit.
- A Shopify repo's platform stub pins a release whose reusable matches it.
- A Shopify repo with no build script passes `shopify theme check --fail-level error`, which its build
  job runs on every push and on every PR that changes theme files.
- No wave is running. The wave reads `default_branch` live, so one that runs mid-cutover commits to
  whichever branch is the default at that moment.
- No merges into the repo from step 2 to step 6, and those steps run back to back. In between, the old
  deploy workflows push to a theme that has been renamed or fire on the new `main`.
- The stub reads the repo-level `SHOPIFY_STORE` and `SHOPIFY_CLI_THEME_TOKEN` unless
  `SHOPIFY_ENVIRONMENT_PER_BRANCH` is `true`. Check which secrets the old deploy workflows read: a
  repo-level copy no workflow used can be stale (foundrae's was), and a failed store login fails the
  push job with no message.

**Steps:**

1. **Read the repo's state before changing anything.**
   - Open PRs by base branch. Merge or close a PR from the working branch into `main`
     (Driver-Digital-Website #170): the rename closes a PR whose head is the renamed branch.
   - The commits only on `main`: `compare/<default>...main`. They are usually old "Update main with
     stable develop" promotions; read them anyway.
   - Open issues whose first line names the old branch. Delete that line.
   - Protection on both branches and environments.
2. **Prepare the platform.**
   - Shopify: in the admin, confirm the exact name of the preview theme (`DRIVER/develop`,
     `Kissy-2.0/develop` or `DRIVER/staging`), that no `DRIVER/main` exists, that the store is under
     its theme limit, and that none of these is the live theme. Then rename the preview theme to
     `DRIVER/main`, or leave it and let the first push create a new `DRIVER/main`. The reusable creates
     a new theme when no theme carries the name, so a mismatch fails silently. A new theme lacks any
     file Shopify rejects on push; a renamed one keeps its old copy.
   - Vercel: turn off "Auto-assign Custom Production Domains" on the project. On Team-Laird, delete
     the custom `staging` environment.
3. **Tag the old `main` and delete it.**
   - Tag it as `archive/main-<yyyy-mm>` through the API.
   - Retarget any PR whose base is `main` first, because GitHub closes PRs whose base branch is deleted.
   - Delete its protection (`DELETE repos/DriverDigital/<repo>/branches/main/protection`). Every
     cutover repo has `allow_deletions` off there, and the old rule would otherwise linger.
4. **Rename the working branch to `main`:** `POST repos/DriverDigital/<repo>/branches/<develop|staging>/rename`
   with `new_name=main`. GitHub retargets its open PRs, moves its protection rule and makes it the
   default. It does not touch workflow branch filters, Vercel or Dependabot settings, or rulesets
   (see step 9). Remove any `target-branch: develop` the wave has not.
5. **Vercel only: delete the hooks.** In Vercel, delete the project's deploy hooks; on the repo,
   delete their `VERCEL_DEPLOY_HOOK_*` secrets.
6. **Merge one switch-over PR into `main`.** Open it as a draft from a `cutover/<stub>` branch, and
   leave `skip-ci` out. On a Shopify repo the draft runs the new stub (and not the deleted
   workflows); it changes no theme files, so it builds and pushes no preview. Merging it deploys
   from `main`. A file Shopify rejects fails that push job with its error; on a pin older than the
   release that carries #115 the job stays green, so read the log for "pushed with errors". Causes
   so far: a strict-Liquid error in a snippet (LittleMe, Kissy-Kissy), and
   `assets/.vite/manifest.json` where `.shopifyignore` lists only the bare folder (R-Finds); fix
   either in a follow-up PR. Palmers takes one PR per `main*` branch. The commit:
   - deletes the old deploy workflows: every theme workflow in the table above, or the Vercel
     `deploy.yml`
   - adds the platform stub (Shopify)
   - adds `lint.yml` where it's missing, now that the workflows it would fail on are gone
   - adds the `@.github/claude-standards.md` import to `CLAUDE.md` where it's missing; a repo with
     no `CLAUDE.md` gets one holding only that line, and its to-do keeps `/init` for the rest
   - rewrites the repo's README and CLAUDE.md lines that name the old branches, deploy workflows or
     preview themes
7. **Check that it worked, and set protection.**
   - Shopify: the push run updated `DRIVER/<branch>` (`DRIVER/main` outside Palmers), and the next
     PR that changes theme files deploys its preview.
   - Vercel: the push staged a build and the production domain still serves the previous
     deployment. Promote once,
     then confirm auto-assign is still off. That first promotion ships everything the working branch
     gained since old `main` was last promoted, not only the switch-over PR (38 commits on
     Team-Laird); read `compare/<live deployment's commit>...main` first.
   - Vercel with an embedded Sanity Studio: to review the staged Studio, add the `main` branch alias
     (`<project>-git-main-<team>.vercel.app`) in Sanity as a development host, not a registered
     studio. A registered studio syncs its schema into the dataset, and the staged one would
     overwrite the live schema before the promotion.
   - The open PRs target `main`.
   - Set the repo's `driver-ruleset` property, so the org ruleset protects `main` (and any `main-*`
     branch), then delete the classic protection the rename carried over from `develop` or
     `staging` ([fleet operations](fleet-operations.md#branch-protection)).
   - `tools/fleet-pin-audit.sh` shows the repo's row.
   - Close the repo's cutover to-do.
8. **Every clone,** each engineer's included. Check a local `main` for unpushed work first, since
   `-M` replaces it:
   `git fetch --prune origin && git branch -M <develop|staging> main && git branch -u origin/main main && git remote set-head origin -a`
9. **Stale branches, when the CTO says so.** Tag every branch that is not an ancestor of `main` as
   `archive/<branch>` and read the tag back (a squash-merged PR's branch counts), then delete every
   remote branch except `main` and the heads of open PRs. Delete a ruleset that still names the old
   branch.

**foundrae-blackridge has two stores.** `main` deploys to the main store with the repo-level
secrets. `main-development` (once `dev-staging`, tagged `archive/dev-staging-2026-10`) deploys to the
development store through the `main-development` environment, with
`SHOPIFY_ENVIRONMENT_PER_BRANCH=true`; `main` has no environment secrets, so its jobs fall back to the
repo-level ones. Its `.github/scripts/get-store.sh` picks the local dev store by the same branch
name. The `testparty/*` branches stay, and head branches are never deleted on merge here
([repository settings](fleet-operations.md#repository-settings)).

driver-agents also deploys through Vercel, from `main` only. It is a tool, not a site, so it stays
outside this standard until it needs one.

## Order

1. Release the tag that carries the main-only Vercel reusable and wave it (README, *Release + repin
   order*); the wave's `dependabot.yml` drops the Vercel repos' `target-branch: develop`.
2. Canary the `shopify-theme.yml` stub on savannahfriedkin (steps 1, 6 and 7) and read its push job
   log. Then pilot the Shopify cutover on LittleMe: `main` is a strict ancestor of `develop`, it has
   few open PRs and two deploy files, and there is no production workflow. Then the rest, one at a
   time.
3. The Vercel cutovers, one at a time.
4. `tools/fleet-pin-audit.sh --stale` reads converged.
