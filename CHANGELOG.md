# Changelog

## 1.0.1 — 2026-12-02
- The repo is now `anilsoylu/famiglia-agent-skills` (old URLs redirect). The plugin and marketplace name stay `famiglia`.
- README shortened to install, a short "Try it" table and a pointer to the rest. The skill list and credits moved to
  `docs/skills.md`; how the skills fit together, hooks, the full "Use" tables and updating moved to `docs/guide.md`.
- `scripts/sync-readme.py` now writes `docs/skills.md` instead of the README.

## 1.0.0 — 2026-12-02
- `start-anil-session` is now `kickoff`, a skill for any user. It no longer hard-codes Turkish chat, the GitHub user
  `anilsoylu` or "Anil's rules".
- New per-user profile at `~/.config/kickoff/profile.json` (`chat_language`, `repo_language`), managed by
  `scripts/profile.py` (`show`, `set`, `render`, `migrate`). The first `/kickoff` asks for each field, with the chat
  language detected from `$LANG`. `set` renders the rules file once the profile is complete.
- `references/rules.md` is now `references/rules.template.md`. `profile.py render` fills it and writes
  `~/.config/kickoff/rules.md`.
- Project `CLAUDE.md` and `AGENTS.md` import `~/.config/kickoff/rules.md` inside a `kickoff` block, so they no
  longer depend on the skill's folder path. An old `start-anil-session` block counts as different and is replaced.
- Commits use the machine's git identity. The GitHub account check and `gh auth switch` are gone: they only served a
  machine with two GitHub accounts. The env check reports the account and git author, and the report uses the
  profile's chat language.
- `profile.py migrate --root DIR [--dry-run]` replaces old `start-anil-session` blocks in `CLAUDE.md` and
  `AGENTS.md` files under DIR.
- Upgrade: install `kickoff`, run `/kickoff` once per machine to create the profile, run
  `python3 skills/kickoff/scripts/profile.py migrate --root <projects dir>`, then remove the old `start-anil-session`
  skill.

## 0.18.0 — 2026-12-02
- `start-anil-session` installs the agent roster into Codex and OpenCode through the new `scripts/install-agents.py`,
  converting the Claude Code files rather than keeping copies. Model tiers come from each agent's `model:` field
  (haiku = small, sonnet = medium, opus = large).
  - Codex: `~/.codex/agents/<name>.toml`. Small agents use `gpt-6-luna`, the rest inherit the session's model. Codex
    has no per-agent tool list, so read-only agents get a read-only line in their instructions.
  - OpenCode: `~/.config/opencode/agents/<name>.md` with `mode: subagent` and a `permissions` list built from the
    tools (deny all, then allow each tool's action, with OpenCode's own `.env` read rules). The first run asks the
    user for a model per tier from `opencode models` and saves the choice.
  - Cursor reads `~/.claude/agents/`, so it needs no step.
- `rules.md` points Codex and OpenCode at the script instead of the main-thread fallback.

## 0.17.1 — 2026-12-02
- `guard.py` asks the user before a `git push` that rewrites or deletes remote history: `--force`, `-f`,
  `--force-with-lease`, `--force-if-includes`, `--delete`, `-d`, `--mirror`, `--prune`, a short flag cluster holding
  `f` or `d`, or a `+` or `:` refspec, wherever it sits in the command. An allow rule such as `Bash(git push:*)`
  matches these as well, and `deny` rules only match a flag placed first, so `git push origin x --force` used to run
  without a prompt. Abbreviated long options (`--del`, `--force-w`), pushes inside `$(...)` or backticks, and `-c`
  config that mirrors or force-pushes (`remote.<name>.mirror`, a `+` or `:` `remote.<name>.push`) ask too.
- `guard.py` judges every segment and returns the strictest verdict, so a deny later in a command (a remote migration,
  a commit on the default branch) is no longer hidden behind an earlier ask.

