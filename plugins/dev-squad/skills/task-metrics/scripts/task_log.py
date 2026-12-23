#!/usr/bin/env python3
"""task_log: measure whether the squad helps, from real tasks (stdlib only, local files only).

One append-only file per task, <task>.jsonl, holds timestamped events. The report turns them
into active and elapsed time, rework and escaped defects, for tasks done with the squad and without it.

Usage:
  task_log.py start  <task> --type feature [--mode squad|solo] [--size S|M|L]
  task_log.py wait   <task>                      # waiting for the user: does not count as active time
  task_log.py resume <task>                      # the user answered; without it, the work after a wait counts as waiting
  task_log.py rework <task> --source qa|review|security|design|guard|user|other [--note "..."]
  task_log.py finish <task> [--outcome done|abandoned]
  task_log.py escape <task> [--note "..."]       # a defect found after the task was finished
  task_log.py report [--days N] [--json]

--at <ISO time with offset> back-fills an event. The files live in dev-squad/metrics/ inside the repository's git
directory: never committed, shared by all worktrees, and out of reach of the files a clone brings along. Set
$DEV_SQUAD_METRICS_DIR to keep them elsewhere (required outside a git repository).

Exit codes: 0 ok, 2 bad input (nothing was written).
"""

import argparse
import datetime
import json
import os
import re
import statistics
import subprocess
import sys

TYPES = ("feature", "bugfix", "hotfix", "ui", "perf", "db-change", "upgrade", "other")
MODES = ("squad", "solo")
SIZES = ("S", "M", "L")
SOURCES = ("qa", "review", "security", "design", "guard", "user", "other")
OUTCOMES = ("done", "abandoned")
EVENTS = ("start", "wait", "resume", "rework", "finish", "escape")
TASK_RE = re.compile(r"[a-z0-9][a-z0-9._-]{0,79}")
MIN_N = 5            # below this many tasks on either side, the report refuses to compare
MAX_NOTE = 200
UTC = datetime.timezone.utc


class BadInput(Exception):
    pass


def metrics_dir():
    override = os.environ.get("DEV_SQUAD_METRICS_DIR")
    if override:
        return os.path.abspath(os.path.expanduser(override))
    # On Windows, never run a git.exe that the repository ships in the current directory.
    os.environ.setdefault("NoDefaultCurrentDirectoryInExePath", "1")
    try:
        # safe.bareRepository: a clone can carry a bare repository in a subfolder; never take that for the git directory.
        out = subprocess.run(["git", "-c", "safe.bareRepository=explicit", "rev-parse", "--git-common-dir"],
                             capture_output=True, timeout=10)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise BadInput(f"cannot run git: {exc}")
    common = os.fsdecode(out.stdout).rstrip("\r\n")
    if out.returncode or not common:
        raise BadInput("not in a git repository; set DEV_SQUAD_METRICS_DIR to a folder for the log")
    directory = os.path.join(os.path.abspath(common), "dev-squad", "metrics")
    for part in (os.path.dirname(directory), directory):  # git older than 2.38 ignores safe.bareRepository
        if os.path.islink(part):
            raise BadInput(f"{part} is a symlink; refusing to use it")
    return directory


def parse_time(text):
    try:
        when = datetime.datetime.fromisoformat(re.sub(r"[zZ]$", "+00:00", text))
    except (TypeError, ValueError):
        raise BadInput(f"not an ISO time: {text!r}")
    if when.tzinfo is None:
        raise BadInput(f"time needs an offset, e.g. 2026-01-31T09:00:00+07:00: {text!r}")
    try:
        return when.astimezone(UTC)
    except OverflowError:
        raise BadInput(f"time out of range: {text!r}")


def is_valid(event):
    kind = event["event"]
    if kind == "start":
        return event.get("type") in TYPES and event.get("mode") in MODES and event.get("size") in (*SIZES, None)
    if kind == "rework":
        return event.get("source") in SOURCES
    if kind == "finish":
        return event.get("outcome") in OUTCOMES
    return kind in EVENTS


def read_events(path):
    """Valid events in file order, and the number of lines that were skipped."""
    events, bad = [], 0
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            if not line.strip():
                continue
            try:
                event = json.loads(line)
                if not is_valid(event):
                    raise BadInput("not an event this script writes")
                event["when"] = parse_time(event["at"])
            except (ValueError, KeyError, TypeError, AttributeError, RecursionError, BadInput):
                bad += 1
                continue
            events.append(event)
    return events, bad


def state_of(events):
    kinds = [e["event"] for e in events]
    if "start" not in kinds:
        return "none"
    if "finish" not in kinds:
        return "waiting" if kinds[-1] == "wait" else "open"
    return next(e["outcome"] for e in events if e["event"] == "finish")


ALLOWED = {"wait": ("open", "waiting"), "resume": ("waiting",), "rework": ("open", "waiting"),
           "finish": ("open", "waiting"), "escape": ("done",)}


