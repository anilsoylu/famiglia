#!/usr/bin/env python3
"""Lint the skills in skills/: frontmatter is valid and fits the Agent Skills spec (agentskills.io), and every file a
skill's markdown points to exists.

A reference is any `backticked` token ending in .md, .py, .sh, .json or a trailing / . It resolves against the skill dir,
then the skill's references/ dir, then the file's own dir. Vendored skills (vendor.json) only get the frontmatter check,
and a spec miss there is a warning: they stay byte-for-byte upstream.

Our own skills must also have numbered steps (a `1.` list item, `## 1.` heading or `**1.` label), a
`## If something fails` section with a failure -> fix table, a description of at most 60 words, and a SKILL.md under 500
lines.
"""
import json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NAME = re.compile(r"^(?=.{1,64}$)[a-z0-9]+(-[a-z0-9]+)*$")
REF = re.compile(r"`([\w./-]+\.(?:md|py|sh|json|mjs|cjs)|[\w./-]+/)`")
STEPS = re.compile(r"^\s*(?:#+ |\*\*)?1\.\s", re.M)
FAILS = re.compile(r"^## If something fails\n(.*?)(?=^## |\Z)", re.M | re.S)
IGNORE = {"AGENCY.md", "CLIENT.md", "HANDOFF.md", "LEDGER.md", "LINKS.md", "TECH.md", "REPORT.md", "STRATEGY.md",
          "SITE.md", "RULES.md", "CLAUDE.md", "geo.md", "keywords.md", "agency/", "docs/", "plans/", "briefs/", "pages/", "data/", "scratch/",
          "artifacts/", "README.md", "SKILL.md", "CONTRIBUTING.md", "AGENTS.md", "CODING_STANDARDS.md", "package.json", "app.json",
          "tsconfig.json", "package-lock.json", ".oxfmtrc.json", "target/"}


def frontmatter(p: Path) -> dict:
    m = re.match(r"^---\n(.*?)\n---\n", p.read_text(), re.S)
    if not m:
        return {}
    out, key = {}, None
    for line in m.group(1).splitlines():
        if re.match(r"^\w[\w-]*:", line):
            key, _, val = line.partition(":")
            out[key] = val.strip()
        elif key:
            out[key] += " " + line.strip()
    return out


def yaml_errors(p: Path) -> list:
    """Top-level frontmatter values a YAML parser rejects. A plain (unquoted) scalar can't hold ': ' or ' #', and
    the skills CLI skips a skill whose frontmatter doesn't parse."""
    m = re.match(r"^---\n(.*?)\n---\n", p.read_text(), re.S)
    out = []
    for line in (m.group(1).splitlines() if m else []):
        key, sep, val = line.partition(": ")
        val = val.strip()
        if not sep or not re.match(r"^\w[\w-]*$", key) or not val or val[0] in "\"'>|[{&*!":
            continue
        if ": " in val or val.endswith(":") or " #" in val:
            out.append(f"frontmatter {key!r} has ': ' or ' #' in an unquoted value; quote it or reword")
    return out


def main() -> int:
    vendored = {n for s in json.loads((ROOT / "vendor.json").read_text())["sources"] for n in s["skills"]}
    errors, warnings = [], []
    for skill in sorted(p for p in (ROOT / "skills").iterdir() if p.is_dir()):
        sk = skill / "SKILL.md"
        if not sk.exists():
            errors.append(f"{skill.name}: no SKILL.md"); continue
        fm = frontmatter(sk)
        (warnings if skill.name in vendored else errors).extend(f"{skill.name}: {e}" for e in yaml_errors(sk))
        if fm.get("name") != skill.name:
            errors.append(f"{skill.name}: frontmatter name is {fm.get('name')!r}")
        desc = fm.get("description", "").strip("\"'>|- ")
        if len(desc) < 40:
            errors.append(f"{skill.name}: description missing or too short")
        spec = [m for ok, m in ((NAME.match(skill.name), "name must be 1-64 lowercase letters, digits or hyphens"),
                                (len(desc) <= 1024, f"description is {len(desc)} chars, spec max is 1024")) if not ok]
        if skill.name in vendored:
            warnings += [f"{skill.name}: {m}" for m in spec]
            continue
        errors += [f"{skill.name}: {m}" for m in spec]
        text = sk.read_text()
        lines, words = text.count("\n"), len(desc.split())
        fails = FAILS.search(text)
        errors += [f"{skill.name}: {m}" for ok, m in (
            (fails and re.search(r"^\|", fails.group(1), re.M), "no `## If something fails` section with a table"),
            (lines < 500, f"SKILL.md is {lines} lines, max is 499"),
            (words <= 60, f"description is {words} words, max is 60"),
            (STEPS.search(text), "no numbered steps")) if not ok]
        for md in skill.rglob("*.md"):
            if "evals" in md.parts:
                continue
            for ref in set(REF.findall(md.read_text())):
                if ref in IGNORE or "<" in ref or ref.startswith(("http", "~", "/", "sources/seo-prompt/", "sources/code-prompt/")) or "YYYY" in ref:
                    continue
                if not any((base / ref).exists() for base in (skill, skill / "references", md.parent)):
                    errors.append(f"{md.relative_to(ROOT)}: missing `{ref}`")
    for w in warnings:
        print("WARN", w)
    for e in errors:
        print("FAIL", e)
    print("ok" if not errors else f"{len(errors)} problem(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