## 0.17.0 — 2026-12-02
- New `writer` agent (`haiku`, `effort: medium`, no shell) writes PR titles and bodies, PR comments, changelog entries
  and release notes from facts in the brief, revised with `no-tropes` and `humanizer`. It returns text only; the main
  thread posts it. This keeps the writing skills (`humanizer` alone is about 32 KB) out of the main thread's context.
- `start-anil-session` installs seven agents; `rules.md` routes outgoing prose to `writer`.
- `dev-flow` drafts the PR title and body with `writer` before `/cpr` and passes them in.

## 0.16.0 — 2026-12-02
Cuts token use. Measured over one week of local transcripts: subagents made 69% of tokens and ran 9x as many shell
commands as the main thread, `worker` on Opus alone was 72% of subagent tokens, and the main thread's median context
was 254k tokens per call.
- `start-anil-session` rules: the main thread edits directly when a change touches at most 2 files and about 40 lines
  with no new tests; larger or parallel work goes to `worker`. Commands that reach outside the working tree (`git push`,
  `gh`, `ssh`, remote `docker`, deploys, `pkill`) run in the main thread, where the auto mode classifier sees the
  user's request. Search goes to `explorer`, not `general-purpose`, whose fallback now runs on `sonnet`. The rules
  suggest `/clear` between unrelated tasks.
- The `worker` agent runs on `sonnet` and is rerun once on `opus` only after it fails. It no longer pushes, opens PRs
  or runs remote commands. An installed `~/.claude/agents/worker.md` is never overwritten, so copy it by hand.
- `stop-check.py` reads the session's context size from the transcript and, past 150k tokens, shows the user one line
  per 50k step: `/clear` when the work is finished, `/compact` when it is not (uncommitted or untracked changes on any
  branch count as open). The steps restart after `/compact`, and synthetic all-zero usage lines are skipped.
- `dev-flow` merge stage: commits that passed the gate before they were committed are not gated again as a branch.
- `start-anil-session` reports an installed agent that differs from its copy and offers to replace it. The main thread
  starts test containers and tunnels before it briefs `tester` or `worker`.

## 0.15.0 — 2026-11-29
- `start-anil-session` installs two Claude Code hooks (new step 4, after a dry run and one question) through
  `scripts/install-hooks.py`, which copies them to `~/.claude/hooks/famiglia/` and adds their handlers to
  `~/.claude/settings.json` idempotently, with a `.bak` first and `--dry-run` to preview.
  - `hooks/guard.py` (PreToolUse, Bash) denies `git commit` on the default branch, and migration, seed and
    schema-push commands (Prisma, Drizzle, Alembic, Rails, Knex, Sequelize, TypeORM, Django, Supabase, package
    scripts) whose database host is not local or a compose service. The reason shows only the host.
  - `hooks/stop-check.py` (Stop) flags a feature branch with uncommitted changes or unpushed commits. It starts in
    observe mode (logs to `stop-observe.jsonl`, `--report` summarizes); `--enforce` blocks the stop once.
- Lead review effort follows risk: `dev-flow` and the rules run `review-tier.mjs` from the `review` skill and then
  `/code-review <tier>`, skipping on `none`. The tier may be escalated, never downgraded; `max` and `ultra` stay the
  user's call. Without `node` or the script, the effort is `medium`.

## 0.14.0 — 2026-11-29
- `start-anil-session` rules shrink from 131 to 84 lines, keeping only rules that hold every session. The finishing flow
  (gate, commit, PR, review, merge), the docs-first steps for a new stack and the full security audit trigger move into
  `dev-flow` (new sections 4 and 5); rules.md keeps a short "Finishing a task" pointer with a fallback when the skill
  isn't installed. Reports label each claim measured, inferred or guessed; escalate to a stronger model only after the
  cheaper one failed.
- `dev-flow` lead review runs `/code-review medium` directly, only when code or scripts changed, with at most two fix
  rounds. CI waits run `gh pr checks --watch` in the background (or `/steward`), never polling in the main thread, and
  a repo without CI skips the wait.
