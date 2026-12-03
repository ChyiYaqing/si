# pstack-codex

Treat the sibling `pstack/` directory as upstream input when developing this port. Use [the Codex harness guide](docs/harness/codex.md) to choose native tools and check available capabilities.

Edit Codex workflows in `skills/`. Regenerate the upstream overlay after changing a vendored file. Test candidate updates with `scripts/validate.sh` and inspect the diff before adopting them. See [Upstream maintenance](docs/upstream.md).

For plugin maintenance, use a temporary `CODEX_HOME` for install, update, uninstall and discovery checks. Use only the current project's scoped files for workflow fixtures.
