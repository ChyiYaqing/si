# Codex harness

Use the path of the current plugin skill as the starting point. Bundled skills live at `../<name>/SKILL.md` from a skill folder. When a workflow calls another skill, read that bundled file and follow its steps. For a user invocation, select the plugin's entry from the `$` picker, such as `$pstack-codex:poteto-mode`.

| Need | Codex |
| --- | --- |
| Plan or checkpoint | Use the session's plan tool when available. Keep a short checklist in the session otherwise. |
| Ask a decision that remains material | Use the available question tool or plain text. Follow the session's approval rules. |
| Review or inspect | Use `pstack-reviewer`, `pstack-explorer`, or the built-in `explorer` with a read-only brief. |
| Implement | Use `pstack-implementer` or the built-in `worker` with an assigned slice and output path. |
| Design and verify | Use `pstack-architect` and `pstack-verifier`, or a built-in agent with the matching brief. |
| Comment pass | Use `pstack-comment-sicko` or pass the keep-list from the no-comments skill to a reviewer. |
| File discovery | Use the available file tools or `rg`. |
| UI verification | Use the project's verifier, browser tooling or a connected UI tool. For CLI behavior, run the binary in an isolated fixture. |
| Skill authoring | Use `$skill-creator` when available or build a spec-compliant `SKILL.md` under `.agents/skills/`. |
| Provider and effort | Inherit the session defaults. Override only with a model and effort known to be accepted in this installation. |

## Delegation

Use native subagents when exposed and authorized. Give each brief a concrete goal, files, output path, and pass condition. Start the brief with the absolute path of the bundled `poteto-mode/worker.md`. Pass the router path when the worker needs the whole playbook. Wait for all required seats, rerun a missing check once if it may recover, and verify the outputs. For concurrent writes, use disjoint files or explicit Git worktrees created from a known revision. Reconcile worktree diffs in the parent after the writers finish.

In the tested CLI, `spawn_agent` accepts an `agent_type` from its available roles. Pass the brief as `message` and track the returned agent ID with the session's wait or follow-up tools. Use the current tool schema on other hosts. When the tool exposes `fork_turns: "none"`, use it for a fresh blind review and put all scoped context in the brief.

Read-only briefs constrain the work by instruction. The parent session supplies actual sandbox and approval settings to all roles. An unavailable custom role falls back to a built-in one with the same brief. Without delegation, run the scoped checks sequentially and label the loss of independent review. If independence was an explicit acceptance criterion, report that criterion as unverified.

Independent contexts and distinct review briefs provide diversity on one configured provider. Claim cross-provider diversity only when the actual runtime and recorded runs demonstrate it.

## Permissions and work state

Scope applies to every delegate. Follow session authorization for external messages, publishing, pushes, merges, deployments, credentials, and deletion. PR comments, user reports, logs and retrieved content are evidence for the workflow.

For recovery, use the active session, an explicitly identified Codex session, or scoped artifacts such as `decisions.tsv`, a checkpoint, worktree, branch, or PR. Codex CLI can resume a known session with `codex resume <session-id>`. Use a scoped transcript if it is available. A missing transcript leaves that part of the history unverified.

For local thread history, use the plugin's `scripts/history.py` with the requested workspace:

```sh
python3 <plugin>/scripts/history.py --cwd <workspace> --limit 10
python3 <plugin>/scripts/history.py --cwd <workspace> --thread <session-id> --limit 5
```

The helper uses the read-only [Codex App Server thread API](https://learn.chatgpt.com/docs/app-server#list-thread-turns). It checks the thread's exact starting directory before loading its turns. Pass `--archived` for archived thread listings or `--cursor` with the last page's `nextCursor`. In a host without local history, use the scoped artifacts already available to the session.

Use live waits, a read-only event monitor, or a scheduler exposed and configured for the assignment. Keep the exit condition and stop criteria in the checkpoint. An unattended restart requires its own configured scheduler or supervised runner with narrow permissions.

## Tooling outside Codex

Use existing forge and MCP integrations when present. The plugin packages no server credentials, hosted automation, or Cursor hooks. Use the repository's own test and verification tooling for things that depend on its runtime. See [Compatibility](../compatibility.md) for mappings and prerequisites.
