#!/usr/bin/env python3
"""Install or remove the local Codex plugin and its native agent roles."""

import argparse
import fcntl
import hashlib
import json
import os
import runpy
import shutil
import subprocess
import tempfile
import tomllib
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
NAME = "pstack-codex"
MARKET = "pstack-local"
PLUGIN = f"{NAME}@{MARKET}"
MARKET_KEY = f"marketplaces.{MARKET}"
PLUGIN_KEY = f"plugins.{PLUGIN}"
INSTALL_ERRORS = (OSError, ValueError, subprocess.CalledProcessError, KeyboardInterrupt)
REQUIRED_ROLES = {
    f"pstack-{role}.toml"
    for role in ("architect", "comment-sicko", "explorer", "implementer", "reviewer", "verifier")
}


def codex(home, *args):
    result = subprocess.run(
        ["codex", "plugin", *args, "--json"],
        check=True,
        stdout=subprocess.PIPE,
        text=True,
        env={**os.environ, "CODEX_HOME": str(home)},
    )
    return json.loads(result.stdout)


def settings(home):
    try:
        with (home / "config.toml").open("rb") as file:
            config = tomllib.load(file)
    except FileNotFoundError:
        config = {}
    return {
        MARKET_KEY: config.get("marketplaces", {}).get(MARKET),
        PLUGIN_KEY: config.get("plugins", {}).get(PLUGIN),
    }


def check_marketplace(config, allow_moved=False):
    market = config[MARKET_KEY]
    if market is None:
        return False
    source = market.get("source", "")
    if market.get("source_type") == "local" and source:
        path = Path(source).expanduser().resolve()
        if path == ROOT:
            return True
        if allow_moved and config[PLUGIN_KEY] is not None and not path.exists():
            return True
    raise ValueError(f"{MARKET} already points to another source: {source}")


def owned_link(path, cache):
    if not path.is_symlink():
        return False
    target = path.readlink()
    try:
        version, folder, filename = target.relative_to(cache).parts
    except ValueError:
        return False
    return version != ".." and folder == "agents" and filename == path.name


def role_sources():
    sources = {}
    for file in sorted((ROOT / "agents").glob("pstack-*.toml")):
        if file.is_symlink() or not file.is_file():
            raise ValueError(f"expected a regular agent file: {file}")
        content = file.read_bytes()
        try:
            role = tomllib.loads(content.decode())
        except ValueError as error:
            raise ValueError(f"invalid agent file {file}: {error}") from error
        if role.get("name") != file.stem or any(
            not isinstance(role.get(key), str) or not role[key].strip()
            for key in ("description", "developer_instructions")
        ):
            raise ValueError(f"invalid agent definition in {file}: expected matching name, description and instructions")
        sources[file.name] = content
    missing = REQUIRED_ROLES - sources.keys()
    if missing:
        raise ValueError(f"missing required agent definitions: {', '.join(sorted(missing))}")
    return sources


def managed_roles(home, cache, required=()):
    manifest = home / ".pstack-roles.json"
    if manifest.is_symlink():
        raise ValueError(f"role manifest must not be a symlink: {manifest}")
    hashes = json.loads(manifest.read_bytes()) if manifest.exists() else {}
    if not isinstance(hashes, dict):
        raise ValueError(f"invalid role manifest: {manifest}")
    managed = {}
    for path in (home / "agents").glob("pstack-*.toml"):
        if owned_link(path, cache):
            managed[path.name] = path.readlink()
        elif path.name in hashes and not path.is_symlink() and path.is_file():
            content = path.read_bytes()
            if hashlib.sha256(content).hexdigest() == hashes[path.name]:
                managed[path.name] = content
    for name in required:
        path = home / "agents" / name
        if name not in managed and (path.exists() or path.is_symlink()):
            raise ValueError(f"agent path is already in use: {path}")
    return managed


def replace_roles(home, previous, sources):
    roles = home / "agents"
    manifest = home / ".pstack-roles.json"
    hashes = {name: hashlib.sha256(data).hexdigest() for name, data in sources.items()}
    with tempfile.TemporaryDirectory(prefix=".pstack-roles-", dir=home) as directory:
        staging = Path(directory)
        for name, data in sources.items():
            (staging / name).write_bytes(data)
        index = staging / manifest.name
        index.write_text(json.dumps(hashes, sort_keys=True) + "\n")
        changed = []
        try:
            for name in sorted(previous.keys() | sources.keys()):
                if previous.get(name) == sources.get(name):
                    continue
                path = roles / name
                changed.append(name)
                if name in sources:
                    (staging / name).replace(path)
                else:
                    path.unlink()
            index.replace(manifest)
        except (OSError, KeyboardInterrupt):
            for name in reversed(changed):
                path = roles / name
                if name not in previous:
                    path.unlink(missing_ok=True)
                    continue
                original = previous[name]
                saved = staging / name
                saved.unlink(missing_ok=True)
                if isinstance(original, Path):
                    saved.symlink_to(original)
                else:
                    saved.write_bytes(original)
                saved.replace(path)
            raise


