#!/usr/bin/env python3
"""PreToolUse hook (Bash) that enforces two rules from rules.md that markdown alone can't guarantee.

- `git commit` on the repo's default branch is denied.
- Migration, seed and schema-push commands are denied unless the database host is local: `localhost`, `127.0.0.1`,
  `::1` or a docker-compose service name. The reason names only the host, never the URL or a password.

Reads the hook JSON on stdin. Prints a deny decision on stdout or nothing (no decision). Always exits 0, so a bug here
never breaks the session; when unsure, it allows.

Usage (from ~/.claude/settings.json): python3 ~/.claude/hooks/famiglia/guard.py
"""
import re, sys

# Fast path: most Bash calls match nothing, so exit before the heavier imports (about 11 ms saved per call).
FAST = re.compile(r"commit|migrat|seed|db[:\s]|push|alembic|schema:")
RAW = sys.stdin.buffer.read().decode(errors="replace") if __name__ == "__main__" else ""
if __name__ == "__main__" and not FAST.search(RAW):
    sys.exit(0)

import json, os, shlex, subprocess
from pathlib import Path
from urllib.parse import urlsplit

SPLIT = re.compile(r"&&|\|\||[;|&\n]")
ASSIGN = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
MIGRATION = re.compile(
    r"\bprisma\s+(migrate\s+(dev|deploy|reset)|db\s+(push|seed|execute))\b"
    r"|\bdrizzle-kit\s+(push|migrate)\b"
    r"|\balembic\b.*\b(upgrade|downgrade)\b"
    r"|\b(rails|rake)\s+db:(migrate|seed|setup|reset|rollback|drop|schema:load|prepare)\b"
    r"|\bknex\b.*\b(migrate:(latest|up|down|rollback)|seed:run)\b"
    r"|\bsequelize(-cli)?\b.*\bdb:(migrate|seed)"
    r"|\btypeorm[\w-]*\b.*\b(migration:(run|revert)|schema:(sync|drop))\b"
    r"|\bmanage\.py\s+(migrate|loaddata|flush)\b"
    r"|\bsupabase\s+db\s+(push|reset)\b")
SCRIPT = re.compile(r"\b(npm|pnpm|yarn|bun)\s+(?:(run|run-script)\s+)?([\w:.-]+)")
DB_KEYS = ("DATABASE_URL", "POSTGRES_URL", "DB_HOST")
LOCAL = {"localhost", "127.0.0.1", "::1"}
COMPOSE_FILES = ("compose.yaml", "compose.yml", "docker-compose.yaml", "docker-compose.yml")
REASON_BRANCH = "Commit on a feature branch; rules.md: never on the default branch."
REASON_DB = "rules.md: migrations run against local Docker only; ask the user."


def git(cwd, *args):
    r = subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, text=True, timeout=3)
    return r.stdout.strip() if r.returncode == 0 else ""


def deny(reason):
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                             "permissionDecisionReason": reason}}))


def tokens(segment):
    try:
        return shlex.split(segment.strip().strip("()"))
    except ValueError:
        return segment.split()


def resolve(base, path):
    return (Path(base) / os.path.expanduser(path)).resolve() if base else None


def default_branch_commit(cwd, words):
    """Directory of a `git commit` that would land on the default branch, else None."""
    if not cwd or not words or Path(words[0]).name != "git":
        return None
    i = 1
    while i < len(words) and words[i].startswith("-"):
        if words[i] == "-C" and i + 1 < len(words):
            cwd, i = resolve(cwd, words[i + 1]), i + 2
        elif words[i] == "-c":
            i += 2
        elif words[i].startswith(("--git-dir", "--work-tree")):
            return None  # unusual layout: allow
        else:
            i += 1
    if i >= len(words) or words[i] != "commit" or not Path(cwd).is_dir():
        return None
    branch = git(cwd, "symbolic-ref", "--short", "HEAD")
    if not branch or not git(cwd, "rev-parse", "--verify", "-q", "HEAD"):
        return None  # detached HEAD or the repo's first commit
    default = git(cwd, "symbolic-ref", "--short", "refs/remotes/origin/HEAD").removeprefix("origin/")
    return cwd if branch == default or not default and branch in ("main", "master") else None


