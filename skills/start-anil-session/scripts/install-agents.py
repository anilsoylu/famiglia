#!/usr/bin/env python3
"""Install the Claude Code agent roster into Codex or OpenCode.

The source of truth stays the Claude Code files: references/agents/*.md plus the review skill's reviewer.md. Each one
is converted to the target's format:

- Codex: ~/.codex/agents/<name>.toml (CODEX_HOME is honored). Codex has no per-agent tool list, so an agent without
  Write, Edit or Bash gets a read-only line in its instructions. Small agents use the Codex small model; the others
  inherit the session's model.
- OpenCode: ~/.config/opencode/agents/<name>.md (XDG_CONFIG_HOME is honored), `mode: subagent`, with a `permissions`
  list built from the agent's tools. Models come from --models, or from the choice saved by an earlier run. With
  neither, the script prints the tiers to choose and exits 2, so the caller can ask the user.

Model tiers come from each agent's Claude `model:` field: haiku = small, sonnet = medium, opus = large.

An existing file that differs is reported and left alone unless --update is given. Writes nothing with --dry-run.

Usage: python3 install-agents.py --target codex|opencode [--models small=ID,medium=ID,large=ID|inherit] [--update]
                                 [--dry-run]
"""
import argparse, json, os, sys
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
SOURCES = sorted((SKILL / "references" / "agents").glob("*.md")) + [SKILL.parent / "review" / "reviewer.md"]
TIERS = {"haiku": "small", "sonnet": "medium", "opus": "large"}
CODEX_MODELS = {"small": "gpt-6-luna", "medium": None, "large": None}  # None: inherit the session's model
WRITE_TOOLS = {"Write", "Edit", "Bash"}
OPENCODE_ACTIONS = {"Read": "read", "Grep": "grep", "Glob": "glob", "Write": "edit", "Edit": "edit", "Bash": "shell",
                    "WebFetch": "webfetch", "WebSearch": "websearch", "Skill": "skill"}
READ_ONLY = "You are read-only: never create, edit or delete files, and run no command that changes state."


def parse(path):
    """(frontmatter dict, body) of a Claude Code agent file."""
    text = path.read_text()
    _, head, body = text.split("---\n", 2)
    meta = {}
    for line in head.splitlines():
        key, _, value = line.partition(":")
        meta[key.strip()] = value.strip()
    meta["tools"] = [t.strip() for t in meta.get("tools", "").split(",") if t.strip()]
    return meta, body.strip().replace("`CLAUDE.md`", "`AGENTS.md`")


def codex_file(meta, body):
    model = CODEX_MODELS[TIERS.get(meta.get("model"), "medium")]
    if not WRITE_TOOLS & set(meta["tools"]):
        body = f"{READ_ONLY}\n\n{body}"
    lines = [f"name = {json.dumps(meta['name'])}", f"description = {json.dumps(meta['description'])}"]
    if model:
        lines.append(f"model = {json.dumps(model)}")
    if meta.get("effort"):
        lines.append(f"model_reasoning_effort = {json.dumps(meta['effort'])}")
    lines.append(f"developer_instructions = '''\n{body}\n'''")
    return "\n".join(lines) + "\n"


def opencode_file(meta, body, models):
    rules = [("*", "*", "deny")]  # last matching rule wins, so the broad deny goes first
    for action in dict.fromkeys(OPENCODE_ACTIONS[t] for t in meta["tools"] if t in OPENCODE_ACTIONS):
        rules.append((action, "*", "allow"))
    if "read" in [r[0] for r in rules]:  # same .env handling as OpenCode's built-in agents
        rules += [("read", "*.env", "ask"), ("read", "*.env.*", "ask"), ("read", "*.env.example", "allow")]
    lines = ["---", f"description: {json.dumps(meta['description'])}", "mode: subagent"]
    model = models.get(TIERS.get(meta.get("model"), "medium"))
    if model and model != "inherit":
        lines.append(f"model: {json.dumps(model)}")
    lines.append("permissions:")
    lines += [f"  - {{action: {json.dumps(a)}, resource: {json.dumps(r)}, effect: {e}}}" for a, r, e in rules]
    return "\n".join(lines + ["---", "", body]) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", choices=("codex", "opencode"), required=True)
    ap.add_argument("--models", help="small=ID,medium=ID,large=ID; a value of 'inherit' keeps the session's model")
    ap.add_argument("--update", action="store_true", help="replace installed files that differ")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    saved = None
    if args.target == "codex":
        dest = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex") / "agents"
        ext, models = "toml", None
    else:
        config = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "opencode"
        dest, ext = config / "agents", "md"
        saved = config / "famiglia-models.json"
        if args.models:
            models = dict(pair.split("=", 1) for pair in args.models.split(","))
            missing = {"small", "medium", "large"} - models.keys()
            if missing:
                print(f"error: --models lacks {', '.join(sorted(missing))}")
                return 1
        elif saved.exists():
            models = json.loads(saved.read_text())
        else:
            print("needs-models: small (reader, writer), medium (worker, tester, explorer, researcher), "
                  "large (reviewer). Ask the user, using `opencode models` for the choices, then rerun with "
                  "--models small=ID,medium=ID,large=ID (a value may be 'inherit').")
            return 2

    plan = []
    for src in SOURCES:
        if not src.exists():
            print(f"skip {src.stem}: {src} not found")
            continue
        meta, body = parse(src)
        text = codex_file(meta, body) if args.target == "codex" else opencode_file(meta, body, models)
        path = dest / f"{meta['name']}.{ext}"
        if not path.exists():
            plan.append((path, text, "install"))
        elif path.read_text() == text:
            print(f"same {path}")
        elif args.update:
            plan.append((path, text, "update"))
        else:
            print(f"differs {path} (left alone; rerun with --update to replace it)")
    for path, _, verb in plan:
        print(f"{verb} {path}")
    if args.dry_run:
        print("dry run: nothing written")
        return 0
    dest.mkdir(parents=True, exist_ok=True)
    for path, text, _ in plan:
        path.write_text(text)
    if saved and args.models:
        saved.write_text(json.dumps(models, indent=2) + "\n")
    print("done")
    return 0


if __name__ == "__main__":
    sys.exit(main())