def restore_settings(home, previous):
    current = settings(home)
    edits = [
        {"keyPath": key, "value": value, "mergeStrategy": "replace"}
        for key, value in previous.items()
        if current[key] != value
    ]
    if edits:
        AppServer = runpy.run_path(str(ROOT / "scripts/history.py"))["AppServer"]
        with AppServer(home, env={**os.environ, "CODEX_HOME": str(home)}) as server:
            server.request("config/batchWrite", {"edits": edits})


def install(home, operation, cache):
    sources = role_sources()
    previous = settings(home)
    configured = check_marketplace(previous)
    if operation == "update" and not configured:
        raise ValueError("local marketplace is absent; run install.sh first")

    roles = home / "agents"
    roles.mkdir(exist_ok=True)
    previous_roles = managed_roles(home, cache, sources)

    cache.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=".pstack-recovery-", dir=cache.parent))
    backup = staging / "previous-cache"
    keep_backup = False
    try:
        if cache.exists():
            shutil.copytree(cache, backup, symlinks=True)
        try:
            if not configured:
                codex(home, "marketplace", "add", str(ROOT))
            result = codex(home, "add", PLUGIN)
            installed = Path(result.get("installedPath", "")).resolve()
            if installed.parent != cache:
                raise ValueError(f"unexpected Codex plugin cache path: {installed}")

            targets = {name: installed / "agents" / name for name in sources}
            for name, target in targets.items():
                if target.is_symlink() or not target.is_file() or target.read_bytes() != sources[name]:
                    raise ValueError(f"agent definition changed during install: {target}")
            if managed_roles(home, cache, sources) != previous_roles:
                raise ValueError("agent files changed during install")
            replace_roles(home, previous_roles, sources)
        except INSTALL_ERRORS as error:
            keep_backup = True
            try:
                if cache.exists() or cache.is_symlink():
                    cache.rename(staging / "failed-cache")
                if backup.exists():
                    backup.rename(cache)
                restore_settings(home, previous)
            except (*INSTALL_ERRORS, RuntimeError) as rollback:
                raise RuntimeError(f"{error}; rollback failed: {rollback}. Recovery files: {staging}") from error
            keep_backup = False
            raise
    finally:
        if not keep_backup:
            shutil.rmtree(staging)
    print(f"{PLUGIN} is enabled with {len(sources)} agent roles in {home}.")


def uninstall(home, cache):
    previous = managed_roles(home, cache)
    if check_marketplace(settings(home), allow_moved=True):
        codex(home, "marketplace", "remove", MARKET)
    codex(home, "remove", PLUGIN)
    if managed_roles(home, cache) != previous:
        raise ValueError("agent files changed during uninstall")
    for name in previous:
        (home / "agents" / name).unlink()
    (home / ".pstack-roles.json").unlink(missing_ok=True)
    print(f"{PLUGIN} was removed from {home}.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("install", "update", "uninstall"))
    parser.add_argument("--codex-home", type=Path, default=os.environ.get("CODEX_HOME") or "~/.codex")
    args = parser.parse_args()
    home = args.codex_home.expanduser().resolve()
    home.mkdir(parents=True, exist_ok=True)
    cache_path = home / "plugins/cache" / MARKET / NAME
    lock_path = home / ".pstack-codex.lock"
    if lock_path.is_symlink():
        raise ValueError(f"lock file must not be a symlink: {lock_path}")
    lock_fd = os.open(lock_path, os.O_WRONLY | os.O_CREAT | os.O_APPEND | os.O_NOFOLLOW, 0o600)
    with os.fdopen(lock_fd, "a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        for path in (cache_path, home / "agents", home / "config.toml"):
            if not path.resolve().is_relative_to(home):
                raise ValueError(f"path resolves outside the selected Codex profile: {path}")
        cache = cache_path.parent.resolve() / NAME
        if cache.is_symlink():
            raise ValueError(f"expected a regular plugin cache directory: {cache}")
        if args.operation == "uninstall":
            uninstall(home, cache)
        else:
            install(home, args.operation, cache)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        raise SystemExit(130) from None
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as error:
        raise SystemExit(f"pstack-codex: {error}") from None
