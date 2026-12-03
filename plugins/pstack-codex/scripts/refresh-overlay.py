#!/usr/bin/env python3
"""Rebuild the Codex patch from a rendered upstream base and this package."""

import runpy
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SYNC = runpy.run_path(str(ROOT / "scripts/sync-upstream.py"))


def populate(source, target):
    for item in SYNC["VENDORED"]:
        src, dst = source / item, target / item
        dst.parent.mkdir(parents=True, exist_ok=True)
        if src.is_dir():
            shutil.copytree(src, dst, ignore=shutil.ignore_patterns(".git", "node_modules", ".DS_Store"))
        else:
            shutil.copy2(src, dst)


def main(base):
    with tempfile.TemporaryDirectory(prefix="pstack-overlay-") as temporary:
        repo = Path(temporary)

        def git(*args):
            return subprocess.run(
                ["git", "-c", "diff.noprefix=false", "-c", "diff.mnemonicPrefix=false",
                 "-c", "core.autocrlf=false", *args],
                cwd=repo,
                check=True,
                stdout=subprocess.PIPE,
            ).stdout

        git("init", "--quiet")
        populate(base, repo)
        git("add", "--force", *SYNC["VENDORED"])
        for item in SYNC["VENDORED"]:
            path = repo / item
            if path.is_dir():
                shutil.rmtree(path)
            else:
                path.unlink()
        populate(ROOT, repo)
        git("add", "-N", "--ignore-removal", "--force", *SYNC["VENDORED"])
        patch = git("diff", "--binary", "--no-ext-diff", "--no-color", "--", *SYNC["VENDORED"])
        (ROOT / "patches/codex.patch").write_bytes(patch)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: refresh-overlay.py RENDERED_UPSTREAM_BASE")
    main(Path(sys.argv[1]).resolve())