def record(args):
    if not TASK_RE.fullmatch(args.task):
        raise BadInput(f"task name must match {TASK_RE.pattern}: {args.task!r}")
    now = datetime.datetime.now(UTC)
    when = parse_time(args.at) if args.at else now
    if when > now:
        raise BadInput("--at is in the future")
    directory = metrics_dir()
    path = os.path.join(directory, args.task + ".jsonl")
    if os.path.islink(path):
        raise BadInput(f"{path} is a symlink; refusing to write through it")
    if args.cmd == "start":
        if os.path.exists(path):
            raise BadInput(f"task {args.task!r} already has a log; pick another name")
        os.makedirs(directory, exist_ok=True)
    else:
        if not os.path.isfile(path):
            raise BadInput(f"no log for task {args.task!r}; run start first")
        events, _ = read_events(path)
        state = state_of(events)
        if state not in ALLOWED[args.cmd]:
            raise BadInput(f"cannot record {args.cmd}: task {args.task!r} is {state}")
        last = events[-1]["when"]
        if args.at and when < last:
            raise BadInput(f"--at is before the last event ({last.isoformat()})")
        when = max(when, last)  # the clock may have been set back
    event = {"event": args.cmd, "at": when.isoformat(timespec="seconds" if args.at else "milliseconds")}
    for key in ("type", "mode", "size", "source", "outcome", "note"):
        value = getattr(args, key, None)
        if value:
            event[key] = " ".join(value.split())[:MAX_NOTE]
    flags = os.O_WRONLY | os.O_APPEND | getattr(os, "O_NOFOLLOW", 0)
    if args.cmd == "start":
        flags |= os.O_CREAT | os.O_EXCL
    with os.fdopen(os.open(path, flags, 0o644), "w", encoding="utf-8") as fh:
        fh.write(json.dumps(event) + "\n")
    print(f"{args.cmd}: {args.task} ({path})")


def measure(task, events):
    start = next(e for e in events if e["event"] == "start")
    info = {"task": task, "type": start["type"], "mode": start["mode"], "size": start.get("size"),
            "state": state_of(events), "started": start["when"], "finished": None,
            "rework": [e["source"] for e in events if e["event"] == "rework"],
            "escaped": sum(e["event"] == "escape" for e in events),
            "unresumed": any(e["event"] == "wait" and after["event"] != "resume"
                             for e, after in zip(events, events[1:]))}
    finish = next((e for e in events if e["event"] == "finish"), None)
    if finish:
        info["finished"] = finish["when"]
        elapsed = (finish["when"] - start["when"]).total_seconds()
        waited = sum(max(0.0, (after["when"] - e["when"]).total_seconds())
                     for e, after in zip(events, events[1:]) if e["event"] == "wait")
        info["elapsed_min"] = round(max(0.0, elapsed) / 60, 1)
        info["active_min"] = round(max(0.0, elapsed - waited) / 60, 1)
    return info


def summarise(tasks):
    done = [t for t in tasks if t["state"] == "done"]
    n = len(done)
    out = {"done": n, "abandoned": sum(t["state"] == "abandoned" for t in tasks)}
    if n:
        out.update({
            "sizes": {s or "?": sum(t["size"] == s for t in done) for s in (*SIZES, None)
                      if any(t["size"] == s for t in done)},
            "median_active_min": round(statistics.median(t["active_min"] for t in done), 1),
            "median_elapsed_min": round(statistics.median(t["elapsed_min"] for t in done), 1),
            "tasks_with_rework": sum(bool(t["rework"]) for t in done),
            "rework_loops": sum(len(t["rework"]) for t in done),
            "tasks_with_escapes": sum(bool(t["escaped"]) for t in done),
            "escaped_defects": sum(t["escaped"] for t in done)})
    return out


def compare(groups):
    """Squad against solo, one task type at a time: mixing types would compare different work."""
    rows = []
    for kind in TYPES:
        squad, solo = groups.get(("squad", kind), {"done": 0}), groups.get(("solo", kind), {"done": 0})
        if not squad["done"] and not solo["done"]:
            continue
        row = {"type": kind, "squad_done": squad["done"], "solo_done": solo["done"],
               "enough_data": min(squad["done"], solo["done"]) >= MIN_N}
        if row["enough_data"] and solo["median_active_min"]:
            row["active_time_change_pct"] = round(
                100 * (squad["median_active_min"] / solo["median_active_min"] - 1))
        rows.append(row)
    return rows


