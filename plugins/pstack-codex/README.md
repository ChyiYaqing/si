# pstack for Codex

[中文说明](README.zh-CN.md) · [Workflow guide](docs/guide/README.md) · [Compatibility](docs/compatibility.md)

pstack brings verifiable engineering playbooks to Codex. It includes 59 upstream skills, native agent roles for delegation and review, scoped session history, PR monitoring, and formal verification tools.

## Install

Use Codex CLI 0.172.0 or a version with equivalent local plugin commands, Bash, and Python 3.11 or later on macOS or Linux.

```sh
cd pstack-codex
./install.sh
```

The installer registers the local marketplace, enables the plugin through Codex, and installs six regular TOML files under `$CODEX_HOME/agents/` (default `~/.codex/agents/`). Keep this directory at a stable location for marketplace refreshes. Use `--codex-home PATH` on any lifecycle command to target a separate Codex profile.

Run `./update.sh` after updating the package files. It refreshes the installed cache even when the manifest version stays the same. Run `./uninstall.sh` to remove the plugin, its marketplace and its unmodified managed roles. A same-named role you created yourself takes precedence in a trusted project's `.codex/agents/`.

Install and update migrate legacy role links automatically. The installer records SHA-256 hashes in `$CODEX_HOME/.pstack-roles.json`. An edited or unrelated role with the same name blocks installation and updates. Uninstall preserves those files.

For a CLI-only plugin installation without the extra agent roles, run `codex plugin marketplace add "$(pwd -P)"` followed by `codex plugin add pstack-codex@pstack-local`. The workflows can use Codex's built-in roles in this setup.

## Use

Start a new Codex session and select a skill from the `$` picker. Use the full name in text:

```text
$pstack-codex:poteto-mode Refactor the parser. Done means all existing parser fixtures pass.
$pstack-codex:how Explain how requests reach the RPC handlers, with code references.
$pstack-codex:arena Compare two data models. Run the same acceptance checks on both candidates.
$pstack-codex:interrogate Independently review the current diff for regressions.
```

Read the [Codex harness guide](docs/harness/codex.md) for native subagents, worktree isolation, and history. GitHub PR monitoring needs `gh` and Bun. Statechart needs a supported JavaScript runtime and the relevant TLC or Lean toolchain. See [Compatibility](docs/compatibility.md) for details.

## Maintain

Run `scripts/validate.sh` for packaging checks and a temporary native CLI installation. See [Upstream maintenance](docs/upstream.md) for the pinned source, overlay and update workflow.

Adapted from [Cursor pstack](https://github.com/cursor/plugins/tree/main/pstack), version 0.15.50. [MIT license](LICENSE).
