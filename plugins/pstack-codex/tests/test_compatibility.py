import json
import os
import re
import runpy
import shutil
import subprocess
import tempfile
import tomllib
import unittest
from pathlib import Path
from queue import Queue
from threading import Event, Thread
from unittest.mock import Mock, patch


ROOT = Path(__file__).resolve().parents[1]
ID = "pstack-codex@pstack-local"
ROLES = sorted((ROOT / "agents").glob("*.toml"))
SKILLS = {path.parent.name for path in (ROOT / "skills").glob("*/SKILL.md")}
HISTORY = runpy.run_path(str(ROOT / "scripts/history.py"))
SYNC = runpy.run_path(str(ROOT / "scripts/sync-upstream.py"))


def command(*args, cwd=ROOT, env=None, check=True):
    return subprocess.run(
        [str(arg) for arg in args],
        cwd=cwd,
        env=env,
        check=check,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=45,
    )


class PackageTests(unittest.TestCase):
    def test_upstream_copy_ignores_dependency_links_and_rejects_bundled_links(self):
        with tempfile.TemporaryDirectory(prefix="pstack-sync-links-") as temporary:
            top = Path(temporary)
            upstream = top / "upstream"
            skill = upstream / "skills/example"
            commands = skill / "scripts/node_modules/.bin"
            commands.mkdir(parents=True)
            (commands / "tsc").symlink_to("../typescript/bin/tsc")
            (skill / "SKILL.md").write_text(
                "---\nname: example\npaths:\n  - 'docs/---index.md'\n\n  - '**/*.txt'\n"
                "icon: [\n  one,\n  two\n]\ncolor:\n- blue\n"
                "description: Example skill\nmetadata:\n  paths: keep\n---\n"
            )
            dotted = upstream / "skills/example.v1"
            dotted.mkdir()
            (dotted / "SKILL.md").write_text(
                "---\nname: example.v1\ndescription: Example skill\n---\n/example.v1 /exampleXv1\n"
            )
            (upstream / "docs/guide").mkdir(parents=True)
            (upstream / "LICENSE").write_text("Fixture license\n")
            output = top / "rendered"
            SYNC["render"](upstream, output)
            self.assertEqual(
                (output / "skills/example/SKILL.md").read_text(),
                "---\nname: example\n\ndescription: Example skill\nmetadata:\n  paths: keep\n---\n",
            )
            self.assertIn("$pstack-codex:example.v1 /exampleXv1", (output / "skills/example.v1/SKILL.md").read_text())
            self.assertFalse((output / "skills/example/scripts/node_modules").exists())
            (skill / "reference.md").symlink_to("missing.md")
            with self.assertRaisesRegex(ValueError, "unexpected symlink"):
                SYNC["render"](upstream, top / "rejected")
            bundled = output / "skills/example/reference.md"
            bundled.symlink_to("SKILL.md")
            with self.assertRaisesRegex(ValueError, "unexpected symlink"):
                SYNC["files"](output)

    @unittest.skipUnless(shutil.which("git"), "Git is required")
    def test_overlay_applies_with_host_git_diff_and_eol_settings(self):
        with tempfile.TemporaryDirectory(prefix="pstack-overlay-config-") as temporary:
            top = Path(temporary)
            base, package = top / "base", top / "package"
            for tree in (base, package):
                (tree / "skills").mkdir(parents=True)
                (tree / "docs/guide").mkdir(parents=True)
                (tree / "docs/guide/index.md").write_text("# Guide\n")
                (tree / "LICENSE").write_text("License\n")
            (base / "skills/example.md").write_bytes(b"before\r\n")
            (package / "skills/example.md").write_bytes(b"after\r\n")
            (package / "scripts").mkdir()
            (package / "patches").mkdir()
            for name in ("refresh-overlay.py", "sync-upstream.py", "patches/upstream.json"):
                relative = Path(name) if "/" in name else Path("scripts") / name
                shutil.copy2(ROOT / relative, package / relative)
            config = top / "gitconfig"
            config.write_text("[diff]\n\tnoprefix = true\n\tmnemonicPrefix = true\n[core]\n\tautocrlf = true\n")
            env = {**os.environ, "GIT_CONFIG_GLOBAL": str(config)}
            command("python3", package / "scripts/refresh-overlay.py", base, env=env)
            patch = package / "patches/codex.patch"
            command("git", "apply", "--whitespace=nowarn", patch, cwd=base, env=env)
            self.assertEqual((base / "skills/example.md").read_bytes(), b"after\r\n")

            origin = top / "origin"
            command("git", "init", "-q", origin, env=env)
            (origin / "example.sh").write_bytes(b"#!/bin/sh\n")
            command("git", "add", "example.sh", cwd=origin, env=env)
            command("git", "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                    "-c", "commit.gpgsign=false", "commit", "-qm", "fixture", cwd=origin, env=env)
            checkout = top / "checkout"
            with unittest.mock.patch.dict(os.environ, {"GIT_CONFIG_GLOBAL": str(config)}):
                SYNC["checkout"](str(origin), "HEAD", checkout)
            self.assertEqual((checkout / "example.sh").read_bytes(), b"#!/bin/sh\n")

    def test_packaged_names_and_policy(self):
        plugin = json.loads((ROOT / ".codex-plugin/plugin.json").read_text())
        catalog = json.loads((ROOT / ".agents/plugins/marketplace.json").read_text())
        upstream = json.loads((ROOT / "patches/upstream.json").read_text())
        self.assertEqual(plugin["version"], upstream["version"])
        self.assertEqual(f"{catalog['plugins'][0]['name']}@{catalog['name']}", ID)
        self.assertEqual(catalog["plugins"][0]["source"]["path"], "./")
        self.assertEqual(plugin["skills"], "./skills/")
        self.assertEqual(len(SKILLS), 61)
        self.assertIn("no-prose", SKILLS)
        self.assertEqual(len(list((ROOT / "skills/poteto-mode/playbooks").glob("*.md"))), 23)
        for name in SKILLS:
            with self.subTest(skill=name):
                folder = ROOT / "skills" / name
                _, frontmatter, _ = (folder / "SKILL.md").read_text().split("---", 2)
                self.assertIn(f"\nname: {name}\n", frontmatter)
                self.assertIn("\ndescription:", frontmatter)
                metadata = folder / "agents/openai.yaml"
                if name == "setup-pstack":
                    self.assertFalse(metadata.exists())
                else:
                    self.assertIn("allow_implicit_invocation: false", metadata.read_text())
        self.assertEqual(len(ROLES), 6)
        for path in ROLES:
            role = tomllib.loads(path.read_text())
            self.assertEqual(role["name"], path.stem)
            self.assertEqual(set(role), {"name", "description", "developer_instructions"})

    def test_references_resolve(self):
        self.assert_references_resolve(ROOT)

    def test_reference_check_works_under_test_parent(self):
        with tempfile.TemporaryDirectory(prefix="pstack-links-") as temporary:
            root = Path(temporary) / "test" / "pstack-codex"
            (root / "docs").mkdir(parents=True)
            (root / "docs/index.md").write_text("[Missing](missing.md)\n")
            with self.assertRaisesRegex(AssertionError, "missing.md"):
                self.assert_references_resolve(root)

    def assert_references_resolve(self, root):
        links = re.compile(r"\[[^\]\n]+\]\(([^)\s]+)\)")
        for folder in ("skills", "docs"):
            for path in (root / folder).rglob("*.md"):
                relative = path.relative_to(root)
                if "test" in relative.parts or "node_modules" in relative.parts:
                    continue
                for link in links.findall(path.read_text()):
                    target = link.split("#", 1)[0]
                    if not target or ":" in target or "<" in target:
                        continue
                    self.assertTrue((path.parent / target).exists(), f"{relative}: {link}")

    @unittest.skipUnless(shutil.which("git"), "Git is required")
    def test_read_only_worktree_audit(self):
        with tempfile.TemporaryDirectory(prefix="pstack-worktrees-") as temporary:
            top = Path(temporary)
            fixture = top / "root tree"
            commands = top / "bin"
            commands.mkdir()
            for name in ("gh", "origin"):
                stub = commands / name
                stub.write_text("#!/bin/sh\nexit 1\n")
                stub.chmod(0o755)
            env = {**os.environ, "PATH": f"{commands}:{os.environ['PATH']}"}
            command("git", "init", "-q", fixture)
            (fixture / "note.txt").write_text("original\n")
            command("git", "add", "note.txt", cwd=fixture)
            command("git", "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                    "-c", "commit.gpgsign=false", "commit", "-qm", "fixture", cwd=fixture)
            clean, changed = top / "clean tree", top / "changed tree"
            command("git", "worktree", "add", "-q", "-b", "clean", clean, cwd=fixture)
            command("git", "worktree", "add", "-q", "-b", "changed", changed, cwd=fixture)
            orphan = top / "orphan tree"
            command("git", "worktree", "add", "--orphan", "-b", "orphan", orphan, cwd=fixture)
            unreadable = top / "unreadable tree"
            command("git", "worktree", "add", "-q", "-b", "unreadable", unreadable, cwd=fixture)
            (changed / "note.txt").write_text("local edits\n")
            command("git", "tag", "origin/clean", cwd=fixture)
            command("git", "tag", "origin/main", cwd=fixture)
            command("git", "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                    "-c", "commit.gpgsign=false", "commit", "--allow-empty", "-qm", "remote ahead", cwd=fixture)
            command("git", "update-ref", "refs/remotes/origin/clean", "HEAD", cwd=fixture)
            command("git", "update-ref", "refs/remotes/origin/main", "HEAD", cwd=fixture)
            command("git", "worktree", "add", "-q", "-b", "remote-base", top / "remote base", cwd=fixture)
            du = commands / "du"
            du.write_text(
                '#!/bin/sh\ncase "$2" in *"changed tree"|*"unreadable tree") echo "1K partial"; exit 1;; esac\n'
                'exec "$PSTACK_TEST_REAL_DU" "$@"\n'
            )
            du.chmod(0o755)
            env["PSTACK_TEST_REAL_DU"] = shutil.which("du")
            script = ROOT / "skills/poteto-mode/scripts/worktree-audit.sh"
            result = command(script, fixture, env=env)
            rows = {line.split("\t")[-1].rsplit("/", 1)[-1]: line.split("\t")[:-1]
                    for line in result.stdout.splitlines()[2:]}
            self.assertEqual(rows[r"clean\ tree"][2:5], ["YES", "clean", "behind1"])
            self.assertEqual(rows[r"changed\ tree"][0], "?")
            self.assertEqual(rows[r"changed\ tree"][-1], "hold-changes")
            self.assertEqual(rows[r"unreadable\ tree"][3], "?")
            self.assertEqual(rows[r"unreadable\ tree"][-1], "hold-changes")
            self.assertEqual(rows[r"remote\ base"][2], "YES")
            self.assertEqual(rows[r"orphan\ tree"][1:5], ["?", "?", "clean", "?"])
            self.assertEqual((changed / "note.txt").read_text(), "local edits\n")
            self.assertNotIn("while", command(script, "--help").stdout)
            not_git = command(script, cwd=top, check=False)
            self.assertEqual(not_git.returncode, 1)
            self.assertIn("not in a git repo; pass a repo path", not_git.stderr)


class HistoryTests(unittest.TestCase):
    def test_missing_and_relative_workspace_metadata_are_excluded(self):
        with tempfile.TemporaryDirectory(prefix="pstack-history-") as temporary:
            cwd = Path(temporary).resolve()
            invalid = [{}, {"cwd": ""}, {"cwd": "."}, {"cwd": 7}, {"cwd": str(cwd / "other")}]
            server = Mock()
            server.request.return_value = {"data": [
                {"id": str(i), **thread} for i, thread in enumerate(invalid)
            ] + [{"id": "in-scope", "cwd": str(cwd)}]}
            original = Path.cwd()
            try:
                os.chdir(cwd)
                result = HISTORY["history"](server, cwd, None, 5, None, False)
                self.assertEqual([thread["id"] for thread in result["data"]], ["in-scope"])
                for thread in invalid:
                    server.request.reset_mock()
                    server.request.return_value = {"thread": thread}
                    with self.assertRaisesRegex(ValueError, "different workspace"):
                        HISTORY["history"](server, cwd, "requested", 5, None, False)
                    self.assertEqual(server.request.call_count, 1)
            finally:
                os.chdir(original)

    def test_failed_initialization_reaps_server_and_preserves_exception(self):
        app_server = HISTORY["AppServer"]
        server = app_server.__new__(app_server)
        server.process, server.reader = Mock(), Mock()
        server.stopped = Event()
        server.process.stdin.close.side_effect = BrokenPipeError
        server.process.poll.return_value = None
        server.request = Mock(side_effect=KeyboardInterrupt)
        with self.assertRaises(KeyboardInterrupt):
            server.__enter__()
        server.process.terminate.assert_called_once()
        server.process.wait.assert_called_once_with(timeout=5)
        self.assertTrue(server.stopped.is_set())

    def test_close_stops_reader_while_another_process_could_hold_stdout(self):
        app_server = HISTORY["AppServer"]
        server = app_server.__new__(app_server)
        server.process, server.stopped, server.messages = Mock(), Event(), Queue()
        server.process.poll.return_value = 0
        read_fd, write_fd = os.pipe()
        server.process.stdout = os.fdopen(read_fd)
        with os.fdopen(write_fd, "wb") as writer:
            server.reader = Thread(target=server.read_messages, daemon=True)
            server.reader.start()
            try:
                writer.write(b'{"id": 1}\n')
                writer.flush()
                self.assertEqual(server.receive(lambda message: message.get("id") == 1, timeout=2), {"id": 1})
            finally:
                server.close()
            self.assertFalse(server.reader.is_alive())
            self.assertTrue(server.process.stdout.closed)

    def test_malformed_rpc_error_reports_protocol_failure(self):
        app_server = HISTORY["AppServer"]
        server = app_server.__new__(app_server)
        server.sequence, server.send = 0, Mock()
        for error in (None, {}, {"message": []}):
            with self.subTest(error=error):
                server.receive = Mock(return_value={"error": error})
                with self.assertRaisesRegex(RuntimeError, "initialize: invalid error response"):
                    server.request("initialize", {})


@unittest.skipUnless(shutil.which("codex"), "Codex CLI is required for native integration")
class NativeTests(unittest.TestCase):
    def fixture(self):
        temporary = tempfile.TemporaryDirectory(prefix="pstack-lifecycle-")
        self.addCleanup(temporary.cleanup)
        top = Path(temporary.name).resolve()
        package = top / "local marketplace"
        shutil.copytree(ROOT, package, ignore=shutil.ignore_patterns(".git", "node_modules", "__pycache__"))
        home = top / "codex home"
        home.mkdir()
        return top, package, home, {**os.environ, "CODEX_HOME": str(home)}

    def fail_after_native(self, top, env, native_command, interrupt=False):
        tools = top / "bin"
        tools.mkdir()
        shim = tools / "codex"
        shim.write_text(
            '#!/bin/sh\n'
            'if [ "$1 $2" = "$PSTACK_TEST_FAIL_AFTER" ] || [ "$1 $2 $3" = "$PSTACK_TEST_FAIL_AFTER" ]; then\n'
            '    "$PSTACK_TEST_REAL_CODEX" "$@" >/dev/null || exit\n'
            '    echo "fixture failure after native mutation" >&2\n'
            '    if [ "$PSTACK_TEST_INTERRUPT" = yes ]; then kill -INT "$PPID"; fi\n'
            '    exit 23\n'
            'fi\n'
            'exec "$PSTACK_TEST_REAL_CODEX" "$@"\n'
        )
        shim.chmod(0o755)
        return {
            **env,
            "PATH": f"{tools}:{env['PATH']}",
            "PSTACK_TEST_REAL_CODEX": shutil.which("codex"),
            "PSTACK_TEST_FAIL_AFTER": native_command,
            "PSTACK_TEST_INTERRUPT": "yes" if interrupt else "no",
        }

    def test_role_write_failure_restores_files_and_links(self):
        _, _, home, _ = self.fixture()
        roles = home / "agents"
        roles.mkdir()
        regular = roles / "pstack-architect.toml"
        link = roles / "pstack-reviewer.toml"
        regular.write_bytes(b"original")
        link.symlink_to("previous.toml")
        previous = {regular.name: regular.read_bytes(), link.name: link.readlink()}
        sources = {name: b"updated" for name in (*previous, "pstack-verifier.toml")}
        manifest = home / ".pstack-roles.json"
        manifest.mkdir()
        replace = runpy.run_path(str(ROOT / "scripts/manage-plugin.py"))["replace_roles"]
        with self.assertRaises(OSError):
            replace(home, previous, sources)
        self.assertEqual(regular.read_bytes(), b"original")
        self.assertEqual(link.readlink(), Path("previous.toml"))
        self.assertEqual(set(roles.iterdir()), {regular, link})

    def test_migrate_links_and_protect_edited_roles(self):
        top, package, home, env = self.fixture()
        command(package / "install.sh", cwd=top, env=env)
        cache = home / "plugins/cache/pstack-local/pstack-codex"
        cached = next(cache.glob("*/agents/pstack-reviewer.toml"))
        role = home / "agents" / cached.name
        role.unlink()
        role.symlink_to(cached)
        command(package / "update.sh", cwd=top, env=env)
        self.assertFalse(role.is_symlink())
        with os.fdopen(os.open(role, os.O_RDONLY | os.O_NOFOLLOW), "rb") as reader:
            self.assertEqual(reader.read(), cached.read_bytes())
        source = package / "agents" / role.name
        source.write_bytes(source.read_bytes() + b"\n# patched\n")
        command(package / "update.sh", cwd=top, env=env)
        self.assertEqual(role.read_bytes(), source.read_bytes())
        edited = role.read_bytes() + b"# personal\n"
        role.write_bytes(edited)
        rejected = command(package / "update.sh", cwd=top, env=env, check=False)
        self.assertNotEqual(rejected.returncode, 0)
        self.assertIn("already in use", rejected.stderr)
        self.assertEqual(role.read_bytes(), edited)
        command(package / "uninstall.sh", cwd=top, env=env)
        self.assertEqual(list(role.parent.iterdir()), [role])
        self.assertEqual(role.read_bytes(), edited)

    def test_invalid_role_does_not_replace_installed_files(self):
        top, package, home, env = self.fixture()
        command(package / "install.sh", cwd=top, env=env)
        role = "pstack-reviewer.toml"
        source = package / "agents" / role
        original = source.read_bytes()
        installed = home / "agents" / role
        source.unlink()
        source.symlink_to("missing.toml")
        rejected = command(package / "update.sh", cwd=top, env=env, check=False)
        self.assertNotEqual(rejected.returncode, 0)
        self.assertFalse(installed.is_symlink())
        self.assertEqual(installed.read_bytes(), original)

        source.unlink()
        rejected = command(package / "update.sh", cwd=top, env=env, check=False)
        self.assertNotEqual(rejected.returncode, 0)
        self.assertIn(role, rejected.stderr)
        self.assertEqual(installed.read_bytes(), original)

        source.write_text("invalid TOML\n")
        manifest = package / ".codex-plugin/plugin.json"
        values = json.loads(manifest.read_text())
        values["version"] = "99.0.0"
        manifest.write_text(json.dumps(values))
        rejected = command(package / "update.sh", cwd=top, env=env, check=False)
        self.assertNotEqual(rejected.returncode, 0)
        self.assertIn(role, rejected.stderr)
        self.assertFalse(installed.is_symlink())
        self.assertEqual(installed.read_bytes(), original)

    def test_post_install_failure_rolls_back_cache_links_and_enablement(self):
        top, package, home, env = self.fixture()
        command(package / "install.sh", cwd=top, env=env)
        config = home / "config.toml"
        config.write_text(
            config.read_text().replace("enabled = true", "enabled = false")
            + '\n[plugins."unrelated@elsewhere"]\nenabled = true\n'
        )
        before = tomllib.loads(config.read_text())
        role = home / "agents/pstack-reviewer.toml"
        previous_path = next(home.glob("plugins/cache/pstack-local/pstack-codex/*/agents/pstack-reviewer.toml"))
        previous_role = role.read_bytes()
        role.unlink()
        role.symlink_to(previous_path)
        (package / "agents/pstack-reviewer.toml").write_text(previous_role.decode() + "\n# Updated\n")
        manifest = package / ".codex-plugin/plugin.json"
        values = json.loads(manifest.read_text())
        values["version"] = "99.0.0"
        manifest.write_text(json.dumps(values))

        env = self.fail_after_native(top, env, "plugin add")
        rejected = command(package / "update.sh", cwd=top, env=env, check=False)
        self.assertNotEqual(rejected.returncode, 0)
        self.assertIn("fixture failure after native mutation", rejected.stderr)
        self.assertEqual(tomllib.loads(config.read_text()), before)
        self.assertEqual(role.readlink(), previous_path)
        self.assertEqual(role.read_bytes(), previous_role)
        self.assertFalse((previous_path.parents[2] / "99.0.0").exists())

    def test_first_install_rollback_removes_only_new_plugin_entries(self):
        for native_command, interrupt in (("plugin marketplace add", False), ("plugin add", False), ("plugin add", True)):
            with self.subTest(native_command=native_command, interrupt=interrupt):
                top, package, home, env = self.fixture()
                config = home / "config.toml"
                config.write_text('[plugins."unrelated@elsewhere"]\nenabled = true\n')
                before = tomllib.loads(config.read_text())
                rejected = command(package / "install.sh", cwd=top,
                                   env=self.fail_after_native(top, env, native_command, interrupt), check=False)
                self.assertNotEqual(rejected.returncode, 0)
                if interrupt:
                    self.assertEqual(rejected.returncode, 130)
                self.assertIn("fixture failure after native mutation", rejected.stderr)
                self.assertEqual(tomllib.loads(config.read_text()), before)
                self.assertEqual(list((home / "agents").iterdir()), [])
                cache_parent = home / "plugins/cache/pstack-local"
                self.assertEqual(list(cache_parent.iterdir()), [])
                command(package / "install.sh", cwd=top, env=env)

    def test_lifecycle_rejects_profile_lock_symlink(self):
        top, package, home, env = self.fixture()
        marker = home / "unrelated.txt"
        marker.write_text("preserve\n")
        lock = home / ".pstack-codex.lock"
        lock.symlink_to(marker)
        rejected = command(package / "install.sh", cwd=top, env=env, check=False)
        self.assertNotEqual(rejected.returncode, 0)
        self.assertIn("lock file must not be a symlink", rejected.stderr)
        self.assertEqual(marker.read_text(), "preserve\n")
        self.assertFalse((home / "config.toml").exists())

    def test_broken_unrelated_marketplace_and_moved_package(self):
        top, package, home, env = self.fixture()
        other = top / "unrelated"
        manifest = other / ".agents/plugins/marketplace.json"
        manifest.parent.mkdir(parents=True)
        manifest.write_text('{"name":"unrelated","plugins":[]}')
        command("codex", "plugin", "marketplace", "add", other, "--json", cwd=top, env=env)
        other.rename(top / "moved unrelated")

        command(package / "install.sh", cwd=top, env=env)
        command(package / "update.sh", cwd=top, env=env)
        moved = top / "moved pstack"
        package.rename(moved)
        for _ in range(2):
            command(moved / "uninstall.sh", cwd=top, env=env)
        config = tomllib.loads((home / "config.toml").read_text())
        self.assertEqual(set(config["marketplaces"]), {"unrelated"})
        self.assertNotIn(ID, config.get("plugins", {}))
        self.assertEqual(list((home / "agents").iterdir()), [])

    def test_lifecycle_rejects_paths_outside_selected_profile(self):
        top, package, _, env = self.fixture()
        for index, relative in enumerate(("agents", "plugins/cache", "config.toml")):
            with self.subTest(path=relative):
                home = top / f"linked profile {index}"
                link = home / relative
                link.parent.mkdir(parents=True)
                outside = top / f"outside {index}"
                outside.mkdir()
                target = outside / "config.toml" if relative == "config.toml" else outside
                if target != outside:
                    target.write_text('model = "preserve-me"\n')
                link.symlink_to(target)
                profile_env = {**env, "CODEX_HOME": str(home)}
                for action in ("install", "uninstall"):
                    rejected = command(package / f"{action}.sh", cwd=top, env=profile_env, check=False)
                    self.assertNotEqual(rejected.returncode, 0)
                    self.assertIn("outside the selected Codex profile", rejected.stderr)
                self.assertEqual(list(outside.iterdir()), [target] if target != outside else [])

    def test_install_discover_update_recover_uninstall(self):
        with tempfile.TemporaryDirectory(prefix="pstack-native-") as temporary:
            top = Path(temporary)
            fixture = top / "workspace"
            fixture.mkdir()
            other = top / "other workspace"
            other.mkdir()
            package = top / "local marketplace"
            shutil.copytree(ROOT, package, ignore=shutil.ignore_patterns(".git", "node_modules", "__pycache__"))
            codex_dir = top / "codex home"
            codex_dir.mkdir()
            env = {**os.environ, "CODEX_HOME": str(codex_dir)}
            env.pop("PSTACK_TEST_MODEL_KEY", None)
            (codex_dir / "agents").mkdir()
            conflict = codex_dir / "agents" / ROLES[0].name
            conflict.write_text("user owned\n")
            blocked = command(package / "install.sh", cwd=fixture, env=env, check=False)
            self.assertNotEqual(blocked.returncode, 0)
            self.assertIn("already in use", blocked.stderr)
            self.assertEqual(conflict.read_text(), "user owned\n")
            conflict.unlink()
            for _ in range(2):
                command(package / "install.sh", cwd=fixture, env=env)

            listed = json.loads(command("codex", "plugin", "list", "--marketplace", "pstack-local",
                                        "--json", cwd=fixture, env=env).stdout)
            self.assertTrue(listed["installed"])
            prompt = command("codex", "debug", "prompt-input", "Local package probe", cwd=fixture, env=env).stdout
            self.assertIn("pstack-codex:setup-pstack", prompt)
            self.assertNotIn("pstack-codex:poteto-mode", prompt)
            for role in ROLES:
                self.assertIn(role.stem, prompt)
                self.assertFalse((codex_dir / "agents" / role.name).is_symlink())

            marker = "Pstack native installation fixture marker."
            skill_file = package / "skills/poteto-mode/SKILL.md"
            with skill_file.open("a") as output:
                output.write(f"\n{marker}\n")
            command(package / "update.sh", cwd=fixture, env=env)
            args = (
                "-c", 'model_provider="pstack_test"',
                "-c", 'model_providers.pstack_test={name="Fixture",base_url="http://127.0.0.1:1",env_key="PSTACK_TEST_MODEL_KEY"}',
            )
            with HISTORY["AppServer"](fixture, args, env) as server:
                data = server.request("skills/list", {"cwds": [str(fixture)], "forceReload": True})["data"]
                installed = {skill["name"]: Path(skill["path"]) for row in data for skill in row["skills"]
                             if skill.get("pluginId") == ID and skill["enabled"]}
                self.assertEqual(set(installed), {f"pstack-codex:{name}" for name in SKILLS})
                self.assertIn(marker, installed["pstack-codex:poteto-mode"].read_text())
                for explicit in (False, True):
                    thread = server.request(
                        "thread/start", {"cwd": str(fixture), "sandbox": "read-only", "approvalPolicy": "never"}
                    )["thread"]
                    prompt_text = "$pstack-codex:poteto-mode " if explicit else ""
                    prompt_text += "Verify a local parser change."
                    server.request("turn/start", {"threadId": thread["id"], "input": [
                        {"type": "text", "text": prompt_text}
                    ]})
                    server.receive(lambda event: event.get("method") == "turn/completed")
                    self.assertEqual(marker in Path(thread["path"]).read_text(), explicit)
                recovered = HISTORY["history"](server, fixture, thread["id"], 5, None, False)
                self.assertIn("Verify a local parser change.", json.dumps(recovered))
                listed = HISTORY["history"](server, fixture, None, 5, None, False)
                self.assertIn(thread["id"], {row["id"] for row in listed["data"]})
                with self.assertRaisesRegex(ValueError, "different workspace"):
                    HISTORY["history"](server, other, thread["id"], 5, None, False)
                self.assertEqual(HISTORY["history"](server, other, None, 5, None, False)["data"], [])

            old_temp_name = codex_dir / "agents" / f".{ROLES[0].name}.pstack-update"
            old_temp_name.write_text("unrelated file\n")
            manifest_path = package / ".codex-plugin/plugin.json"
            manifest = json.loads(manifest_path.read_text())
            manifest["version"] = "99.0.0"
            manifest_path.write_text(json.dumps(manifest))
            command(package / "update.sh", cwd=fixture, env=env)
            for role in ROLES:
                self.assertTrue((codex_dir / "agents" / role.name).resolve(strict=True).is_file())
                self.assertFalse((codex_dir / "agents" / role.name).is_symlink())
                self.assertEqual((codex_dir / "agents" / role.name).read_bytes(), role.read_bytes())
            self.assertEqual(old_temp_name.read_text(), "unrelated file\n")

            conflict.unlink()
            conflict.write_text("personal override\n")
            for _ in range(2):
                command(package / "uninstall.sh", cwd=fixture, env=env)
            self.assertEqual(conflict.read_text(), "personal override\n")
            self.assertEqual(set(conflict.parent.iterdir()), {conflict, old_temp_name})
            after = json.loads(command("codex", "plugin", "marketplace", "list", "--json",
                                       cwd=fixture, env=env).stdout)
            self.assertNotIn("pstack-local", {entry["name"] for entry in after["marketplaces"]})