def build_report(directory, days):
    tasks, bad = [], 0
    names = sorted(os.listdir(directory)) if os.path.isdir(directory) else []
    for name in names:
        path = os.path.join(directory, name)
        if not name.endswith(".jsonl") or not TASK_RE.fullmatch(name[:-6]) or not os.path.isfile(path):
            continue
        events, skipped = read_events(path)
        bad += skipped
        if any(e["event"] == "start" for e in events):
            tasks.append(measure(name[:-6], events))
    closed = [t for t in tasks if t["finished"]]
    if days is not None:
        cutoff = datetime.datetime.now(UTC) - datetime.timedelta(days=days)
        closed = [t for t in closed if t["finished"] >= cutoff]
    groups = {}
    for t in closed:
        groups.setdefault((t["mode"], t["type"]), []).append(t)
    groups = {key: summarise(value) for key, value in groups.items()}
    sources = {}
    for t in closed:
        for source in t["rework"] if (t["mode"], t["state"]) == ("squad", "done") else ():
            sources[source] = sources.get(source, 0) + 1
    return {"directory": directory, "days": days, "malformed_lines": bad,
            "groups": [dict(mode=m, type=k, **groups[m, k]) for m, k in sorted(groups)],
            "comparison": compare(groups), "squad_rework_sources": sources,
            "tasks_with_unresumed_wait": sorted(t["task"] for t in closed if t["unresumed"]),
            "open_tasks": [{"task": t["task"], "started": t["started"].isoformat(timespec="minutes")}
                           for t in tasks if not t["finished"]]}


def to_markdown(r):
    window = f"last {r['days']} days" if r["days"] is not None else "all time"
    lines = [f"# Task metrics ({window})", ""]
    if not r["groups"]:
        lines.append("No finished tasks.")
    else:
        lines += ["| Mode | Type | Done | Sizes | Abandoned | Median active | Median elapsed | Tasks sent back | Rework loops "
                  "| Tasks with escaped defects |", "|---|---|---|---|---|---|---|---|---|---|"]
        for g in r["groups"]:
            n = g["done"]
            cells = ([f"{g['median_active_min']} min", f"{g['median_elapsed_min']} min",
                      f"{g['tasks_with_rework']}/{n}", str(g["rework_loops"]), f"{g['tasks_with_escapes']}/{n}"]
                     if n else ["-"] * 5)
            sizes = " ".join(f"{k}:{v}" for k, v in g.get("sizes", {}).items()) or "-"
            lines.append(f"| {g['mode']} | {g['type']} | {n} | {sizes} | {g['abandoned']} | " + " | ".join(cells) + " |")
        lines += ["", "## Squad vs solo", ""]
        for c in r["comparison"]:
            counts = f"{c['squad_done']} squad, {c['solo_done']} solo"
            if not c["enough_data"]:
                lines.append(f"- {c['type']}: not enough data ({counts}; needs {MIN_N} of each)")
            elif "active_time_change_pct" in c:
                lines.append(f"- {c['type']}: squad median active time {c['active_time_change_pct']:+d}% ({counts})")
            else:
                lines.append(f"- {c['type']}: no ratio, the solo median is 0 min ({counts})")
        lines += ["", "Small samples of unlike tasks: a signal, not proof. Escaped defects take time to surface, "
                      "so recent tasks look better than they are."]
    if r["squad_rework_sources"]:
        ranked = sorted(r["squad_rework_sources"].items(), key=lambda kv: (-kv[1], kv[0]))
        lines += ["", "Squad rework by source: " + ", ".join(f"{k} {v}" for k, v in ranked)]
    if r["tasks_with_unresumed_wait"]:
        lines += ["", "Active time may be too low (no resume after a wait): " + ", ".join(r["tasks_with_unresumed_wait"])]
    if r["open_tasks"]:
        lines += ["", "Not finished (excluded): " + ", ".join(f"{t['task']} (since {t['started']})"
                                                              for t in r["open_tasks"])]
    if r["malformed_lines"]:
        lines += ["", f"Skipped {r['malformed_lines']} malformed line(s)."]
    return "\n".join(lines)


def parser():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    for cmd in EVENTS:
        s = sub.add_parser(cmd)
        s.add_argument("task")
        s.add_argument("--at", help="ISO time with offset (default: now)")
        if cmd == "start":
            s.add_argument("--type", choices=TYPES, required=True)
            s.add_argument("--mode", choices=MODES, default="squad")
            s.add_argument("--size", choices=SIZES)
        if cmd == "rework":
            s.add_argument("--source", choices=SOURCES, required=True)
        if cmd in ("rework", "escape"):
            s.add_argument("--note")
        if cmd == "finish":
            s.add_argument("--outcome", choices=OUTCOMES, default="done")
    r = sub.add_parser("report")
    r.add_argument("--days", type=int)
    r.add_argument("--json", action="store_true")
    return p


def main(argv=None):
    args = parser().parse_args(argv)
    try:
        if args.cmd == "report":
            if args.days is not None and not 0 < args.days <= 36500:
                raise BadInput("--days must be between 1 and 36500")
            report = build_report(metrics_dir(), args.days)
            print(json.dumps(report, indent=2) if args.json else to_markdown(report))
        else:
            record(args)
    except (BadInput, OSError) as exc:
        print(f"task_log: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
