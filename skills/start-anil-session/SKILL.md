---
name: start-anil-session
description: Start a work session in a project with Anil's rules (Turkish chat, English repo, anilsoylu commits, subagents for larger code work, local Docker tests, gate → cpr → merge), wired into CLAUDE.md and AGENTS.md so they survive /clear, and install his subagent roster.
disable-model-invocation: true
allowed-tools: Bash(bash ${CLAUDE_SKILL_DIR}/scripts/env-check.sh)
metadata:
  version: 0.8.0
---

# Start Anil session

Set up the current project so Anil's working rules apply now and in every later session, then report the environment
in Turkish. The rules live in one file, `references/rules.md` next to this skill. Read it now and follow it for the
rest of this session.

A skill's text disappears from context on `/clear`; `CLAUDE.md` is reloaded every time. That is why step 2 links the
rules file from the project's `CLAUDE.md` instead of relying on this message.

## 1. Find the project

`scripts/env-check.sh` runs the fixed checks of steps 1 and 5 and prints one `key: value` report. If an `ENV-CHECK`
block appears below, use it. Otherwise run `bash <this skill's folder>/scripts/env-check.sh` from the project
directory and use its output.

!`bash ${CLAUDE_SKILL_DIR}/scripts/env-check.sh || true`

- Project root: the `repo:` line. `not a git repo`: use the current directory, still do steps 2 to 5, skip the git
  rows, and say in the report that commits and PRs need `git init` and a remote. `git is not runnable here`: report
  that as ✗ instead; it is not the same as a missing repo.
- Default branch: `default-branch:` (gh first, then `origin/HEAD`, `init.defaultBranch`, else `main`).
- Remote: `remote:`. `none` means `/cpr` and merge can't run yet; put that in the notes.

## 2. Wire the rules into CLAUDE.md and AGENTS.md

The project-root `CLAUDE.md` must end up with exactly one copy of this block:

```
<!-- start-anil-session:begin -->
@~/.claude/skills/start-anil-session/references/rules.md
<!-- start-anil-session:end -->
```

- File missing: create it with the block.
- Block missing: append it after a blank line (add a trailing newline to the file first if it lacks one). Leave all
  other content untouched.
- Block present but different, or present more than once: replace them with the single block above.
- Block present and identical: nothing to do.

Do the same for the project-root `AGENTS.md`, read by Codex, Cursor and other agents. `AGENTS.md` has no `@` imports,
so its block holds a plain path reference instead, with the same markers and the same create, append, replace rules:

```
<!-- start-anil-session:begin -->
Follow the working rules in `~/.claude/skills/start-anil-session/references/rules.md`.
<!-- start-anil-session:end -->
```

These are small config edits, so do them directly rather than through a subagent. They go into the next commit; the
reference resolves only on Anil's machine and is ignored for other contributors.

## 3. Install the agents

The roster has seven agents. The `references/agents/` folder next to this
skill holds six of them (`worker`, `tester`, `explorer`, `reader`, `researcher`, `writer`). The seventh, `reviewer`, comes from
the sibling `review` skill: `<skills-dir>/review/reviewer.md` (for a Claude Code user install,
`~/.claude/skills/review/reviewer.md`). `/review` spawns an agent named `reviewer` with that contract, so the installed
one must be the same file. `rules.md` routes work to them.

**Claude Code:**

- Run `mkdir -p ~/.claude/agents`.
- For each file in `references/agents/`, copy it to `~/.claude/agents/<same file name>` only if that path does not
  exist. Use a no-clobber copy such as `cp -n`.
- Copy the `review` skill's reviewer file to `~/.claude/agents/reviewer.md` the same way. If the `review` skill is not
  installed, skip it and say so in the report.
- Never overwrite or merge an existing file without the user's yes, even if it differs. The user's copy wins.
- Note which files you installed and which were already present, for the report. For a present file that differs from
  this skill's copy (`cmp -s`), say so in the report and offer to replace it; replace it only on the user's yes.

**Codex:** run `python3 <this skill's folder>/scripts/install-agents.py --target codex`. It converts the same files to
`~/.codex/agents/<name>.toml`. Small agents (`reader`, `writer`) use the Codex small model; the rest inherit the
session's model. `worker` and `explorer` replace Codex's built-in agents of the same name.

**OpenCode:** run `python3 <this skill's folder>/scripts/install-agents.py --target opencode`. On the first run it
prints `needs-models` and exits 2. Then run `opencode models`, ask the user one question per tier with those models as
the options plus "inherit" (small: `reader`, `writer`; medium: `worker`, `tester`, `explorer`, `researcher`; large:
`reviewer`), and rerun with `--models small=<id>,medium=<id>,large=<id>`. The choice is saved, so later runs don't
ask.

**Cursor:** it reads `~/.claude/agents/` as well, so the Claude Code step covers it.

For every target the script leaves a file that differs alone and reports it as `differs`; offer `--update` and pass
it only on the user's yes. Do this directly rather than through a subagent, like the `CLAUDE.md` edit. Newly
installed agents may only appear after a reload or in a new session.

## 4. Install the hooks

Claude Code only; other agents skip this step and the report says hooks are Claude Code only. Two rules in `rules.md`
get a hook that enforces them, because markdown alone doesn't guarantee them:

- `hooks/guard.py` (PreToolUse, Bash) denies `git commit` on the default branch, and migration, seed or schema-push
  commands whose database host isn't `localhost`, `127.0.0.1`, `::1` or a compose service, and asks the user when it
  can't resolve the host. It shows only the host. It asks the user before a `git push` that forces, deletes or
  mirrors, wherever the flag sits, because an allow rule such as `Bash(git push:*)` would pass it without a prompt.
