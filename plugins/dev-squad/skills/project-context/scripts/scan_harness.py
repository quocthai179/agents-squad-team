#!/usr/bin/env python3
"""scan_harness — inventory a project's own AI harness so the dev-squad can adopt it (stdlib only, read-only).

Finds the instructions, rules and agents a project already gives to Claude Code or other coding assistants:
  - instruction files: CLAUDE.md (any depth), AGENTS.md (any depth), GEMINI.md, .github/copilot-instructions.md,
    .github/instructions/*.instructions.md, .cursorrules, .cursor/rules/, .windsurfrules, .windsurf/rules/,
    .clinerules, CONVENTIONS.md, .junie/guidelines.md, CONTRIBUTING.md
  - the project's Claude Code harness: .claude/agents, .claude/commands, .claude/skills, .claude/rules,
    hook events in .claude/settings.json, MCP server names in .mcp.json
  - process files: PR/MR templates, CODEOWNERS, CI configs
  - project commands: package.json scripts, Makefile targets, justfile recipes
  - conflict hints: lines that may clash with the squad's safety rules (pushing, skipping review or hooks, ...)

It never prints file bodies, hook commands, permission rules or MCP env values: only paths, sizes, hashes,
headings, agent frontmatter (name, description, tools, model) and script/target names.

Modes:
  python scan_harness.py --json .squad/tmp/harness.json            # inventory
  python scan_harness.py --draft .squad/project                    # also write PROJECT.draft.md + agents.draft.md
  python scan_harness.py --lock-out .squad/project/sources.lock.json  # record the sources the pack was built from
  python scan_harness.py --check .squad/project/sources.lock.json  # exit 1 if sources changed, vanished or appeared
"""

import argparse
import datetime
import fnmatch
import hashlib
import json
import os
import re
import sys

SKIP_DIRS = {"node_modules", ".git", ".hg", ".svn", ".squad", "dist", "build", "out", "target", "vendor", ".venv",
             "venv", "__pycache__", ".next", ".nuxt", ".turbo", ".gradle", ".idea", "coverage", ".tox", ".mypy_cache",
             ".pytest_cache", "site-packages", "bower_components", ".terraform"}
MAX_DEPTH = 12
MAX_HEADINGS = 25
MAX_BYTES_READ = 512 * 1024

# (kind, glob relative to the repo root). "**/" means: at any depth, outside SKIP_DIRS.
SOURCES = [
    ("instructions", "**/CLAUDE.md"),
    ("instructions", ".claude/CLAUDE.md"),
    ("instructions", "**/AGENTS.md"),
    ("instructions", "GEMINI.md"),
    ("instructions", ".github/copilot-instructions.md"),
    ("instructions", ".github/instructions/*.instructions.md"),
    ("instructions", ".cursorrules"),
    ("instructions", ".cursor/rules/**"),
    ("instructions", ".windsurfrules"),
    ("instructions", ".windsurf/rules/**"),
    ("instructions", ".clinerules"),
    ("instructions", ".clinerules/**"),
    ("instructions", "CONVENTIONS.md"),
    ("instructions", ".junie/guidelines.md"),
    ("process", "CONTRIBUTING.md"),
    ("process", ".github/CONTRIBUTING.md"),
    ("process", "docs/CONTRIBUTING.md"),
    ("process", ".github/pull_request_template.md"),
    ("process", ".github/PULL_REQUEST_TEMPLATE.md"),
    ("process", ".github/PULL_REQUEST_TEMPLATE/*.md"),
    ("process", ".gitlab/merge_request_templates/*.md"),
    ("process", "CODEOWNERS"),
    ("process", ".github/CODEOWNERS"),
    ("process", "docs/CODEOWNERS"),
    ("claude-agent", ".claude/agents/**"),
    ("claude-command", ".claude/commands/**"),
    ("claude-skill", ".claude/skills/*/SKILL.md"),
    ("claude-rule", ".claude/rules/**"),
    ("claude-settings", ".claude/settings.json"),
    ("mcp", ".mcp.json"),
    ("ci", ".github/workflows/*.yml"),
    ("ci", ".github/workflows/*.yaml"),
    ("ci", ".gitlab-ci.yml"),
    ("ci", "Jenkinsfile"),
    ("ci", "azure-pipelines.yml"),
    ("ci", ".circleci/config.yml"),
    ("ci", "bitbucket-pipelines.yml"),
    ("commands", "package.json"),
    ("commands", "Makefile"),
    ("commands", "makefile"),
    ("commands", "GNUmakefile"),
    ("commands", "justfile"),
    ("commands", "Justfile"),
]
TEXT_EXT = (".md", ".mdc", ".txt", "")
# Personal files: listed so the user knows they exist, never hashed or imported.
PERSONAL = ["**/CLAUDE.local.md", ".claude/settings.local.json"]

