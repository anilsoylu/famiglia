# famiglia

Agent skills that take a feature from plan to merged PR, run SEO for a site, and keep agent-written text from
reading as AI. For Claude Code, Codex, Cursor, OpenCode and any agent that supports the
[Agent Skills spec](https://agentskills.io).

- `dev-flow`: takes a feature from plan and risk review to a merged PR, then runs a production-readiness audit.
- `kickoff`: one command per project sets your working rules and subagents, plus Claude Code hooks that block commits
  to the default branch.
- `seo-agency`: runs a site's SEO in stages, with a weekly Search Console loop and state kept in `agency/`.
- `no-tropes` and `humanizer`: strip AI tells from PR bodies, commit messages and docs the agent writes.

## Install

```bash
npx skills add anilsoylu/famiglia-agent-skills                          # pick skills and agents interactively
npx skills add anilsoylu/famiglia-agent-skills --skill dev-flow review   # only some skills
npx skills add anilsoylu/famiglia-agent-skills --list                    # see what's in here
```

Add `-g` to install for your user instead of the current project. If you run the command from inside an agent
session, name the agent (`-a claude-code`, `-a codex`, `-a cursor`), or the CLI may install only to `.agents/skills/`.

### Claude Code plugin

```text
/plugin marketplace add anilsoylu/famiglia-agent-skills
/plugin install famiglia@famiglia
```

Outside an interactive session: `claude plugin marketplace add anilsoylu/famiglia-agent-skills`, then
`claude plugin install famiglia@famiglia`.

### Codex plugin

```bash
codex plugin marketplace add anilsoylu/famiglia-agent-skills
```

Then run `/plugins` inside Codex and pick **famiglia**.

Copy by hand and updating: [docs/guide.md](docs/guide.md#copy-by-hand).

## Try it

Just talk. The right skill picks itself up. You can also call one directly with `/name`.

| You say | What runs |
|---|---|
| "let's build team invites" | `dev-flow` → plan: risk review, "what if the server dies / scales" check, a plan file for approval |
| "ready to commit" / `/commit-gate` | `/perf` → `/optimize` → `/security-audit` on the diff, one go/no-go report. Never commits |
| "open a PR" / `/cpr` | `clean` → `pr-update`, ends with the PR link |
| "merge to master" | `dev-flow` → merge: `/cpr`, then waits for green checks, merges and pulls |
| "start SEO for mysite.com" | `seo-agency` → onboarding: asks the stage and your data sources, sets up `agency/` in your project |
| "write a page for <keyword>" | brief → write → fresh-context review → ship list |
| "fix this text, it reads like AI" | `no-tropes` or `humanizer` |
| "why aren't users staying or paying?" | `product-growth-audit`: read-only audit of activation, retention and paid conversion, ends in a prioritized plan |

All the tables (code, SEO, writing, growth): [docs/guide.md](docs/guide.md#use).

## What's inside

famiglia is eleven skills of its own (`dev-flow`, `review`, `commit-gate`, `optimize`, `ci-speed`, `suck-codebase`,
`find-state-machines`, `papercut`, `seo-agency`, `product-growth-audit`, `kickoff`) plus the best
skills they hand work to, bundled unchanged from their authors. `kickoff` can also install subagents (Claude Code, Codex,
OpenCode) and two hooks (Claude Code only). The full list is in [docs/skills.md](docs/skills.md); how it all fits together is in
[docs/guide.md](docs/guide.md).

## Contributing

Issues and PRs are welcome. [AGENTS.md](AGENTS.md) explains the layout, the scripts and the evals. In short: edit our
eleven skills directly; never edit a bundled one, bump its pin in `vendor.json` instead. `scripts/check-refs.py` lints
our own skills: numbered steps, an `## If something fails` table, a description of at most 60 words, and a SKILL.md
under 500 lines.

## Credits

The bundled skills are byte-for-byte copies from their authors, pinned in `vendor.json`. The full list and licenses
are in [docs/skills.md](docs/skills.md#credits).

## License

famiglia's own code and skills are [Apache-2.0](LICENSE). Bundled skills keep their own licenses.