- The `tester` agent runs on `sonnet` with `effort: high`; `worker` stays `opus` with `effort: medium`.
- `papercut` triage only proposes eval cases or rules for groups seen 2 or more times.
- `AGENTS.md` eval rules: keep a case only if the baseline arm fails and the plugin arm passes, read per-case flips
  rather than averages, rerun a single-case drop, and report the eval cost in the PR body.
- Ideas from four articles: eval-driven development, Addy Osmani's Claude Ship, 0xShoopy's Claude token usage fixes,
  and 0xarcos's skill engineering with hooks.

## 0.13.0 — 2026-11-29
- `check-refs.py` now lints our own skills (not vendored ones): numbered steps, an `## If something fails` table,
  a description of at most 60 words, and a SKILL.md under 500 lines.
- Added an `## If something fails` table to `ci-speed`, `find-state-machines`, `optimize`, `product-growth-audit`,
  `review`, `seo-agency` and `suck-codebase`. `find-state-machines` now lists its work as numbered steps.
- Added an `## If something fails` table to `commit-gate`, `dev-flow` and `start-anil-session`, covering a missing
  script block, git not runnable, a repo without tests or CI, and a remote test database.
- `start-anil-session` now wires the rules into the project's `AGENTS.md` as well as `CLAUDE.md`, as a plain path
  reference because `AGENTS.md` has no `@` imports.
- `start-anil-session` rules: ambitious asks are the real target (plan for all of it, measure, name what blocks the
  rest); slowness is a bug to diagnose, not wait out; reports stay short; a lean flow runs `/commit-gate` and `/review`
  only for code or script diffs and evals only for the changed skill, asks before fanning out past 3 subagents, and
  keeps git/gh in the main thread; a test counts only after it failed once;
  invariant results say whether they are exhaustive or bounded, and counterexamples are replayed against the real code.
- `commit-gate` stops with "docs-only diff, nothing to gate" when the diff has no runtime or asset files. The `worker`
  agent may now branch, commit, push and run `/cpr` when its brief asks, but never merges.
- `dev-flow` testing guidance and `find-state-machines` pick up the same two rules: see a new test fail once, and label
  a check exhaustive or bounded and replay a counterexample before calling it a bug. Ideas from
  DeadInternetStudios/100x-engineer-skill (MIT).

## 0.12.0 — 2026-11-29
- The fixed checks in three skills now run as scripts that print one compact block, and the skill text only says what
  to do with each result. `start-anil-session` uses `scripts/env-check.sh` (GitHub account, git author, default
  branch, Docker and compose services, database hosts from env and config files, tracked `.env` files, stack
  versions). `dev-flow` uses `scripts/detect-stage.sh` (branch, working tree, commits ahead, the branch's PR, a stage
  hint). `commit-gate` uses `scripts/classify-diff.py` (runtime, assets and docs files, including comment-only edits).
  Claude Code runs each script when the skill loads; Codex and Cursor run it by hand. The scripts always exit 0, put
  `gh` calls under a short timeout, and print database hosts only, never URLs or passwords.

## 0.11.0 — 2026-11-27
- Added `papercut`: when an agent hits friction with a skill or tool (a step that doesn't fit the repo, a retry loop, a
  missing fallback), it appends one JSON record to `~/.claude/papercuts/YYYY-MM.jsonl` and carries on. Its triage mode
  groups the records by skill and problem, and drafts eval cases from the ones the user picks. It ships with one eval
  case.
- `start-anil-session` rules now log friction with `papercut`, and log each `[ADOPT]` review finding as a papercut
  against the skill that should have caught it.

## 0.10.0 — 2026-11-24
- Added `product-growth-audit`: a read-only, evidence-first audit of a live app or SaaS that covers activation,
  retention, monetization and acquisition fit, ends in a prioritized plan, and waits for approval before any build.
  It ships with three eval cases.

## 0.9.0 — 2026-11-24
- Vendored `onboarding-optimization` from appeeky/aso-skills. It maps an app's first-run flow toward one activation
  event and audits drop-off, permission prompts and sign-up friction.

