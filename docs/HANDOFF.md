# Handoff

State of play: what is in flight, blocked, open and next. Conventions and how-tos live in
[`README.md`](../README.md); the agent-facing subset is [`CLAUDE.md`](../CLAUDE.md). To-dos are the
open `todo` issues (`gh issue list --label todo`); this file points at them rather than copying them.

## In flight

- **v1.23.0 is released and waved**, and the pin audit reads converged.
- **This branch's draft PR needs a release and a wave**: the validate job runs `typecheck` (#166),
  `dependabot-report` loses its paused case (#168), and the implementer opens an issue's links (#170)
  and renders the ticket's Figma frame and reads its pinned comments (#151).
- **thegathery-rcyc now stages production builds** like the other Vercel sites: auto-assign is off
  and the `main` branch alias is on its Turnstile widget. Its own docs still say a push to `main`
  deploys to production (thegathery-rcyc#7).
- **Docs elsewhere** still describe `vercel-deploy` and auto-merge on Vercel sites:
  Driver-Digital-Website#203. Team-Laird#89 and studio-sulzer#99 are on paused repos, so no one
  works them until the client returns.

## Blocked or gated

- **v1.24.0 waits on driver-agents#116** (Figma comment author list, ids filled in): the implementer
  now reads Figma comments, so the server must return team members' comments only before the
  release. Cut the tag once #116 is merged and Vercel has deployed it; run driver-agents'
  `figma-mcp-smoke.yml` from `main` to confirm.
- **Store access for the implementer** waits on driver-engineering-app's Admin API gate (its PR #7)
  and #169. No repo holds the app's credentials, so every implementer run logs the store-tooling
  skip line; that is expected.

## Open decisions

- **npm or pnpm (#132).** Weighed on its own, not tied to the next wave.
- **#79 (ticket-assets screenshots) is tabled** until #95's Figma paragraph has run on real tickets
  (driver-agents #47 is the live test). `AGENTS_GH_PAT` can read `ticket-assets` if it is needed.
- **Macroscope's policy on public repos.** Its docs do not say whether a private policy repo serves a
  public one. Set the policy on vite-plugin-shopify-clean and open a PR touching only an ignored path
  to find out, if the public repos should share it.

## Watch-items

- **The first auto-merges on the other repos.** A PR whose head is a merge from "Update branch" waits
  for a person by design. A merge that starts no push run on its merge commit means
  `DEPENDABOT_MERGE_TOKEN` lost its org approval or its access.
- **Dependabot sometimes ignores `@dependabot rebase`** (Driver-Digital-Website #196-#198 on 11-03,
  #198 on 11-16), cause unknown. It answered the v1.23.0 wave's request on LittleMe#57; if one
  goes unanswered again, file it.
- **`maintenance-paused` switches Dependabot off** (`docs/branch-model.md`). Eleven paused repos
  are archived. Team-Laird and studio-sulzer stay on the kit with no `dependabot.yml` and their alerts
  and security updates off.
- **The Node-pin to-dos** (from #86) have merged on every repo still on the kit, foundrae's
  `main-development` included.
- **Stores at Shopify's 100-theme limit.** LittleMe hit it (LittleMe#61's push failed). While the
  CLI 5 bug was live, every closed PR's cleanup failed too, so stale `DRIVER/<branch>` themes may
  have piled up on other stores. Delete them in the admin; a push that fails on the limit clears on
  a re-run.
- **First wave of `lint.yml`** on driver-onboarding, vite-plugin-shopify-clean, plugins and
  client-workspaces: a red `actionlint` there is a finding in the repo's own workflows.
- **First PRs under the ruleset** on client-workspaces, plugins, driver-onboarding, studio-sulzer and
  driver-engineering-app, which had not run `validate / validate` on a PR yet. A PR stuck on
  "Expected" there means the stub did not start; an org admin can merge past it.
- **After the v1.21.0 wave:** the first `@claude` issue a person opens with no Bonsai task ends with a review request on its PR; the
  first implementer PR on an issue with acceptance criteria has a How to QA section after its
  Bonsai line, pointed at the right preview for the repo's platform.
- **The kit-tag cooldown exemption** is unverified live. Watch vite-plugin-shopify-clean's Dependabot
  PR for the next tag's stub pins.
- **`claude-standards.md` on the comment path** is unverified (the issues path loads it). Have a
  collaborator's `@claude` ask the implementer to quote the attachment header; bot comments do not
  reach it.
- **Team-Laird and The-Gathery on the implementer.** Team-Laird's build throws without
  `SANITY_API_READ_TOKEN`, which the implementer never gets; until Team-Laird#86 names the no-secrets
  build in its `CLAUDE.md`, say so in the `@claude` request. The-Gathery has no preview deploy, so its
  PRs carry QA steps with no preview link.
- **Palmers' `DRIVER/main-ma`** was created afresh at the cutover: the push found no unpublished theme
  of that name, though July's deploy had updated one (id 163173007417). It was deleted, renamed or
  published; check the Morocco store's admin.
- **The first real ticket through the implementer.** The guard steps should stay quiet; if one
  fires, the failure note lands on the issue and, on a private repo, the transcript is in the run log.
- **Figma fidelity runs need the `figma` label.** A theme PR opened before the v1.22.0 wave keeps the
  old, unlabelled agent copy on its branch until it merges `main`. The first ticket with a design
  should show the label on its PR and one fidelity check.
- **A PR whose head is `main` or a `main-*` branch** would delete that branch's own `DRIVER/<branch>`
  theme when it closes: `shopify-theme.yml`'s cleanup deletes every non-live theme named after the
  head branch. None exists today (a foundrae `main-development` → `main` PR would be the first); the
  next push would recreate the theme under a new id.
- **The first implementer run after the release that allows WebFetch** (#170 stays open until then).
  In the run log, the init message's `tools` lists `WebFetch` and `WebSearch`, a fetch returns
  content, and `permission_denials` is empty. Check WebSearch on its own: the subscription login may
  not get it. If WebFetch is refused, the prompt falls back to `curl`.
- **Dependabot security updates are new on nine repos** (the `Dependabot only` configuration,
  `docs/fleet-operations.md`): Palmers, foundrae-blackridge, indie-ridge, The-Gathery,
  thegathery-rcyc, driver-onboarding, ticket-assets, pages and indie-ridge-prototype. Expect a first
  batch of security PRs through validate and report.
- **A red validate on an old Dependabot PR** clears on `@dependabot rebase` or any push.

## Next steps

1. Seven client repos each have a `todo` issue to link their team-memory folder from `CLAUDE.md`.
   On Palmers, LaPointe and The-Gathery the folder has no team-memory docs yet, so that to-do sets
   them up first or waits. Team-Laird and studio-sulzer (paused) and primavera-shopify-theme have none.
2. Settle the open decisions above.

## Pointers

- [`README.md`](../README.md): the pipeline, the rails, the kit, release + repin order, and
  [Macroscope on a PR](../README.md#macroscope-on-a-pr).
- [`fleet-operations.md`](fleet-operations.md): wave mechanics, what the pin audit cannot see, branch
  protection.
- [`branch-model.md`](branch-model.md): the platform standards, the topics, and the cutover runbook.
- `driver-agents`: the dispatcher, the ticket map, the canonical Shopify instructions and Macroscope's
  policy (`.macroscope/`).
- The optional `repository_dispatch` trigger for the revise loop is #98.
