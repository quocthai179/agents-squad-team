#!/usr/bin/env python3
"""tree_state — print hashes of the repository's state, to see whether a read-only agent changed it (stdlib only).

Run it before and after the agent and compare the output: any differing line is a change. It writes nothing.
Not covered: git-ignored files, remote-tracking refs, .squad/reports/, .squad/tmp/,
.squad/ui/shots/ and files outside the repository.
"""
import argparse
import hashlib
import os
import stat
import subprocess
import sys

EXCLUDE = ["--", ":/", ":(top,exclude).squad/reports", ":(top,exclude).squad/tmp",
           ":(top,exclude).squad/ui/shots"]


def git(*args):
    res = subprocess.run(["git", "-c", "core.fsmonitor=false", *args], capture_output=True)
    if res.returncode:
        raise SystemExit(f"git {args[0]} failed: {res.stderr.decode('utf-8', 'replace').strip()}")
    return res.stdout


def describe(path):
    """Type, mode and content of one path, without following a symlink or opening a special file."""
    try:
        mode = os.lstat(path).st_mode
        if stat.S_ISLNK(mode):
            return b"link " + os.fsencode(os.readlink(path))
        if not stat.S_ISREG(mode):
            return b"special %o" % mode
        digest = hashlib.sha256()
        with open(path, "rb") as fh:
            for chunk in iter(lambda: fh.read(1 << 20), b""):
                digest.update(chunk)
        return b"file %o " % mode + digest.hexdigest().encode()
    except OSError as err:
        return b"unreadable " + type(err).__name__.encode()


def files(paths):
    return b"\0".join(os.fsencode(p) + b"\0" + describe(p) for p in sorted(paths))


def main():
    argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter).parse_args()
    os.chdir(os.fsdecode(git("rev-parse", "--show-toplevel")).rstrip("\n"))
    common = os.path.abspath(os.fsdecode(git("rev-parse", "--git-common-dir")).rstrip("\n"))
    hooks = os.path.abspath(os.fsdecode(git("rev-parse", "--git-path", "hooks")).rstrip("\n"))
    listed = git("ls-files", "-z", "--cached", "--others", "--exclude-standard", *EXCLUDE).split(b"\0")
    state = {
        "head": git("rev-parse", "--symbolic-full-name", "HEAD") + git("rev-parse", "HEAD"),
        "refs": git("for-each-ref", "refs/heads", "refs/tags", "refs/stash"),
        "index": git("ls-files", "--stage", "-z", *EXCLUDE),
        "files": files({os.fsdecode(p) for p in listed if p}),
        "git-config": files([os.path.join(common, "config")]),
        "git-hooks": files([os.path.join(hooks, n) for n in os.listdir(hooks)] if os.path.isdir(hooks) else []),
    }
    for name, data in state.items():
        print(f"{name}: {hashlib.sha256(data).hexdigest()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
