#!/usr/bin/env python3
"""Stop hook that notices unfinished work: a feature branch with uncommitted tracked changes or unpushed commits.

Observe mode (default) appends one JSON line per finding to ~/.claude/hooks/famiglia/stop-observe.jsonl and lets the
stop happen. With --enforce it blocks the stop once and asks to finish with /dev-flow or say what remains. Local git
only, no network. Always exits 0, so a bug here never breaks the session.

Usage (from ~/.claude/settings.json): python3 ~/.claude/hooks/famiglia/stop-check.py [--enforce]
       python3 stop-check.py --report   # counts by reason from the observe log
"""
import json, subprocess, sys, time
from collections import Counter
from pathlib import Path

LOG = Path.home() / ".claude" / "hooks" / "famiglia" / "stop-observe.jsonl"


def git(cwd, *args):
    r = subprocess.run(["git", "-C", cwd, *args], capture_output=True, text=True, timeout=3)
    return r.stdout.strip() if r.returncode == 0 else ""


def unfinished(cwd):
    """(repo, branch, reason keys, reason text), or None when there is nothing to flag."""
    root = git(cwd, "rev-parse", "--show-toplevel")
    branch = root and git(root, "symbolic-ref", "--short", "HEAD")
    if not branch:
        return None
    default = git(root, "symbolic-ref", "--short", "refs/remotes/origin/HEAD").removeprefix("origin/")
    if branch == default or not default and branch in ("main", "master"):
        return None
    keys, text = [], []
    if git(root, "-c", "core.fsmonitor=false", "status", "--porcelain", "--untracked-files=no"):
        keys.append("uncommitted")
        text.append("uncommitted changes")
    if git(root, "rev-parse", "--abbrev-ref", "@{upstream}"):
        ahead = git(root, "rev-list", "--count", "@{upstream}..HEAD")
        if ahead not in ("", "0"):
            keys.append("unpushed")
            text.append(f"{ahead} unpushed commit(s)")
    elif not git(root, "config", f"branch.{branch}.merge"):  # an upstream that is gone was merged and deleted
        base = next((b for b in (f"origin/{default}", default, "origin/main", "origin/master", "main", "master")
                     if b and git(root, "rev-parse", "--verify", "-q", b)), None)
        ahead = base and git(root, "rev-list", "--count", f"{base}..HEAD")
        if ahead not in (None, "", "0"):
            keys.append("no-upstream")
            text.append(f"{ahead} commit(s) on a branch with no upstream")
    return (Path(root).name, branch, keys, "; ".join(text)) if keys else None


def report():
    try:
        lines = [line for line in LOG.read_text(errors="replace").splitlines() if line.strip()]
    except OSError:
        print(f"No observe log yet: {LOG}")
        return
    rows = []
    for line in lines:
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if isinstance(row, dict):
            rows.append(row)
    print(f"stops flagged: {len(rows)} ({LOG})")
    if len(rows) < len(lines):
        print(f"skipped {len(lines) - len(rows)} unreadable line(s)")
    for title, counts in (("by reason", Counter(k for r in rows for k in r.get("reason", "").split("+"))),
                          ("by repo", Counter(r.get("repo", "?") for r in rows))):
        print(f"{title}:")
        for name, n in counts.most_common():
            print(f"  {n:5}  {name}")


def main():
    if "--report" in sys.argv:
        return report()
    data = json.loads(sys.stdin.read())
    if data.get("stop_hook_active") or not data.get("cwd"):
        return
    found = unfinished(data["cwd"])
    if not found:
        return
    repo, branch, keys, text = found
    enforce = "--enforce" in sys.argv
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with LOG.open("a") as f:
        f.write(json.dumps({"ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "repo": repo, "branch": branch,
                            "reason": "+".join(keys), "mode": "enforce" if enforce else "observe"}) + "\n")
    if enforce:
        print(json.dumps({"decision": "block", "reason": f"Unfinished work on {branch}: {text}. If this unit of work "
                                                         "is done, run /dev-flow; otherwise say what remains."}))


if __name__ == "__main__":
    try:
        main()
    except Exception:  # never break the session; no output lets the stop happen
        pass
    sys.exit(0)