- `hooks/stop-check.py` (Stop) notices a feature branch left with uncommitted changes or unpushed commits. It starts in
  observe mode: it logs to `~/.claude/hooks/famiglia/stop-observe.jsonl` and never blocks. It also reads the
  session's context size and, past 150k tokens, shows the user one line per 50k step: `/clear` when the work is
  finished, `/compact` when it isn't.
- Both are best effort, a tripwire and not a sandbox; the real protection stays in `rules.md` and local-only
  database credentials.

Steps:

1. Run `python3 <this skill's folder>/scripts/install-hooks.py --dry-run`. It prints what it would copy to
   `~/.claude/hooks/famiglia/` and the diff for `~/.claude/settings.json`. "Nothing to do" means they are already
   installed; skip the rest of this step.
2. Show the user that plan and ask one question: install the hooks? (AskUserQuestion in Claude Code.)
3. On yes, run it without `--dry-run`. It only adds handlers, never removes or reorders existing ones, and writes
   `settings.json.bak` first. On no, skip and note it.
4. Tell the user how to move past observe mode: `python3 ~/.claude/hooks/famiglia/stop-check.py --report` shows how
   often stops were flagged and why. Once the log looks right, add `--enforce` to the Stop hook's command in
   `~/.claude/settings.json`; it then blocks a flagged stop once and asks to run `/dev-flow` or say what remains.

## 5. Check the environment

The `ENV-CHECK` block from step 1 holds the results. Fix only what the "If wrong" column says to fix; everything else
is reported. A line the block lacks (the script failed, or it couldn't run) is checked by hand with the commands in
`scripts/env-check.sh`.

| Check | Lines | If wrong |
|---|---|---|
| GitHub account | `gh-active:`, `gh-accounts:` | `gh auth switch -u anilsoylu`; if that account isn't in `gh-accounts:`, tell the user to run `gh auth login` |
| Git author | `git-author:` (effective), `git-author-global:` | Name isn't `anilsoylu`: if the global identity is `anilsoylu`, set repo-local name and email from it; otherwise ask the user |
| Branch | `branch:`, `on-default-branch:` | On the default branch: first task starts on a new kebab-case feature branch (note) |
| Docker | `docker:`, `compose:` (each service and its state) | Report; start services only when a test needs them |
| Test database | `db:` (file, key, host only, `local` / `REMOTE` / `unresolved variable`, `template`) | `REMOTE` in a non-template file the tests use: ⚠ in the report plus a note that tests, migrations and seeds stay blocked until it points at local Docker; offer to switch it to the compose DB service. `unresolved variable`: find where the value comes from before calling it local. Never print credentials |
| Tracked secrets | `tracked-env:`, `gitignore-env:` | Note it as a security risk; don't untrack or rewrite history without the user's yes |
| Stack | `node:`, `python:`, `go:` (installed or lockfile versions, `(range)` when only the manifest has one), `compose-images:`, `stack-files:` | Report main frameworks and services with versions, used later for docs research. For an ecosystem the script only lists in `stack-files:`, read its lockfile |

## 6. Report in Turkish

Use ✓ for OK, ✗ for missing or failed, ⚠ for works but risky. Then a notes list for anything that needs attention
(only include notes that apply), then ask what to work on.

```
Oturum hazır: <repo> (<current branch>, default: <default branch>)
<✓|✗> GitHub: <active account>
<✓|✗> Git author: <name> <email>
<✓|✗|⚠> Docker: <daemon state>; <compose services and their state>
<✓|⚠> Test DB: <host>
Stack: <framework@version, ...>; servisler: <postgres:17, ...>
CLAUDE.md: kurallar bağlandı | zaten bağlı | güncellendi
AGENTS.md: kurallar bağlandı | zaten bağlı | güncellendi
Ajanlar (<araç>): kuruldu <list> | mevcut, dokunulmadı <list> | eski sürüm, güncellensin mi? <list>
Hook'lar: kuruldu (gözlem modu) | zaten kurulu | atlandı | yalnızca Claude Code

Notlar:
- <default branch note, remote missing, non-local DB, tracked secrets, CLAUDE.md/AGENTS.md change goes into next commit>

Ne üzerinde çalışalım?
```

## If something fails

| Failure | Fix |
|---|---|
| No `ENV-CHECK` block, or it shows the literal `!` line | Run `bash <this skill's folder>/scripts/env-check.sh` by hand from the project directory. |
| `git is not runnable here` | Report git as ✗, still wire `CLAUDE.md` and `AGENTS.md` and install the agents, and skip the git rows. |
| `db:` shows a `REMOTE` host the tests use | Stop and ask before any test, migration or seed; offer to point it at the compose DB service. |
| `scripts/install-hooks.py` says `~/.claude/settings.json` is not valid JSON | Stop the hook step and report the error; never overwrite the file. The user fixes it, then rerun. |
| `python3` is missing | Skip the hooks and say so in the report; the rules still apply as written. |
| `scripts/install-agents.py` exits 2 with `needs-models` | Ask the user for the three OpenCode tiers, then rerun with `--models`. |
| `opencode models` fails or lists nothing | Rerun with `--models small=inherit,medium=inherit,large=inherit` and note that every agent uses the session's model. |
| `gh` is missing or not logged in | Report GitHub as ✗ and tell the user to run `gh auth login`; `/cpr` and merge wait until then. |

From here on, plan in the main thread and hand work to the agents as `rules.md` routes them.
