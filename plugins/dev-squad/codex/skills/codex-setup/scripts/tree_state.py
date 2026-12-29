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


def git(top, *args):
    res = subprocess.run(["git", "-c", "core.fsmonitor=false", *args], cwd=top, capture_output=True)
    if res.returncode:
        raise SystemExit(f"git {args[0]} failed: {res.stderr.decode('utf-8', 'replace').strip()}")
    return res.stdout


def is_repository(path):
    """True for the top level of a submodule or nested repository (a broken .git resolves to the outer repository)."""
    if not os.path.lexists(os.path.join(path, ".git")):
        return False
    res = subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=path, capture_output=True)
    return res.returncode == 0 and os.path.realpath(os.fsdecode(res.stdout).rstrip("\n")) == os.path.realpath(path)


def head(top):
    ref = subprocess.run(["git", "symbolic-ref", "-q", "HEAD"], cwd=top, capture_output=True).stdout
    commit = subprocess.run(["git", "rev-parse", "--verify", "-q", "HEAD"], cwd=top, capture_output=True).stdout
    return b"ref " + ref + b"commit " + commit  # either is empty when detached or without commits


def describe(path):
    """Type, mode and content of one path, without following a symlink or opening a special file."""
    try:
        mode = os.lstat(path).st_mode
        if stat.S_ISLNK(mode):
            return b"link " + os.fsencode(os.readlink(path))
        if stat.S_ISDIR(mode) and is_repository(path):
            return b"repository " + repr(repository_state(path)).encode()
        if not stat.S_ISREG(mode):
            return b"special %o" % mode
        digest = hashlib.sha256()
        with open(path, "rb") as fh:
            for chunk in iter(lambda: fh.read(1 << 20), b""):
                digest.update(chunk)
        return b"file %o " % mode + digest.hexdigest().encode()
    except OSError as err:
        return b"unreadable " + type(err).__name__.encode()


def files(top, paths):
    return b"\0".join(os.fsencode(p) + b"\0" + describe(os.path.join(top, p)) for p in sorted(paths))


def git_path(top, *args):
    return os.path.join(top, os.fsdecode(git(top, "rev-parse", *args)).rstrip("\n"))


def repository_state(top):
    common, hooks = git_path(top, "--git-common-dir"), git_path(top, "--git-path", "hooks")
    listed = git(top, "ls-files", "-z", "--cached", "--others", "--exclude-standard", *EXCLUDE).split(b"\0")
    # the excluded directories themselves count when they are symlinks: reports would be written elsewhere
    links = [p for p in (".squad", ".squad/reports", ".squad/tmp", ".squad/ui", ".squad/ui/shots")
             if os.path.islink(os.path.join(top, p))]
    state = {
        "head": head(top),
        "refs": git(top, "for-each-ref", "refs/heads", "refs/tags", "refs/stash"),
        "index": git(top, "ls-files", "--stage", "-z", *EXCLUDE),
        "files": files(top, {os.fsdecode(p) for p in listed if p} | set(links)),
        "git-config": files(common, ["config", "info/exclude", "info/attributes"])
        + describe(git_path(top, "--git-path", "config.worktree")),
        "git-hooks": files(hooks, os.listdir(hooks) if os.path.isdir(hooks) else []),
    }
    return {name: hashlib.sha256(data).hexdigest() for name, data in state.items()}


def main():
    argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter).parse_args()
    for name, digest in repository_state(os.fsdecode(git(".", "rev-parse", "--show-toplevel")).rstrip("\n")).items():
        print(f"{name}: {digest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
