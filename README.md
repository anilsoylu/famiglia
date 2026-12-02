# famiglia

Agent skills for three jobs: shipping code from plan to production, running SEO for a site, and writing that doesn't
read as AI. Works with Claude Code, Codex, Cursor and any agent that supports the
[Agent Skills spec](https://agentskills.io).

famiglia is eleven skills of its own (`dev-flow`, `review`, `commit-gate`, `optimize`, `ci-speed`, `suck-codebase`,
`find-state-machines`, `papercut`, `seo-agency`, `product-growth-audit`, `kickoff`) plus the best
skills they hand work to, bundled unchanged from their authors. See [Credits](#credits) for those.

## Install

### Any agent (recommended)

```bash
npx skills add anilsoylu/famiglia                          # pick skills and agents interactively
npx skills add anilsoylu/famiglia --skill dev-flow review   # only some skills
npx skills add anilsoylu/famiglia --list                    # see what's in here
```

Add `-g` to install for your user instead of the current project. If you run the command from inside an agent
session, name the agent (`-a claude-code`, `-a codex`, `-a cursor`), or the CLI may install only to `.agents/skills/`.

### Claude Code plugin

```text
/plugin marketplace add anilsoylu/famiglia
/plugin install famiglia@famiglia
```

Outside an interactive session: `claude plugin marketplace add anilsoylu/famiglia`, then
`claude plugin install famiglia@famiglia`.

### Codex plugin

```bash
codex plugin marketplace add anilsoylu/famiglia
```

Then run `/plugins` inside Codex and pick **famiglia**.

### Copy by hand

```bash
git clone https://github.com/anilsoylu/famiglia.git
cp -R famiglia/skills/* ~/.claude/skills/                   # or your agent's skills folder
cp famiglia/skills/review/reviewer.md ~/.claude/agents/    # optional, Claude Code only
```

Installing replaces any skill you already have with the same name (for example a local `ui-ux-pro-max`).

## Use

Just talk. The right skill picks itself up. You can also call one directly with `/name`.

**Code**

| You say | What runs |
|---|---|
| "let's build team invites" | `dev-flow` → plan: risk review, "what if the server dies / scales" check, a plan file for approval |
| "make this screen look premium" | `ui-ux-pro-max` or `frontend-design`, then `ui-only` while you iterate on the look |
| "feature's done, what's next?" | `dev-flow` → review: inefficiency review, `/review`, `/simplify` |
| "ready to commit" / `/commit-gate` | `/perf` → `/optimize` → `/security-audit` on the diff, one go/no-go report. Never commits |
| "open a PR" / `/cpr` | `clean` → `pr-update`, ends with the PR link |
| "merge to master" | `dev-flow` → merge: `/cpr`, then waits for green checks, merges and pulls |
| "fix CI", "address the reviews" | `pr-ready` |
| "is it production ready?" | `dev-flow` → end: production audit with a scorecard and the "server dies / scale" answers |

**SEO**

| You say | What runs |
|---|---|
| "start SEO for mysite.com" | `seo-agency` → onboarding: asks the stage and your data sources, sets up `agency/` in your project |
| "what should we rank for?" | strategy: keyword patterns with buying intent, a read of page one |
| "write a page for <keyword>" | brief → write → fresh-context review → ship list |
| "weekly SEO pass" | Search Console quick wins, respects the 90-day wait, stops for your pick |
| "get us cited by ChatGPT/Claude" | AI visibility, with `/ai-seo` |
| "add structured data" | `schema` |

`seo-agency` keeps its state in your project's `agency/` folder, so the next session picks up where the last one stopped.

**Writing**

Two skills remove AI tells. Install both and pick per job, or keep the one you like.

| Skill | Use it for |
|---|---|
| `no-tropes` | a quick self-check on text the agent writes: PR bodies, commit messages, comments, docs |
| `humanizer` | rewriting existing text so it reads like its writer: 26 patterns, strongest first, voice matching |

**Growth**

| You say | What runs |
|---|---|
| "why aren't users staying or paying?" | `product-growth-audit`: read-only audit of activation, retention and paid conversion, ends in a prioritized plan |
| "who almost paid?", "win back abandoned checkouts" | `almost-paid`: segments, value, an offer per segment, never sends |
| "this landing page doesn't convert" | `cro` |

## How the skills fit together

```text
dev-flow: one stage at a time

  plan     risk review, "what if the server dies or scales?",
           a plan file you approve before any code
  build    frontend-design, ui-ux-pro-max, ui-only,
           vercel-react-best-practices, tests first for bug fixes
  review   inefficiency pass, /review, /simplify
  commit   commit-gate: perf → optimize → security-audit,
           one go/no-go report, never commits; Markdown-only diffs skip it
  merge    /cpr (clean → pr-update), then /code-review at the effort
           review-tier.mjs picks (none skips it), CI waited on in the
           background or skipped when there is none, then merge;
           pr-ready handles red CI and review threads
  end      production audit + security-audit

seo-agency: strategy → pages → links → technical → AI visibility → weekly loop

  pages          copywriting, schema, programmatic-seo, site-architecture
  technical      seo-audit
  AI visibility  ai-seo
```

Every hand-off has a fallback, so a skill still works when you install it alone.

### Your profile (`kickoff`)

`/kickoff` asks for your profile on first run: chat language, repo language (default English), GitHub user and git
name and email. It detects defaults from `gh`, `git` and `$LANG`, and saves your answers to
`~/.config/kickoff/profile.json`. It then fills `skills/kickoff/references/rules.template.md` and writes
`~/.config/kickoff/rules.md`. Project `CLAUDE.md` and `AGENTS.md` files point at that file, not at the skill's folder.
Change the profile with `python3 skills/kickoff/scripts/profile.py set key=value` (it rewrites the rules file once
the profile is complete), or delete `profile.json` to be asked again. To move projects that still have an old `start-anil-session` block, run
`python3 skills/kickoff/scripts/profile.py migrate --root <projects dir>` (add `--dry-run` to preview).

### Hooks (Claude Code only)

`kickoff` can install two hooks into `~/.claude/settings.json`. It shows a dry run and asks first, and it
backs up the file before writing:

- `guard.py` (PreToolUse on Bash) denies `git commit` on the default branch, and migration, seed or schema-push
  commands whose database host is not local Docker. When it can't tell the host, it asks you. It also asks before a
  `git push` that forces, deletes or mirrors, wherever the flag sits. It is a tripwire, not a
  sandbox: the real protection is keeping production credentials off your machine.
- `stop-check.py` (Stop) notices unfinished work on a feature branch. It starts in observe mode and only logs;
  `stop-check.py --report` summarizes the log, and adding `--enforce` to its handler makes it send the agent back once
  with a pointer to `/dev-flow`. Past 150k tokens of context it also suggests `/clear` (work finished) or `/compact`
  (work open) to the user, once per 50k step.

```bash
python3 skills/kickoff/scripts/install-hooks.py --dry-run   # see what it adds
python3 skills/kickoff/scripts/install-hooks.py             # install
```

### Feedback loop

- `papercut` logs friction an agent hits with a skill or tool to `~/.claude/papercuts/`. `papercut triage` groups the
  records and turns groups seen two or more times into eval cases.
- `python3 scripts/skill-stats.py` reads local Claude Code transcripts and reports per-skill calls, who chose the skill
  (you or the agent), context cost, errors, and the skills that never fired.

## Skills

<!-- SKILLS:START -->
### Code: plan to production

| Skill | What it does | From |
|---|---|---|
| [kickoff](skills/kickoff/) | Set up a project for agent work: your profile's rules (chat language, repo language, git identity), wired into CLAUDE.md and AGENTS.md, a subagent… | famiglia |
| [dev-flow](skills/dev-flow/) | Stage-aware delivery flow for a feature or project: plan with guardian risk review, build, review, commit gate, merge through /cpr, and the… | famiglia |
| [grill-with-docs](skills/grill-with-docs/) | A relentless interview to sharpen a plan or design, which also creates docs (ADR's and glossary) as we go. | [mattpocock/skills](https://github.com/mattpocock/skills) |
| [grilling](skills/grilling/) | Grill the user relentlessly about a plan, decision, or idea. | [mattpocock/skills](https://github.com/mattpocock/skills) |
| [domain-modeling](skills/domain-modeling/) | Build and sharpen a project's domain model. | [mattpocock/skills](https://github.com/mattpocock/skills) |
| [to-spec](skills/to-spec/) | Turn the current conversation into a spec and publish it to the project issue tracker: no interview, just synthesis of what you've already discussed. | [mattpocock/skills](https://github.com/mattpocock/skills) |
| [to-tickets](skills/to-tickets/) | Break a plan, spec, or the current conversation into a set of tracer-bullet tickets, each declaring its blocking edges, published to the configured… | [mattpocock/skills](https://github.com/mattpocock/skills) |
| [setup-matt-pocock-skills](skills/setup-matt-pocock-skills/) | Configure this repo for the engineering skills: set up its issue tracker, triage label vocabulary, and domain doc layout. | [mattpocock/skills](https://github.com/mattpocock/skills) |
| [triage](skills/triage/) | Move issues and external PRs through a state machine of triage roles, categorise, verify, grill if needed, and write agent-ready briefs. | [mattpocock/skills](https://github.com/mattpocock/skills) |
| [review](skills/review/) | Review a finished diff: tier check, one reviewer, findings routed. | famiglia |
| [commit-gate](skills/commit-gate/) | Pre-commit gate: /perf, /optimize, then /security-audit on the current diff, one go/no-go report. | famiglia |
| [perf](skills/perf/) | The general profile-driven perf loop for any language or runtime: baseline, profile, fix the real hot path, re-measure. | [OutThisLife/brooklyn-skills](https://github.com/OutThisLife/brooklyn-skills) |
| [optimize](skills/optimize/) | Exact-parity speed rewrite of a named routine or the diff's hot spot: shorter, measurably faster, same behavior. | famiglia |
| [ci-speed](skills/ci-speed/) | Make a repo's CI fast without letting it lie: audit real runs, hit per-stage budgets (PR result under 2 min p50), one PR per change. | famiglia |
| [security-audit](skills/security-audit/) | Security guidance and vulnerability review for codebases, APIs, services, CLI tools, libraries, and daemons. | [cloudflare/security-audit-skill](https://github.com/cloudflare/security-audit-skill) |
| [clean](skills/clean/) | Polish your own diff by hand with KISS/DRY and local style — the pre-handoff pass, not a test run and not a subagent sweep. | [OutThisLife/brooklyn-skills](https://github.com/OutThisLife/brooklyn-skills) |
| [cpr](skills/cpr/) | Clean the diff, then open or refresh the PR/MR — one pass, ending in the linked URL. | [OutThisLife/brooklyn-skills](https://github.com/OutThisLife/brooklyn-skills) |
| [pr-update](skills/pr-update/) | Open a PR/MR if missing, or refresh an existing one's title and description so they match the current diff. | [OutThisLife/brooklyn-skills](https://github.com/OutThisLife/brooklyn-skills) |
| [pr-ready](skills/pr-ready/) | Clear everything blocking an existing PR/MR from merging — rebase onto the default branch, get CI green, and resolve review threads (Copilot and… | [OutThisLife/brooklyn-skills](https://github.com/OutThisLife/brooklyn-skills) |
| [pr-triage](skills/pr-triage/) | Maintainer triage on OTHER people's PRs/MRs — verdict of approve, supersede, or close, salvage with credit, close the cluster. | [OutThisLife/brooklyn-skills](https://github.com/OutThisLife/brooklyn-skills) |
| [stacked-pr](skills/stacked-pr/) | Handle dependent/stacked PRs and same-code-on-multiple-bases correctly. | [OutThisLife/brooklyn-skills](https://github.com/OutThisLife/brooklyn-skills) |
| [list-open-work](skills/list-open-work/) | List my open MRs/PRs in the current repo/worktree, each with its tracker ticket. | [OutThisLife/brooklyn-skills](https://github.com/OutThisLife/brooklyn-skills) |
| [suck-codebase](skills/suck-codebase/) | Untangle a whole codebase in one pass, so agents working in it read less per change, break less without noticing, and debug faster. | famiglia |
| [find-state-machines](skills/find-state-machines/) | Find implicit state machines, where one lifecycle's state, transitions, and ownership are scattered across flags, effects, callbacks, and async… | famiglia |
| [retro](skills/retro/) | Conduct a retrospective on a coding session. | [mattpocock/skills](https://github.com/mattpocock/skills) |
| [papercut](skills/papercut/) | Log a record when a skill or tool gives you friction: a step that doesn't fit the repo, a retry loop, a missing fallback, a wrong assumption, a tool… | famiglia |

### UI and frontend

| Skill | What it does | From |
|---|---|---|
| [frontend-design](skills/frontend-design/) | Guidance for distinctive, intentional visual design when building new UI or reshaping an existing one. | [anthropics/skills](https://github.com/anthropics/skills) |
| [ui-ux-pro-max](skills/ui-ux-pro-max/) | UI/UX design intelligence for web, mobile, and desktop. | [nextlevelbuilder/ui-ux-pro-max-skill](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) |
| [ui-only](skills/ui-only/) | While iterating on UI, do not waste time on tsc, lint, typecheck, format, full test suites, commit, or push until the user likes how it looks and… | [OutThisLife/brooklyn-skills](https://github.com/OutThisLife/brooklyn-skills) |
| [ui-system](skills/ui-system/) | Reuse existing UI primitives, CSS vars, and DESIGN.md patterns instead of inventing new buttons, colors, borders, shadows, or helpers — including… | [OutThisLife/brooklyn-skills](https://github.com/OutThisLife/brooklyn-skills) |
| [visual-verify](skills/visual-verify/) | Use to verify rendered UI against its design reference. | [OutThisLife/brooklyn-skills](https://github.com/OutThisLife/brooklyn-skills) |
| [vercel-react-best-practices](skills/vercel-react-best-practices/) | React and Next.js performance optimization guidelines from Vercel Engineering. | [vercel-labs/agent-skills](https://github.com/vercel-labs/agent-skills) |

### SEO and AI search

| Skill | What it does | From |
|---|---|---|
| [seo-agency](skills/seo-agency/) | Run SEO for a site as a staged one-agent agency (strategy, pages, links, technical checks, reports, AI visibility, the weekly Search Console loop),… | famiglia |
| [seo-audit](skills/seo-audit/) | When the user wants to audit, review, or diagnose SEO issues on their site. | [coreyhaines31/marketingskills](https://github.com/coreyhaines31/marketingskills) |
| [ai-seo](skills/ai-seo/) | When the user wants to optimize content for AI search engines, get cited by LLMs, or appear in AI-generated answers. | [coreyhaines31/marketingskills](https://github.com/coreyhaines31/marketingskills) |
| [schema](skills/schema/) | When the user wants to add, fix, or optimize schema markup and structured data on their site. | [coreyhaines31/marketingskills](https://github.com/coreyhaines31/marketingskills) |
| [programmatic-seo](skills/programmatic-seo/) | When the user wants to create SEO-driven pages at scale using templates and data. | [coreyhaines31/marketingskills](https://github.com/coreyhaines31/marketingskills) |
| [site-architecture](skills/site-architecture/) | When the user wants to plan, map, or restructure their website's page hierarchy, navigation, URL structure, or internal linking. | [coreyhaines31/marketingskills](https://github.com/coreyhaines31/marketingskills) |
| [link-building](skills/link-building/) | When the user wants to earn backlinks or third-party mentions that lift rankings and AI citations. | [coreyhaines31/marketingskills](https://github.com/coreyhaines31/marketingskills) |
| [competitors](skills/competitors/) | When the user wants to create competitor comparison or alternative pages for SEO and buyer-facing use. | [coreyhaines31/marketingskills](https://github.com/coreyhaines31/marketingskills) |
| [content-strategy](skills/content-strategy/) | When the user wants to plan a content strategy, decide what content to create, or figure out what topics to cover. | [coreyhaines31/marketingskills](https://github.com/coreyhaines31/marketingskills) |

### Writing

| Skill | What it does | From |
|---|---|---|
| [no-tropes](skills/no-tropes/) | Detect and eliminate common AI writing tropes from generated text. | [OutThisLife/brooklyn-skills](https://github.com/OutThisLife/brooklyn-skills) |
| [humanizer](skills/humanizer/) | Rewrite AI-sounding text so it reads like the writer without changing what it says. | [blader/humanizer](https://github.com/blader/humanizer) |
| [copywriting](skills/copywriting/) | When the user wants to write, rewrite, or improve marketing copy for any page, including homepage, landing pages, pricing pages, feature pages,… | [coreyhaines31/marketingskills](https://github.com/coreyhaines31/marketingskills) |
| [stop-slop](skills/stop-slop/) | Rewrite any English text so it stops sounding machine-written. | [nestyme/awesome-prompts](https://github.com/nestyme/awesome-prompts) |
| [writing-for-agents](skills/writing-for-agents/) | Writing documents for agents. | [mattpocock/skills](https://github.com/mattpocock/skills) |

### Growth and analytics

| Skill | What it does | From |
|---|---|---|
| [product-growth-audit](skills/product-growth-audit/) | Read-only, evidence-first growth audit of a live app or SaaS: finds what holds back activation, retention and paid conversion, sizes the upside, and… | famiglia |
| [cro](skills/cro/) | When the user wants to optimize, improve, or increase conversions on any marketing page or form — including homepage, landing pages, pricing pages,… | [coreyhaines31/marketingskills](https://github.com/coreyhaines31/marketingskills) |
| [analytics](skills/analytics/) | When the user wants to set up, improve, or audit analytics tracking and measurement. | [coreyhaines31/marketingskills](https://github.com/coreyhaines31/marketingskills) |
| [lead-magnets](skills/lead-magnets/) | When the user wants to create, plan, or optimize a lead magnet for email capture or lead generation. | [coreyhaines31/marketingskills](https://github.com/coreyhaines31/marketingskills) |
| [almost-paid](skills/almost-paid/) | Find the users who almost paid — saw the paywall, started checkout, ran out of free credits, let a trial lapse — size what they are worth, and turn… | [nestyme/awesome-prompts](https://github.com/nestyme/awesome-prompts) |
| [onboarding-optimization](skills/onboarding-optimization/) | When the user wants to improve their app's onboarding experience, increase activation rate, reduce Day 1 drop-off, or optimize the first-run flow. | [appeeky/aso-skills](https://github.com/appeeky/aso-skills) |
<!-- SKILLS:END -->

## Updating

- Installed with `npx skills`: run `npx skills update`. It tracks this repo, so you get a bundled skill's new version
  once famiglia picks it up.
- Claude Code plugin: `/plugin marketplace update famiglia`. Codex: `codex plugin marketplace upgrade`.

## Contributing

Issues and PRs are welcome. [AGENTS.md](AGENTS.md) explains the layout, the scripts and the evals. In short: edit our
eleven skills directly; never edit a bundled one, bump its pin in `vendor.json` instead. `scripts/check-refs.py` lints
our own skills: numbered steps, an `## If something fails` table, a description of at most 60 words, and a SKILL.md
under 500 lines.

## Credits

The bundled skills are byte-for-byte copies from their authors, pinned in `vendor.json`. Their licenses are in
[LICENSES/](LICENSES/).

<!-- CREDITS:START -->
| Source | Skills | License | Pinned at |
|---|---|---|---|
| [coreyhaines31/marketingskills](https://github.com/coreyhaines31/marketingskills) | `ai-seo`, `analytics`, `competitors`, `content-strategy`, `copywriting`, `cro`, `lead-magnets`, `link-building`, `programmatic-seo`, `schema`, `seo-audit`, `site-architecture` | MIT | `0cd9b3a` |
| [cloudflare/security-audit-skill](https://github.com/cloudflare/security-audit-skill) | `security-audit` | MIT | `c1c8a8c` |
| [OutThisLife/brooklyn-skills](https://github.com/OutThisLife/brooklyn-skills) | `clean`, `cpr`, `list-open-work`, `no-tropes`, `perf`, `pr-ready`, `pr-triage`, `pr-update`, `stacked-pr`, `ui-only`, `ui-system`, `visual-verify` | MIT | `b28c329` |
| [anthropics/skills](https://github.com/anthropics/skills) | `frontend-design` | Apache-2.0 | `ca45fc4` |
| [vercel-labs/agent-skills](https://github.com/vercel-labs/agent-skills) | `vercel-react-best-practices` | MIT | `1a2c79d` |
| [nextlevelbuilder/ui-ux-pro-max-skill](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) | `ui-ux-pro-max` | MIT | `28b3b8d` |
| [blader/humanizer](https://github.com/blader/humanizer) | `humanizer` | MIT | `0ef9fe5` |
| [nestyme/awesome-prompts](https://github.com/nestyme/awesome-prompts) | `almost-paid`, `stop-slop` | none (shared publicly by the author) | `d200ba5` |
| [mattpocock/skills](https://github.com/mattpocock/skills) | `domain-modeling`, `grill-with-docs`, `grilling`, `retro`, `setup-matt-pocock-skills`, `to-spec`, `to-tickets`, `triage`, `writing-for-agents` | MIT | `abeeaf9` |
| [appeeky/aso-skills](https://github.com/appeeky/aso-skills) | `onboarding-optimization` | MIT | `f46308d` |
<!-- CREDITS:END -->

`review` started from Matt Pocock's [`code-review`](https://github.com/mattpocock/skills) skill (MIT) and has since
been rewritten. `almost-paid` comes from a repo with no license file. Its author shared it publicly, and it stays theirs
(see [LICENSES/awesome-prompts](LICENSES/awesome-prompts/README.md)).

## License

famiglia's own code and skills are [Apache-2.0](LICENSE). Bundled skills keep their own licenses.
