#!/usr/bin/env python3
"""Render pstack's Codex adaptation from an upstream snapshot."""

import argparse
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
LOCK = json.loads((ROOT / "patches/upstream.json").read_text())
VENDORED = ("skills", "docs/guide", "LICENSE")
CLAUDE_NOTE = (
    "In Claude Code, read [the Claude Code adapter](../../docs/harness/claude-code.md) "
    "once per session before you follow this skill. It maps the Cursor names in pstack skills to Claude Code."
)
CODEX_NOTE = "Read [the Codex harness guide](../../docs/harness/codex.md) for tool, agent and path conventions."
POLICY = "policy:\n  allow_implicit_invocation: false\n"
IGNORED = (".git", "node_modules", ".DS_Store")
CURSOR_FIELD = re.compile(r"^(?:disable-model-invocation|icon|color|paths):")
FRONTMATTER_DELIMITER = re.compile(r"^---[ \t]*(?:\n|$)", re.M)


def upstream_snapshot(path):
    path = path.resolve()
    for candidate in (path, path / "pstack"):
        if all((candidate / item).exists() for item in (*VENDORED, "plugin.json")):
            return candidate
    raise ValueError(f"not an upstream pstack snapshot: {path}")


def vendored_root(root, item):
    relative = Path(item)
    for entry in (relative, *relative.parents):
        if entry != Path(".") and (root / entry).is_symlink():
            raise ValueError(f"unexpected symlink in vendored files: {root / entry}")
    return root / relative


def strip_cursor_fields(metadata):
    lines = []
    removing = False
    for line in metadata.splitlines(keepends=True):
        if CURSOR_FIELD.match(line):
            removing = True
            continue
        if not line.strip() or line.lstrip().startswith("#"):
            lines.append(line)
            continue
        if removing and (
            line[0].isspace() or line.startswith(("- ", "-\t", "]", "}")) or line.strip() == "-"
        ):
            continue
        removing = False
        lines.append(line)
    return "".join(lines)


def render(source, destination):
    ignore = shutil.ignore_patterns(*IGNORED)

    def check_entries(directory, names):
        skipped = ignore(directory, names)
        for name in set(names) - skipped:
            path = Path(directory) / name
            if path.is_symlink():
                raise ValueError(f"unexpected symlink in upstream: {path}")
        return skipped

    for item in VENDORED:
        src, dst = vendored_root(source, item), destination / item
        dst.parent.mkdir(parents=True, exist_ok=True)
        if src.is_dir():
            shutil.copytree(src, dst, ignore=check_entries)
        else:
            shutil.copy2(src, dst)

    skills = list((destination / "skills").glob("*/SKILL.md"))
    names = "|".join(re.escape(name) for name in sorted(
        (path.parent.name for path in skills), key=len, reverse=True
    ))
    invocation = re.compile(r"(?<![\w./:<>-])/(?:pstack:)?(" + names + r")(?![\w/-])")
    for skill in skills:
        parts = FRONTMATTER_DELIMITER.split(skill.read_text(), maxsplit=2)
        if len(parts) != 3 or parts[0]:
            raise ValueError(f"invalid skill frontmatter: {skill}")
        _, metadata, body = parts
        if re.search(r"^disable-model-invocation:\s*true\s*$", metadata, re.M):
            policy_path = skill.parent / "agents/openai.yaml"
            policy_path.parent.mkdir(exist_ok=True)
            if policy_path.exists():
                raise ValueError(f"merge the upstream skill policy: {policy_path}")
            policy_path.write_text(POLICY)
        metadata = strip_cursor_fields(metadata)
        skill.write_text(f"---\n{metadata}---\n{body.replace(CLAUDE_NOTE, CODEX_NOTE)}")

    for folder in ("skills", "docs/guide"):
        for path in (destination / folder).rglob("*.md"):
            if "test" in path.relative_to(destination).parts:
                continue
            content = path.read_text()
            updated = invocation.sub(r"$pstack-codex:\1", content)
            updated = updated.replace("~/.cursor/skills/", "~/.agents/skills/")
            updated = updated.replace(".cursor/skills/", ".agents/skills/")
            if updated != content:
                path.write_text(updated)


def files(path):
    snapshot = {}
    for item in VENDORED:
        entry = vendored_root(path, item)
        for file in entry.rglob("*") if entry.is_dir() else (entry,):
            relative = file.relative_to(path)
            if set(IGNORED) & set(relative.parts):
                continue
            if file.is_symlink():
                raise ValueError(f"unexpected symlink in vendored files: {file}")
            if file.is_file():
                snapshot[relative] = file.read_bytes(), bool(file.stat().st_mode & 0o111)
    return snapshot


def checkout(remote, ref, directory):
    subprocess.run(["git", "init", "--quiet", str(directory)], check=True)
    subprocess.run(["git", "fetch", "--quiet", "--depth=1", remote, ref], cwd=directory, check=True)
    subprocess.run(
        ["git", "-c", "core.autocrlf=false", "checkout", "--quiet", "--detach", "FETCH_HEAD"],
        cwd=directory,
        check=True,
    )
    return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=directory, text=True).strip()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--source", type=Path, help="local upstream checkout or exported pstack directory")
    source.add_argument("--ref", help="upstream Git ref (default: pinned commit)")
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--check", action="store_true", help="compare the rendered tree with the package")
    action.add_argument("--output", type=Path, help="write a review candidate to a new directory")
    action.add_argument("--base-output", type=Path, help="write the pre-overlay tree for patch maintenance")
    args = parser.parse_args()

    with tempfile.TemporaryDirectory(prefix="pstack-sync-") as temporary:
        work = Path(temporary)
        commit = "local snapshot"
        if args.source:
            upstream = upstream_snapshot(args.source)
        else:
            commit = checkout(LOCK["repository"], args.ref or LOCK["commit"], work / "upstream")
            upstream = upstream_snapshot(work / "upstream")
        version = json.loads((upstream / "plugin.json").read_text())["version"]
        rendered = work / "rendered"
        rendered.mkdir()
        render(upstream, rendered)
        if not args.base_output:
            subprocess.run(
                ["git", "-c", "core.autocrlf=false", "apply", "--whitespace=nowarn", str(ROOT / "patches/codex.patch")],
                cwd=rendered,
                check=True,
            )
        if args.check:
            expected, actual = files(rendered), files(ROOT)
            differences = sorted(path for path in expected.keys() | actual.keys() if expected.get(path) != actual.get(path))
            if version != LOCK["version"] or differences:
                print(f"Upstream version: {version} (pinned: {LOCK['version']})")
                for path in differences:
                    print(path)
                return 1
            print(f"Rendered pstack {version} matches this package ({len(expected)} files).")
        else:
            output = (args.output or args.base_output).resolve()
            output.mkdir()
            for path in rendered.iterdir():
                shutil.move(path, output / path.name)
            print(f"Rendered pstack {version} at {commit}: {output}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        raise SystemExit(f"pstack upstream sync: {error}") from None
