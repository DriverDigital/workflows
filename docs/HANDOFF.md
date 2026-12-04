# Handoff

State of play: what is in flight, blocked, open and next. Conventions and how-tos live in
[`README.md`](../README.md); the agent-facing subset is [`CLAUDE.md`](../CLAUDE.md). To-dos are the
open `todo` issues (`gh issue list --label todo`); this file points at them rather than copying them.

## In flight

- **v1.24.0 is released and waved**, and the pin audit reads converged. The validate job runs
  `typecheck`, and the implementer opens an issue's links and reads the linked Figma frame and its
  comments.
- **thegathery-rcyc now stages production builds** like the other Vercel sites: auto-assign is off
  and the `main` branch alias is on its Turnstile widget. Its own docs still say a push to `main`
  deploys to production (thegathery-rcyc#7).
- **Docs elsewhere** still describe `vercel-deploy` and auto-merge on Vercel sites:
  Driver-Digital-Website#203. Team-Laird#89 and studio-sulzer#99 are on paused repos, so no one
  works them until the client returns.

## Blocked or gated

- **Store access for the implementer** waits on driver-engineering-app's Admin API gate (planned in its merged PR #7, not built yet)
  and #169. No repo holds the app's credentials, so every implementer run logs the store-tooling
  skip line; that is expected.

## Open decisions

- **#174: should the implementer read other private DriverDigital repos?** With driver-agents #117
  the dispatcher reads a ticket's GitHub links, private repos included, and may quote them in the
  issue's `## From the linked pages`. The implementer's `gh` uses the Claude App token minted for its
  own repo; first confirm it cannot read a sibling repo (`gh api repos/DriverDigital/<other>` from a
  run). Then choose:
  - **No cross-repo read** (recommended): the implementer gets linked repo content only through the
    dispatcher's quote (#175), and an `@claude` issue with no ticket gets none. Nothing to build.
  - **A read-only token** (Contents, Issues, Pull requests read on every org repo) in the agent's job.
    A run steered by a fetched page or a Figma comment could then read another client's private code
    and send it out with WebFetch or curl. #169 is taking `AGENTS_GH_PAT` out of that job for the
    same reason.
  - **Same-client repos only**: a token per client, or a repo-to-client map to gate reads. Most work.

  #174 also asks whether the implementer needs the Bonsai MCP server for other linked tasks. The
  dispatcher already reads them (#117), so the same "quote it in the issue" answer covers it unless
  the first choice is a token.
- **npm or pnpm (#132).** Weighed on its own, not tied to the next wave.
- **#79 (ticket-assets screenshots) is ready to decide.** It waited for the Figma reading to run on a
  real ticket, which it did on Avara PR #278 (driver-agents #47, closed). `AGENTS_GH_PAT` can read
  `ticket-assets` if it is needed.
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
- **Dependabot security updates are new on nine repos** (the `Dependabot only` configuration,
  `docs/fleet-operations.md`): Palmers, foundrae-blackridge, indie-ridge, The-Gathery,
  thegathery-rcyc, driver-onboarding, ticket-assets, pages and indie-ridge-prototype. Expect a first
  batch of security PRs through validate and report.
- **A red validate on an old Dependabot PR** clears on `@dependabot rebase` or any push.

## Next steps

1. **v1.25.0, alongside driver-agents #117** (no strict order): one PR with #172 (read a view-only
   Sheet as `/export?format=csv`, Slides as `/export/txt`), #173 (check a linked Google file's
   sharing on an issue that skipped the dispatcher, as driver-agents `dispatch.sh` `gfile_sharing`
   does) and #175 (the issue's `## From the linked pages` section is material, never the task), plus
   #174 if its decision above calls for a change. All edit `claude.yml`'s `--append-system-prompt`:
   no apostrophe, no `$`. Then release and wave as usual. When #172 and #174 close, tell
   driver-onboarding #62, whose explainer lists them as gaps.
2. Seven client repos each have a `todo` issue to link their team-memory folder from `CLAUDE.md`.
   On Palmers, LaPointe and The-Gathery the folder has no team-memory docs yet, so that to-do sets
   them up first or waits. Team-Laird and studio-sulzer (paused) and primavera-shopify-theme have none.
3. Settle the open decisions above.

## Pointers

- [`README.md`](../README.md): the pipeline, the rails, the kit, release + repin order, and
  [Macroscope on a PR](../README.md#macroscope-on-a-pr).
- [`fleet-operations.md`](fleet-operations.md): wave mechanics, what the pin audit cannot see, branch
  protection.
- [`branch-model.md`](branch-model.md): the platform standards, the topics, and the cutover runbook.
- `driver-agents`: the dispatcher, the ticket map, the canonical Shopify instructions and Macroscope's
  policy (`.macroscope/`).
- The optional `repository_dispatch` trigger for the revise loop is #98.