## 0.8.0 — 2026-11-20
- `start-anil-session` now installs six Claude Code subagents into `~/.claude/agents/`: `worker`, `tester`,
  `explorer`, `reader` and `researcher` from its own folder, plus `reviewer` from the `review` skill. It copies a file
  only when it is missing and never touches an existing one. `rules.md` routes each task to one of them and falls back
  to `general-purpose` when an agent is missing.
- The `review` skill's `reviewer` agent now runs at effort `high` instead of `xhigh`.

## 0.7.0 — 2026-11-20
- Vendored `triage` from mattpocock/skills. It moves issues through a state machine of triage labels. With it
  installed, `setup-matt-pocock-skills` also sets up the five triage labels, and creates any that are missing on GitHub
  or GitLab. One of them is `ready-for-agent`, the label `to-spec` and `to-tickets` apply.

## 0.6.0 — 2026-11-20
- Added `start-anil-session`: a user-invoked skill that wires Anil's working rules (Turkish chat, English repo,
  `anilsoylu` commits, subagents write code, local Docker tests, gate → cpr → merge) into the project's `CLAUDE.md` so
  they survive `/clear`, and reports the environment.
- Vendored `grill-with-docs`, `grilling`, `domain-modeling`, `to-spec`, `to-tickets`, `setup-matt-pocock-skills`,
  `retro` and `writing-for-agents` from mattpocock/skills. `grill-with-docs` runs a grilling interview and records ADRs
  and a glossary as it goes. `to-spec` and `to-tickets` turn a conversation into a spec, or into tickets linked by what
  blocks them, in the issue tracker that `setup-matt-pocock-skills` sets up. `retro` runs a retrospective on a session.
  `writing-for-agents` is a guide for writing skills and `AGENTS.md`/`CLAUDE.md`. Their license is in
  `LICENSES/mattpocock-skills/`, because `LICENSES/skills/` already holds the anthropics/skills one.

## 0.5.0 — 2026-11-15
- Added `ci-speed`: makes a repo's CI fast without letting it lie. It audits real runs into waiting, setup and running
  (`scripts/ci-audit.py`), works to per-stage budgets (PR result under 2 min at p50), keeps the full suite in a merge
  queue, never adds retries or skips, checks every tool switch side by side, and ships one PR per change with before
  and after numbers.

## 0.4.0 — 2026-11-10
- Added `suck-codebase`: a user-invoked, whole-codebase refactor that lists hidden links, needless links, surplus and
  special cases, redesigns from first principles, and fixes them one commit at a time behind a test baseline.
- Added `find-state-machines`: finds implicit state machines, documents their states and transitions, and fixes
  reachable invalid states with regression tests.

## 0.3.0 — 2026-11-01
- Added `stop-slop` from nestyme/awesome-prompts to the bundled writing skills.

## 0.2.0 — 2026-10-29
- Vendored every skill famiglia points to, byte-for-byte from upstream so `npx skills update` can replace them cleanly:
  frontend-design (anthropics/skills), vercel-react-best-practices (vercel-labs/agent-skills), ui-ux-pro-max
  (nextlevelbuilder), humanizer (blader), the ten marketingskills that ai-seo and seo-audit list as related, and the
  brooklyn-skills originals of clean, cpr, list-open-work, no-tropes, perf, pr-ready, pr-triage and pr-update (plus
  stacked-pr, ui-only, ui-system, visual-verify, which they call). Our edits to the brooklyn eight are gone, and
  perf's field notes moved to `optimize/field-notes.md`. `sync-vendor.py` gains `--latest`, root-level skills
  (`{path, files}`), nested license paths and NOTICE copying. no-tropes and humanizer both ship, and the de-AI routing
  eval accepts either.
- dev-flow's merge stage does the merge itself (green checks, merge, pull, documented follow-ups), since upstream `/cpr`
  stops at the PR. The three UI/React skills are no longer "if installed".
- Works outside Claude Code: `npx skills add anilsoylu/famiglia` for any agent, plus Claude Code, Codex and Cursor plugin
  manifests. review resolves its scripts from its own folder, and Claude-only tools are named as examples with a fallback.
