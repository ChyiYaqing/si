---
name: setup-pstack
description: Check pstack plugin and agent-role availability in Codex. When asked, help configure supported models and reasoning effort in a Codex role's TOML file. Use for $pstack-codex:setup-pstack, plugin setup, or pstack role configuration.
---

# Set up pstack for Codex

Check that the local plugin loads and the user can select `$pstack-codex:poteto-mode`. Inspect `codex plugin list --marketplace pstack-local --json` when CLI is available. Use the [installation guide](../../README.md#install) to distinguish a missing plugin from a missing subagent role.

Native roles default to the current Codex environment's model selection. Check whether `pstack-implementer`, `pstack-explorer` and `pstack-verifier` are exposed. The installer registers all bundled roles for the selected Codex home. Built-in roles work for delegation when custom roles are unavailable.

Only when asked to customize, help the user choose project or personal agent settings. Read their existing `.codex/agents/<role>.toml` or `~/.codex/agents/<role>.toml` first and retain their instructions. Add `model` or `model_reasoning_effort` only for values the current client accepts. For installer-managed role files, use a project role file to override the profile locally. See [Codex custom agents](https://learn.chatgpt.com/docs/agent-configuration/subagents#custom-agents).

For a first workflow, ask for a goal and its real pass condition. Use the bundled verification skill to add a reusable driver for tests, CLI or UI if the user requests one. Suggest `$pstack-codex:poteto-help` when the user needs to choose a workflow.