CONFLICT_HINTS = [
    ("push", re.compile(r"\bgit push\b|\bpush (directly |straight )?(to|on) (main|master|develop|the default branch)\b", re.I)),
    ("force-push", re.compile(r"--force\b|\bpush -f\b|\bforce[- ]push", re.I)),
    ("skip-hooks", re.compile(r"--no-verify\b|\bskip (the )?(pre-commit|hooks?)\b", re.I)),
    ("skip-review", re.compile(r"\bskip(ping)? (the )?(code )?review\b|\bno review\b|\bwithout (a )?review\b", re.I)),
    ("skip-tests", re.compile(r"\bskip(ping)? (the )?tests\b|\bwithout (running )?tests\b|-DskipTests\b", re.I)),
    ("auto-merge", re.compile(r"\bauto-?merge\b|\bmerge (it )?(yourself|automatically)\b", re.I)),
    ("open-pr", re.compile(r"\b(open|create|raise) (a |an )?(pr|mr|pull request|merge request)\b", re.I)),
    ("network", re.compile(r"\bcurl\b[^\n|]*\|\s*(ba)?sh\b|\bwget\b[^\n|]*\|\s*(ba)?sh\b", re.I)),
]


def rel(path, root):
    return os.path.relpath(path, root).replace(os.sep, "/")


def walk(root, truncated=None):
    """Yield repo-relative paths of regular files, skipping vendored/build dirs and symlinks.

    Directories cut off by MAX_DEPTH are appended to `truncated`, so the scan never drops files silently."""
    root_depth = root.rstrip(os.sep).count(os.sep)
    for dirpath, dirnames, filenames in os.walk(root):
        depth = dirpath.count(os.sep) - root_depth
        keep = []
        for d in dirnames:
            if d in SKIP_DIRS or os.path.islink(os.path.join(dirpath, d)):
                continue
            # hidden dirs: only the ones that hold harness files
            if d.startswith(".") and d not in {".claude", ".github", ".cursor", ".windsurf", ".clinerules", ".junie",
                                               ".gitlab", ".circleci"}:
                continue
            keep.append(d)
        if depth >= MAX_DEPTH and keep and truncated is not None:
            truncated.append(rel(dirpath, root))
        dirnames[:] = keep if depth < MAX_DEPTH else []
        for f in filenames:
            p = os.path.join(dirpath, f)
            if os.path.islink(p) or not os.path.isfile(p):
                continue
            yield rel(p, root)


def match(path, pattern):
    if pattern.startswith("**/"):
        tail = pattern[3:]
        return fnmatch.fnmatchcase(path, tail) or fnmatch.fnmatchcase(path, "*/" + tail)
    if pattern.endswith("/**"):
        return path.startswith(pattern[:-2])
    return fnmatch.fnmatchcase(path, pattern) and path.count("/") == pattern.count("/")


def classify(path):
    for kind, pattern in SOURCES:
        if match(path, pattern):
            return kind
    return None


def read_text(root, path):
    with open(os.path.join(root, path), "rb") as fh:
        data = fh.read(MAX_BYTES_READ)
    return data.decode("utf-8-sig", "replace")