def is_migration(segment):
    if MIGRATION.search(segment):
        return True
    m = SCRIPT.search(segment)
    if not m or m.group(1) == "npm" and not m.group(2):
        return False
    name = m.group(3)
    return bool(re.search(r"migrat|seed", name) or name.startswith("db:"))


def env_value(cwd):
    for name in (".env.local", ".env"):
        try:
            lines = (Path(cwd) / name).read_text(errors="replace").splitlines()
        except OSError:
            continue
        found = {}
        for line in lines:
            m = re.match(r"\s*(?:export\s+)?([A-Z_]+)\s*=\s*(.*)", line)
            if m and m.group(1) in DB_KEYS and m.group(1) not in found:
                found[m.group(1)] = m.group(2).split(" #")[0].strip().strip("'\"")
        for key in DB_KEYS:
            if key in found:
                return key, found[key]
    return None, None


def host_of(key, value):
    """(host, is_local_file). Host is None when it can't be resolved."""
    if not value or "${" in value or value.startswith("$"):
        return None, False
    if key == "DB_HOST":
        return value, False
    parts = urlsplit(value)
    if parts.scheme in ("file", "sqlite"):
        return "local file", True
    try:
        return parts.hostname, False
    except ValueError:
        return None, False


def compose_services(cwd):
    names, d = set(), Path(cwd)
    for d in [d, *d.parents]:
        for f in COMPOSE_FILES:
            try:
                lines = (d / f).read_text(errors="replace").splitlines()
            except OSError:
                continue
            inside, indent = False, None
            for line in lines:
                if not line.strip() or line.lstrip().startswith("#"):
                    continue
                n = len(line) - len(line.lstrip())
                if n == 0:
                    inside = line.startswith("services:")
                elif inside:
                    indent = indent or n
                    if n == indent:
                        names.add(line.strip().split(":")[0].strip("'\""))
        if (d / ".git").exists():
            break
    return names


def check_db(cwd, segment, inline):
    words = tokens(segment)
    if re.search(r"\bsupabase\s+db\b", segment):
        if "--local" in words:
            return None
        url = next((w.split("=", 1)[1] for w in words if w.startswith("--db-url=")), None)
        if url is None and "--db-url" in words and words.index("--db-url") + 1 < len(words):
            url = words[words.index("--db-url") + 1]
        if url is None:
            return f"Target is the linked Supabase project, not local Docker. {REASON_DB}"
        key, value = "DATABASE_URL", url
    else:
        key = next((k for k in DB_KEYS if k in inline), None)
        value = inline.get(key)
        if key is None:
            key = next((k for k in DB_KEYS if os.environ.get(k)), None)
            value = os.environ.get(key) if key else None
        if key is None and cwd:
            key, value = env_value(cwd)
    host, local_file = host_of(key, value)
    if local_file or host and (host.lower() in LOCAL or cwd and host in compose_services(cwd)):
        return None
    if not host:
        return f"Could not resolve the database host ({key or 'no DATABASE_URL'}). {REASON_DB}"
    return f"Database host '{host}' is not local Docker. {REASON_DB}"


def main():
    data = json.loads(RAW)
    command = (data.get("tool_input") or {}).get("command") or ""
    cwd = resolve(data.get("cwd") or os.getcwd(), ".")
    inline = {}
    for segment in SPLIT.split(command):
        words = tokens(segment)
        while words and (ASSIGN.match(words[0]) or words[0] in ("env", "export")):
            if ASSIGN.match(words[0]) and words[0].split("=", 1)[0] in DB_KEYS:
                k, v = words[0].split("=", 1)
                inline[k] = v
            words = words[1:]
        if words and words[0] == "cd":
            target = words[1] if len(words) > 1 else "~"
            cwd = None if target == "-" else resolve(cwd, target)
            continue
        if default_branch_commit(cwd, words):
            return deny(REASON_BRANCH)
        if is_migration(segment):
            reason = check_db(cwd, segment, inline)
            if reason:
                return deny(reason)
        if "<<" in segment:
            return  # a heredoc body follows: its lines are text, not commands


if __name__ == "__main__":
    try:
        main()
    except Exception:  # never break the session; no output means no decision
        pass
    sys.exit(0)
