# How famiglia works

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

`/kickoff` asks for your profile on first run: chat language and repo language (default English). It detects the
chat language from `$LANG`, and saves your answers to
`~/.config/kickoff/profile.json`. It then fills `skills/kickoff/references/rules.template.md` and writes
`~/.config/kickoff/rules.md`. Project `CLAUDE.md` and `AGENTS.md` files point at that file, not at the skill's folder.
From a clone of the repo, change the profile with `python3 skills/kickoff/scripts/profile.py set key=value` (it rewrites the rules file once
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

## Copy by hand

```bash
git clone https://github.com/anilsoylu/famiglia-agent-skills.git
cp -R famiglia-agent-skills/skills/* ~/.claude/skills/                   # or your agent's skills folder
cp famiglia-agent-skills/skills/review/reviewer.md ~/.claude/agents/    # optional, Claude Code only
```

Installing replaces any skill you already have with the same name (for example a local `ui-ux-pro-max`).

## Updating

- Installed with `npx skills`: run `npx skills update`. It tracks this repo, so you get a bundled skill's new version
  once famiglia picks it up.
- Claude Code plugin: `/plugin marketplace update famiglia`. Codex: `codex plugin marketplace upgrade`.