def sha256(root, path):
    h = hashlib.sha256()
    with open(os.path.join(root, path), "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def frontmatter(text):
    m = re.match(r"---\r?\n(.*?)\r?\n---", text, re.S)
    out = {}
    if not m:
        return out
    for line in m.group(1).splitlines():
        km = re.match(r"^([A-Za-z_-]+):\s*(.*)$", line)
        if km and km.group(1) in ("name", "description", "tools", "model", "argument-hint"):
            out[km.group(1)] = km.group(2).strip().strip("\"'")[:300]
    return out


def headings(text):
    found = []
    in_code = False
    for i, line in enumerate(text.splitlines(), 1):
        if line.lstrip().startswith("```"):
            in_code = not in_code
            continue
        if not in_code and re.match(r"^#{1,4} \S", line):
            found.append({"line": i, "text": line.strip()[:120]})
            if len(found) >= MAX_HEADINGS:
                break
    return found


def conflict_hints(text, path):
    hints = []
    for i, line in enumerate(text.splitlines(), 1):
        for tag, rx in CONFLICT_HINTS:
            if rx.search(line):
                hints.append({"where": f"{path}:{i}", "tag": tag})
                break
    return hints


def settings_summary(root, path):
    """Hook events and matcher counts; permission rule counts. Never the commands or rules themselves."""
    try:
        data = json.loads(read_text(root, path))
    except ValueError:
        return {"error": "invalid JSON"}
    hooks = data.get("hooks") if isinstance(data, dict) else None
    summary = {"hook_events": {}, "permissions": {}}
    if isinstance(hooks, dict):
        for event, groups in hooks.items():
            if isinstance(groups, list):
                summary["hook_events"][event] = sum(len(g.get("hooks", [])) for g in groups if isinstance(g, dict))
    perms = data.get("permissions") if isinstance(data, dict) else None
    if isinstance(perms, dict):
        for key in ("allow", "ask", "deny"):
            if isinstance(perms.get(key), list):
                summary["permissions"][key] = len(perms[key])
    return summary


def mcp_summary(root, path):
    try:
        data = json.loads(read_text(root, path))
    except ValueError:
        return {"error": "invalid JSON"}
    servers = data.get("mcpServers") if isinstance(data, dict) else None
    return {"servers": sorted(servers) if isinstance(servers, dict) else []}


def project_commands(root, path):
    text = read_text(root, path)
    if path.endswith("package.json"):
        try:
            scripts = json.loads(text).get("scripts") or {}
        except (ValueError, AttributeError):
            return []
        return sorted(scripts)[:60] if isinstance(scripts, dict) else []
    # best effort: Makefile `target:` and justfile `recipe param...:`; skips variables (`:=`), URLs and patterns
    justfile = os.path.basename(path).lower() == "justfile"
    rx = re.compile(r"^([A-Za-z0-9_][A-Za-z0-9_-]*)(?:\s+[^:#]*)?:(?![=/])" if justfile
                    else r"^([A-Za-z0-9][A-Za-z0-9_.-]*)\s*:(?![=/:])")
    names = []
    for line in text.splitlines():
        m = rx.match(line)
        if m and m.group(1) not in names:
            names.append(m.group(1))
    return names[:60]


def scan(root):
    root = os.path.abspath(root)
    sources, personal, truncated = [], [], []
    for path in sorted(walk(root, truncated)):
        if any(match(path, p) for p in PERSONAL):
            personal.append(path)
            continue
        kind = classify(path)
        if not kind:
            continue
        if kind in ("claude-agent", "claude-command", "claude-rule") and not path.endswith((".md", ".mdc")):
            continue
        full = os.path.join(root, path)
        entry = {"path": path, "kind": kind, "bytes": os.path.getsize(full), "sha256": sha256(root, path)}
        if kind == "claude-settings":
            entry["summary"] = settings_summary(root, path)
        elif kind == "mcp":
            entry["summary"] = mcp_summary(root, path)
        elif kind == "commands":
            entry["names"] = project_commands(root, path)
        elif kind != "ci" and (os.path.splitext(path)[1] in TEXT_EXT or path.endswith(".mdc")):
            text = read_text(root, path)
            entry["lines"] = text.count("\n") + 1
            if kind in ("claude-agent", "claude-command", "claude-skill"):
                entry["frontmatter"] = frontmatter(text)
            if path.endswith((".md", ".mdc")):  # never from CODEOWNERS or extension-less rule files
                entry["headings"] = headings(text)
            hints = conflict_hints(text, path)
            if hints:
                entry["conflict_hints"] = hints
        sources.append(entry)
    return {"root": root, "scanned_at": datetime.date.today().isoformat(), "sources": sources, "personal": personal,
            "depth_limited": sorted(set(truncated))}


def agent_name(entry):
    fm = entry.get("frontmatter", {})
    return fm.get("name") or os.path.splitext(os.path.basename(entry["path"]))[0]


def oneline(text):
    """Untrusted text (descriptions, names, paths) made safe for a markdown table cell in a draft."""
    text = re.sub(r"[`<>\x00-\x1f\x7f]", " ", str(text or ""))
    return re.sub(r"\s+", " ", text).replace("|", "\\|").strip()


def draft_project(inv):
    by_kind = {}
    for s in inv["sources"]:
        by_kind.setdefault(s["kind"], []).append(s)
    lines = [
        "# Project context",
        "",
        f"<!-- Draft from scan_harness.py on {inv['scanned_at']}. Curate every TODO from the sources; keep a Source: line per rule. -->",
        "",
        "## Sources",
        "",
    ]
    for s in inv["sources"]:
        lines.append(f"- `{oneline(s['path'])}` ({s['kind']})")
    lines += ["", "## Commands", "", "TODO: the exact build, lint, format, type-check and test commands, and when to run each.", ""]
    for s in by_kind.get("commands", []):
        if s.get("names"):
            lines.append(f"- `{oneline(s['path'])}`: " + ", ".join(f"`{oneline(n)}`" for n in s["names"][:30]))
    lines += ["", "## Rules", "",
              "TODO: one rule per bullet, each ending with `Source: <path>:<line>`. Keep the project's MUST/NEVER wording.", "",
              "## Conventions", "", "TODO: naming, structure, error handling, logging, testing, commit and branch style.", "",
              "## Review and release", "", "TODO: the project's own review checklist, required approvals, CI gates, release steps.", "",
              "## Glossary", "", "TODO: domain terms the squad must use correctly.", "",
              "## Conflicts with squad rules", "",
              "TODO: each point where the project's harness and the squad's safety rules differ, with the user's decision.", ""]
    hints = [h for s in inv["sources"] for h in s.get("conflict_hints", [])]
    for h in hints:
        lines.append(f"- [ ] `{oneline(h['where'])}` ({h['tag']}): TODO decide")
    if inv["personal"]:
        lines += ["", "<!-- Personal files, not imported: " + ", ".join(oneline(p).replace("--", "- -") for p in inv["personal"]) + " -->"]
    return "\n".join(lines) + "\n"


def draft_agents(inv):
    lines = [
        "# Project agents and the squad",
        "",
        "<!-- Relation: replaces | consult-before | run-alongside | ignore. Squad role: a dev-squad agent or pipeline step. -->",
        "",
        "| Project agent | What it does | Relation | Squad role / step | When |",
        "|---|---|---|---|---|",
    ]
    for s in inv["sources"]:
        if s["kind"] == "claude-agent":
            fm = s.get("frontmatter", {})
            desc = oneline(fm.get("description", ""))[:160]
            lines.append(f"| `{oneline(agent_name(s))}` (`{oneline(s['path'])}`) | {desc} | TODO | TODO | TODO |")
    cmds = [s for s in inv["sources"] if s["kind"] in ("claude-command", "claude-skill")]
    if cmds:
        lines += ["", "## Project commands and skills", "", "| Name | Path | Use it for |", "|---|---|---|"]
        for s in cmds:
            fm = s.get("frontmatter", {})
            name = fm.get("name") or os.path.splitext(os.path.basename(s["path"]))[0]
            if s["kind"] == "claude-skill":
                name = fm.get("name") or s["path"].split("/")[-2]
            lines.append(f"| `{oneline(name)}` | `{oneline(s['path'])}` | {oneline(fm.get('description', ''))[:160] or 'TODO'} |")
    settings = [s for s in inv["sources"] if s["kind"] in ("claude-settings", "mcp")]
    if settings:
        lines += ["", "## Harness the project already enforces", ""]
        for s in settings:
            lines.append(f"- `{oneline(s['path'])}`: {oneline(json.dumps(s.get('summary', {}), sort_keys=True))}")
    return "\n".join(lines) + "\n"


def fingerprint(entry):
    """What drift means for a source: its bytes, or for package.json/Makefile/justfile only its script names.

    `names:` entries are checked by --check only; the hook skips them, so a dependency bump never raises a warning."""
    if entry["kind"] == "commands":
        return "names:" + hashlib.sha256(json.dumps(entry.get("names", [])).encode()).hexdigest()
    return entry["sha256"]


def lock(inv):
    return {"version": 1, "generated": inv["scanned_at"],
            "sources": {s["path"]: fingerprint(s) for s in inv["sources"] if s["kind"] != "ci"}}


def check(inv, lock_path):
    with open(lock_path, encoding="utf-8") as fh:
        old = json.load(fh).get("sources", {})
    new = lock(inv)["sources"]
    return {
        "changed": sorted(p for p in old if p in new and new[p] != old[p]),
        "missing": sorted(p for p in old if p not in new),
        "new": sorted(p for p in new if p not in old),
    }


def write(path, text):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default=".", help="repository root (default: .)")
    ap.add_argument("--json", help="write the inventory to this path")
    ap.add_argument("--draft", metavar="DIR", help="write PROJECT.draft.md and agents.draft.md into DIR")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--lock-out", metavar="FILE",
                      help="write sources.lock.json right after writing the approved pack; FILE must be "
                           "<root>/.squad/project/sources.lock.json so the hook resolves paths from the same root")
    mode.add_argument("--check", metavar="FILE", help="compare the sources with a lock file; exit 1 on drift")
    args = ap.parse_args(argv)

    for lock_file in (args.lock_out, args.check):
        if lock_file:
            pack_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(lock_file))))
            if os.path.normcase(os.path.realpath(pack_root)) != os.path.normcase(os.path.realpath(args.root)):
                print(f"error: {lock_file} is not under {os.path.join(args.root, '.squad', 'project')}: run from the "
                      "directory that holds .squad/project/ (normally the repo root), or pass --root", file=sys.stderr)
                return 2

    inv = scan(args.root)
    if args.json:
        write(args.json, json.dumps(inv, indent=2) + "\n")
    if args.draft:
        write(os.path.join(args.draft, "PROJECT.draft.md"), draft_project(inv))
        write(os.path.join(args.draft, "agents.draft.md"), draft_agents(inv))
    if args.lock_out:
        write(args.lock_out, json.dumps(lock(inv), indent=2, sort_keys=True) + "\n")

    if args.check:
        if not os.path.isfile(args.check):
            print(f"no lock file at {args.check}: run /dev-squad:adopt first")
            return 2
        drift = check(inv, args.check)
        for key in ("changed", "missing", "new"):
            for p in drift[key]:
                print(f"{key}: {oneline(p)}")
        if any(drift.values()):
            print("DRIFT: re-run /dev-squad:adopt refresh")
            return 1
        print("OK: the project context pack matches its sources")
        return 0

    kinds = {}
    for s in inv["sources"]:
        kinds[s["kind"]] = kinds.get(s["kind"], 0) + 1
    print(f"{len(inv['sources'])} sources: " + ", ".join(f"{k}={v}" for k, v in sorted(kinds.items())))
    for s in inv["sources"]:
        if s["kind"] == "claude-agent":
            print(f"  agent {oneline(agent_name(s))}: {oneline(s['path'])}")
    hints = [h for s in inv["sources"] for h in s.get("conflict_hints", [])]
    for h in hints:
        print(f"  conflict hint ({h['tag']}): {oneline(h['where'])}")
    if inv["personal"]:
        print("  personal (not imported): " + ", ".join(oneline(p) for p in inv["personal"]))
    for d in inv["depth_limited"]:
        print(f"  depth limit ({MAX_DEPTH}) reached, not scanned below: {oneline(d)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