- `almost-paid` (nestyme/awesome-prompts) bundled with credit; that repo has no license file (see LICENSES/awesome-prompts).
- Apache-2.0 `LICENSE`. `AGENTS.md` for agents editing the repo. `check-refs.py` checks the Agent Skills spec (name
  format, description ≤ 1024 chars; a warning for bundled skills). `sync-readme.py` generates the README skill and credits
  tables. README rewritten for public readers.

## 0.1.0 — 2026-10-27
- `seo-agency`: stage-aware SEO agency (5 departments, 8 stages) built from sources/seo-prompt/ playbooks; chains /seo-audit and /ai-seo.
- `dev-flow`: plan → build → review → commit → merge → end, built from sources/code-prompt/1–6; chains /review, /simplify, /commit-gate, /cpr, /security-audit.
- `commit-gate`: /perf → /optimize → /security-audit on the diff, one go/no-go report.
- Bundled third-party skills pinned in vendor.json (marketingskills, security-audit-skill).
- After eval round 1: dev-flow end stage runs /security-audit in guidance mode and asks before full mode; hardcoded credential literals stay blockers until the user confirms they're fake.
- Repo named famiglia. perf, optimize, clean, cpr, pr-update and review are maintained here. Added pr-ready, pr-triage, list-open-work, no-tropes; updated perf and pr-update.
- review ships its own tier script (review-tier.mjs) and reviewer prompt (reviewer.md). perf points known routines to /optimize again and runs clean before pr-update. optimize defines parity for UI/render code.
- README rewritten as a short how-to.
- dev-flow: `references/frontend-data.md` (client cache, cancellation, single-flight token refresh, typed API layer, real-time choice), wired into plan and build; "Database ladder" (cheapest-first DB scaling order) added to review-questions.md.
- dev-flow guardian: items 213–220 (composite indexes, circuit breakers, livelock, proxies/load balancers, API gateways, rate limiting & throttling, GraphQL, mTLS) appended to sections B, C, E, F; false sharing in perf-checklist.md; plan stage skips items for tech the repo doesn't use and reports them in one N/A line.
- Repo review: commit-gate keeps /perf and /optimize from running their commit/PR steps; dev-flow describes /review as it works now (tier, one reviewer); review defines root and the verifier and says where NOTE findings go; perf's stack-specific notes move to perf/field-notes.md (SKILL.md 2090 → 240 words); pr-triage's five overlapping issue-audit sections merged into one.
- Evals move to `evals/<skill>/<case>/` and run against the whole repo as one plugin (`.claude-plugin/plugin.json`), so
  skills can hand off to each other during a run. 6 → 22 cases: 4 rebuilt from real failures in past sessions (/cpr
  stopping at the PR when asked to merge, handing the deploy back, dev-flow not giving the plan file's path, perf and a
  feature the user wants kept) and 12 routing checks between neighbouring skills.
- Hill-climb on Opus 5.5 (0.96 on the first 16 cases, 0.99 on all 22 after): /cpr merges when asked (checks green → merge → pull the default
  branch) and runs requested follow-ups like a documented deploy itself; dev-flow writes the plan to a file and gives its
  full path, lists inefficiencies with `file:line`, and names the next stages at the end of review. Default branch is
  main or master, never assumed.
- Skill descriptions trimmed 737 → 429 words (−42%) with no eval regressions; what they carried for one stage moved
  into that stage's text. `scripts/skill-size.py` reports the sizes.
- dev-flow: `references/testing.md` (reproduce a bug in a failing test first, see every new test fail once, fix the code
  instead of a red test, test public behavior, mock only boundaries the repo doesn't own, no logic in tests, headless e2e
  files), wired into build and review. Two eval cases: bug fix starts with a failing test, red test gets a code fix. Opus
  passes both with or without famiglia loaded, and dev-flow doesn't fire on a plain bug-fix ask, so the rules apply
  inside dev-flow only. One miss left: a plain bug fix sometimes reports the result without the test command.
